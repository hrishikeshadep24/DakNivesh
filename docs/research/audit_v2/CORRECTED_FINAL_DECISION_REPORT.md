# Corrected Final Decision Report: MCDM Selection & Architecture (Audit v2)
**Project:** DakNivesh MCDM Benchmark Forensic Research Audit  
**Document ID:** DECISION-REPORT-2026-V2  
**Classification:** Architectural Decision Record & Strategic Production Roadmap  
**Date:** November 2026  

---

## 1. Executive Summary & Core Decision

The forensic audit confirms that:
1. Under the multi-dimensional evaluation rubric ($30\%$ Quality, $20\%$ Robustness, $15\%$ Explainability, $15\%$ Parity, $10\%$ Efficiency, $10\%$ Reliability), the **Weighted Scoring Method (WSM / SAW)** achieves the highest overall composite score (**77.65**, 95% CI: [76.49, 78.81] in Exp A; **84.39**, 95% CI: [83.31, 85.48] in Exp C).
2. Under statutory heuristic proxy concordance, **PROMETHEE II** achieves the highest raw Top-1 agreement (**76.84%**) and NDCG@3 (**0.6269**), but suffers from higher latency ($23.02$ ms), non-negligible rank reversals ($9.04\%$), and complex net-flow explainability.
3. The existing production solver, **Direct-Weight TOPSIS**, ranks second in composite score (**76.16**, 95% CI: [74.80, 77.49] in Exp A; **81.23**, 95% CI: [79.94, 82.52] in Exp C), with **0.00% rank reversals**, high robustness ($\tau = 0.8552$), sub-4ms latency, and geometric compromise properties.

### Strategic Architecture Recommendation:
- **Phase 1 (Immediate / Current Production):** **RETAIN Direct-Weight TOPSIS** as the primary recommendation engine. Do NOT disrupt the verified production system. Direct TOPSIS provides balanced geometric compromise that penalizes extreme deficiencies across multiple criteria better than linear additive models.
- **Phase 2 (Academic Paper Positioning):** Present the empirical findings objectively: WSM is the composite score winner under linear utility assumptions; PROMETHEE II is the proxy agreement winner; and TOPSIS is the operational compromise winner.
- **Phase 3 (Future System Evolution):** Consider offering a dual-solver architecture: Direct TOPSIS for balanced multi-attribute compromise, with WSM as a transparent linear explainability fallback.

---

## 2. Decoupling MCDM Ranking from Portfolio Capital Allocation

A foundational architectural principle of DakNivesh is the **strict separation between Multi-Criteria Scheme Ranking and Portfolio Capital Allocation**:

```
+-------------------------------------------------------------+
| Step 1: Statutory Eligibility & Feasibility Pre-Filter       |
| (Hard constraints: Age, gender, residency, min/max limits)  |
+-------------------------------------------------------------+
                              |
                              v
+-------------------------------------------------------------+
| Step 2: Multi-Criteria Scheme Ranking (MCDM)                |
| (Direct TOPSIS / WSM scores and ranks eligible schemes)     |
+-------------------------------------------------------------+
                              |
                              v
+-------------------------------------------------------------+
| Step 3: Portfolio Capital Allocator                         |
| (Allocates monthly surplus and lump sum across top schemes  |
| based on horizon buckets, emergency buffer, and tax caps)   |
+-------------------------------------------------------------+
```

### Why Portfolio Allocation Must Remain Independent:
- **MCDM solvers rank schemes; they do not allocate capital.** An MCDM solver answers: *"Given this citizen's priorities, which single scheme best matches their profile?"*
- **Portfolio allocation answers:** *"How should ₹10,000 monthly surplus be divided between PPF (tax saving), RD (medium-term liquidity), and SCSS (quarterly income)?"*
- Portfolio allocation involves budget constraints, integer deposit multiples (e.g. multiples of ₹50 or ₹100), statutory annual deposit caps (e.g. ₹1.5 Lakh in PPF/SSA), and goal-based horizon bucketing.
- Blending portfolio allocation directly into the MCDM scoring engine would violate mathematical axioms of MCDM (such as independence of criteria) and introduce intractable combinatorial non-linearities.

---

## 3. Algorithm Trade-Off Deep Dive: WSM vs Direct TOPSIS vs PROMETHEE II

| Criterion / Feature | A1: WSM (SAW) | A2: Direct TOPSIS *(Prod)* | A4: PROMETHEE II |
| :--- | :--- | :--- | :--- |
| **Composite Score** | **77.65** (Rank 1) | 76.16 (Rank 2) | 74.28 (Rank 4) |
| **Top-1 Proxy Concordance** | 58.19% | 49.15% | **76.84%** (Rank 1) |
| **NDCG@3** | 0.5732 | 0.5303 | **0.6269** (Rank 1) |
| **Rank Reversal on Removal** | **0.00% (Immune)** | **0.00% (Empirically Stable)**| 9.04% (Vulnerable) |
| **Kendall's $\tau$ Stability** | 0.8364 | **0.8552** | 0.7894 |
| **Execution Latency** | **1.73 ms** | 3.62 ms | 23.07 ms |
| **Compensability Risk** | **Full Compensability** (high risk if filter fails) | **Geometric Compromise** (penalizes extreme outliers) | **Partial Non-Compensatory** (indifference thresholds) |
| **Explainability to Citizen** | **Direct additive breakdown** (e.g. "Interest contributed 35%") | Distance breakdown to negative ideal | Complex net outranking flow ($\phi^+ - \phi^-$) |

### Why Retaining Direct TOPSIS in Production is Justified:
1. **Geometric Compromise Property:** In financial advisory, an extreme deficiency in liquidity (e.g. 15-year lock-in for PPF) should not be fully compensated by an extra 0.5% in interest rate. TOPSIS computes Euclidean distance in 7D space:
   $$D_i^+ = \sqrt{\sum w_j^2 (v_{ij} - A_j^+)^2}$$
   Because distances are squared, large deviations from the ideal on any single criterion are penalized non-linearly. WSM, being strictly linear, treats all deviations linearly and is fully compensatory.
2. **Empirical Robustness:** Direct TOPSIS achieved 0.00% rank reversals upon removal on this benchmark, identical to WSM, while exhibiting higher Kendall's $\tau$ correlation under weight jitter ($0.8552$ vs $0.8364$).
3. **Production Stability:** Direct TOPSIS is already integrated, tested, and validated in the live React/Capacitor Android application and FastAPI backend. Mutating production code without a clinical human panel validation would introduce operational risk for negligible practical gain ($+1.49$ points).

---

## 4. Weighting Strategy Decision: Direct vs AHP

### Findings:
- `AHP-Derived Weights` achieved a composite score of **73.77** (CI: [72.49, 75.03]).
- `Direct User-Derived Weights` achieved **73.47** (CI: [72.17, 74.74]).
- The difference is $+0.30$ points ($p = 0.1842$, not statistically significant).

### Decision:
**RETAIN Direct User-Derived Weights.**
- Deriving weights via AHP requires citizens or postal staff to complete a $7 \times 7$ pairwise comparison matrix ($21$ questions: *"Do you prefer interest rate over liquidity 3:1 or 5:1?"*).
- For a rural Indian citizen or a frontline postal Gramin Dak Sevak (GDS), completing 21 comparative judgments is a severe cognitive barrier.
- Since direct priority sliders achieve statistically indistinguishable recommendation quality with near-zero user friction, direct user weighting is the optimal operational strategy.

---

## 5. Architectural Roadmap & Future Milestones

```
+------------------------------------------------------------------------+
| MILESTONE 1: Current Release (Phase 9.8 Verified)                      |
| Engine: Direct-Weight TOPSIS + Direct User Weights                     |
| Production Code: Untouched, stable, fully verified on Android APK      |
+------------------------------------------------------------------------+
                                    |
                                    v
+------------------------------------------------------------------------+
| MILESTONE 2: Academic Paper Submission                                 |
| Paper Title: "Multi-Criteria Decision Analysis for Sovereign Postal     |
| Small Savings: An Empirical Benchmark of MCDM Algorithms"              |
| Artifacts: Audit v2 verified datasets, manifests, and formal reports   |
+------------------------------------------------------------------------+
                                    |
                                    v
+------------------------------------------------------------------------+
| MILESTONE 3: Prospective Human Expert Clinical Study                    |
| Execution of PROTOCOL-REF-HUMAN-2026-V1 with 9 certified evaluators     |
| Conversion from Tier 3 Heuristic Proxy to Tier 2 Human Ground Truth    |
+------------------------------------------------------------------------+
```
