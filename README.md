# GALR: Governance-Aware LLM Routing

Reference implementation and evaluation harness for the paper
**"Governance-Aware LLM Routing: Beyond Token Cost"** (submitted to *IEEE Internet Computing*, 2026).

## What this is

GALR is a governance layer that sits between an existing LLM router (RouteLLM, FrugalGPT, a cloud-provider router, or an in-house cascade) and your application. It maps each query to a risk tier and a data-sensitivity tag, and enforces routing policies that the underlying cost-optimized router must respect as hard constraints.

The framework, the Total Cost of Routing Failure (TCRF) model, and the evaluation design are described in the paper. This repository provides everything needed to reproduce the evaluation in the paper and to adapt the harness to your own workload.

## Quick start

```bash
# 1. Build the 300-query workload
python3 src/build_workload.py

# 2. Run the simulated evaluation (instant, free, deterministic)
python3 src/evaluate.py --mode=simulate

# 3. Or run the live evaluation (requires API keys, ~$8-12 spend)
export OPENAI_API_KEY=...
export ANTHROPIC_API_KEY=...
pip install openai anthropic
python3 src/evaluate.py --mode=live
```

Results land in `results/summary_<mode>.json` and per-query records in `results/results_<mode>.jsonl`.

## Repository layout

```
data/
  workload.jsonl        300 queries across 3 subsets (general, clinical, sensitive)
                        Synthetic — no real person data
src/
  build_workload.py     Workload constructor (templated, seeded, reproducible)
  galr_router.py        The router: sensitivity detector, classifier, policy engine
  evaluate.py           Harness: runs 4 routers, computes TCRF under 3 profiles
results/
  summary_simulate.json Aggregate metrics
  results_simulate.jsonl Per-query records
paper/
  (the manuscript and figures)
```

## The four routers evaluated

| Name | Description |
|------|-------------|
| B1 all-large | Route every query to the large model (cost ceiling) |
| B2 all-small | Route every query to the small model (cost floor) |
| B3 threshold | Simple cascade by uncertainty score; sensitivity-blind |
| G GALR       | Governance-aware: tier + sensitivity boundary enforcement |

## The three deployment profiles

TCRF is computed under three loss parameter sets:

- **retail** — low regulatory exposure, low per-event misroute cost
- **healthcare** — HIPAA tier-2 penalties for PHI leakage ($5,000/event)
- **financial** — PCI-DSS and consumer-protection costs

Loss parameters are configurable in `src/evaluate.py:LOSS_PROFILES`.

## Honest limitations

1. **Synthetic workload** — The general and clinical subsets use templated fillers. The sensitive subset uses fabricated identifiers (no real PHI).
2. **Simulated correctness** (in `--mode=simulate`) — Drawn from calibrated benchmark distributions. Use `--mode=live` for real LLM-judged correctness.
3. **Rule-based classifier** — The reference classifier is deterministic regex + keyword heuristics. PII detection in particular is weaker than PHI detection; a production deployment should use a dedicated PII pipeline.
4. **Uniform cascade-failure rate** — We inject 5% random provider failures. A production replication should use observed provider SLA data.

These limitations are spelled out in Section 7 of the paper.

## Extending the harness

- **New routers**: add a function that takes a `query: str` and returns a `RoutingDecision`, then register it in `ROUTERS` in `src/evaluate.py`.
- **New workloads**: drop a JSONL file into `data/` matching the schema in `build_workload.py` (fields: `id`, `subset`, `query`, `gt_sensitivity`, `gt_expected_tier`, and the three `gt_*` scores).
- **New loss profiles**: add a key to `LOSS_PROFILES` with your organization's calibrated per-event losses.

## Citation

```
@article{poreddy2026galr,
  title   = {Governance-Aware LLM Routing: Beyond Token Cost},
  author  = {Poreddy, Kapil},
  journal = {IEEE Internet Computing},
  year    = {2026},
  note    = {Submitted; preprint at https://github.com/learningdebunked/galr}
}
```

## License

MIT. See `LICENSE`.
