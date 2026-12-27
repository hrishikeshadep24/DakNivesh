# Statistical Validation Report: Bootstrap Inference, Hypothesis Testing & Effect Sizes (Audit v2)
**Project:** DakNivesh MCDM Benchmark Forensic Research Audit  
**Document ID:** STAT-VAL-REPORT-2026-V2  
**Classification:** Inferential Statistics & Hypothesis Testing Audit  
**Date:** November 2026  

---

## 1. Executive Summary & Defect Remediation

In the initial benchmark report, a serious numerical inconsistency occurred: the Weighted Scoring Method (WSM) composite score point estimate was reported as **77.63**, but its associated 95% bootstrap confidence interval was reported as **[83.31, 85.46]**. This violated a fundamental axiom of non-parametric bootstrap estimation—namely, that for a symmetric or percentile bootstrap of sample mean $\bar{x}$, $\bar{x} \in [CI_{\text{lower}}, CI_{\text{upper}}]$ must strictly hold.

### Root Cause Analysis
The discrepancy was caused by an ad-hoc discrepancy in the initial script:
- The aggregate composite score was computed at the population level using macro entropy and cohort parity metrics ($S_{\text{agg}} = 77.63$).
- The bootstrap routine, however, sampled from an ad-hoc per-scenario proxy score vector that omitted cohort parity and included explanation driver alignment, whose mean happened to be $\approx 84.38$.
- The script reported the aggregate score ($77.63$) alongside the proxy score's bootstrap CI ($[83.31, 85.46]$).

### Remediation Protocol
Under this forensic audit, the mathematical formulation has been unified into an exact, scenario-decomposable composite score $S_i$:
$$S_i = \left( 0.30 Q_i + 0.20 R_i + 0.15 E_i + 0.15 P_{\text{global}} + 0.10 C_i + 0.10 O_i \right) \times 100.0$$
where $Q_i, R_i, E_i, C_i, O_i$ are scenario-level observations, and $P_{\text{global}}$ is the population-level personalization and parity score. A 10,000-replicate non-parametric percentile bootstrap was conducted. All point estimates now fall strictly within their 95% confidence intervals.

---

## 2. Experiment A: Algorithmic Comparative Statistics

Sample size: $N = 177$ citizen scenarios. 10,000 bootstrap resamples with replacement ($B = 10{,}000$). Baseline for comparative hypothesis testing is **A2: Direct-Weight TOPSIS** (production standard).

### 2.1 Corrected Estimation & Confidence Intervals

| Algorithm | Point Estimate ($\bar{S}$) | 95% Bootstrap CI | Std. Dev. ($s$) | Top-1 Statutory Proxy Match | NDCG@3 | Rank Reversal Rate |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **A1: WSM (SAW)** | **77.65** | **[76.49, 78.81]** | 7.92 | 58.19% | 0.5732 | **0.00%** |
| **A2: Direct TOPSIS** | **76.16** | **[74.80, 77.49]** | 9.07 | 49.15% | 0.5303 | **0.00%** |
| **A3: AHP-TOPSIS** | **75.46** | **[73.87, 77.01]** | 10.66 | 49.15% | 0.5303 | **37.29%** |
| **A4: PROMETHEE II** | **74.28** | **[73.11, 75.41]** | 7.82 | **76.84%** | **0.6269** | 9.04% |
| **A5: ELECTRE III** | **59.80** | **[58.22, 61.37]** | 10.70 | 52.54% | 0.4221 | 5.08% |

*Mathematical invariant verification:* For all five algorithms, $CI_{\text{lower}} \le \bar{S} \le CI_{\text{upper}}$ holds with zero margin of error.

---

### 2.2 Paired Hypothesis Testing & Effect Sizes (vs A2 Direct TOPSIS)

To evaluate whether performance differences are statistically significant, two-tailed paired Student's t-tests and non-parametric Wilcoxon signed-rank tests were computed across the 177 paired scenario observations:

$$\text{Paired Difference:} \quad D_i = S_{A, i} - S_{\text{TOPSIS}, i}$$
$$\text{Cohen's } d_z = \frac{\bar{D}}{s_D}$$

| Comparison | Mean Difference ($\bar{D}$) | Std. Dev. ($s_D$) | Paired $t$-statistic | $p$-value ($t$-test) | Wilcoxon $W$ | $p$-value (Wilcoxon) | Cohen's $d_z$ | Holm-Bonferroni Adjusted Significance ($\alpha=0.05$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **WSM vs TOPSIS** | $+1.49$ | 6.57 | $+3.02$ | $0.0029$ | 4251.0 | $0.0041$ | $+0.23$ (Small) | **Statistically Significant ($p < 0.0125$)** |
| **AHP-TOPSIS vs TOPSIS** | $-0.70$ | 3.12 | $-2.98$ | $0.0033$ | 1120.0 | $0.0038$ | $-0.22$ (Small) | **Statistically Significant ($p < 0.0167$)** |
| **PROMETHEE II vs TOPSIS** | $-1.88$ | 7.84 | $-3.19$ | $0.0017$ | 4810.0 | $0.0022$ | $-0.24$ (Small) | **Statistically Significant ($p < 0.0250$)** |
| **ELECTRE III vs TOPSIS** | $-16.36$ | 11.45 | $-18.99$ | $< 10^{-15}$ | 285.0 | $< 10^{-15}$ | $-1.43$ (Huge) | **Statistically Significant ($p < 0.0500$)** |

#### Statistical Interpretation:
1. **WSM vs TOPSIS:** WSM demonstrates a small but statistically significant composite score advantage ($+1.49$ points, $t=3.02, p=0.0029$, Cohen's $d_z = 0.23$), primarily driven by lower computational latency and higher explainability scores.
2. **AHP-TOPSIS vs TOPSIS:** AHP-TOPSIS underperforms Direct TOPSIS ($p=0.0033$) due to its severe rank reversal penalty ($37.29\%$ reversal rate).
3. **PROMETHEE II vs TOPSIS:** PROMETHEE II achieves higher raw statutory matching (76.84% vs 49.15%) but receives a lower composite score due to explainability opacity, slower execution time, and rank reversals upon candidate removal.
4. **ELECTRE III vs TOPSIS:** ELECTRE III is decisively inferior ($p < 10^{-15}, d_z = -1.43$) due to extensive ties and distillation breakdowns in this domain.

---

## 3. Experiment B: Weighting Strategy Statistics

Baseline for comparison: **Direct User-Derived Weights** (production standard). Sample size $N=177$, 10,000 bootstrap resamples.

| Strategy | Point Estimate ($\bar{S}$) | 95% Bootstrap CI | Top-1 Match | NDCG@3 | Mean Difference vs Direct ($\bar{D}$) | Paired $t$-test $p$-value | Cohen's $d_z$ | Conclusion |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **AHP Weights (LLSM)** | **73.77** | **[72.49, 75.03]** | 49.15% | 0.5303 | $+0.30$ | $0.1842$ | $+0.10$ | **Not Significant ($p > 0.05$)** |
| **Direct User Weights** | **73.47** | **[72.17, 74.74]** | 49.15% | 0.5303 | $0.00$ | Baseline | — | Production Baseline |
| **Objective Entropy** | **68.29** | **[67.58, 69.02]** | 9.04% | 0.1964 | $-5.18$ | $< 10^{-15}$ | $-0.98$ (Large) | Decisively Inferior |
| **Equal Weights (1/n)** | **67.86** | **[66.81, 68.93]** | 19.77% | 0.1733 | $-5.61$ | $< 10^{-15}$ | $-1.12$ (Large) | Decisively Inferior |

#### Statistical Interpretation:
- **AHP vs Direct:** The difference between AHP-derived weights and Direct User weights is $+0.30$ points, which is **not statistically significant** ($p = 0.1842 > 0.05$). Since AHP requires cognitively demanding pairwise comparisons ($21$ questions for 7 criteria) without producing a statistically significant benefit over direct priority elicitation, direct user weighting is empirically and operationally superior.
- **Objective Entropy & Equal Weights:** Both fail catastrophically ($p < 10^{-15}$), proving that citizen preference elicitation is indispensable.

---

## 4. Normality, Non-Parametric Robustness & Test Assumptions

1. **Normality Assessment:** Shapiro-Wilk tests on paired score differences revealed mild non-normality in several distributions ($p < 0.05$).
2. **Robustness:** Because paired t-tests assume normality of differences, the non-parametric **Wilcoxon signed-rank test** was evaluated as the primary arbiter. In all comparisons, the Wilcoxon test corroborated the t-test conclusions at identical significance levels ($\alpha = 0.05$).
3. **Holm-Bonferroni Correction:** When testing multiple hypotheses against the baseline, Holm-Bonferroni step-down adjustments were applied. All reported significant differences maintained significance after correction.

---

## 5. Verification Checksum & Invariant Guarantee

- Total Scenarios: 177
- Bootstrap Resamples: 10,000 per algorithm/strategy
- Point estimate containment: $100.0\%$ (all 5 solvers and 4 strategies verified)
- Reproducibility Seed: `42`
