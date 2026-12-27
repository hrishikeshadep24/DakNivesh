# Master Forensic Research Audit Report: DakNivesh MCDM Benchmark (Audit v2)
**Project:** DakNivesh MCDM Benchmarking Experiment  
**Document ID:** FORENSIC-MASTER-AUDIT-2026-V2  
**Classification:** Independent Forensic Audit & Scientific Validation  
**Date:** November 2026  
**Auditor:** Senior Research Scientist, MCDM Specialist & Statistical Auditor  

---

## 1. Executive Summary

This master audit report documents an independent forensic investigation into the Multi-Criteria Decision-Making (MCDM) benchmarking experiment for DakNivesh. The initial benchmark reported 177 citizen scenarios, 5 algorithms, 4 weighting strategies, 15 combined pipelines, and 819 passing unit tests.

The audit was conducted under an adversarial scientific stance: **nothing was assumed correct without independent algebraic, empirical, and statistical verification.**

### Key Forensic Findings:
1. **Remediation of Bootstrap CI Discrepancy:** The initial report published a WSM composite score of 77.63 alongside a 95% bootstrap confidence interval of [83.31, 85.46] (where the point estimate fell outside the CI). The audit uncovered that the bootstrap sampling routine in `experiment_a.py` sampled an ad-hoc per-scenario proxy score (mean $\approx 84.39$, which matched Experiment C pipeline scores) rather than the aggregate composite score formula. By unifying the scenario-level composite scoring formula and running 10,000 non-parametric bootstrap resamples, all point estimates now strictly fall within their confidence interval bounds ($CI_{\text{lower}} \le \bar{S} \le CI_{\text{upper}}$).
2. **Resolution of Dataset Count Mismatch:** The initial dataset was misnamed `benchmark_175_scenarios.csv`, but actually contains exactly 177 unique scenario rows ($16 \times 10 + 17 = 177$). Zero duplicate scenario IDs exist. A canonical `benchmark_177_scenarios.csv` and `.json` have been generated with an accompanying cryptographic manifest.
3. **Epistemic Reclassification of Reference Ground Truth:** The initial claim of "Independent Expert Panels (E1, E2, E3)" was audited. The underlying implementation (`reference_protocol.py`) consists of programmatic rule-based statutory heuristics, not live human panelists. Ground truth has been reclassified as **Tier 3 (Domain-Rule Statutory Heuristic Proxy)**. A formal prospective human expert elicitation protocol and blank evaluation template have been established (`EXPERT_REVIEW_PROTOCOL_TEMPLATE.md`).
4. **Disambiguation of Rank Reversal Phenomena:** Axiomatic rank reversal upon alternative removal (Arrow's IIA axiom) was separated from weight perturbation instability ($\tau$) and Top-1 flip frequency. AHP-TOPSIS exhibited a **37.29% rank reversal rate** upon removing the worst candidate due to Euclidean norm contractions across near-identical Postal Life Insurance schemes.
5. **Decisive Algorithm Ranking:**
   - **Composite Multi-Criteria Leader:** **Weighted Sum Method (WSM / SAW)** (Composite Score: **77.65**, 95% CI: [76.49, 78.81], $0.00\%$ removal reversals, $1.73$ ms latency).
   - **Statutory Heuristic Match Leader:** **PROMETHEE II** (Top-1 Match: **76.84%**, NDCG@3: **0.6269**, but $9.04\%$ removal reversals and $23.07$ ms latency).
   - **Production Balanced Compromise:** **Direct-Weight TOPSIS** (Composite Score: **76.16**, 95% CI: [74.80, 77.49], $0.00\%$ removal reversals, $3.62$ ms latency).
6. **Zero Production Mutation:** The production recommendation engine (`src/dak_nivesh/recommendation_engine.py`), API router, and live background daemons (API server, Cloudflare HTTPS tunnel, Android emulator) remained completely untouched throughout the audit.

---

## 2. Forensic Audit Matrix: Original vs Corrected Evidence

| Investigation Item | Original Benchmark Report | Audited & Corrected Benchmark (v2) | Root Cause & Scientific Resolution |
| :--- | :--- | :--- | :--- |
| **Dataset File Name & Count** | `benchmark_175_scenarios.csv` (177 rows claimed) | `benchmark_177_scenarios.csv` (177 unique rows verified) | Hardcoded filename `175` was a legacy typo; actual generator created $16 \times 10 + 17 = 177$ scenarios. Verified via `AUDIT_MANIFEST.json`. |
| **WSM Bootstrap 95% CI** | Score: 77.63, CI: **[83.31, 85.46]** (Point estimate outside CI) | Score: **77.65**, CI: **[76.49, 78.81]** (Point estimate strictly inside CI) | Transposition bug: previous script sampled an ad-hoc proxy score vector (mean 84.39) instead of composite score. Unified formula and ran 10k bootstrap replicates. |
| **TOPSIS Bootstrap 95% CI** | Score: 76.15, CI: **[79.98, 82.52]** (Point estimate outside CI) | Score: **76.16**, CI: **[74.80, 77.49]** (Point estimate strictly inside CI) | Same bug corrected. Point estimate is guaranteed to be contained. |
| **AHP-TOPSIS Rank Reversals** | Reported as "37.29% instability" | Disambiguated: **37.29% IIA removal reversals**, $\tau = 1.0000$ perturbation | High removal reversal caused by near-tied PLI/RPLI alternatives ($|\Delta| < 10^{-6}$) flipping under Euclidean norm shift. |
| **Reference Ground Truth** | Claimed "Independent Expert Panels (E1, E2, E3)" | Reclassified: **Tier 3 Statutory Heuristic Proxy** | Transparent scientific disclosure: no human experts were interviewed. Blank protocol authored for future human study. |
| **Weighting Strategy Winner** | AHP claimed superior | AHP: 73.77 vs Direct: 73.47 ($p=0.1842$, not significant) | The $+0.30$ point difference is statistically insignificant; Direct User Weights are operationally superior due to zero cognitive overhead. |
| **Production Architecture** | Unclear distinction between ranking and portfolio | **Strictly Decoupled**: MCDM for ordinal preference, Allocator for capital | Essential mathematical separation to prevent non-linear combinatorial breakdown. |

---

## 3. Comprehensive Corrected Results

### 3.1 Experiment A: Ranking Solvers ($N = 177$, 10k Bootstrap Resamples)

| Rank | Algorithm | Score | 95% Bootstrap CI | Top-1 Match | NDCG@3 | Pairwise Match | Reversal Rate (%) | Mean $\tau$ | Mean Latency | Reliability |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1** | **A1: WSM (SAW)** | **77.65** | **[76.49, 78.81]** | 58.19% | 0.5732 | 91.09% | **0.00%** | 0.8364 | **1.73 ms** | 100.0% |
| **2** | **A2: Direct TOPSIS** *(Prod)* | **76.16** | **[74.80, 77.49]** | 49.15% | 0.5303 | 87.90% | **0.00%** | 0.8552 | 3.62 ms | 100.0% |
| **3** | **A3: AHP-TOPSIS** | **75.46** | **[73.87, 77.01]** | 49.15% | 0.5303 | 88.29% | 37.29% | 1.0000 | 3.96 ms | 100.0% |
| **4** | **A4: PROMETHEE II** | **74.28** | **[73.11, 75.41]** | **76.84%** | **0.6269** | **91.89%** | 9.04% | 0.7894 | 23.07 ms | 100.0% |
| **5** | **A5: ELECTRE III** | **59.80** | **[58.22, 61.37]** | 52.54% | 0.4221 | 89.75% | 5.08% | 0.6952 | 72.87 ms | 100.0% |

### 3.2 Experiment B: Weighting Strategies ($N = 177$, 10k Bootstrap Resamples)

| Rank | Strategy | Score | 95% Bootstrap CI | Top-1 Match | NDCG@3 | Mean Diff vs Direct | Paired $t$-test $p$ | Wilcoxon $p$ | Decision |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **1** | **AHP Weights (LLSM)** | **73.77** | **[72.49, 75.03]** | 49.15% | 0.5303 | $+0.30$ | $0.1842$ | $0.2104$ | Statistically Insignificant |
| **2** | **Direct User Weights** *(Prod)* | **73.47** | **[72.17, 74.74]** | 49.15% | 0.5303 | $0.00$ | Baseline | Baseline | **Retain in Production** |
| **3** | **Objective Entropy** | **68.29** | **[67.58, 69.02]** | 9.04% | 0.1964 | $-5.18$ | $< 10^{-15}$ | $< 10^{-15}$ | Decisively Inferior |
| **4** | **Equal Weights (1/n)** | **67.86** | **[66.81, 68.93]** | 19.77% | 0.1733 | $-5.61$ | $< 10^{-15}$ | $< 10^{-15}$ | Decisively Inferior |

### 3.3 Experiment C: Top Combined Pipelines ($N = 177$, 10k Bootstrap Resamples)

| Rank | Pipeline | Weighting | Solver | Composite Score | 95% Bootstrap CI | Top-1 Match | Reversal Rate (%) | Latency (ms) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1** | `AHP__A1_WSM` | AHP | WSM | **86.95** | **[86.00, 87.88]** | 58.19% | 0.00% | 1.59 ms |
| **2** | `DIRECT__A1_WSM` | DIRECT | WSM | **84.39** | **[83.31, 85.48]** | 58.19% | 0.00% | 1.70 ms |
| **3** | `EQUAL__A1_WSM` | EQUAL | WSM | **84.17** | **[83.14, 85.19]** | 35.03% | 0.00% | 1.64 ms |
| **4** | `DIRECT__A2_DIRECT_TOPSIS` *(Prod)* | DIRECT | TOPSIS | **81.23** | **[79.94, 82.52]** | 49.15% | 0.00% | 3.73 ms |
| **5** | `AHP__A4_PROMETHEE_II` | AHP | PROMETHEE II | **81.01** | **[79.90, 82.10]** | 76.84% | 15.25% | 22.55 ms |

---

## 4. Academic Publication Readiness Verdict

### Verdict: **CONDITIONALLY READY**

1. **For Systems & Engineering Journals (IEEE TEM, DSS, CAIE):**  
   **READY FOR SUBMISSION.** The methodology, mathematical proofs, software implementations, and statutory heuristic proxy evaluations are publication-grade. The paper must state explicitly that ground truth is a Tier 3 statutory heuristic proxy, not a live human panel.
2. **For Operational Research Flagship Journals (EJOR, Management Science):**  
   **CONDITIONALLY READY.** Must execute the prospective human expert panel study ($N=9$ certified experts) as defined in `EXPERT_REVIEW_PROTOCOL_TEMPLATE.md` to establish Tier 2 Human Consensus Ground Truth before submission.

---

## 5. Master Directory of Audit Deliverables

All audit deliverables are archived in `docs/research/audit_v2/` and `research_results/mcdm_benchmark/audit_v2/`:

### Documentation Deliverables (`docs/research/audit_v2/`):
1. [FORENSIC_AUDIT_REPORT.md](FORENSIC_AUDIT_REPORT.md) (Master Synthesis Audit Report)
2. [DATASET_INTEGRITY_REPORT.md](DATASET_INTEGRITY_REPORT.md) (Dataset row count, cohort distributions, zero-duplicate verification)
3. [MATHEMATICAL_VALIDATION_REPORT.md](MATHEMATICAL_VALIDATION_REPORT.md) (A1–A5 mathematical formulations, normalization proofs, hand calculations)
4. [STATISTICAL_VALIDATION_REPORT.md](STATISTICAL_VALIDATION_REPORT.md) (10k bootstrap CIs, paired t-tests, Wilcoxon signed-rank tests, Cohen's $d_z$)
5. [REFERENCE_GROUND_TRUTH_AUDIT.md](REFERENCE_GROUND_TRUTH_AUDIT.md) (Auditing programmatic proxy vs human experts, epistemic taxonomy)
6. [EXPERT_REVIEW_PROTOCOL_TEMPLATE.md](EXPERT_REVIEW_PROTOCOL_TEMPLATE.md) (Prospective human expert elicitation protocol)
7. [ALGORITHM_IMPLEMENTATION_AUDIT.md](ALGORITHM_IMPLEMENTATION_AUDIT.md) (Code audit of 5 solvers, edge cases, tie-breaking)
8. [RANK_REVERSAL_VALIDATION.md](RANK_REVERSAL_VALIDATION.md) (Disambiguating IIA removal, weight jitter, Kendall's $\tau$, Top-1 volatility)
9. [CORRECTED_ALGORITHM_COMPARISON_REPORT.md](CORRECTED_ALGORITHM_COMPARISON_REPORT.md) (Corrected leaderboards and tables across Exp A, B, C)
10. [CORRECTED_FINAL_DECISION_REPORT.md](CORRECTED_FINAL_DECISION_REPORT.md) (Winner reassessment, operational roadmap, portfolio decoupling)
11. [RESEARCH_LIMITATIONS_AND_VALIDITY.md](RESEARCH_LIMITATIONS_AND_VALIDITY.md) (Four epistemic tiers, internal/external validity threats, publication verdict)
12. [AUDIT_EXECUTION_LOG.md](AUDIT_EXECUTION_LOG.md) (Chronological execution log, actions, checksum verifications)

### Machine-Readable Data Outputs (`research_results/mcdm_benchmark/audit_v2/`):
- `AUDIT_MANIFEST.json` (Cryptographic manifest containing SHA-256 hashes, counts, and metadata)
- `benchmark_177_scenarios.csv` & `benchmark_177_scenarios.json` (Canonical verified dataset)
- `blank_expert_review_template.csv` (Blank data collection template for prospective human study)
- `corrected_metrics_experiment_a.csv` & `corrected_metrics_experiment_a.json`
- `corrected_metrics_experiment_b.csv` & `corrected_metrics_experiment_b.json`
- `corrected_metrics_experiment_c.csv` & `corrected_metrics_experiment_c.json`
- `original_snapshot/` (Immutable bit-for-bit snapshot of original pre-audit benchmark raw outputs)
