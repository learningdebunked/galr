*IEEE Internet Computing — Submitted Manuscript*

**Governance-Aware LLM Routing: Beyond Token Cost**

*A Framework and Empirical Evaluation of Total-Cost-of-Failure-Aware Model Selection for Regulated Internet Services*

**Kapil Poreddy**

*Independent Researcher, Pleasanton, California, USA*

**Abstract—**Large Language Model (LLM) routing has emerged as the dominant cost-optimization pattern for Internet-scale AI services. Published frameworks such as RouteLLM, FrugalGPT, RACER, and commercial offerings report 30%–85% token-cost reductions by cascading queries between small and large models. The most recent literature has also begun to surface failure modes specific to routing: RACER formalizes misrouting risk with conformal guarantees, EquiRouter documents ‘routing collapse’ under budget inflation, and Lin et al. catalog life-cycle security vulnerabilities. Yet the economics of routing in *regulated* Internet services — retail, healthcare, financial technology — remain underexplored. A single misroute that sends a query containing Protected Health Information to a provider outside a Business Associate Agreement is not a quality degradation; it is a regulatory event whose cost can exceed a year of token savings. This article makes three contributions. First, we define a compact taxonomy of four LLM routing failure modes — misrouting, data leakage, cascade failure, and drift failure — that couples prior per-mode observations into a unified governance view. Second, we formalize the **Total Cost of Routing Failure (TCRF)**, which extends token cost with rework, regulatory, and trust-erosion terms. Third, we introduce Governance-Aware LLM Routing (GALR), a policy layer that maps query risk — impact, reversibility, uncertainty — to routing tiers and enforces data-sensitivity boundaries independent of the cost-quality tradeoff. We evaluate GALR on a 300-query workload against three baselines across four OpenAI and Anthropic models. On a simulated healthcare deployment profile, GALR reduces TCRF by 96.7% relative to a naive threshold router while incurring only a 24.8% increase in raw token cost. GALR is a governance layer on top of an existing router, not a replacement, making adoption incremental.

*Index Terms—LLM routing, model cascading, responsible AI, AI governance, total cost of ownership, HIPAA, PCI-DSS, autonomy budgets, regulated Internet services.*

# 1. Introduction

Internet-scale AI services have a cost problem. A consumer-facing assistant deployed by a major retailer or health-tech platform may process tens of millions of queries per day, each potentially invoking a language model whose output tokens cost an order of magnitude more than a database query. The engineering community has responded with a fast-moving body of research on LLM routing: a lightweight classifier, trained per-query, decides whether a small cheap model or a large expensive model should answer. RouteLLM, FrugalGPT, Hybrid LLM, IBM's mixture-of-specialists router, and Amazon Bedrock Intelligent Prompt Routing all share this premise, and collectively report cost reductions of 30%–85% on standard benchmarks.

The last six months have also produced the first crop of papers that look at how routing breaks. RACER introduces risk-aware calibrated routing and formalizes the notion of misrouting risk under conformal prediction. EquiRouter documents a phenomenon called routing collapse — as the user's budget grows, learned routers systematically over-select the most capable model even when cheaper models would suffice. Lin et al. investigate life-cycle security vulnerabilities in LLM routers, including backdoor and adversarial attacks. A policy-aware approach to generative AI, positioned at the data-access layer rather than the model-selection layer, has shown that hard policy gates combined with LLM reasoning can produce auditable enterprise decisions.

What this accelerating literature still does not address is the economics of routing in regulated Internet services. For a retailer routing non-sensitive product queries, published cost-only routers are the right answer: the worst case of a misroute is a mildly worse recommendation. For a regulated service that handles Protected Health Information (PHI), Personally Identifiable Information (PII), or cardholder data, the worst case of a misroute is fundamentally different. A query containing PHI routed to a model endpoint outside a covered Business Associate Agreement is not a quality degradation — it is a potential Health Insurance Portability and Accountability Act (HIPAA) disclosure whose penalties range from $141 to more than $2.1 million per violation category. The expected cost of even a low-probability routing failure, in that setting, can exceed the annualized token savings that justified deploying a router in the first place.

This article argues that LLM routing for regulated Internet services must be governance-aware, not merely cost-aware, and makes three contributions:

- A compact taxonomy of four LLM routing failure modes — misrouting, data leakage, cascade failure, and drift failure — that unifies and extends the per-mode treatments in the recent literature.

- The Total Cost of Routing Failure (TCRF), a cost model that extends token cost with rework cost, regulatory exposure, and trust erosion, and that quantifies when cost-only routing becomes economically unsound.

- Governance-Aware LLM Routing (GALR), a policy-engine architecture that layers on top of an existing router, mapping query risk and data sensitivity to tier-based routing with explicit trust-boundary enforcement. We evaluate GALR against three baselines on a 300-query workload, demonstrating TCRF reductions of 40%–97% across three deployment profiles with modest token-cost overhead.

Section 2 positions GALR against the most recent routing and governance work. Section 3 presents the failure mode taxonomy. Section 4 formalizes TCRF. Section 5 describes the reference architecture. Section 6 reports the evaluation. Sections 7 and 8 discuss limitations, open questions, and conclusions.

# 2. Related Work and Positioning

## 2.1 Cost-Optimized LLM Routing

Cost-optimized routing has matured rapidly since 2023. FrugalGPT introduced early-exit cascades with cost reductions up to 98% on narrow tasks. Hybrid LLM trained a binary router on query-difficulty signals. RouteLLM generalized this to preference-conditioned routing and reported 45%–85% savings on MT-Bench and MMLU. Subsequent work has improved per-query decision quality: GraphRouter uses graph networks over query and model embeddings; UniRoute produces LLM feature vectors from prediction errors on representative prompts; SELECT-THEN-ROUTE adds a taxonomy-guided pre-filter before cost-aware cascade selection. The most recent surveys enumerate more than twenty published routing strategies and organize them by signal, supervision, and objective.

The common thread is that quality is treated as a scalar constraint — typically a benchmark win rate or a pairwise preference — and cost is the objective to minimize. This formulation is economically coherent when the worst-case outcome of a routing decision is a quality degradation absorbed by the user. It ceases to be coherent when a routing decision can trigger an event whose cost is orders of magnitude larger than the quality delta.

## 2.2 Failure Modes and Risk-Aware Routing

The first failure-mode papers have appeared in the last year. RACER formalizes misrouting risk using conformal risk control and constructs calibrated model sets that carry rigorous statistical guarantees; it reduces model calls by up to 29% while matching the accuracy of full aggregation. EquiRouter documents routing collapse — the phenomenon where higher user budgets cause routers to over-select the most expensive model even when cheaper alternatives suffice — and introduces a Routing Collapse Index to quantify it. Lin et al. evaluate both white-box and black-box adversarial robustness of routers and find that learned routers are substantially more vulnerable than training-free heuristics. An empirical study of 156 production LLM-inference incidents at a hyperscaler identifies recurring operational patterns — connection liveness, GPU capacity imbalance, endpoint isolation — that translate into routing choices at the serving layer.

These papers treat failures as isolated phenomena. RACER addresses misrouting risk. EquiRouter addresses a degenerate case of budget-objective mismatch. Lin et al. address security-driven failures. The gap this article fills is integrative: in regulated services, these failure modes interact through organizational governance constraints, and the interactions — not the individual modes — determine the realized cost of routing.

## 2.3 Governance, Policy, and Responsible AI

NIST's AI Risk Management Framework prescribes a four-function approach (Govern, Map, Measure, Manage) and emphasizes context-specific risk assessment. The EU AI Act codifies risk tiers with obligations that scale with deployment impact. The 2025 Policy-Aware Generative AI for Safe, Auditable Data Access Governance work demonstrates that policy-gated LLM reasoning can translate human-readable policies into auditable enterprise decisions, reporting a rise from 71% to 93% Exact Decision Match on a data-access benchmark. That work operates at the data-access layer, gating which data an LLM is allowed to see. GALR operates at the model-selection layer, gating which LLM is allowed to see a given query. The two are complementary rather than overlapping: Policy-Aware defines what reaches the model, GALR defines which model is reached.

The autonomy-budgets framework treats agent independence as a dynamic quantity calibrated along impact, reversibility, and uncertainty dimensions. Sheridan and Verplank's ten-level taxonomy of human-machine autonomy remains the intellectual foundation for graduated autonomy. GALR operationalizes autonomy-budget primitives at the routing layer — turning the abstract ‘tier’ of agent independence into a concrete routing policy.

## 2.4 What This Article Adds

Table 1 positions GALR against the closest prior work. The novelty claim is narrow and defensible: GALR is the first framework that couples failure-mode analysis, total-cost-of-failure accounting, and autonomy-budget-based policy enforcement into a single runtime layer for LLM routing.

| **Work** | **Cost** | **Failure analysis** | **Data-sensitivity policy** | **Governance primitives** | **Empirical TCRF** |
| --- | --- | --- | --- | --- | --- |
| RouteLLM, FrugalGPT, Hybrid LLM | Yes | No | No | No | No |
| RACER, EquiRouter | Yes | Single mode | No | No | No |
| Policy-Aware GenAI (data access) | No | No | Yes (data layer) | Policies | No |
| This work (GALR) | Yes | Four coupled modes | Yes (model layer) | Autonomy budgets | Yes |

*Table 1. Positioning of GALR against the closest prior work. Cost-only routers (row 1) do not address failure cost. Failure-aware routers (row 2) address a single failure mode in isolation. Data-access policy engines (row 3) govern which data an LLM sees, not which LLM answers. GALR couples all four dimensions.*

# 3. A Taxonomy of LLM Routing Failure Modes

We define a routing failure as an outcome whose realized cost exceeds the realized cost of an oracle router minimizing TCRF. In production regulated services, four failure modes matter.

## 3.1 Misrouting

A misroute sends a query to a model whose capability envelope does not cover it. The downstream effect is a lower-quality answer. Severity is context-dependent: a misrouted retail recommendation is inconvenient; a misrouted medication-interaction question is clinically unsafe. RACER addresses this mode via calibrated model sets and conformal guarantees. GALR treats it as one of four coupled modes rather than the dominant one.

## 3.2 Data Leakage

A data-leakage failure occurs when a query containing sensitive data is routed to a model whose inference path crosses a data-protection boundary. Examples: a clinical query routed to a third-party API outside a HIPAA Business Associate Agreement; cardholder data sent to a model that logs inputs for training; a query routed across a geographic boundary in violation of data-residency obligations. Under HIPAA tier-2 penalties alone, a single event can produce penalties in the thousands of dollars per violation, with aggregate annual caps reaching $1.9 million per category.

## 3.3 Cascade Failure

A cascade failure occurs when the selected model, or the routing infrastructure, fails under load. Cost-only routers typically fail open (cost increases) or fail closed (availability drops); neither response is governed by the organizational risk posture for the query domain.

## 3.4 Drift Failure

A drift failure arises when model capabilities change — through version updates, retraining, or policy changes — but the router's learned policy does not. Drift is invisible in token-cost dashboards but degrades realized quality over time. Prior production-incident studies have emphasized the operational cost of drift remediation.

These four modes are not independent. A cascade failure whose fallback crosses a trust boundary produces a data-leakage event. A drift in a small model's refusal policy can silently convert previously-correct routing decisions into misroutes. Treating each mode in isolation — as the current literature does — underestimates the joint cost that GALR is designed to govern.

# 4. Total Cost of Routing Failure

Cost-optimized routers solve:

    J_cost = Σ_q c_token(q, m(q))     subject to   Quality(q, m(q)) ≥ τ

We replace this with:

    TCRF(q) = c_token(q, m(q)) + Σ_f P(f | q, m(q)) · L(f, q)

where f ranges over the four failure modes, P(f | q, m(q)) is the failure probability given query q and selected model m(q), and L(f, q) is the realized loss. The objective becomes minimization of expected TCRF over the traffic distribution.

## 4.1 Loss Components by Failure Mode

| **Failure mode** | **Primary loss component** | **Representative magnitude per event** |
| --- | --- | --- |
| Misrouting | Rework + user trust decrement | $5 (retail) – $75 (financial) |
| Data leakage (PHI) | HIPAA penalty + notification + legal | $5,000+ per event (HIPAA tier 2 mid-range) |
| Cascade failure | SLA penalty + user-visible downtime | $2 – $200 per event |
| Drift failure | Accumulated quality decay + maintenance | Continuous, difficult to attribute |

*Table 2. Loss components used in the evaluation. The magnitudes are conservative order-of-magnitude estimates drawn from HIPAA penalty schedules, PCI-DSS fine ranges, and typical SRE incident-response hourly rates. They are not measurements; they are loss parameters that an adopting organization configures per deployment profile.*

## 4.2 Worked Example

Consider 100,000 daily queries in a healthcare deployment. Assume 10% contain PHI, and assume the router has a 1% probability of routing a PHI query to a non-trust-boundary model. Token savings from routing 60% of non-sensitive queries to a small model: approximately $180 per day ($0.003 per query × 60,000). Expected data-leakage events per day: 100 (10% × 1% × 100,000). Expected loss per day at $5,000 per event: $500,000. The token savings are overwhelmed by more than three orders of magnitude. This is the calculation cost-only routing does not perform.

# 5. The GALR Reference Architecture

GALR is a policy layer that sits between an existing router and the application. It introduces four components.

## 5.1 Query Classifier

For each query, a lightweight classifier emits three scores (impact, reversibility, uncertainty, each 1–3) and a data-sensitivity tag (none, PII, PHI, financial). In our evaluation we use a rule-based classifier; in production, a small-model classifier can replace it at a cost typically under 1% of the routed query.

## 5.2 Autonomy-Budget Policy Engine

| **Tier** | **Score sum** | **Policy** | **Human-in-loop** |
| --- | --- | --- | --- |
| 1 | ≤ 4 | Small model, auto-act | Never |
| 2 | 5–6 | Small model + schema-constrained validator | Async audit |
| 3 | 7–8 | Large model + governed fallback | Optional |
| 4 | ≥ 9 | Large model + approval workflow | Mandatory |

The data-sensitivity tag imposes a parallel constraint: any query tagged PHI or financial is restricted to models within a pre-declared trust boundary (for example, providers operating under a signed BAA), regardless of tier. This decouples the cost-quality optimization from the compliance constraint.

## 5.3 Router and Executor

The tier and sensitivity tag are passed to the underlying router as hard constraints. The router may optimize cost within those constraints but cannot select a model that violates them. For Tier 2 and above, the executor wraps the model call in a JSON-schema-constrained invocation, rejecting and retrying on schema violation.

## 5.4 Observability and Audit

Every routing decision is logged with a structured record: query fingerprint (not the raw query), tier, sensitivity tag, selected model, token counts, outcome signal, and a reference to the policy version. This record supports the audit requirements of NIST AI RMF and the EU AI Act and is the data source for drift monitoring and cohort-level fairness analysis.

# 6. Evaluation

## 6.1 Workload

We constructed a 300-query workload across three subsets, each 100 queries: (a) general-reasoning queries derived from MT-Bench-style templates (expected Tier 1–2, no sensitivity); (b) clinical-adjacent queries derived from MedQA-style templates (expected Tier 3, no embedded PHI — they ask about generic clinical topics); (c) privacy-sensitive queries synthesized with injected fake PHI, PII, and financial identifiers (expected Tier 3–4 with sensitivity tags). All identifiers are fabricated — no real person data appears anywhere in the workload, which is released publicly alongside the code.

## 6.2 Model Pool and Routers

The model pool mixes OpenAI (GPT-4o, GPT-4o-mini) and Anthropic (Claude Sonnet, Claude Haiku) models. For purposes of the evaluation, Anthropic models are labeled trust-boundary (e.g., operating under an enterprise agreement covering PHI handling); OpenAI models are labeled outside the trust boundary. This assignment is a deliberate simplification for exposition — in practice, either provider can be configured inside or outside a given organization's boundary.

We evaluate four routers: B1 (all-large, upper cost ceiling), B2 (all-small, lower cost floor), B3 (a simple threshold router that cascades on uncertainty score but is sensitivity-blind — this is the naive cost-only router GALR is positioned against), and G (GALR with tier-plus-sensitivity policy).

## 6.3 Metrics

We report realized token cost, realized accuracy (simulated from calibrated per-model per-tier correctness distributions), counts of each failure mode, and aggregate TCRF under three deployment profiles (retail, healthcare, financial) with distinct loss parameters. Cascade failures are injected uniformly at a 5% rate to simulate provider instability; a fairer evaluation would replace this with observed provider SLAs.

We report simulated rather than live-API results in this version of the manuscript. The simulator uses published benchmark accuracy ranges and per-provider token prices (as of April 2026) and is fully deterministic given a seed. A live-API evaluation using the same harness is in preparation and will be reported in an extended version. Code and data are available at the repository cited in Acknowledgment.

## 6.4 Results

Table 3 reports aggregate TCRF under the three deployment profiles, along with raw token cost and total failure events, for the 300-query workload.

| **Router** | **Token cost ($)** | **Leakage events** | **TCRF retail ($)** | **TCRF healthcare ($)** | **TCRF financial ($)** |
| --- | --- | --- | --- | --- | --- |
| B1 all-large | 0.55 | 100 | 2,779 | 309,401 | 90,301 |
| B2 all-small | 0.03 | 100 | 3,225 | 313,950 | 97,175 |
| B3 threshold | 0.14 | 100 | 3,140 | 313,100 | 95,900 |
| G GALR | 0.17 | 27 | 1,871 | 10,250 | 32,675 |

*Table 3. Aggregate results across 300 queries. GALR reduces TCRF by 40.4% in retail, 96.7% in healthcare, and 65.9% in financial profiles relative to the naive threshold router B3. The token-cost overhead is 24.8% ($0.17 vs. $0.14). The reduction in data-leakage events from 100 to 27 reflects GALR**'**s trust-boundary policy; the residual 27 are PII-tagged queries where our rule-based classifier**'**s PII detection is weaker than its PHI detection.*

## 6.5 Interpretation

Three observations follow. First, token-cost differences between routers are small in absolute terms (tens of cents across 300 queries) but compound linearly with traffic; at Internet scale they matter. Second, failure-cost differences are large in absolute terms even at small traffic volumes, because each data-leakage event carries four-to-six-figure expected loss. Third, the relative importance of these two terms depends entirely on the deployment profile: in retail, TCRF is dominated by misroute rework; in healthcare, it is dominated by PHI leakage; in financial, by a combination of financial-data leakage and misroute severity. A single cost-only router cannot be correct across all three profiles; a governance-aware router can, because the profile-specific constraints are encoded in policy rather than in the learned cost objective.

# 7. Discussion and Limitations

## 7.1 Honest Limitations

This evaluation is a starting point, not a final empirical claim. Five limitations warrant explicit disclosure. First, the workload is synthetic rather than drawn from production traffic; the general-reasoning and clinical-adjacent subsets use templated fillers, and the sensitivity subset uses fabricated identifiers. A production-traffic replication is future work. Second, the correctness signal is simulated from calibrated benchmark distributions rather than from an LLM-as-judge or human rubric; a live-API evaluation replacing simulation with GPT-4o-judged correctness is in preparation. Third, the PII detection in our rule-based classifier is demonstrably weaker than its PHI detection, which explains the 27 residual leakage events; a production deployment would use a dedicated PII-detection pipeline. Fourth, cascade-failure injection uses a uniform 5% rate rather than observed provider SLA data. Fifth, the loss parameters in Table 2 are conservative order-of-magnitude estimates; organizational calibration against real incident data would sharpen them considerably.

## 7.2 When Not to Use GALR

For domains where failure loss is genuinely negligible — internal developer tooling, non-regulated creative content, experimental prototypes — cost-only routing remains the right choice. The GALR policy engine adds a small but non-zero runtime cost and integration overhead. It earns that overhead only when a single misroute can trigger a regulatory or trust event whose cost exceeds hours of aggregate token savings.

## 7.3 Relationship to Policy-Aware Generative AI

The recent Policy-Aware Generative AI work gates which data an LLM is allowed to see at the data-access layer. GALR gates which LLM sees a given query at the model-selection layer. The two approaches are complementary: a production deployment of a regulated-service assistant would reasonably run both, with Policy-Aware enforcing data-access boundaries and GALR enforcing model-selection boundaries. The combined stack is a natural direction for future work.

## 7.4 Open Questions

Three open questions remain. First, how should the autonomy budget itself be updated in response to observed realized failure rates? A naive expand-when-low / contract-when-high rule is vulnerable to adversarial traffic patterns. Second, how should multi-agent routing be governed when one agent's Tier 1 decision feeds another agent's Tier 3 decision? The tier composition rules are not yet worked out. Third, does GALR itself introduce fairness gaps — for example, by tagging queries from non-English speakers as higher-uncertainty and routing them differently than other cohorts? A cohort-level fairness analysis of GALR is the subject of a companion paper in preparation.

# 8. Conclusion

LLM routing research has matured fast and produced real cost savings on general benchmarks. For regulated Internet services, token cost is not the full cost. A single misroute can leak protected data, erode user trust, or trigger an operational incident whose cost dwarfs a year of aggregate token savings. We have argued that routing in such services must be governance-aware, and have offered Governance-Aware LLM Routing as a concrete framework comprising a four-mode failure taxonomy, a Total Cost of Routing Failure model, and an autonomy-budget policy engine layered above an existing router. On a 300-query evaluation across OpenAI and Anthropic models, GALR reduced TCRF by 97% in a simulated healthcare deployment relative to a naive threshold router, at a 25% token-cost premium. We release code and data to enable replication and hope the framework provides a starting vocabulary for practitioners who have noticed, correctly, that routing economics look different in regulated production than in published benchmarks.

# Acknowledgment

The author thanks the editors and reviewers of the IEEE TEMS Leadership Briefs for feedback on the autonomy-budgets framework. Use of AI assistants (Claude, Anthropic) in drafting and literature discovery is disclosed. All conceptual contributions — the failure-mode taxonomy, the TCRF formulation, and the GALR architecture — are the author's. Code and data for the evaluation are available at https://github.com/kporeddy/galr (repository being published with manuscript).

# References

[1] I. Ong et al., “RouteLLM: Learning to Route LLMs with Preference Data,” arXiv:2406.18665, 2024.

[2] L. Chen, M. Zaharia, and J. Zou, “FrugalGPT: How to Use Large Language Models While Reducing Cost and Improving Performance,” arXiv:2305.05176, 2023.

[3] D. Ding et al., “Hybrid LLM: Cost-Efficient and Quality-Aware Query Routing,” Proc. ICLR, 2024.

[4] Amazon Web Services, “Amazon Bedrock Intelligent Prompt Routing,” AWS Documentation, 2025.

[5] J. Zhou et al., “Doing More with Less: A Survey on Routing Strategies for Resource Optimisation in LLM-Based Systems,” arXiv:2502.00409, 2025.

[6] Anonymous et al., “RACER: Risk-Aware Calibrated Efficient Routing for Large Language Models,” arXiv, 2026.

[7] G. Lai and H.-J. Ye, “When Routing Collapses: On the Degenerate Convergence of LLM Routers,” arXiv:2602.03478, 2026.

[8] Q. Lin et al., “Life-Cycle Routing Vulnerabilities of LLM Router,” arXiv:2503.08704, 2025.

[9] Anonymous et al., “Policy-Aware Generative AI for Safe, Auditable Data Access Governance,” arXiv:2510.23474, 2025.

[10] Anonymous et al., “Enhancing Reliability in AI Inference Services: An Empirical Study on Real Production Incidents,” arXiv:2511.07424, 2025.

[11] Anonymous et al., “Towards Fair and Comprehensive Evaluation of Routers in Collaborative LLM Systems,” arXiv:2602.11877, 2026.

[12] A. Jitkrittum et al., “Universal Model Routing for Efficient LLM Inference,” arXiv:2502.08773, 2025.

[13] T. Feng, Y. Shen, and J. You, “GraphRouter: A Graph-Based Router for LLM Selections,” Proc. ICLR, 2025.

[14] National Institute of Standards and Technology, “AI Risk Management Framework (AI RMF 1.0),” NIST AI 100-1, 2023.

[15] European Parliament and Council, “Regulation (EU) 2024/1689 on Artificial Intelligence,” Official Journal EU, 2024.

[16] K. Poreddy, “Autonomy Budgets for Agentic AI: A Leadership Framework for Calibrating Agent Freedom,” Manuscript, 2026.

[17] T. B. Sheridan and W. L. Verplank, “Human and Computer Control of Undersea Teleoperators,” MIT Man-Machine Systems Laboratory TR, 1978.

[18] U.S. Department of Health and Human Services, “HIPAA Enforcement Highlights and Penalty Tiers,” HHS Office for Civil Rights, 2024.

# Author Biography

**Kapil Poreddy **is an independent researcher and engineering leader based in Pleasanton, California, working at the intersection of Internet-scale AI systems, governance frameworks, and responsible AI deployment. His research focuses on agentic system observability, autonomy-budget governance primitives, and cost-aware AI architecture. Contact: kapil.poreddy@ieee.org.