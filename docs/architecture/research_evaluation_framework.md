# Dak Nivesh — MCDM Research Evaluation Framework

## 1. Overview & Research Motivation

The **Dak Nivesh Research Evaluation Framework** provides an automated, empirical benchmark infrastructure designed to systematically compare multi-criteria decision-making (MCDM) algorithms on real-world Indian postal and small savings schemes. 

While customer-facing interactions strictly mandate a single, unambiguous recommendation (`RecommendationSessionResult`), architectural decisions regarding which algorithm to deploy into production require rigorous, reproducible, empirical evidence.

The evaluation framework addresses critical research questions outlined in the **Master Blueprint (Section 13.2 / RQ 4.4)**:
1. **Model Convergence & Divergence**: Do linear additive weighting (`WEIGHTED_SCORING`) and non-linear Euclidean compromise programming (`TOPSIS`) recommend the same top investment schemes? Under what conditions do they diverge?
2. **Preference Weight Sensitivity**: How significantly does preference derivation via Analytic Hierarchy Process (AHP) change the ranking compared to direct baseline weights?
3. **Perturbation Invariance**: How stable are top recommendations and ordinal rankings when citizen preferences experience controlled perturbations ($\pm 5\%$, $\pm 10\%$)?
4. **Candidate-Pool Boundary Effects**: How do candidate set sizes and attribute distributions affect ranking stability?

---

## 2. Architecture & Component Structure

```
src/dak_nivesh/research/
├── comparison_models.py       # Pydantic models for single-scenario comparison (rank/score matrices, correlations)
├── comparison_engine.py       # ResearchComparisonEngine: executes 4 canonical configurations on identical pool
├── evaluation_models.py       # Pydantic models for batch evaluation, sensitivity results, aggregate metrics
├── scenario_catalog.py        # 12 curated realistic citizen scenarios across cohorts
├── sensitivity_analyzer.py    # Controlled weight perturbation (±5%, ±10%) with proportional rescaling
├── evaluation_engine.py       # ResearchEvaluationEngine: orchestrates batch runs, sensitivity, and evidence synthesis
└── __init__.py                # Clean research package exports

scripts/
├── run_mcdm_comparison.py     # Single-scenario 3-case CLI comparison
└── run_research_evaluation.py # 12-scenario full empirical benchmark CLI runner
```

---

## 3. The 12-Scenario Benchmark Catalog

The catalog (`SCENARIO_CATALOG` in `scenario_catalog.py`) defines 12 policy-compliant, realistic citizen scenarios representing diverse cohorts across India:

| Scenario ID | Name & Cohort | Profile / Demographics | Goal & Horizon | Core Preference Focus |
|---|---|---|---|---|
| `SCEN_01_YOUNG_ACCUMULATOR` | Young Professional Accumulator | Age 25, Resident Indian | Retirement, Long-Term, ₹1,50,000 | High Return (90), Safety (80) |
| `SCEN_02_GIRL_CHILD_EDUCATION` | Parent for Girl Child Education | Age 35, Girl Child Age 4 | Child Education, Long-Term, ₹50,000 | Return (100), Goal Alignment (90), Safety (80) |
| `SCEN_03_SENIOR_REGULAR_INCOME` | Senior Citizen Quarterly Income | Age 65, Senior Resident | Regular Income, Medium-Term, ₹5,00,000 | Payout Priority (100), Safety (90), Return (70) |
| `SCEN_04_EMERGENCY_LIQUIDITY` | Emergency Fund Saver | Age 28, Resident Indian | Emergency Fund, Immediate, ₹25,000 | Extreme Liquidity (100), High Safety (90) |
| `SCEN_05_TAX_BRACKET_OPTIMIZER` | High-Bracket Tax Optimizer | Age 42, Resident Indian | Tax Saving, Medium-Term, ₹1,50,000 | Tax Exemption (100), Return (85), Safety (80) |
| `SCEN_06_CAPITAL_PRESERVATION` | Risk-Averse Capital Preservation | Age 58, Near Retirement | Capital Preservation, Short-Term, ₹2,00,000 | Safety (100), Low Volatility / Capital Protection |
| `SCEN_07_HIGH_RETURN_GROWTH` | Aggressive Return Growth | Age 31, Resident Indian | Wealth Growth, Long-Term, ₹1,00,000 | Return Maximization (100), Safety (40) |
| `SCEN_08_BALANCED_INVESTOR` | Balanced Diversified Saver | Age 38, Resident Indian | Wealth Growth, Medium-Term, ₹75,000 | Equal Return, Safety, and Liquidity (70/70/70) |
| `SCEN_09_RECURRING_MICRO_SAVER` | Low-Income Recurring Micro-Saver | Age 24, Resident Indian | Regular Savings, Short-Term, ₹1,000/mo | Low Min Deposit (95), Ease of Access (90) |
| `SCEN_10_FIXED_TERM_PLANNER` | 5-Year Milestone Planner | Age 33, Resident Indian | Milestone/House Downpayment, 5 Yrs, ₹3,00,000 | Fixed Term Maturity (95), Capital Protection (85) |
| `SCEN_11_RURAL_LIFE_INSURANCE` | Rural Breadwinner Family Protection | Age 30, Rural Resident | Family Protection, Long-Term, ₹40,000 | Life Cover (100), Safety (90), Return (60) |
| `SCEN_12_UNSPECIFIED_PREFERENCES` | Citizen with Unspecified Preferences | Age 29, Resident Indian | Wealth Growth, Medium-Term, ₹60,000 | Unspecified (`None`); tests uniform baseline fallback |

---

## 4. Fair Comparison Guarantee & Upstream Isolation

A fundamental requirement for scientific validity in algorithmic benchmarking is **Candidate Set Identity**:

$$\mathcal{C}_{\text{WEIGHTED\_SCORING}} = \mathcal{C}_{\text{AHP\_WEIGHTED}} = \mathcal{C}_{\text{DIRECT\_TOPSIS}} = \mathcal{C}_{\text{AHP\_TOPSIS}}$$

1. **Strict Upstream Evaluation**: Statutory Eligibility and Context Suitability are computed **once** per scenario using the frozen, read-only `TemporalPolicyEngine`.
2. **Identical Criteria Matrix**: The evaluated candidate schemes and their raw criteria evaluations ($8$ dimensions in $[0, 100]$: Return, Safety, Liquidity, Tax Benefit, Min Deposit Accessibility, Horizon Match, Payout Match, Goal Alignment) are completely shared across all 4 algorithms.
3. **Verification Assertion**: `fair_comparison_verified` asserts that every applicable algorithm in the scenario received the exact same candidate set. If sets diverge, `fair_comparison_all_passed` flags `False`.

---

## 5. Statistical Safeguards for Small Candidate Pools

In public savings advisory, strict eligibility and suitability filtering can produce small candidate sets. Computing rank correlations on small candidate sets introduces severe statistical artifacts:

1. **$n \le 1$ Candidates**:
   When $n = 1$, rank variance is zero ($\sigma = 0$), making the standard Spearman correlation formula $\frac{0}{0}$ (mathematically undefined).
   - *Safeguard*: Returns `(None, "NOT_APPLICABLE (n<=1)")`.

2. **$n = 2$ Candidates**:
   With only two points, degrees of freedom $df = n - 2 = 0$. The correlation can only take extreme values: $+1.0000$ (complete agreement) or $-1.0000$ (complete reversal).
   - *Safeguard*: Returns `(rho, "LOW_POWER (n=2)")`, warning researchers not to over-interpret the correlation coefficient.

3. **$n \ge 3$ Candidates**:
   Degrees of freedom $df \ge 1$.
   - *Safeguard*: Returns `(rho, "VALID (n=X)")`.

---

## 6. Sensitivity Analysis via Controlled Perturbation

To measure recommendation robustness, `SensitivityAnalyzer` executes controlled multi-directional perturbations:

1. **Perturbation Factors**: $\delta \in \{-0.10, -0.05, +0.05, +0.10\}$.
2. **Proportional Rescaling**:
   When priority weights $w_j' = w_j \cdot (1 + \delta)$ exceed the Pydantic domain boundary of $100.0$, the entire weight vector is proportionally normalized:
   $$w_j'' = w_j' \cdot \frac{100.0}{\max_k(w_k')}$$
   This preserves relative priority ratios while strictly respecting model validation constraints.
3. **Stability Metrics**:
   - **Winner Stability Rate**: $\frac{\sum \mathbb{I}(w^*_{\text{perturbed}} = w^*_{\text{baseline}})}{N_{\text{tests}}}$
   - **Mean Absolute Rank Displacement**: $\frac{1}{M} \sum_{i=1}^M |r_{\text{perturbed}, i} - r_{\text{baseline}, i}|$
   - **Max Rank Displacement**: $\max_i |r_{\text{perturbed}, i} - r_{\text{baseline}, i}|$

---

## 7. Empirical Results Across 12 Scenarios

Execution of the full benchmark suite (`python scripts/run_research_evaluation.py`) yielded the following empirical findings:

### 7.1 Scenario Winners & Cross-Algorithm Consensus

| Scenario ID | Pool Size | WS Winner | AHP_WS Winner | DIR_TOP Winner | AHP_TOP Winner | Agreement Ratio |
|---|---|---|---|---|---|---|
| `SCEN_01_YOUNG_ACCUMULATOR` | 4 | `PO_PPF` | `PO_PPF` | `PO_PPF` | `PO_PPF` | 100.0% |
| `SCEN_02_GIRL_CHILD_EDUCATION` | 1 | `PO_SSA` | `PO_SSA` | `PO_SSA` | `PO_SSA` | 100.0% |
| `SCEN_03_SENIOR_REGULAR_INCOME` | 2 | `PO_SCSS` | `PO_SCSS` | `PO_SCSS` | `PO_MIS` | 75.0% |
| `SCEN_04_EMERGENCY_LIQUIDITY` | 2 | `PO_SB` | `PO_SB` | `PO_SB` | `PO_SB` | 100.0% |
| `SCEN_05_TAX_BRACKET_OPTIMIZER` | 8 | `PO_PPF` | `PO_PPF` | `PO_PPF` | `PO_PPF` | 100.0% |
| `SCEN_06_CAPITAL_PRESERVATION` | 8 | `PO_TD_3YR` | `PO_TD_3YR` | `PO_TD_1YR` | `PO_TD_1YR` | 50.0% |
| `SCEN_07_HIGH_RETURN_GROWTH` | 9 | `PO_TD_5YR` | `PO_NSC` | `PO_TD_5YR` | `PO_TD_5YR` | 75.0% |
| `SCEN_08_BALANCED_INVESTOR` | 8 | `PO_TD_3YR` | `PO_TD_5YR` | `PO_TD_1YR` | `PO_TD_3YR` | 50.0% |
| `SCEN_09_RECURRING_MICRO_SAVER` | 8 | `PO_TD_5YR` | `PO_RD` | `PO_TD_5YR` | `PO_RD` | 50.0% |
| `SCEN_10_FIXED_TERM_PLANNER` | 8 | `PO_NSC` | `PO_NSC` | `PO_NSC` | `PO_NSC` | 100.0% |
| `SCEN_11_RURAL_LIFE_INSURANCE` | 7 | `PLI_SANTOSH`| `PLI_SANTOSH`| `PLI_SANTOSH`| `PLI_SANTOSH`| 100.0% |
| `SCEN_12_UNSPECIFIED_PREF` | 8 | `PO_TD_5YR` | N/A (Missing) | `PO_TD_5YR` | N/A (Missing) | 100.0% |

### 7.2 Key Algorithmic Insights

1. **Universal Consensus Scenarios (100% Agreement)**:
   In high-specificity scenarios (`PO_PPF` for tax planning, `PO_SSA` for girl child education, `PO_SB` for instant emergency liquidity, `PLI_SANTOSH` for rural life protection, and `PO_NSC` for fixed 5-year terms), **all 4 algorithms unanimously selected the exact same winner**. This demonstrates that strong policy alignment dominates algorithmic variance.

2. **Linear vs. Euclidean Divergence (SCEN_06 Capital Preservation)**:
   - `WEIGHTED_SCORING` and `AHP_WEIGHTED` selected `PO_TD_3YR`.
   - `DIRECT_TOPSIS` and `AHP_TOPSIS` selected `PO_TD_1YR`.
   - *Rationale*: TOPSIS calculates Euclidean distance to the positive ideal and negative ideal. For short-term capital preservation, the 1-Year Time Deposit's superior liquidity and minimal lock-in distance outweighed the marginal interest rate advantage of the 3-Year Time Deposit in Euclidean space.

3. **Additive vs. Preference-Weighted Prioritization (SCEN_09 Recurring Micro-Saver)**:
   - Direct weights selected `PO_TD_5YR` (driven by high interest score).
   - AHP-weighted models (`AHP_WEIGHTED` and `AHP_TOPSIS`) selected `PO_RD` (National Savings Recurring Deposit).
   - *Rationale*: The pairwise comparison explicitly weighted Low Minimum Deposit and Low Penalty over pure yield, properly capturing the micro-saver's operational reality.

4. **Aggregate Performance Metrics**:
   - **Weighted Scoring (Baseline Linear)**: 100.0% consensus agreement; 100.0% winner stability under perturbation; 0.013 mean rank displacement.
   - **AHP + Weighted Scoring**: 72.7% consensus agreement; 100.0% winner stability; 0.000 mean rank displacement under perturbation.
   - **Direct TOPSIS**: 83.3% consensus agreement; 100.0% winner stability; 0.036 mean rank displacement.
   - **AHP + TOPSIS**: 72.7% consensus agreement; 100.0% winner stability; 0.000 mean rank displacement.

---

## 8. Absence of Ground Truth & Selection Evidence

A critical scientific premise enforced by this framework:

> **Ground Truth Notice**: In public policy financial advisory, there is **no external, objective ground truth** proving that one algorithmic recommendation is definitively "correct". A recommendation represents a multi-dimensional utility compromise.

### Criteria for Production Selection:

1. **Cognitive Elicitation Burden**:
   - `WEIGHTED_SCORING`: Zero elicitation burden; operates seamlessly on direct sliders or default uniform weights.
   - `AHP`: Requires $\frac{n(n-1)}{2}$ pairwise comparisons and enforces a strict Consistency Ratio ($CR \le 0.10$). If judgments are missing or inconsistent, AHP cannot produce recommendations without falling back.
2. **Explainability & Citizen Trust**:
   - Simple Additive Weighting ($S_i = \sum w_j x_{ij}$) is intuitive, linear, and easily explained to citizens and grievance auditors.
   - TOPSIS involves Euclidean norms, vector normalization, and dual-distance ratios that are mathematically rigorous but opaque to non-technical citizens.
3. **Current Architectural Recommendation**:
   Maintain `WEIGHTED_SCORING` with `BASELINE_WEIGHTED` as the production default, while supporting `AHP_WEIGHTED` and `AHP_TOPSIS` as advanced opt-in research pathways when citizens complete structured pairwise preference elicitation.
