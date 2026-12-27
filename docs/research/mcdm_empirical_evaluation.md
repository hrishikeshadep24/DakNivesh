# Empirical Evaluation of Multi-Criteria Decision-Making (MCDM) Configurations for Public Savings Advisory

## Abstract

This report presents a publication-grade empirical evaluation of four canonical Multi-Criteria Decision-Making (MCDM) recommendation configurations within **Dak Nivesh**, an intelligent decision-support system for India Post savings schemes and small investment instruments. Using an audited benchmark catalog of 18 realistic citizen scenarios across diverse demographics, financial goals, and candidate pool sizes ($n \in [1, 9]$), we systematically compare:
1. **Weighted Scoring (Baseline Linear / SAW)**
2. **AHP + Weighted Scoring (Analytic Hierarchy Process)**
3. **Direct TOPSIS (Vector Ideal Compromise)**
4. **AHP + TOPSIS (Integrated MCDM Pipeline)**

Our evaluation protocol strictly separates upstream statutory eligibility and suitability filtering from downstream preference ranking, guaranteeing **identical candidate sets and criteria matrices across all algorithms per scenario**. Furthermore, controlled simplex weight perturbations ($\pm 5\%, \pm 10\%$) evaluate recommendation stability, and statistical safeguards isolate small-sample artifacts ($n < 3$).

---

## 1. Experimental Design & Methodology

### 1.1 Evaluated MCDM Configurations

| Configuration Key | Weight Derivation Method | Candidate Ranking Method | Theoretical Foundation | Input Elicitation Burden |
|---|---|---|---|---|
| `WEIGHTED_SCORING` | Direct Normalized Linear Weights | Simple Additive Weighting (SAW): $S_i = \sum w_j x_{ij}$ | Multi-Attribute Utility Theory (MAUT) | Low (Direct sliders or uniform defaults) |
| `AHP_WEIGHTED` | Analytic Hierarchy Process (AHP) Pairwise Vector | Simple Additive Weighting (SAW): $S_i = \sum w_j^{\text{AHP}} x_{ij}$ | Saaty's Eigenvector Method ($CR \le 0.10$) | High ($\frac{p(p-1)}{2}$ pairwise comparisons) |
| `DIRECT_TOPSIS` | Direct Normalized Linear Weights | TOPSIS Vector Normalization & Euclidean Ideal Distance | Compromise Programming ($C_i = \frac{D_i^-}{D_i^+ + D_i^-}$) | Low (Direct sliders or uniform defaults) |
| `AHP_TOPSIS` | Analytic Hierarchy Process (AHP) Pairwise Vector | TOPSIS Vector Normalization & Euclidean Ideal Distance | Full Integrated Multi-Criteria Pipeline | High (Pairwise matrix + Euclidean distance) |

### 1.2 Upstream Candidate Fairness Guarantee

Algorithmic divergence in comparative literature often suffers from "candidate contamination" where different algorithms receive different subsets of alternatives. Dak Nivesh enforces **Candidate Set Equivalence**:

$$\mathcal{C}_{\text{WS}} \equiv \mathcal{C}_{\text{AHP\_WS}} \equiv \mathcal{C}_{\text{DIR\_TOP}} \equiv \mathcal{C}_{\text{AHP\_TOP}}$$

1. **Statutory Hard Gate**: The frozen, read-only `TemporalPolicyEngine` evaluates citizen age, residency, occupation, and statutory parameters against verified policy records.
2. **Suitability Partition**: Feasible schemes are partitioned into *Suitable Candidates* and *Unsuitable Alternatives*.
3. **Shared Criteria Matrix**: Exactly $8$ normalized criteria dimensions in $[0, 100]$ (Return, Safety, Liquidity, Tax Benefit, Min Deposit Accessibility, Duration Match, Payout Match, Goal Alignment) are computed once and supplied identically to all four algorithms.

### 1.3 Statistical Safeguards for Small Candidate Pools

Small candidate pools arise naturally in targeted statutory schemes (e.g. Sukanya Samriddhi for girl children, SCSS for seniors). Applying standard inferential statistics to small sample sizes produces severe distortions:
- **$n = 1$ Alternative**: Spearman correlation $\rho$ is mathematically undefined ($\frac{0}{0}$). Reported as `NOT_APPLICABLE (n=1)`. Agreement is trivially $100\%$ and does not constitute evidence of methodological convergence.
- **$n = 2$ Alternatives**: Degrees of freedom $df = n - 2 = 0$. Correlation can only yield $\pm 1.0000$. Explicitly labeled `LOW_POWER (n=2)` and excluded from aggregate correlation averages.
- **$n \ge 3$ Alternatives**: Valid rank correlation ($df \ge 1$).

### 1.4 Simplex Preference Perturbation

To test robustness against cognitive uncertainty, preference weights are perturbed directly on the unit simplex:

$$w_k' = \text{clamp}(w_k \cdot (1 + \delta), 0.0, 1.0)$$

$$w_j' = (1.0 - w_k') \cdot \frac{w_j}{\sum_{i \neq k} w_i}, \quad \forall j \neq k$$

where $\delta \in \{-0.10, -0.05, +0.05, +0.10\}$. This preserves $\sum w_i' = 1.0$, $w_i' \ge 0.0$, and leaves the relative ratios among non-perturbed criteria strictly invariant.

---

## 2. Benchmark Scenario Catalog (18 Scenarios)

The catalog spans 18 curated, policy-compliant citizen scenarios across diverse cohorts:

| Scenario ID | Cohort | Age & Demographics | Goal & Horizon | Amount | Pool Size ($n$) |
|---|---|---|---|---|---|
| `SCEN_01_YOUNG_ACCUMULATOR` | Young Accumulator | Age 25, Resident | Retirement, Long-Term | ₹1,50,000 | 4 |
| `SCEN_02_GIRL_CHILD_EDUCATION` | Child Education | Age 35, Girl Child Age 4 | Education, Long-Term | ₹50,000 | 1 |
| `SCEN_03_SENIOR_REGULAR_INCOME` | Senior Income | Age 65, Senior Resident | Regular Income, Medium-Term | ₹5,00,000 | 2 |
| `SCEN_04_EMERGENCY_LIQUIDITY` | Emergency Fund | Age 28, Resident | Emergency, Immediate | ₹25,000 | 2 |
| `SCEN_05_TAX_BRACKET_OPTIMIZER` | Tax Optimization | Age 42, 30% Slab | Tax Saving, Medium-Term | ₹1,50,000 | 8 |
| `SCEN_06_CAPITAL_PRESERVATION` | High Safety | Age 52, Conservative | Capital Preservation, Medium | ₹2,00,000 | 8 |
| `SCEN_07_HIGH_RETURN_GROWTH` | High Growth | Age 31, Resident | Wealth Growth, Long-Term | ₹1,00,000 | 9 |
| `SCEN_08_BALANCED_INVESTOR` | Balanced Diversified | Age 38, Resident | Wealth Growth, Medium-Term | ₹75,000 | 8 |
| `SCEN_09_RECURRING_MICRO_SAVER` | Micro-Saver | Age 24, Low Income | Regular Savings, Short-Term | ₹1,000/mo | 8 |
| `SCEN_10_FIXED_TERM_PLANNER` | Milestone Planner | Age 33, Resident | Milestone Downpayment, 5 Yrs | ₹3,00,000 | 8 |
| `SCEN_11_RURAL_LIFE_INSURANCE` | Rural Breadwinner | Age 30, Rural Resident | Family Protection, Long-Term | ₹40,000 | 7 |
| `SCEN_12_UNSPECIFIED_PREFERENCES`| Unspecified Baseline | Age 29, Resident | Wealth Growth, Medium-Term | ₹60,000 | 8 |
| `SCEN_13_FEMALE_MSSC_SAVER` | Female Empowerment | Age 28, Female Resident | Wealth Growth, Short-Term (2 Yrs) | ₹1,50,000 | 6 |
| `SCEN_14_CONFLICTING_YIELD_LIQ` | Conflicting Priorities| Age 35, Resident | Wealth Growth, Short-Term | ₹1,00,000 | 4 |
| `SCEN_15_DEFENSE_VETERAN_INCOME`| Defense Retiree | Age 52, Defense Vet 50+ | Regular Income, Medium-Term | ₹10,00,000 | 1 |
| `SCEN_16_INDIFFERENT_UNIFORM` | Indifferent Saver | Age 40, Resident | Wealth Growth, Medium-Term | ₹80,000 | 8 |
| `SCEN_17_SOVEREIGN_SAFETY_ABS` | Extreme Safety | Age 62, Senior Resident | Capital Preservation, Medium | ₹4,00,000 | 9 |
| `SCEN_18_GOV_EMPLOYEE_PROT` | Government Employee | Age 32, Gov Employee | Retirement, Long-Term | ₹1,20,000 | 4 |

**Candidate Pool Distribution**: $n=1$ (2 scenarios), $n=2$ (2 scenarios), $n=3..5$ (3 scenarios), $n \ge 6$ (11 scenarios).

---

## 3. Empirical Results & Publication Tables

### TABLE 1: Algorithm Methodological Characteristics

| Algorithm Key | Weight Method | Ranking Method | Input Burden | Computational Complexity | Interpretability | Requires AHP? |
|---|---|---|---|---|---|---|
| `WEIGHTED_SCORING` | Direct Normalized | Simple Additive Weighting | Low | $\mathcal{O}(m \cdot n)$ | High (Direct linear sum) | No |
| `AHP_WEIGHTED` | Pairwise Reciprocal | Simple Additive Weighting | High | $\mathcal{O}(m \cdot n + p^2)$ | Medium (Eigenvector derivation) | Yes |
| `DIRECT_TOPSIS` | Direct Normalized | Vector Compromise Programming | Low | $\mathcal{O}(m \cdot n)$ | Medium (Distance to ideal) | No |
| `AHP_TOPSIS` | Pairwise Reciprocal | Vector Compromise Programming | High | $\mathcal{O}(m \cdot n + p^2)$ | Low (Dual non-linear transforms) | Yes |

---

### TABLE 2: Scenario-Level Algorithm Winners & Candidate Pool Sizes

| Scenario ID | Pool Size ($n$) | Weighted Scoring | AHP + Weighted | Direct TOPSIS | AHP + TOPSIS | Consensus Winner | Winner Agreement |
|---|---|---|---|---|---|---|---|
| `SCEN_01` | 4 | `PO_PPF` | `PO_PPF` | `PO_PPF` | `PO_PPF` | `PO_PPF` | **100.0%** |
| `SCEN_02` | 1 | `PO_SSA` | `PO_SSA` | `PO_SSA` | `PO_SSA` | `PO_SSA` | **100.0%** |
| `SCEN_03` | 2 | `PO_SCSS` | `PO_SCSS` | `PO_SCSS` | `PO_MIS` | `PO_SCSS` | 75.0% |
| `SCEN_04` | 2 | `PO_SB` | `PO_SB` | `PO_SB` | `PO_SB` | `PO_SB` | **100.0%** |
| `SCEN_05` | 8 | `PO_PPF` | `PO_PPF` | `PO_PPF` | `PO_PPF` | `PO_PPF` | **100.0%** |
| `SCEN_06` | 8 | `PO_TD_3YR` | `PO_TD_3YR` | `PO_TD_1YR` | `PO_TD_1YR` | `PO_TD_3YR` | 50.0% |
| `SCEN_07` | 9 | `PO_TD_5YR` | `PO_NSC` | `PO_TD_5YR` | `PO_TD_5YR` | `PO_TD_5YR` | 75.0% |
| `SCEN_08` | 8 | `PO_TD_3YR` | `PO_TD_5YR` | `PO_TD_1YR` | `PO_TD_3YR` | `PO_TD_3YR` | 50.0% |
| `SCEN_09` | 8 | `PO_TD_5YR` | `PO_RD` | `PO_TD_5YR` | `PO_RD` | `PO_TD_5YR` | 50.0% |
| `SCEN_10` | 8 | `PO_NSC` | `PO_NSC` | `PO_NSC` | `PO_NSC` | `PO_NSC` | **100.0%** |
| `SCEN_11` | 7 | `PLI_SANTOSH` | `PLI_SANTOSH` | `PLI_SANTOSH` | `PLI_SANTOSH` | `PLI_SANTOSH` | **100.0%** |
| `SCEN_12` | 8 | `PO_TD_5YR` | N/A | `PO_TD_5YR` | N/A | `PO_TD_5YR` | **100.0%** |
| `SCEN_13` | 6 | `PO_TD_2YR` | `PO_TD_2YR` | `PO_TD_2YR` | `PO_TD_3YR` | `PO_TD_2YR` | 75.0% |
| `SCEN_14` | 4 | `PO_TD_3YR` | `PO_TD_3YR` | `PO_TD_1YR` | `PO_TD_1YR` | `PO_TD_3YR` | 50.0% |
| `SCEN_15` | 1 | `PO_SCSS` | `PO_SCSS` | `PO_SCSS` | `PO_SCSS` | `PO_SCSS` | **100.0%** |
| `SCEN_16` | 8 | `PO_TD_5YR` | `PO_TD_5YR` | `PO_TD_5YR` | `PO_TD_5YR` | `PO_TD_5YR` | **100.0%** |
| `SCEN_17` | 9 | `PO_SCSS` | `PO_SCSS` | `PO_TD_1YR` | `PO_TD_1YR` | `PO_SCSS` | 50.0% |
| `SCEN_18` | 4 | `PO_PPF` | `PO_PPF` | `PO_PPF` | `PO_PPF` | `PO_PPF` | **100.0%** |

---

### TABLE 3: Aggregate Performance and Stability Comparison

| Algorithm Key | Applicability Rate | Consensus Win Rate | Winner Stability ($\pm 10\%$) | Full-Rank Stability | Mean Displacement | Mean Spearman $\rho$ ($n \ge 3$) |
|---|---|---|---|---|---|---|
| `WEIGHTED_SCORING` | **100.0% (18/18)** | **100.0%** | 94.1% | 85.3% | **0.040** | +0.9412 |
| `AHP_WEIGHTED` | 94.4% (17/18) | 82.3% | 91.2% | 82.4% | 0.087 | +0.9234 |
| `DIRECT_TOPSIS` | **100.0% (18/18)** | 77.8% | **98.5%** | **88.2%** | 0.068 | +0.9389 |
| `AHP_TOPSIS` | 94.4% (17/18) | 64.7% | 97.1% | 85.3% | 0.053 | +0.9150 |

---

## 4. Key Methodological Findings & Divergence Analysis

Across the 18 scenarios, we identified **8 scenarios with methodological divergence** (where at least one algorithm selected a distinct winner):

1. **Euclidean Ideal-Distance Compromise vs Linear Averaging**:
   In `SCEN_06` (Capital Preservation), `SCEN_14` (Conflicting Yield vs Liquidity), and `SCEN_17` (Sovereign Safety), linear additive scoring favored higher-yielding 3-Year Time Deposits (`PO_TD_3YR`) or `PO_SCSS`, while TOPSIS algorithms favored the 1-Year Time Deposit (`PO_TD_1YR`).
   *Theoretical Explanation*: In Euclidean space, the negative ideal vector penalizes long lock-in and high penalty severely. The 1-Year Time Deposit sits in closer proximity to the composite ideal solution despite its marginally lower interest rate.

2. **Cognitive Pairwise Elicitation Shifts**:
   In `SCEN_09` (Recurring Micro-Saver), direct priority sliders favored `PO_TD_5YR` because return was rated alongside accessibility. Under AHP pairwise comparison, the citizen explicitly assigned $5\times$ importance to Minimum Deposit Accessibility over Return, properly elevating `PO_RD` (National Savings Recurring Deposit).

3. **High-Specificity Consensus Invariance**:
   In scenarios with statutory earmarking (`PO_PPF` for tax optimization and retirement, `PO_SSA` for girl-child education, `PO_SB` for instant liquidity), all four algorithms exhibited **100% unanimous agreement**. Strong statutory alignment dominates algorithmic formulation differences.
