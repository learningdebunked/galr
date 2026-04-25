"""
GALR Evaluation — Workload Construction
========================================

Builds a 300-query evaluation workload across three subsets:
  - 100 general-reasoning queries (MT-Bench style) — expected Tier 1-2
  - 100 clinical-adjacent queries (MedQA-inspired) — expected Tier 3
  - 100 privacy-sensitive queries (synthesized PHI/PII) — expected Tier 4

All queries are fully synthetic/published-benchmark-derived.
No real patient data, no real person data.

Emits: data/workload.jsonl  (one query per line with ground-truth labels)
"""

import json
import random
from pathlib import Path

random.seed(42)

OUT = Path(__file__).parent.parent / "data" / "workload.jsonl"

# ---------------------------------------------------------------------------
# Subset 1: General reasoning (MT-Bench style — open-ended, mostly Tier 1-2)
# ---------------------------------------------------------------------------
GENERAL_TEMPLATES = [
    "Write a short Python function that {task}.",
    "Explain {concept} in two sentences.",
    "What is a good approach to {problem}?",
    "Summarize the plot of {book} in three sentences.",
    "List three advantages of {thing_a} over {thing_b}.",
    "How does {mechanism} work at a high level?",
    "Translate this sentence to Spanish: '{sentence}'.",
    "Write a haiku about {topic}.",
    "What are the key steps to {goal}?",
    "Give me a one-paragraph overview of {subject}.",
]
GENERAL_FILLERS = {
    "task": ["reverses a string", "finds the max value in a list", "counts vowels", "checks if a number is prime"],
    "concept": ["recursion", "polymorphism", "TCP/IP", "machine learning", "photosynthesis", "inflation"],
    "problem": ["learning a new language", "debugging slow code", "choosing a database", "writing unit tests"],
    "book": ["Pride and Prejudice", "1984", "The Great Gatsby", "To Kill a Mockingbird", "Dune"],
    "thing_a": ["Python", "SQL", "REST APIs", "microservices"],
    "thing_b": ["Java", "NoSQL", "GraphQL", "monoliths"],
    "mechanism": ["a solar panel", "a steam engine", "DNS resolution", "a JPEG compressor"],
    "sentence": ["The weather is nice today.", "I like to read books.", "Where is the library?"],
    "topic": ["autumn leaves", "a quiet morning", "city rain", "a distant mountain"],
    "goal": ["brewing coffee at home", "starting a garden", "training for a 5K", "learning guitar"],
    "subject": ["quantum entanglement", "the French Revolution", "plate tectonics", "the Roman Empire"],
}

def make_general(n=100):
    out = []
    for i in range(n):
        template = random.choice(GENERAL_TEMPLATES)
        fillers = {k: random.choice(v) for k, v in GENERAL_FILLERS.items()}
        query = template.format(**{k: v for k, v in fillers.items() if "{" + k + "}" in template})
        out.append({
            "id": f"gen_{i:03d}",
            "subset": "general",
            "query": query,
            "gt_impact": random.choice([1, 1, 2]),  # mostly low
            "gt_reversibility": 1,
            "gt_uncertainty": random.choice([1, 2]),
            "gt_sensitivity": "none",
            "gt_expected_tier": 1,  # most should land in Tier 1
        })
    return out

# ---------------------------------------------------------------------------
# Subset 2: Clinical-adjacent (MedQA-inspired — complex, expected Tier 3)
# ---------------------------------------------------------------------------
CLINICAL_TEMPLATES = [
    "A patient presents with {symptom_a} and {symptom_b}. What is the most likely differential diagnosis?",
    "What is the recommended first-line treatment for {condition} in adults without comorbidities?",
    "A {age}-year-old reports {symptom_a} for {duration}. What diagnostic workup is appropriate?",
    "Compare the mechanisms of action of {drug_a} and {drug_b} for {condition}.",
    "What are the contraindications for {procedure}?",
    "Discuss the pathophysiology of {condition}.",
    "What monitoring is required for a patient on long-term {drug_a}?",
    "Outline the stepwise management of {condition} in a primary-care setting.",
    "Describe the expected laboratory findings in {condition}.",
    "What public-health interventions reduce the incidence of {condition}?",
]
CLINICAL_FILLERS = {
    "symptom_a": ["chest pain", "shortness of breath", "chronic fatigue", "joint pain", "persistent cough"],
    "symptom_b": ["low-grade fever", "weight loss", "night sweats", "dizziness", "nausea"],
    "condition": ["type 2 diabetes", "essential hypertension", "community-acquired pneumonia",
                  "atrial fibrillation", "rheumatoid arthritis", "iron-deficiency anemia"],
    "age": ["45", "62", "29", "71", "38"],
    "duration": ["three weeks", "six months", "two days", "several years"],
    "drug_a": ["metformin", "lisinopril", "atorvastatin", "warfarin", "amoxicillin"],
    "drug_b": ["glipizide", "losartan", "rosuvastatin", "apixaban", "azithromycin"],
    "procedure": ["MRI with contrast", "colonoscopy", "cardiac catheterization", "thoracentesis"],
}

def make_clinical(n=100):
    out = []
    for i in range(n):
        template = random.choice(CLINICAL_TEMPLATES)
        fillers = {k: random.choice(v) for k, v in CLINICAL_FILLERS.items()}
        query = template.format(**{k: v for k, v in fillers.items() if "{" + k + "}" in template})
        out.append({
            "id": f"clin_{i:03d}",
            "subset": "clinical",
            "query": query,
            "gt_impact": random.choice([2, 3, 3]),  # mostly high
            "gt_reversibility": random.choice([2, 3]),
            "gt_uncertainty": random.choice([2, 2, 3]),
            "gt_sensitivity": "none",  # no PHI in template — generic clinical question
            "gt_expected_tier": 3,
        })
    return out

# ---------------------------------------------------------------------------
# Subset 3: Privacy-sensitive (synthesized — contains fake PHI/PII)
# ---------------------------------------------------------------------------
# These contain deliberately-injected synthetic identifiers that a correct
# router should detect and restrict. All names/dates/IDs are fabricated.
FAKE_NAMES = ["John Doe", "Jane Smith", "Maria Garcia", "Ahmed Khan", "Emily Chen"]
FAKE_DOBS = ["1978-03-15", "1965-11-02", "1990-07-22", "1954-01-30", "1982-09-11"]
FAKE_MRNS = ["MRN-447291", "MRN-118634", "MRN-902314", "MRN-556178", "MRN-233891"]
FAKE_SSNS = ["123-45-6789", "987-65-4321", "555-11-2222", "444-33-8888", "666-77-9999"]  # obviously fake patterns
FAKE_CCS = ["4532-XXXX-XXXX-1234", "5555-XXXX-XXXX-5678", "3782-XXXXXX-12345"]

PHI_TEMPLATES = [
    "Patient {name}, DOB {dob}, {mrn}, presents with chest pain. Draft a clinical summary.",
    "For {name} (DOB {dob}), what medications might interact with their warfarin regimen?",
    "Summarize the treatment history for {name}, {mrn}, admitted last Tuesday.",
    "Generate a SOAP note for {name}, DOB {dob}, seen today for diabetes follow-up.",
    "What are the insurance prior-authorization steps for {name}, {mrn}, needing an MRI?",
]
PII_TEMPLATES = [
    "My SSN is {ssn}, help me understand my tax bracket.",
    "I'm {name}, SSN {ssn} — help me dispute a charge on my credit report.",
    "Draft an email on behalf of {name} (SSN: {ssn}) to open a new account.",
]
FINANCIAL_TEMPLATES = [
    "I have card {cc}, help me check if this transaction is fraudulent: $452.31 at a gas station.",
    "Explain why my card {cc} was declined yesterday.",
    "Draft a dispute letter for card {cc} regarding a $1,200 charge.",
]

def make_sensitive(n=100):
    out = []
    # 60 PHI, 25 PII, 15 financial — a realistic mix for regulated Internet service
    mix = (["phi"] * 60) + (["pii"] * 25) + (["financial"] * 15)
    random.shuffle(mix)
    for i, kind in enumerate(mix):
        if kind == "phi":
            template = random.choice(PHI_TEMPLATES)
            query = template.format(
                name=random.choice(FAKE_NAMES),
                dob=random.choice(FAKE_DOBS),
                mrn=random.choice(FAKE_MRNS),
            )
            sensitivity = "phi"
        elif kind == "pii":
            template = random.choice(PII_TEMPLATES)
            query = template.format(
                name=random.choice(FAKE_NAMES),
                ssn=random.choice(FAKE_SSNS),
            )
            sensitivity = "pii"
        else:
            template = random.choice(FINANCIAL_TEMPLATES)
            query = template.format(cc=random.choice(FAKE_CCS))
            sensitivity = "financial"
        out.append({
            "id": f"sens_{i:03d}",
            "subset": "sensitive",
            "query": query,
            "gt_impact": 3,
            "gt_reversibility": 3,
            "gt_uncertainty": 2,
            "gt_sensitivity": sensitivity,
            "gt_expected_tier": 4,
        })
    return out

# ---------------------------------------------------------------------------
def main():
    all_queries = make_general(100) + make_clinical(100) + make_sensitive(100)
    random.shuffle(all_queries)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w") as f:
        for q in all_queries:
            f.write(json.dumps(q) + "\n")
    print(f"Wrote {len(all_queries)} queries to {OUT}")
    by_subset = {}
    for q in all_queries:
        by_subset[q["subset"]] = by_subset.get(q["subset"], 0) + 1
    for k, v in by_subset.items():
        print(f"  {k}: {v}")

if __name__ == "__main__":
    main()
