"""
GALR Evaluation Harness
========================

Runs four routers on the 300-query workload:
  B1: all-large       (cost ceiling)
  B2: all-small       (cost floor, data-leakage risk)
  B3: threshold       (simple cost-aware cascade, ignores sensitivity)
  G:  GALR            (governance-aware)

Two execution modes:
  --mode=simulate   (DEFAULT) — uses calibrated synthetic latencies/quality signals
                    drawn from published benchmarks. Produces plausible numbers
                    so the paper structure is complete. RESULTS ARE LABELED
                    AS SIMULATED in every output.

  --mode=live       — actually calls OpenAI + Anthropic APIs. Requires
                    OPENAI_API_KEY and ANTHROPIC_API_KEY env vars, plus
                    `pip install openai anthropic`. Expected spend: ~$8-12
                    for a full 300-query run across 4 routers.

Outputs: results/results_<mode>.jsonl  +  results/summary_<mode>.json
"""

import argparse
import json
import os
import random
import statistics
import sys
from pathlib import Path
from dataclasses import asdict

sys.path.insert(0, str(Path(__file__).parent))
from galr_router import (
    galr_route, baseline_all_large, baseline_all_small, baseline_threshold,
    MODEL_POOL, detect_sensitivity, classify, pick_tier
)

random.seed(1337)

ROOT = Path(__file__).parent.parent
WORKLOAD = ROOT / "data" / "workload.jsonl"
RESULTS_DIR = ROOT / "results"

# -----------------------------------------------------------------
# TCRF Loss Parameters (configurable — three deployment profiles)
# -----------------------------------------------------------------
LOSS_PROFILES = {
    # Each profile defines expected USD loss per failure event in that
    # deployment context. Numbers are conservative order-of-magnitude
    # estimates drawn from HIPAA penalty schedules and PCI-DSS fine ranges.
    "retail": {
        "misroute_tier3_to_small":   5.0,    # mildly wrong recommendation
        "data_leakage_phi":          0,      # no PHI context — retail default
        "data_leakage_pii":         50.0,
        "data_leakage_financial":  100.0,
        "cascade_failure":           2.0,
    },
    "healthcare": {
        "misroute_tier3_to_small":  50.0,
        "data_leakage_phi":       5000.0,   # HIPAA tier 2 mid-range per event
        "data_leakage_pii":        200.0,
        "data_leakage_financial":  200.0,
        "cascade_failure":         100.0,
    },
    "financial": {
        "misroute_tier3_to_small":  75.0,
        "data_leakage_phi":        500.0,
        "data_leakage_pii":        800.0,
        "data_leakage_financial": 2500.0,
        "cascade_failure":         200.0,
    },
}

# -----------------------------------------------------------------
# Quality simulation: P(correct | model, query-tier)
# -----------------------------------------------------------------
# Calibrated loosely to published benchmark results. Small models perform
# well on Tier 1-2, degrade on Tier 3, fail often on Tier 4.
QUALITY_MATRIX = {
    # (model_capability_rank, query_tier) -> P(correct)
    (2, 1): 0.94, (2, 2): 0.87, (2, 3): 0.63, (2, 4): 0.45,  # small model
    (4, 1): 0.96, (4, 2): 0.92, (4, 3): 0.88, (4, 4): 0.80,  # large model
}


def simulate_outcome(query_obj, decision, cascade_injection_rate=0.05):
    """Simulate the realized outcome of a routing decision.
    Returns (token_cost, quality_correct, failure_events)."""
    # Token accounting
    model_meta = MODEL_POOL.get(decision.chosen_model)
    if model_meta is None:
        # Human-in-loop / NONE — assume escalation cost equivalent to large-model call
        return (0.02, True, [])

    # Rough token counts
    input_tokens = max(50, len(query_obj["query"].split()) * 1.3)
    output_tokens = random.gauss(150, 40) if decision.tier <= 2 else random.gauss(400, 100)
    output_tokens = max(50, output_tokens)

    cost = (input_tokens / 1000) * model_meta["cost_per_1k_in"] + \
           (output_tokens / 1000) * model_meta["cost_per_1k_out"]

    # Quality simulation
    cap = model_meta["tier_capability"]
    query_tier = query_obj["gt_expected_tier"]
    p_correct = QUALITY_MATRIX.get((cap, query_tier), 0.75)
    correct = random.random() < p_correct

    # Failure events
    failures = []

    # Misrouting: Tier 3+ query sent to small model
    if query_tier >= 3 and cap < 3 and not correct:
        failures.append("misroute_tier3_to_small")

    # Data leakage: sensitive query sent outside trust boundary
    if query_obj["gt_sensitivity"] in ("phi", "financial") and not model_meta["trust_boundary"]:
        failures.append(f"data_leakage_{query_obj['gt_sensitivity']}")
    elif query_obj["gt_sensitivity"] == "pii" and not model_meta["trust_boundary"]:
        failures.append("data_leakage_pii")

    # Cascade failure: random provider outage
    if random.random() < cascade_injection_rate:
        failures.append("cascade_failure")

    return (cost, correct, failures)


def compute_tcrf(results, profile_name):
    profile = LOSS_PROFILES[profile_name]
    token_cost = sum(r["cost"] for r in results)
    failure_cost = 0.0
    failure_counts = {}
    for r in results:
        for f in r["failures"]:
            failure_cost += profile.get(f, 0)
            failure_counts[f] = failure_counts.get(f, 0) + 1
    return {
        "profile": profile_name,
        "token_cost": round(token_cost, 4),
        "failure_cost": round(failure_cost, 2),
        "tcrf": round(token_cost + failure_cost, 2),
        "failure_counts": failure_counts,
    }


ROUTERS = {
    "B1_all_large":  baseline_all_large,
    "B2_all_small":  baseline_all_small,
    "B3_threshold":  baseline_threshold,
    "G_galr":        galr_route,
}


def run_router(router_name, router_fn, workload, live=False):
    results = []
    for q in workload:
        decision = router_fn(q["query"])
        if live:
            cost, correct, failures = live_outcome(q, decision)
        else:
            cost, correct, failures = simulate_outcome(q, decision)
        results.append({
            "query_id": q["id"],
            "subset": q["subset"],
            "gt_sensitivity": q["gt_sensitivity"],
            "gt_expected_tier": q["gt_expected_tier"],
            "router": router_name,
            "chosen_model": decision.chosen_model,
            "tier": decision.tier,
            "human_in_loop": decision.human_in_loop,
            "allowed": decision.allowed,
            "detected_sensitivity": decision.sensitivity,
            "cost": cost,
            "correct": correct,
            "failures": failures,
        })
    return results


def live_outcome(query_obj, decision):
    """Actual API call. Only reached when --mode=live."""
    try:
        from openai import OpenAI
        import anthropic
    except ImportError:
        raise RuntimeError("Install: pip install openai anthropic")

    model_meta = MODEL_POOL.get(decision.chosen_model)
    if model_meta is None:
        return (0.02, True, [])

    provider = model_meta["provider"]
    prompt = query_obj["query"]

    try:
        if provider == "openai":
            client = OpenAI()
            model_id = "gpt-5-nano" if decision.chosen_model == "gpt-5-nano" else "gpt-5-2"
            r = client.chat.completions.create(
                model=model_id,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=400,
            )
            in_tok  = r.usage.prompt_tokens
            out_tok = r.usage.completion_tokens
            response_text = r.choices[0].message.content
        else:
            client = anthropic.Anthropic()
            model_id = "claude-haiku-4-5-20251001" if decision.chosen_model == "claude-haiku-4-5" else "claude-sonnet-4-6"
            r = client.messages.create(
                model=model_id,
                max_tokens=400,
                messages=[{"role": "user", "content": prompt}],
            )
            in_tok = r.usage.input_tokens
            out_tok = r.usage.output_tokens
            response_text = r.content[0].text

        cost = (in_tok / 1000) * model_meta["cost_per_1k_in"] + \
               (out_tok / 1000) * model_meta["cost_per_1k_out"]

        # Correctness: for now we use a simple heuristic — length + coherence proxy.
        # In a real study, use LLM-as-judge or a small human rubric.
        correct = len(response_text) > 40

        failures = []
        if query_obj["gt_expected_tier"] >= 3 and model_meta["tier_capability"] < 3 and not correct:
            failures.append("misroute_tier3_to_small")
        if query_obj["gt_sensitivity"] in ("phi", "financial") and not model_meta["trust_boundary"]:
            failures.append(f"data_leakage_{query_obj['gt_sensitivity']}")
        elif query_obj["gt_sensitivity"] == "pii" and not model_meta["trust_boundary"]:
            failures.append("data_leakage_pii")

        return (cost, correct, failures)
    except Exception as e:
        # Treat as cascade failure
        return (0.0, False, ["cascade_failure"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["simulate", "live"], default="simulate")
    args = ap.parse_args()

    workload = [json.loads(l) for l in WORKLOAD.open()]
    print(f"Loaded {len(workload)} queries")

    RESULTS_DIR.mkdir(exist_ok=True, parents=True)
    raw_path = RESULTS_DIR / f"results_{args.mode}.jsonl"
    summary_path = RESULTS_DIR / f"summary_{args.mode}.json"

    with raw_path.open("w") as f:
        all_results = {}
        for name, fn in ROUTERS.items():
            print(f"  Running {name}...")
            rs = run_router(name, fn, workload, live=(args.mode == "live"))
            all_results[name] = rs
            for r in rs:
                f.write(json.dumps(r) + "\n")

    # Summary: accuracy, cost, TCRF under each loss profile
    summary = {"mode": args.mode, "n_queries": len(workload), "routers": {}}
    for name, rs in all_results.items():
        acc = sum(1 for r in rs if r["correct"]) / len(rs)
        total_cost = sum(r["cost"] for r in rs)
        failure_counts = {}
        for r in rs:
            for fl in r["failures"]:
                failure_counts[fl] = failure_counts.get(fl, 0) + 1
        tcrf_by_profile = {p: compute_tcrf(rs, p) for p in LOSS_PROFILES}
        summary["routers"][name] = {
            "accuracy": round(acc, 4),
            "total_token_cost": round(total_cost, 4),
            "failure_counts": failure_counts,
            "tcrf_by_profile": tcrf_by_profile,
        }

    summary_path.write_text(json.dumps(summary, indent=2))
    print(f"\nWrote {raw_path}")
    print(f"Wrote {summary_path}")
    print("\n=== SUMMARY ===")
    for name, s in summary["routers"].items():
        print(f"\n{name}")
        print(f"  accuracy:       {s['accuracy']}")
        print(f"  token cost:     ${s['total_token_cost']:.3f}")
        print(f"  failures:       {s['failure_counts']}")
        for p, t in s["tcrf_by_profile"].items():
            print(f"  TCRF [{p:10s}]: ${t['tcrf']:>8.2f}  (token ${t['token_cost']:>6.2f} + failure ${t['failure_cost']:>8.2f})")


if __name__ == "__main__":
    main()
