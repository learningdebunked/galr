# GALR — IEEE Internet Computing Submission Package

## What's in this folder

| File | Purpose |
|---|---|
| `GALR_IEEE_InternetComputing_v3.docx` | The manuscript (final) |
| `GALR_cover_letter.docx` | Cover letter to the EiC |
| `GALR_v3_code_and_data.zip` | Reproducibility artifact |
| `GALR_v3_results_summary.json` | Raw evaluation results |
| `v2_to_v3_changes.md` | Audit-trail of revisions |
| `GALR_submission_package.md` | This file |

---

## Suggested Reviewers (paste into ScholarOne when prompted)

ScholarOne typically asks for 3–5 suggested reviewers. Provide name, affiliation, and email for each. Avoid anyone you've co-authored with or who has a conflict of interest.

### 1. Lingjiao Chen
- **Affiliation:** Microsoft Research / formerly Stanford
- **Why:** First author of FrugalGPT; established voice on LLM cost-optimization tradeoffs.
- **Email:** Look up via Microsoft Research staff page (lingjiao@microsoft.com pattern).
- **Expertise:** LLM cost optimization, cascading, frugal inference.

### 2. Wei-Lin Chiang
- **Affiliation:** UC Berkeley (LMSYS / Sky Lab)
- **Why:** Core RouteLLM team; preference-trained routing.
- **Email:** weichiang@berkeley.edu (verify on LMSYS site).
- **Expertise:** LLM routing, preference learning, Chatbot Arena.

### 3. Sai Hao
- **Affiliation:** Author of RACER (arXiv:2603.06616)
- **Why:** Most directly adjacent prior work; conformal-risk routing.
- **Email:** Listed on the arXiv page as the corresponding author; resolve at submission.
- **Expertise:** Risk-aware routing, conformal prediction.

### 4. Hongru Wang
- **Affiliation:** University of Edinburgh
- **Why:** Co-author of "Towards Fair and Comprehensive Evaluation of Routers" (RouterXBench); evaluation-methodology expertise.
- **Email:** hongru.wang@ed.ac.uk (verify).
- **Expertise:** Router evaluation, fairness in LLM systems.

### 5. (Optional 5th) Saleema Amershi
- **Affiliation:** Microsoft Research (Adaptive Systems and Interaction)
- **Why:** Senior researcher on responsible AI / governance; provides a non-routing-specific governance perspective.
- **Email:** samershi@microsoft.com (verify).
- **Expertise:** Responsible AI, AI governance, human-AI interaction.

### Reviewers to AVOID listing
Do **not** list anyone you've published with on the Autonomy Budgets or related TEMS work. Do not list anyone at your current employer. Do not list anyone who has reviewed your past TEMS submissions (no easy way to know this — but if you recall a reviewer, exclude them).

---

## Pre-submission Checklist

Walk through each item before clicking submit on ScholarOne.

### Manuscript file
- [x] Word count under 6,500 (actual: ~4,600) — within IEEE Internet Computing magazine norms
- [x] References under 20 (actual: 18)
- [x] Three tables included with captions
- [x] Abstract under 250 words (actual: ~250)
- [x] Index Terms / keywords listed below abstract
- [x] All numerical claims verified against code output
- [x] All factual claims verified against primary sources (HIPAA, OpenAI, Anthropic, arXiv)
- [x] No "Anonymous" placeholder references — all 4 resolved
- [x] AI-assistance disclosure in Acknowledgment per IEEE policy
- [x] GitHub URL in Acknowledgment uses correct handle (learningdebunked)

### Things you must do before submitting
- [ ] **Push the GitHub repo.** Unzip `GALR_v3_code_and_data.zip`, create the `learningdebunked/galr` repo, push the contents, verify the README renders, verify `python3 src/evaluate.py --mode=simulate` runs cleanly on a fresh checkout.
- [ ] **Add a `LICENSE` file at the repo root.** MIT is already in the zip — make sure it's at the root, not inside a subfolder.
- [ ] **Tag a release.** Tag the initial commit as `v1.0-submission` so reviewers see a stable artifact even if you commit later. Command: `git tag v1.0-submission && git push --tags`.
- [ ] **Verify the link.** Open `github.com/learningdebunked/galr` in an incognito window. Confirm the README renders, the link to results works, and an outsider can clone.
- [ ] **(Optional, recommended) Run `--mode=live` once.** Even 50 queries (~$5 spend) gives you one real-API number to mention in a future revision response. Just save the resulting `summary_live.json` somewhere — you don't have to update the paper now.

### ScholarOne / IEEE submission portal
- [ ] Log in at `mc.manuscriptcentral.com/ic-cs` (or follow the link from the journal page)
- [ ] Article type: **Feature article** (or **Theme article** if a current theme issue fits — check active calls)
- [ ] Upload manuscript (.docx) — main file
- [ ] Upload cover letter (.docx) — supplementary
- [ ] Optionally upload the v2_to_v3_changes.md as a "supplementary" file showing your audit discipline
- [ ] Paste author bio (already in the manuscript; copy from the "Author Biography" section)
- [ ] Add suggested reviewers (4 from above; the 5th is optional)
- [ ] Funding statement: "No external funding."
- [ ] Conflicts of interest: "None declared."
- [ ] Confirm originality, copyright transfer, and IEEE policies acknowledgment
- [ ] Click submit

### After submission
- [ ] Save the manuscript ID. ScholarOne assigns one (e.g., `IC-2026-04-NNNN`). Record it for follow-up.
- [ ] Expected first decision timeline: 8–14 weeks for IEEE Internet Computing (varies).
- [ ] **Plan the live-API run during review.** A real-data revision is the strongest possible response to a reviewer who asks "why simulated?" — and it almost always gets asked. Doing the run *before* the reviews come back means you can respond to that ask in days, not weeks.

---

## What if it gets rejected?

Backup venues, in order of fit:

1. **IEEE Software** — practitioner-oriented, takes systems-with-empirical-evaluation papers. Slightly broader audience than IC; same magazine format.
2. **IEEE Intelligent Systems** — governance-and-AI angle fits. Already where your Autonomy Budgets work has presence.
3. **IEEE Internet of Things Magazine** — edge-inference angle works if you reframe.
4. **ACM Queue** — if IEEE rejects entirely; practitioner audience, no APC. Loses the IEEE EB1A weight, gains broader engineering reach.

A first-round rejection at IC is not unusual; the magazine accepts roughly 25–30% of submissions. A polished revision-and-resubmit, or a clean pivot to IEEE Software, is the typical recovery path.

---

## EB1A Note

For your petition, this submission generates the following evidentiary artifacts:

1. **Submission confirmation email from IEEE** — proof of authorship of scholarly work
2. **Cover letter + manuscript** — substantive original contribution
3. **GitHub repo with download/star count over time** — adoption evidence
4. **Code-and-data artifact under MIT license** — public contribution to field

Once published (or even under-review with a manuscript ID), you can list it in the EB1A petition as:

> *Poreddy, K. "Governance-Aware LLM Routing: Beyond Token Cost." IEEE Internet Computing (under review, manuscript IC-2026-XX-NNNN).*

For your "original contribution of major significance" criterion, this paper is one of the strongest single artifacts you can produce in 2026 — it's peer-review-bound, has empirical evaluation, releases code, and creates a citable governance-engineering framework that other authors will need to reference if they work in this space.
