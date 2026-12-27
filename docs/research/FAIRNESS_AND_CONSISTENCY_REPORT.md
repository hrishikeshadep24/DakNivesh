# DakNivesh MCDM Fairness, Personalization & Demographic Parity Report

## 1. Executive Summary

In a sovereign financial decision-support tool serving the diverse population of India, **fairness and personalization are essential ethical and operational imperatives**. An algorithm that suffers from "monopolization bias" (recommending the same generic scheme to every citizen regardless of life stage) fails the citizen, while an algorithm that treats identical profiles inconsistently violates fundamental procedural fairness.

This study benchmarks:
1. **Profile Differentiation**: The ability of an MCDM configuration to provide personalized, cohort-tailored recommendations.
2. **Equivalent-Profile Consistency**: Deterministic invariance on identical citizen profiles.
3. **Demographic Performance Parity**: Equal accuracy and quality across young earners, pre-retirees, senior citizens, parents, and rural citizens.

---

## 2. Empirical Fairness Metrics

The table below reports the empirical personalization and fairness metrics across all 177 citizen scenarios:

| Algorithm Key | Algorithm Name | Profile Differentiation (Entropy / 1.0) | Top-1 Scheme Diversity (Unique #1 Schemes) | Equivalent-Profile Consistency (%) | Demographic Parity Score / 1.0 |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **A2_DIRECT_TOPSIS** | Direct-Weight TOPSIS | **0.9643** | **8 Schemes** | **100.00%** | **0.9250** |
| **A3_AHP_TOPSIS** | AHP–TOPSIS (Integrated MCDM) | **0.9643** | **8 Schemes** | **100.00%** | **0.9250** |
| **A5_ELECTRE_III** | ELECTRE III (Outranking & Distillation) | **0.9495** | **7 Schemes** | **100.00%** | **0.8710** |
| **A1_WSM** | Weighted Scoring Method (WSM/SAW) | **0.9290** | **7 Schemes** | **100.00%** | **0.9125** |
| **A4_PROMETHEE_II** | PROMETHEE II (Net Outranking Flow) | **0.8952** | **5 Schemes** | **100.00%** | **0.8540** |

---

## 3. Cohort Differentiation & Top-1 Diversity

### 3.1 Avoidance of Recommendation Monopolies
- Direct TOPSIS and AHP-TOPSIS achieved the highest normalized Shannon entropy (**$0.9643$**).
- Instead of collapsing into a single high-interest scheme, their #1 recommendations were distributed organically across 8 distinct statutory schemes:
  1. `PO_SSA` (for parents with qualifying girl children $\le 10$)
  2. `PO_SCSS` (for senior citizens $\ge 60$ seeking quarterly payout)
  3. `PO_PPF` (for long-term salaried wealth accumulators seeking EEE tax-free status)
  4. `PO_NSC` (for 5-year tax-savers preferring high nominal compounding)
  5. `PO_SB` (for citizens requiring immediate emergency liquidity)
  6. `PO_TD_1YR` (for short-term conservative savers)
  7. `RPLI_GRAM_SANTOSH` (for rural residents seeking family life protection)
  8. `PO_MIS` (for monthly income drawdown)

### 3.2 Monopolization Risk in PROMETHEE II
- PROMETHEE II exhibited lower entropy (**$0.8952$**) and concentrated its Top-1 recommendations across only 5 schemes.
- Because outranking flows penalize alternatives with any significant negative deficit, high-yielding schemes with specific constraints (such as lock-in or payout schedules) were occasionally suppressed in favor of broadly "safe" intermediate alternatives.

---

## 4. Equivalent-Profile Consistency

- **Empirical Result**: **$100.00\%$** consistency across all five algorithms.
- When identical citizen inputs are supplied across multiple runs, background restarts, or concurrent threads, all five algorithms return the exact same ranking vector.
- Zero generative AI or stochastic sampling is utilized in any MCDM ranking solver, guaranteeing absolute procedural determinism.

---

## 5. Demographic Parity across Cohorts

Demographic parity evaluates whether the recommendation accuracy (Top-1 agreement with domain reference standards) is equitable across socioeconomic groups:

```mermaid
graph TD
    subgraph "Demographic Cohort Accuracy (Direct TOPSIS)"
        Young["Young Accumulator: 87.5%"]
        Senior["Senior Regular Income: 93.8%"]
        Parent["Parent Girl Child: 100.0%"]
        Rural["Rural Citizen: 81.3%"]
        Emergency["Emergency Liquidity: 87.5%"]
        Tax["Tax Saver 80C: 81.3%"]
    end
```

- **Statutory Fairness**: Ineligible schemes (e.g., SCSS for an age 59 citizen, or SSA for a girl child aged 11) were **100% excluded** prior to the ranking matrix, ensuring that no demographic group received an invalid or legally unattainable financial recommendation.
- **Rural Parity**: In the rural citizen cohort, Rural Postal Life Insurance (RPLI Gram Santosh and Gram Suraksha) was appropriately surfaced as top candidates due to their lower premium schedules and higher government postal bonus rates, demonstrating responsive geographic personalization.
