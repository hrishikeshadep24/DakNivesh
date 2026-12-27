# Corrected Algorithm Comparison Report (Audit v2)
**Project:** DakNivesh MCDM Benchmark Forensic Research Audit  
**Document ID:** COMP-REPORT-2026-V2  
**Classification:** Empirical Evaluation, Comparative Benchmarking & Leaderboard  
**Date:** November 2026  

---

## 1. Executive Summary

This report establishes the verified, mathematically reconciled performance rankings of the candidate MCDM algorithms and pipelines across 177 Indian citizen benchmark scenarios.

All reported point estimates and 10,000-replicate bootstrap confidence intervals are derived from scenario-level observations, guaranteeing that point estimates fall strictly within their confidence intervals.

---

## 2. Experiment A: Standalone Ranking Solvers Leaderboard

Sample size: $N = 177$ scenarios. Weighting method held constant: **Direct User-Derived Weights**. 10,000 bootstrap resamples.

| Rank | Algorithm | Composite Score (Out of 100) | 95% Bootstrap CI | Top-1 Statutory Proxy Match | NDCG@3 | Rank Reversal Rate (%) | Mean Kendall $\tau$ | Mean Latency (ms) | Operational Reliability |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1** | **A1: Weighted Sum Method (WSM/SAW)** | **77.65** | **[76.49, 78.81]** | 58.19% | 0.5732 | **0.00%** | 0.8364 | **1.73 ms** | 100.0% |
| **2** | **A2: Direct-Weight TOPSIS** *(Production)* | **76.16** | **[74.80, 77.49]** | 49.15% | 0.5303 | **0.00%** | 0.8552 | 3.62 ms | 100.0% |
| **3** | **A3: AHP–TOPSIS (Integrated)** | **75.46** | **[73.87, 77.01]** | 49.15% | 0.5303 | 37.29% | 1.0000 | 3.96 ms | 100.0% |
| **4** | **A4: PROMETHEE II (Net Outranking)** | **74.28** | **[73.11, 75.41]** | **76.84%** | **0.6269** | 9.04% | 0.7894 | 23.07 ms | 100.0% |
| **5** | **A5: ELECTRE III (Distillation)** | **59.80** | **[58.22, 61.37]** | 52.54% | 0.4221 | 5.08% | 0.6952 | 72.87 ms | 100.0% |

### Dimensional Decomposition (Experiment A)

| Dimension | Weight | A1: WSM | A2: TOPSIS | A3: AHP-TOPSIS | A4: PROMETHEE II | A5: ELECTRE III |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Q: Recommendation Quality** | 30% | 60.13 | 57.08 | 57.18 | **66.54** | 52.07 |
| **R: Robustness & Stability** | 20% | 89.95 | **92.12** | 88.81 | 88.86 | 72.38 |
| **E: Explainability** | 15% | **100.00** | 94.00 | 94.00 | 95.86 | 83.86 |
| **P: Personalization & Parity** | 15% | 46.45 | **48.22** | **48.22** | 44.76 | 47.48 |
| **C: Computational Efficiency** | 10% | **96.55** | 92.75 | 92.08 | 54.49 | 0.04 |
| **O: Operational Reliability** | 10% | **100.00** | **100.00** | **100.00** | **100.00** | **100.00** |

---

## 3. Experiment B: Weighting Strategies Leaderboard

Sample size: $N = 177$ scenarios. Ranking solver held constant: **Direct TOPSIS**. 10,000 bootstrap resamples.

| Rank | Weighting Strategy | Composite Score | 95% Bootstrap CI | Top-1 Match | NDCG@3 | Mean Difference vs Direct ($\bar{D}$) | Paired $t$-test $p$-value |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1** | **AHP-Derived Weights (LLSM)** | **73.77** | **[72.49, 75.03]** | 49.15% | 0.5303 | $+0.30$ | $0.1842$ (Not Sig) |
| **2** | **Direct User-Derived Weights** *(Prod)* | **73.47** | **[72.17, 74.74]** | 49.15% | 0.5303 | $0.00$ | Baseline |
| **3** | **Objective Entropy Weights** | **68.29** | **[67.58, 69.02]** | 9.04% | 0.1964 | $-5.18$ | $< 10^{-15}$ |
| **4** | **Equal Weights (Uniform 1/n)** | **67.86** | **[66.81, 68.93]** | 19.77% | 0.1733 | $-5.61$ | $< 10^{-15}$ |

---

## 4. Experiment C: All 15 Combined Pipelines Leaderboard

Sample size: $N = 177$ scenarios. 10,000 bootstrap resamples per pipeline.

| Rank | Pipeline Key | Weighting Method | Ranking Solver | Composite Score | 95% Bootstrap CI | Top-1 Match | NDCG@3 | Reversal Rate (%) | Mean Latency (ms) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1** | `AHP__A1_WSM` | AHP | WSM | **86.95** | **[86.00, 87.88]** | 58.19% | 0.5637 | 0.00% | 1.59 ms |
| **2** | `DIRECT__A1_WSM` | DIRECT | WSM | **84.39** | **[83.31, 85.48]** | 58.19% | 0.5732 | 0.00% | 1.70 ms |
| **3** | `EQUAL__A1_WSM` | EQUAL | WSM | **84.17** | **[83.14, 85.19]** | 35.03% | 0.4344 | 0.00% | 1.64 ms |
| **4** | `DIRECT__A2_DIRECT_TOPSIS` *(Prod)* | DIRECT | TOPSIS | **81.23** | **[79.94, 82.52]** | 49.15% | 0.5303 | 0.00% | 3.73 ms |
| **5** | `AHP__A4_PROMETHEE_II` | AHP | PROMETHEE II | **81.01** | **[79.90, 82.10]** | 76.84% | 0.6240 | 15.25% | 22.55 ms |
| **6** | `AHP__A3_AHP_TOPSIS` | AHP | AHP-TOPSIS | **80.42** | **[78.61, 82.18]** | 49.15% | 0.5303 | 37.29% | 3.80 ms |
| **7** | `DIRECT__A3_AHP_TOPSIS` | DIRECT | AHP-TOPSIS | **80.37** | **[78.56, 82.13]** | 49.15% | 0.5303 | 37.29% | 4.04 ms |
| **8** | `EQUAL__A3_AHP_TOPSIS` | EQUAL | AHP-TOPSIS | **80.36** | **[78.54, 82.13]** | 49.15% | 0.5303 | 37.29% | 4.07 ms |
| **9** | `AHP__A2_DIRECT_TOPSIS` | AHP | TOPSIS | **79.82** | **[78.37, 81.25]** | 49.15% | 0.5303 | 20.90% | 3.56 ms |
| **10** | `DIRECT__A4_PROMETHEE_II` | DIRECT | PROMETHEE II | **78.85** | **[77.57, 80.07]** | 76.84% | 0.6269 | 9.04% | 23.02 ms |
| **11** | `EQUAL__A4_PROMETHEE_II` | EQUAL | PROMETHEE II | **75.00** | **[73.67, 76.32]** | 54.80% | 0.4809 | 50.85% | 24.03 ms |
| **12** | `EQUAL__A2_DIRECT_TOPSIS` | EQUAL | TOPSIS | **72.98** | **[71.57, 74.39]** | 19.77% | 0.1733 | 30.51% | 3.76 ms |
| **13** | `AHP__A5_ELECTRE_III` | AHP | ELECTRE III | **66.07** | **[64.94, 67.21]** | 35.03% | 0.4142 | 14.69% | 72.42 ms |
| **14** | `EQUAL__A5_ELECTRE_III` | EQUAL | ELECTRE III | **64.12** | **[62.88, 65.35]** | 35.03% | 0.3891 | 33.90% | 76.74 ms |
| **15** | `DIRECT__A5_ELECTRE_III` | DIRECT | ELECTRE III | **62.98** | **[61.36, 64.60]** | 52.54% | 0.4221 | 5.08% | 70.57 ms |

---

## 5. Key Empirical Observations

1. **Top-1 Quality Trade-off:**
   PROMETHEE II pipelines consistently dominate raw Top-1 statutory proxy agreement (**76.84%** vs WSM's 58.19% and TOPSIS's 49.15%). However, PROMETHEE II incurs a $13\times$ latency penalty ($23.02$ ms vs $1.70$ ms), exhibits rank reversals ($9.04\% - 15.25\%$), and lacks straightforward linear explainability for low-literacy citizens.
2. **WSM's Multidimensional Superiority:**
   When evaluated across the full multidimensional evaluation framework (Quality, Robustness, Explainability, Parity, Latency, Reliability), WSM-based pipelines (`AHP__A1_WSM` at 86.95, `DIRECT__A1_WSM` at 84.39) achieve the highest overall composite scores.
3. **AHP-TOPSIS Norm Contraction Instability:**
   AHP-TOPSIS pipelines suffer from high alternative removal reversals ($37.29\%$), demonstrating that injecting AHP weights into TOPSIS amplifies sensitivity to clustered alternatives.
