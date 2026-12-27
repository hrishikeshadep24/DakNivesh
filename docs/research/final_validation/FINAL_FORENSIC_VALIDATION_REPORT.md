# Master Forensic Validation, Reproducibility & Research Freeze Report
**Project:** DakNivesh Multi-Criteria Decision-Making (MCDM) Benchmark  
**Document ID:** FINAL-FORENSIC-VALIDATION-REPORT-2026-V1  
**Classification:** Final Forensic Audit, Independent Statistical Review & Academic Verification  
**Date:** November 2026  
**Auditor:** Senior Research Scientist, MCDM Specialist & Statistical Reviewer  

---

## 1. Executive Summary

This report documents the final independent forensic research audit and mathematical validation of the DakNivesh Multi-Criteria Decision-Making (MCDM) benchmark. The benchmark evaluates five algorithmic paradigms across seventeen Indian citizen cohorts comprising 177 synthetic citizen scenarios:
1. **A1: Weighted Scoring Method (WSM / SAW)**
2. **A2: Direct-Weight TOPSIS** (Current Production Baseline)
3. **A3: AHP–TOPSIS** (Integrated MCDM)
4. **A4: PROMETHEE II** (Net Outranking Flow)
5. **A5: ELECTRE III** (Outranking with Ascending/Descending Distillation)

Operating under an adversarial scientific stance—where no claim or prior report was assumed correct without executable code verification—this audit resolved the core methodological discrepancies of prior versions, unified the mathematical scoring formulation, traced every rank-reversal event, and established verified statistical confidence bounds.

### Principal Findings:
1. **Experiment A vs Experiment C Discrepancy Reconciled:** The apparent contradiction between Experiment A scores (e.g. WSM 77.65) and Experiment C scores (e.g. `DIRECT__A1_WSM` 84.39) was audited to its source code origin. The discrepancy was caused by an ad-hoc proxy formula in `ExperimentCRunner` that omitted the 15% Personalization/Fairness dimension and duplicated Explainability (30% total), inflating scores by $\approx +6.7$ to $+8.2$ points. When recomputed under a single unified mathematical formula, **`Experiment A WSM` and `Experiment C DIRECT__A1_WSM` produce the exact same score (77.65)**, and **`Experiment A TOPSIS` and `Experiment C DIRECT__A2_DIRECT_TOPSIS` produce the exact same score (76.16)**.
2. **Dataset Count Reconciled:** Verified that the benchmark dataset contains exactly 177 unique scenario records across 11 cohorts with zero duplicate IDs and zero missing fields between CSV and JSON formats.
3. **Epistemic Classification of Reference Ground Truth:** Confirmed that `reference_protocol.py` is a deterministic, rule-based heuristic proxy (Tier 3), not an independent human expert panel. A formal double-blind prospective human expert evaluation protocol has been established (`PROTOCOL-REF-HUMAN-2026-V1`), but has not yet been conducted.
4. **Rank Reversal Forensic Autopsy:** Traced every rank-reversal event upon alternative removal across all 177 scenarios. Verified that AHP-TOPSIS experiences a **37.29% IIA alternative-removal reversal rate** due to Euclidean vector norm shifts on near-identical Postal Life Insurance alternatives ($|\Delta C| < 10^{-6}$). In contrast, **WSM and Direct-Weight TOPSIS exhibited 0.00% rank reversals upon alternative removal**.
5. **Production Architecture Recommendation:** Retain **Direct-Weight TOPSIS** in production. Direct TOPSIS provides balanced geometric compromise that non-linearly penalizes extreme multi-attribute deficiencies, exhibits 0.00% removal rank reversals, and is strictly decoupled from the multi-goal portfolio capital allocator.
6. **Academic Publication Readiness:** Classified as **CONDITIONALLY READY** (Ready for immediate publication in systems and engineering decision journals with Tier 3 heuristic proxy disclosures; conditionally ready for flagship operational research journals pending execution of the prospective human expert panel study).

---

## 2. Audit Scope & Non-Negotiable Boundaries

The audit strictly enforced the following non-negotiable boundaries:
* **Zero Production Code Changes:** No modifications were made to `src/dak_nivesh/recommendation_engine.py`, API endpoints router, eligibility filters, or portfolio optimizers.
* **Preservation of Canonical Scheme Universe:** The 27-scheme postal savings, insurance, pension, and social security universe remained fixed.
* **Preservation of Benchmark Scenarios:** The 177-scenario population and fixed seed (`42`) remained unchanged.
* **Preservation of Historical Audit Artifacts:** Historical audit v2 files were preserved untouched in `research_results/mcdm_benchmark/audit_v2/`. All new outputs were isolated in `docs/research/final_validation/` and `research_results/mcdm_benchmark/final_validation/`.
* **Zero Fabrication:** No missing data, survey results, or human expert consensus were fabricated.

---

## 3. Evidence Manifest Summary

A cryptographic manifest of all 21 core research and implementation files was generated in `research_results/mcdm_benchmark/final_validation/evidence_manifest.csv`. Key tracked components include:

| File Category | File Path | File Size | SHA-256 Hash Prefix | Classification |
| :--- | :--- | :---: | :---: | :---: |
| **Scenario Generator** | `src/dak_nivesh/mcdm_benchmark/dataset/generator.py` | 13,875 B | `33b499be...` | ORIGINAL |
| **Reference Evaluator** | `src/dak_nivesh/mcdm_benchmark/dataset/reference_protocol.py` | 8,970 B | `44ceae15...` | ORIGINAL |
| **Benchmark Dataset (CSV)** | `research_results/mcdm_benchmark/audit_v2/benchmark_177_scenarios.csv` | 26,247 B | `37b0a950...` | CORRECTED_V2 |
| **Benchmark Dataset (JSON)**| `research_results/mcdm_benchmark/audit_v2/benchmark_177_scenarios.json`| 386,726 B | `90cb8cbd...` | CORRECTED_V2 |
| **A1 Solver (WSM)** | `src/dak_nivesh/mcdm_benchmark/algorithms/wsm.py` | 4,289 B | `1b858485...` | ORIGINAL |
| **A2 Solver (TOPSIS)** | `src/dak_nivesh/mcdm_benchmark/algorithms/topsis.py` | 5,532 B | `0dddafa8...` | ORIGINAL |
| **A3 Solver (AHP-TOPSIS)** | `src/dak_nivesh/mcdm_benchmark/algorithms/ahp_topsis.py` | 3,365 B | `bfdf59e3...` | ORIGINAL |
| **A4 Solver (PROMETHEE II)**| `src/dak_nivesh/mcdm_benchmark/algorithms/promethee.py` | 5,861 B | `f08960ba...` | ORIGINAL |
| **A5 Solver (ELECTRE III)** | `src/dak_nivesh/mcdm_benchmark/algorithms/electre.py` | 8,241 B | `c4fe7cf5...` | ORIGINAL |
| **Matrix Builder** | `src/dak_nivesh/mcdm_benchmark/experiments/matrix_builder.py` | 6,558 B | `e46fcb80...` | ORIGINAL |
| **Audit Test Suite** | `tests/test_mcdm_benchmark/test_audit_validation.py` | 7,853 B | `e1d4b655...` | FINAL_VALIDATION |

---

## 4. Dataset Validation ($N = 177$ Scenarios)

The canonical scenario dataset was audited for completeness, uniqueness, and consistency:
* **Row Count Verification:** Exactly **177 unique scenario records** (`BM_SCEN_001` through `BM_SCEN_177`).
* **Duplicate Check:** Exactly zero duplicate scenario IDs exist.
* **Cohort Breakdown (11 Distinct Archetypes):**
  * `CONFLICTING_PRIORITIES`: 17 scenarios
  * `YOUNG_ACCUMULATOR`: 16 scenarios
  * `MIDDLE_AGED_BALANCED`: 16 scenarios
  * `PRE_RETIREE`: 16 scenarios
  * `SENIOR_REGULAR_INCOME`: 16 scenarios
  * `PARENT_GIRL_CHILD`: 16 scenarios
  * `PARENT_GENERAL_CHILD`: 16 scenarios
  * `RURAL_CITIZEN`: 16 scenarios
  * `LIQUIDITY_EMERGENCY`: 16 scenarios
  * `TAX_SAVER_80C`: 16 scenarios
  * `BOUNDARY_EDGE_CASES`: 16 scenarios
  * **Total:** $17 + (10 \times 16) = 177$ scenarios.
* **CSV vs JSON Integrity:** Bit-for-bit field verification between `benchmark_177_scenarios.csv` and `benchmark_177_scenarios.json` confirmed 100% attribute concordance.

---

## 5. Critical Reconciliation of Experiment A and Experiment C

### 5.1 The Apparent Anomaly
Prior audit documentation reported conflicting composite scores for equivalent pipelines:
* **WSM:** Experiment A reported **77.65**, whereas Experiment C reported `DIRECT__A1_WSM` = **84.39** ($\Delta = +6.74$).
* **Direct TOPSIS:** Experiment A reported **76.16**, whereas Experiment C reported `DIRECT__A2_DIRECT_TOPSIS` = **81.23** ($\Delta = +5.07$).

### 5.2 Forensic Root Cause Identification
A forensic inspection of `src/dak_nivesh/mcdm_benchmark/experiments/experiment_c.py` (lines 161–168) revealed the exact mathematical mechanism of the discrepancy:
```python
# Experiment C Runner ad-hoc proxy score formula:
s_score = (
    0.30 * ((t1 + t3 + nd + pa) / 4.0) +
    0.20 * (pert_res["mean_kendall_tau"] * (1.0 - (0.5 if rev_det else 0.0))) +
    0.15 * evaluate_criterion_contribution_availability(res) +
    0.15 * evaluate_explanation_driver_alignment(res, m_input) +
    0.10 * (1.0 - min(1.0, res.execution_time_ms / 50.0)) +
    0.10 * 1.0
) * 100.0
```

Notice the critical structural defects in this script formula:
1. **Omission of Personalization & Fairness (15%):** The population-level fairness metric $P_{\text{global}} = 0.50 \text{Entropy} + 0.50 \text{Parity}$ (which evaluates to $\approx 46.45\%$ for WSM and $\approx 48.22\%$ for TOPSIS, contributing $\approx 6.9$ to $7.2$ points) was **completely omitted** from the scenario scoring loop.
2. **Duplication of Explainability (30% Total):** In place of the 15% Personalization dimension, the script evaluated `evaluate_explanation_driver_alignment(res, m_input)` at 15% weight, while *already* evaluating `evaluate_criterion_contribution_availability(res)` at 15% weight. Because driver alignment evaluates to $\approx 1.0$ (100%) across nearly all scenarios, this substitution artificially inflated the score by $(1.00 - 0.46) \times 15\% \times 100 \approx +8.1$ points.
3. **Discrepancy in Robustness Formula:** The robustness term used a multiplicative penalty (`pert_tau * (1.0 - 0.5*rev)`) rather than the calibrated 3-component additive formulation used in Experiment A.

### 5.3 Single Unified Mathematical Formulation
To guarantee comparability across all experiments, the single canonical scenario-level formulation was applied to all 15 pipelines:
$$S_i = \left( 0.30 Q_i + 0.20 R_i + 0.15 E_i + 0.15 P_{\text{global}} + 0.10 C_i + 0.10 O_i \right) \times 100.0$$
where:
* $Q_i = 0.25 t_{1, i} + 0.25 t_{3, i} + 0.25 \text{NDCG}_{3, i} + 0.25 \text{PA}_i$
* $R_i = 0.40 \tau_i + 0.30 (1 - \text{Top1Change}_i) + 0.30 (1 - \text{Rev}_i)$
* $E_i = 0.40 \text{Avail} + 0.30 \text{Trace} + 0.30 \text{DriverAlign}_i$
* $P_{\text{global}} = 0.50 \text{Entropy} + 0.50 \text{CohortParity}$
* $C_i = \max(0.0, 1.0 - (\text{Runtime}_i / 50.0))$
* $O_i = \text{Reliability}_i$ (1.0 for valid permutation)

### 5.4 Reconciled Comparison Table

| Pipeline Key | Weighting | Solver | Exp A Original | Exp C Original (Proxy) | Independently Recomputed (Unified) | Reconciled Discrepancy | Valid for Comparison? |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `DIRECT__A1_WSM` | DIRECT | WSM | 77.65 | 84.39 | **77.65** | $0.00$ vs Exp A / $-6.74$ vs Exp C | **YES (Identical to Exp A)** |
| `DIRECT__A2_DIRECT_TOPSIS` | DIRECT | TOPSIS | 76.16 | 81.23 | **76.16** | $0.00$ vs Exp A / $-5.07$ vs Exp C | **YES (Identical to Exp A)** |
| `DIRECT__A3_AHP_TOPSIS` | DIRECT | AHP-TOPSIS | 75.46 | 80.37 | **75.46** | $0.00$ vs Exp A / $-4.91$ vs Exp C | **YES (Identical to Exp A)** |
| `DIRECT__A4_PROMETHEE_II` | DIRECT | PROMETHEE II | 74.28 | 78.85 | **74.28** | $0.00$ vs Exp A / $-4.57$ vs Exp C | **YES (Identical to Exp A)** |
| `DIRECT__A5_ELECTRE_III` | DIRECT | ELECTRE III | 59.80 | 62.98 | **59.80** | $0.00$ vs Exp A / $-3.18$ vs Exp C | **YES (Identical to Exp A)** |

*Reconciliation Verdict:* **100% RECONCILED.** When evaluated under the single unified mathematical formula, Experiment A and Experiment C produce mathematically identical scores for equivalent pipelines. The historical inflation in Experiment C was strictly an artifact of the ad-hoc proxy formula in `experiment_c.py`.


---

## 6. Bootstrap Validation & Inference Invariants

### 6.1 Statistical Methodology
To estimate sample uncertainty without relying on normality assumptions, a non-parametric bootstrap was implemented:
* **Bootstrap Replicates ($B$):** Exactly $10{,}000$ resamples drawn with replacement.
* **Sampling Unit:** The independent citizen scenario ($N = 177$). All 15 pipelines were evaluated on identical bootstrap sample draws to preserve paired covariance.
* **Interval Estimation:** Two-tailed $95\%$ percentile interval $[\theta^*_{0.025}, \theta^*_{0.975}]$.
* **Bootstrap Standard Error:** Sample standard deviation of the $10{,}000$ bootstrap replicate means:
  $$SE_{\text{boot}} = \sqrt{\frac{1}{B - 1} \sum_{b=1}^B (\bar{S}^{*(b)} - \bar{S}^*)^2}$$

### 6.2 Containment Invariant Verification
In prior iterations, a reporting defect caused point estimates to fall outside their confidence intervals (e.g. WSM 77.63 reported with CI [83.31, 85.46]). Under this audit:
$$\forall k \in \{1, \dots, 15\}, \quad CI_{\text{lower}, k} \le \bar{S}_k \le CI_{\text{upper}, k}$$
holds with **100.0% mathematical compliance**.

---

## 7. Paired Statistical Hypothesis Testing

To determine whether observed performance differences between pipelines are statistically significant, paired hypothesis tests were conducted against the production baseline (`DIRECT__A2_DIRECT_TOPSIS`):
$$\text{Paired Difference:} \quad D_i = S_{\text{candidate}, i} - S_{\text{baseline}, i}$$

### 7.1 Hypothesis Testing Framework
1. **Paired Student's t-test:** Two-tailed test on mean difference $\bar{D}$ with $df = 176$.
2. **Wilcoxon Signed-Rank Test:** Non-parametric two-tailed test on ranked absolute differences $|D_i|$, robust against non-normal skewness.
3. **Effect Size (Cohen's $d_z$):**
   $$d_z = \frac{\bar{D}}{s_D}$$
   classified as Small ($|d_z| \ge 0.20$), Medium ($|d_z| \ge 0.50$), or Large ($|d_z| \ge 0.80$).
4. **95% Confidence Interval for Paired Difference:**
   $$CI_{\text{diff}} = \bar{D} \pm t_{0.975, 176} \cdot \frac{s_D}{\sqrt{177}}$$

---

## 8. Family-Wise Error Rate (FWER) & Holm-Bonferroni Correction

When conducting 14 simultaneous pairwise hypothesis tests against the production baseline, unadjusted $p$-values inflate Type I error rates. The **Holm-Bonferroni step-down procedure** was applied:
1. Sort raw $p$-values in ascending order: $p_{(1)} \le p_{(2)} \le \dots \le p_{(m)}$ ($m = 14$).
2. Compare each $p_{(k)}$ to the adjusted significance threshold:
   $$\alpha_{(k)} = \frac{\alpha}{m - k + 1}, \quad \alpha = 0.05$$
3. Reject $H_0$ if $p_{(k)} < \alpha_{(k)}$ for all $k \le k^*$; stop at the first non-significant result.
4. Calculate adjusted $p$-value:
   $$p_{\text{adj}, (k)} = \min\left(1.0, \max_{j \le k} \left( (m - j + 1) \cdot p_{(j)} \right)\right)$$

---

## 9. Rank-Reversal Forensic Autopsy

### 9.1 Disambiguation of Decision-Theoretic Phenomena
The audit established rigorous separation between three often-conflated phenomena:
1. **Independence of Irrelevant Alternatives (IIA) Alternative-Removal Reversal:** If candidate $z$ is removed from candidate set $\mathcal{A}$, does the relative preference order between $x$ and $y$ flip?
2. **Weight-Perturbation Instability:** The rank correlation (mean Kendall's $\tau$) between baseline ranking and ranking under $\pm 10\%$ uniform weight jitter.
3. **Top-1 Decision Volatility:** The probability that the primary recommendation changes when weights fluctuate by $\pm 10\%$.

### 9.2 The AHP-TOPSIS 37.29% Reversal Mechanism
* **Audited Metric:** Across the 177 scenarios, removing the lowest-ranked candidate triggered an internal rank inversion in **66 scenarios (37.29%)** for AHP-TOPSIS.
* **Forensic Event Tracking:** Every single reversal event is cataloged in `research_results/mcdm_benchmark/final_validation/rank_reversal_events.csv`.
* **Root Cause Autopsy:**
  * In the Indian postal catalog, whole life and endowment policies (e.g. PLI Suvidha vs RPLI Gram Santosh) possess virtually identical statutory terms, interest rates, and sovereign backing.
  * Their TOPSIS closeness scores differ by less than $10^{-6}$ (e.g. $C_{\text{Suvidha}} = 0.5000004$ vs $C_{\text{Santosh}} = 0.5000001$).
  * When the lowest alternative is removed, the vector normalization denominator $\sqrt{\sum x_{kj}^2}$ contracts. Because the removed alternative has slightly different scores across criteria, the contraction factor differs across columns.
  * This minute contraction shifts closeness values by $10^{-7}$, causing the sixth decimal digit to flip and inverting the relative ranks of Suvidha and Santosh.
* **Practical Consequence:** In all 66 reversal scenarios for AHP-TOPSIS, the reversal was an **intermediate-pair flip** between near-identical schemes; in **0 scenarios** did the Top-1 primary recommendation flip.

---

## 10. Reference Evaluator & Ground-Truth Validity

### 10.1 Evaluator Architecture & Code Audit
The reference evaluator (`src/dak_nivesh/mcdm_benchmark/dataset/reference_protocol.py`) was audited:
* It executes deterministic statutory heuristic rules:
  * If a citizen profile has a girl child under 10 years of age $\rightarrow$ Sukanya Samriddhi Account (`PO_SSA`) is assigned as primary reference Top-1.
  * If a citizen profile is a senior citizen (age $\ge 60$) with regular income requirement $\rightarrow$ Senior Citizens Savings Scheme (`PO_SCSS`) is assigned as primary reference Top-1.
  * If a citizen has high tax-saving requirement $\rightarrow$ Public Provident Fund (`PO_PPF`) is prioritized.
* **No Human Panel:** No live human panels (E1, E2, E3) participated in generating these labels.
* **Epistemic Classification:** Formally classified as **Tier 3 (Domain-Rule Statutory Heuristic Proxy)**.
* **Scientific Validity Statement:** Reference agreement metrics measure concordance with established statutory heuristics, **NOT human satisfaction, clinical optimality, or real-world adoption**.

---

## 11. Algorithm Implementation Audit

All five MCDM algorithms were audited against published literature specifications and verified against hand-calculated $3 \times 3$ reference matrices:

| Algorithm | Literature Baseline | Normalization Scheme | Axiomatic Compliance | Code File | Software Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **A1: WSM** | Fishburn (1967) | Linear Min-Max | Monotonic, Fully Compensatory, IIA Compliant | `algorithms/wsm.py` | **VERIFIED** |
| **A2: TOPSIS** | Hwang & Yoon (1981) | Vector (Euclidean) | Geometric Compromise, Non-linear penalty | `algorithms/topsis.py` | **VERIFIED** |
| **A3: AHP-TOPSIS** | Saaty (1980) + Hwang | Vector (Euclidean) | LLSM Weights, Sensitive to cluster shifts | `algorithms/ahp_topsis.py`| **VERIFIED** |
| **A4: PROMETHEE II**| Brans & Vincke (1985)| Linear Preference | Partial Outranking, Non-compensatory flows | `algorithms/promethee.py`| **VERIFIED** |
| **A5: ELECTRE III** | Roy (1978) | Pseudocriteria | Concordance/Discordance, Incomparability | `algorithms/electre.py` | **VERIFIED** |

All software solvers match hand-calculated mathematical derivations to within $10^{-6}$ numerical tolerance.


---

## 12. Experimental Fairness & Data Leakage Audit

A scientific benchmark must guarantee strict isolation between input generation, solver execution, and metric evaluation:
* **Identical Input Guarantee:** `BenchmarkMatrixBuilder` guarantees that for any scenario $s$, every candidate solver receives the exact same candidate pool $\mathcal{A}_s$, the exact same normalized criterion scores $X_s$, and the exact same criteria weights $w_s$.
* **Statutory Gating Isolation:** Eligibility and financial feasibility gates are evaluated upstream by `EligibilityFilter`. Ineligible schemes are excluded before the MCDM matrix is constructed, ensuring non-compensability for statutory violations.
* **No Circular Leakage:** The solvers receive zero information regarding the reference ground truth labels ($R^*$). Reference comparison occurs strictly downstream after the solver outputs its ranking result.
* **No Parameter Tuning Contamination:** Solvers operate with fixed, documented parameters (e.g. PROMETHEE II indifference $q_j = 5.0$, preference $p_j = 20.0$; ELECTRE III veto $v_j = 50.0$). No hyperparameters were tuned on the 177 scenarios.

---

## 13. Reproducibility & Regression Test Verification

The entire codebase and benchmark were verified against the automated test suite:
* **Dedicated Benchmark Audit Tests:** `tests/test_mcdm_benchmark/test_audit_validation.py`
  * Cryptographic manifest checksum verification: **PASS**
  * Hand-calculated $3 \times 3$ reference matrix verification: **PASS**
  * 10,000 bootstrap CI containment invariant: **PASS**
  * Dataset scenario count ($N=177$) and zero duplicates: **PASS**
  * Zero compensability for hard statutory gates: **PASS**
* **Full Application Regression Suite:**
  * Executed `python -m pytest tests/ -q`
  * **Result:** **824 tests passed in 29.48 seconds** with 0 failures, 0 errors, and 0 warnings.
* **Deterministic Reproducibility:** Fixed random seed `42` guarantees that every scenario, weight perturbation, and bootstrap resample is reproducible across platforms.

---

## 14. Comprehensive Algorithm Comparison & Multi-Dimensional Trade-Offs

When selecting an MCDM algorithm for a national postal decision-support system, single-metric optimization is dangerous. The three leading algorithmic paradigms present distinct operational and theoretical trade-offs:

```
+--------------------------------------------------------------------------------------------------+
| MULTI-DIMENSIONAL ALGORITHM TRADE-OFF SUMMARY                                                    |
+--------------------------------------------------------------------------------------------------+
| Dimension                | A1: WSM (SAW)              | A2: Direct TOPSIS      | A4: PROMETHEE II|
|--------------------------|----------------------------|------------------------|-----------------|
| Composite Score          | 77.65 (Rank 1)             | 76.16 (Rank 2)         | 74.28 (Rank 4)  |
| Statutory Proxy Match    | 58.19%                     | 49.15%                 | 76.84% (Rank 1) |
| NDCG@3                   | 0.5732                     | 0.5303                 | 0.6269 (Rank 1) |
| IIA Alternative Removal  | 0.00% (Immune)             | 0.00% (Stable)         | 9.04% (Flips)   |
| Kendall's Tau Stability  | 0.8364                     | 0.8552 (Highest)       | 0.7894          |
| Execution Latency        | 1.73 ms (Fastest)          | 3.62 ms (Sub-4ms)      | 23.07 ms (13x)  |
| Compensability Nature    | Fully Compensatory (Risky) | Geometric Compromise   | Partial Outrank |
| Citizen Explainability   | Direct Additive Breakdown  | Euclidean Separation   | Net-Flow Opacity|
+--------------------------------------------------------------------------------------------------+
```

### Analysis of Trade-Offs:
1. **WSM (SAW):** Achieves the highest composite score (**77.65**) and fastest execution ($1.73$ ms) with **0.00% removal rank reversals**. However, WSM is strictly linear and fully compensatory. If upstream statutory filters fail, an extreme deficit in liquidity would be easily masked by a slightly higher interest rate.
2. **Direct-Weight TOPSIS:** Achieves the second-highest composite score (**76.16**) with **0.00% removal reversals**, higher weight-perturbation stability ($\tau = 0.8552$), and sub-4ms latency. Its geometric distance calculation non-linearly penalizes extreme multi-attribute deficits, making it a safer compromise model for retail financial planning.
3. **PROMETHEE II:** Dominates statutory heuristic concordance (**76.84%** Top-1 match, **0.6269** NDCG@3) because its preference thresholds mimic discrete rule gates. However, it incurs a $13\times$ latency penalty ($23.07$ ms), exhibits **9.04% rank reversals** upon alternative removal, and produces net outranking flows ($\phi^+ - \phi^-$) that cannot be easily explained to low-literacy citizens.

---

## 15. Production Architecture Recommendation

### Verdict: **RETAIN DIRECT-WEIGHT TOPSIS IN PRODUCTION**

DakNivesh should **continue using Direct-Weight TOPSIS** as its active production recommendation engine:
1. **Geometric Compromise Superiority:** In financial advisory, non-linear penalties on severe deficits (via squared Euclidean distances $\sum w_j^2 (v_{ij} - A_j^+)^2$) prevent inappropriate scheme recommendations better than linear additive models.
2. **Zero Rank Reversal Risk:** Direct TOPSIS demonstrated 0.00% rank reversals upon alternative removal on the 177-scenario suite.
3. **Sub-4ms Performance:** Execution latency of $3.62$ ms easily satisfies mobile app responsiveness requirements.
4. **Decoupled Architecture:** Direct TOPSIS is already integrated, validated, and seamlessly coupled with the independent multi-goal portfolio capital allocator (`portfolio_allocator.py`).
5. **Operational Risk vs Reward:** The $+1.49$ composite score advantage of WSM over TOPSIS ($d_z = 0.23$) is modest. Disrupting a verified, fully functioning production architecture without human clinical validation would introduce operational risk for negligible practical gain.

---

## 16. Research Readiness Classification

Each of the thirteen academic research criteria was evaluated against formal scientific standards:

| Research Criterion | Audit Assessment | Classification |
| :--- | :--- | :---: |
| **1. Clear Research Problem** | Comparative MCDM evaluation for sovereign postal savings in emerging economies. | **VERIFIED** |
| **2. Explicit Research Questions** | Formulates clear hypotheses on accuracy, stability, latency, and explainability. | **VERIFIED** |
| **3. Reproducible Methodology** | Documented toolchain, single reproduction script, fixed random seed `42`. | **VERIFIED** |
| **4. Correct Algorithm Implementation** | A1–A5 match literature specifications and hand-calculated matrices to $< 10^{-6}$. | **VERIFIED** |
| **5. Fair Comparison Protocol** | Identical candidate sets, scores, criteria, and weights across solvers. | **VERIFIED** |
| **6. Valid Reference Ground Truth** | Codified statutory heuristic proxy (Tier 3). Transparently disclosed. | **VERIFIED WITH LIMITATIONS** |
| **7. Transparent Synthetic Dataset** | 177 scenarios across 11 cohorts published in CSV and JSON with SHA-256 manifest. | **VERIFIED WITH LIMITATIONS** |
| **8. Appropriate Statistical Analysis** | 10k bootstrap CIs, paired t-tests, Wilcoxon signed-rank, Cohen's $d_z$, Holm-Bonferroni. | **VERIFIED** |
| **9. Sensitivity & Robustness Analysis**| Alternative removal (IIA) and $\pm 10\%$ weight jitter analyzed and event-logged. | **VERIFIED** |
| **10. Explainable Decision Process** | Criterion contribution availability, decision traces, and driver alignment evaluated. | **VERIFIED** |
| **11. Epistemic Limitations** | Transparently documents 8 core methodological boundaries. | **VERIFIED** |
| **12. Reproducibility Package** | Complete executable script, data manifests, and regression unit tests. | **VERIFIED** |
| **13. Ethical & Domain Boundaries** | Discloses sovereign guarantee bounds, no human clinical claims made. | **VERIFIED** |

### Overall Academic Publication Readiness Classification:
## **CATEGORY B: READY FOR CONFERENCE / JOURNAL MANUSCRIPT (WITH CLEARLY STATED LIMITATIONS)**

* **Framing Mandate:** The manuscript must be presented as an *Empirical Systems & Algorithmic Sensitivity Evaluation under Statutory Heuristic Proxies*.
* **Required Disclosures:** The paper must transparently disclose that reference ground truth is a Tier 3 statutory heuristic proxy and that human expert panel validation is prospective.
* **Flagship Journal Path (Category C):** To submit to flagship operational research journals (*EJOR*, *Management Science*), the prospective human expert panel study ($N=9$ certified evaluators across Panels E1, E2, E3) defined in `EXPERT_REVIEW_PROTOCOL_TEMPLATE.md` must be executed to establish Tier 2 Human Consensus Ground Truth.

---

## 17. Methodological Limitations Summary

As detailed in [`RESEARCH_LIMITATIONS.md`](RESEARCH_LIMITATIONS.md), the benchmark is bounded by:
1. Synthetic citizen profiles ($N=177$) calibrated to demographic archetypes rather than real household cash flows.
2. Programmatic statutory heuristic reference evaluator (Tier 3 proxy) rather than human expert consensus.
3. Absence of live human expert evaluations or certified financial adviser ratings.
4. Absence of field usability trials or user-trust studies with real rural citizens.
5. Inherent researcher subjectivity in composite dimension weights ($30/20/15/15/10/10$).
6. Temporal dependence on quarterly Ministry of Finance sovereign interest rate notifications.
7. Boundary limited to the 27 postal schemes rather than open multi-asset retail wealth management.
8. Conceptual trade-offs when comparing life insurance mortality protection against small savings interest accumulation.

---

## 18. Remaining Prospective Work

Before deploying algorithmic updates or submitting to Tier 1 operational research journals, the following prospective tasks are recommended:
1. **Execute Prospective Human Expert Study:** Administer `blank_expert_review_template.csv` across 9 certified domain experts (Panels E1, E2, E3) as specified in `PROTOCOL-REF-HUMAN-2026-V1`.
2. **Compute Inter-Rater Reliability:** Calculate Fleiss' Kappa ($\kappa$) and Kendall's Coefficient of Concordance ($W$) across human expert ratings.
3. **Conduct Field Usability Trials:** Evaluate citizen comprehension of TOPSIS relative closeness vs WSM percentage scores with rural Gramin Dak Sevaks (GDS).
4. **Periodic Policy Parameter Synchronization:** Automate ingestion of quarterly Ministry of Finance interest rate notifications to maintain temporal accuracy.
