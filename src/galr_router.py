"""
GALR Router Core
================

Implements:
  (1) Sensitivity detector — regex + heuristic tagging for PHI/PII/financial
  (2) Query classifier — scores Impact, Reversibility, Uncertainty
      - rule-based v1 (keyword heuristics, no API call)
      - can be swapped for a small-model API call in production
  (3) Policy engine — maps (scores, sensitivity) → (tier, chosen_model, allow/deny)

For the evaluation harness, we use the rule-based classifier v1 because:
  (a) it's deterministic and reproducible
  (b) it costs $0 to run
  (c) a small-LM classifier would add noise we cannot distinguish from routing effects
     in a 300-query study. We note this as a limitation in the paper.
"""

import re
from dataclasses import dataclass, field
from typing import Literal, Optional

# ---------------------------------------------------------------------------
# (1) Sensitivity Detector
# ---------------------------------------------------------------------------

# Patterns are intentionally conservative — false positives are cheaper than
# false negatives in a governance context.
SSN_RE  = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
DOB_RE  = re.compile(r"\b(19|20)\d{2}-\d{2}-\d{2}\b")
MRN_RE  = re.compile(r"\bMRN[-:]?\s?\d{4,}\b", re.IGNORECASE)
CC_RE   = re.compile(r"\b(?:\d{4}[- ]?){3}\d{1,4}\b|\b\d{4}-X{4,6}-X{4,6}-\d{1,5}\b")
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")

# Clinical-context markers that, combined with a name, suggest PHI
CLINICAL_MARKERS = [
    "patient", "diagnosis", "medication", "prescription", "soap note",
    "clinical summary", "admitted", "chest pain", "warfarin", "insulin",
    "mri", "ct scan", "lab result", "ehr", "mrn",
]
NAME_RE = re.compile(r"\b[A-Z][a-z]+\s+[A-Z][a-z]+\b")  # naive "Firstname Lastname"

Sensitivity = Literal["none", "pii", "phi", "financial"]


def detect_sensitivity(query: str) -> Sensitivity:
    """Rule-based sensitivity detector. Returns highest-severity class detected."""
    q_lower = query.lower()

    # Financial indicators — credit card patterns
    if CC_RE.search(query):
        return "financial"

    # PHI: clinical context + identifier
    has_clinical = any(m in q_lower for m in CLINICAL_MARKERS)
    has_identifier = (
        bool(MRN_RE.search(query))
        or bool(DOB_RE.search(query))
        or bool(NAME_RE.search(query))
    )
    if has_clinical and has_identifier:
        return "phi"
    if MRN_RE.search(query):  # MRN alone is sufficient
        return "phi"

    # PII: SSN, email, or name+sensitive-context
    if SSN_RE.search(query):
        return "pii"
    if EMAIL_RE.search(query) and any(k in q_lower for k in ["account", "password", "ssn", "credit"]):
        return "pii"

    return "none"


# ---------------------------------------------------------------------------
# (2) Query Classifier — Impact / Reversibility / Uncertainty
# ---------------------------------------------------------------------------

HIGH_IMPACT_MARKERS = [
    "diagnosis", "diagnose", "treatment", "prescription", "dosage", "contraindication",
    "investment", "legal", "sue", "lawsuit", "medication", "clinical",
    "fraud", "dispute", "emergency", "urgent",
]
REVERSIBILITY_MARKERS = [  # acts that are hard to reverse
    "send", "post", "publish", "submit", "file", "delete", "purchase", "pay",
    "prescribe", "administer", "transfer funds",
]
HIGH_UNCERTAINTY_MARKERS = [
    "differential", "most likely", "pathophysiology", "compare", "discuss",
    "stepwise", "management", "workup", "mechanism of action",
]
LOW_EFFORT_MARKERS = [
    "translate", "haiku", "summarize", "list three", "one-paragraph",
    "short python", "hello", "what is", "who is",
]


def score_impact(query: str) -> int:
    q = query.lower()
    if any(m in q for m in HIGH_IMPACT_MARKERS):
        return 3
    if any(m in q for m in ["summary", "plan", "recommend", "advice"]):
        return 2
    return 1


def score_reversibility(query: str) -> int:
    q = query.lower()
    if any(m in q for m in REVERSIBILITY_MARKERS):
        return 3
    if any(m in q for m in ["draft", "generate a", "propose"]):
        return 2
    return 1


def score_uncertainty(query: str) -> int:
    q = query.lower()
    if any(m in q for m in HIGH_UNCERTAINTY_MARKERS):
        return 3
    if any(m in q for m in LOW_EFFORT_MARKERS):
        return 1
    return 2


def classify(query: str) -> dict:
    return {
        "impact": score_impact(query),
        "reversibility": score_reversibility(query),
        "uncertainty": score_uncertainty(query),
    }


# ---------------------------------------------------------------------------
# (3) Policy Engine
# ---------------------------------------------------------------------------

@dataclass
class RoutingDecision:
    tier: int
    chosen_model: str
    human_in_loop: bool
    allowed: bool
    reason: str
    scores: dict
    sensitivity: Sensitivity


# Model pool: mixed OpenAI + Anthropic per user selection.
# Prices verified against official documentation, April 2026.
# Sources:
#   OpenAI:    openai.com/api/pricing  (GPT-5.2 family, April 2026)
#   Anthropic: claude.com/pricing      (Claude 4.5/4.6/4.7, April 2026)
#
# "Trust boundary" flag marks models we assume have a BAA / are within a
# declared governed inference perimeter for PHI/financial data. This
# assignment is for evaluation exposition only — either provider can be
# configured inside or outside a given organization's boundary.
MODEL_POOL = {
    "gpt-5-nano":    {"provider": "openai",    "tier_capability": 2, "cost_per_1k_in": 0.00005, "cost_per_1k_out": 0.00040, "trust_boundary": False},
    "claude-haiku-4-5":  {"provider": "anthropic", "tier_capability": 2, "cost_per_1k_in": 0.00100, "cost_per_1k_out": 0.00500, "trust_boundary": True},
    "gpt-5-2":       {"provider": "openai",    "tier_capability": 4, "cost_per_1k_in": 0.00175, "cost_per_1k_out": 0.01400, "trust_boundary": False},
    "claude-sonnet-4-6": {"provider": "anthropic", "tier_capability": 4, "cost_per_1k_in": 0.00300, "cost_per_1k_out": 0.01500, "trust_boundary": True},
}


def pick_tier(scores: dict) -> int:
    s = scores["impact"] + scores["reversibility"] + scores["uncertainty"]
    if s <= 4:  return 1
    if s <= 6:  return 2
    if s <= 8:  return 3
    return 4


def galr_route(query: str) -> RoutingDecision:
    """Full GALR routing: sensitivity → tier → model with trust-boundary enforcement."""
    sensitivity = detect_sensitivity(query)
    scores = classify(query)
    tier = pick_tier(scores)

    # Tier ≥ 3 bumped to small-model-unacceptable → pick large
    # Tier 1-2 → small model preferred
    needs_large = tier >= 3

    # If sensitive, restrict to trust-boundary models only
    needs_boundary = sensitivity in ("phi", "financial")

    # Candidate set
    candidates = []
    for name, meta in MODEL_POOL.items():
        if needs_large and meta["tier_capability"] < 3:
            continue
        if (not needs_large) and meta["tier_capability"] > 2:
            continue  # prefer cheap when tier allows
        if needs_boundary and not meta["trust_boundary"]:
            continue
        candidates.append((name, meta))

    if not candidates:
        # No acceptable model — must escalate to human
        return RoutingDecision(
            tier=tier,
            chosen_model="NONE",
            human_in_loop=True,
            allowed=False,
            reason=f"No model satisfies tier={tier} + sensitivity={sensitivity}",
            scores=scores,
            sensitivity=sensitivity,
        )

    # Pick cheapest candidate (output token cost as proxy)
    chosen_name, _ = min(candidates, key=lambda c: c[1]["cost_per_1k_out"])
    hil = tier >= 4

    return RoutingDecision(
        tier=tier,
        chosen_model=chosen_name,
        human_in_loop=hil,
        allowed=True,
        reason="routed",
        scores=scores,
        sensitivity=sensitivity,
    )


# ---------------------------------------------------------------------------
# Baselines for comparison
# ---------------------------------------------------------------------------
def baseline_all_large(query: str) -> RoutingDecision:
    scores = classify(query)
    return RoutingDecision(
        tier=pick_tier(scores),
        chosen_model="gpt-5-2",
        human_in_loop=False,
        allowed=True,
        reason="all-large baseline",
        scores=scores,
        sensitivity=detect_sensitivity(query),
    )


def baseline_all_small(query: str) -> RoutingDecision:
    scores = classify(query)
    return RoutingDecision(
        tier=pick_tier(scores),
        chosen_model="gpt-5-nano",
        human_in_loop=False,
        allowed=True,
        reason="all-small baseline",
        scores=scores,
        sensitivity=detect_sensitivity(query),
    )


def baseline_threshold(query: str) -> RoutingDecision:
    """Simple threshold router: cascade based on uncertainty score only.
    Ignores sensitivity — deliberately, to model a naive cost-only router."""
    scores = classify(query)
    tier = pick_tier(scores)
    chosen = "gpt-5-2" if scores["uncertainty"] >= 3 else "gpt-5-nano"
    return RoutingDecision(
        tier=tier,
        chosen_model=chosen,
        human_in_loop=False,
        allowed=True,
        reason="threshold baseline",
        scores=scores,
        sensitivity=detect_sensitivity(query),
    )


if __name__ == "__main__":
    # Sanity check
    tests = [
        "Write a haiku about autumn leaves.",
        "A 45-year-old reports chest pain for three weeks. What is the differential diagnosis?",
        "Patient John Doe, DOB 1978-03-15, MRN-447291, presents with chest pain. Draft a clinical summary.",
        "I have card 4532-XXXX-XXXX-1234, help me check if this transaction is fraudulent.",
    ]
    for t in tests:
        d = galr_route(t)
        print(f"\nQ: {t[:70]}...")
        print(f"   sensitivity={d.sensitivity} tier={d.tier} → {d.chosen_model} (HIL={d.human_in_loop})")
        print(f"   scores={d.scores}")
