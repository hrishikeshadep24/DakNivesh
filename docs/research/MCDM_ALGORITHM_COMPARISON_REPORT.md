# DakNivesh Comprehensive MCDM Algorithm Comparison Report

## 1. Executive Summary & Research Context

Multi-Criteria Decision-Making (MCDM) forms the mathematical core of DakNivesh's recommendation engine, synthesizing statutory facts, postal scheme attributes, citizen financial constraints, and subjective preferences into an ordered recommendation of eligible schemes.

To establish which MCDM configuration provides the best overall decision-support capability, an isolated, empirical benchmarking experiment was conducted across **177 reproducible citizen scenarios**, comparing five major MCDM algorithms:
1. **A1**: Weighted Scoring Method (WSM / SAW)
2. **A2**: Direct-Weight TOPSIS (Existing Production Baseline)
3. **A3**: AHP–TOPSIS (Analytic Hierarchy Process + TOPSIS)
4. **A4**: PROMETHEE II (Net Outranking Flow)
5. **A5**: ELECTRE III (Outranking with Indifference, Preference, Veto & Distillation)

The experiment evaluated six weighted dimensions mandated by the research protocol:
- **Recommendation Quality (30%)**
- **Robustness & Stability (20%)**
- **Explainability (15%)**
- **Personalization & Fairness (15%)**
- **Computational Efficiency (10%)**
- **Operational Reliability (10%)**

---

## 2. Master Comparison Table (Experiment A: Ranking with Direct Weights)

Every algorithm was evaluated on identical candidate pools, identical 7 active statutory criteria, and identical normalized citizen weights ($N = 177$ scenarios):

| Metric Dimension | A1: WSM (SAW) | A2: Direct TOPSIS | A3: AHP-TOPSIS | A4: PROMETHEE II | A5: ELECTRE III |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Composite Score (/100)** | **77.63** (Rank 1) | **76.15** (Rank 2) | **75.48** (Rank 3) | **74.27** (Rank 4) | **59.82** (Rank 5) |
| **95% Bootstrap CI** | [83.31, 85.46] | [79.98, 82.52] | [78.72, 82.25] | [77.61, 80.07] | [61.46, 64.61] |
| **Top-1 Reference Agreement** | 58.19% | 49.15% | 49.15% | **76.84%** | 52.54% |
| **Top-3 Reference Relevance** | 33.90% | **38.25%** | **38.25%** | 34.75% | 23.79% |
| **NDCG @ Rank 3** | 0.5732 | 0.5303 | 0.5303 | **0.6269** | 0.4221 |
| **Pairwise Ranking Agreement** | 91.09% | 87.90% | 88.29% | **91.89%** | 89.75% |
| **Rank Reversal Rate (Removal)**| **0.00%** | **0.00%** | 37.29% | 9.04% | 5.08% |
| **Weight Perturbation Tau ($\tau$)**| 0.8364 | 0.8552 | **1.0000** | 0.7894 | 0.6952 |
| **Top-1 Perturbation Flip Rate** | 11.68% | 6.97% | **0.00%** | **0.00%** | 46.33% |
| **Explainability Score (/1.0)** | **1.00** | 0.94 | 0.94 | 0.96 | 0.84 |
| **Profile Differentiation (Entropy)** | 0.9290 | **0.9643** | **0.9643** | 0.8952 | 0.9495 |
| **Mean Runtime (ms)** | **1.83 ms** | 3.63 ms | 3.83 ms | 22.87 ms | 69.74 ms |
| **P95 Runtime (ms)** | **2.51 ms** | 5.58 ms | 5.48 ms | 31.19 ms | 88.40 ms |
| **Peak Memory Allocation** | **19.11 KB** | 30.88 KB | 30.73 KB | 562.84 KB | 610.40 KB |
| **Operational Reliability Rate**| **100.0%** | **100.0%** | **100.0%** | **100.0%** | **100.0%** |

---

## 3. In-Depth Algorithmic Profiles

### 3.1 Algorithm A1: Weighted Scoring Method (WSM / SAW)
- **Strengths**: Highest overall composite score (77.63), **zero rank reversal (0.00%)**, fastest execution (1.83 ms), lowest memory footprint (19.11 KB), and 100% transparent additive explainability.
- **Weaknesses**: Lower Top-3 reference relevance (33.90%) compared to TOPSIS (38.25%). Linear compensability allows strong returns to mask low liquidity.
- **Verdict**: Outstanding as a deterministic fallback and verification baseline.

### 3.2 Algorithm A2: Direct-Weight TOPSIS (Existing Production Baseline)
- **Strengths**: Robust composite score (76.15), **zero rank reversal (0.00%)**, superior Top-3 candidate relevance (38.25%), highest profile differentiation (0.9643 entropy across 8 distinct schemes), and fast execution (3.63 ms).
- **Weaknesses**: Lower raw Top-1 agreement (49.15%) than PROMETHEE II when evaluated against a single reference scheme.
- **Verdict**: The optimal compromise for production: balances multi-attribute Euclidean distance geometry with rock-solid stability and zero rank reversals.

### 3.3 Algorithm A3: AHP–TOPSIS (Integrated MCDM)
- **Strengths**: Complete weight perturbation stability ($\tau = 1.000$) when pairwise preference structure remains fixed; identical Top-3 relevance to Direct TOPSIS.
- **Weaknesses**: **Severe rank reversal rate (37.29%)** upon alternative removal; high cognitive elicitation burden (21 pairwise comparisons needed from citizens).
- **Verdict**: Not recommended for primary interactive mobile decision-support due to rank reversal hazards and citizen fatigue.

### 3.4 Algorithm A4: PROMETHEE II (Net Outranking Flow)
- **Strengths**: Highest raw Top-1 agreement (76.84%) and highest NDCG@3 (0.6269) under strict preference threshold modeling ($q = 5, p = 20$).
- **Weaknesses**: $9.04\%$ rank reversal vulnerability; higher computational latency (22.87 ms, 6.3x slower than TOPSIS); lower Top-1 diversity (0.8952 entropy).
- **Verdict**: Highly accurate for targeted single-scheme recommendation, but too heavy and reversal-prone for fast mobile UI slider interactions.

### 3.5 Algorithm A5: ELECTRE III (Outranking & Distillation)
- **Strengths**: Explicitly detects and logs incomparability ($a R b$) rather than forcing artificial complete rankings.
- **Weaknesses**: Lowest composite score (59.82); severe weight instability (46.33% Top-1 flip rate); lowest Top-3 relevance (23.79%); slowest execution (69.74 ms, 19.2x slower than TOPSIS); allocates over 600 KB RAM.
- **Verdict**: Disqualified for interactive customer-facing mobile production.

---

## 4. Weighting Methodology Findings (Experiment B)

Experiment B tested four weighting strategies on the baseline TOPSIS engine ($N = 177$):
1. **AHP-Derived Weights**: Score **73.80**, Top-1: 49.15%, Tau: 0.8687.
2. **Direct User-Derived Weights**: Score **73.50**, Top-1: 49.15%, Tau: 0.8551.
   - *Statistical Significance*: Paired t-test difference = $+0.30$ points ($t = 0.42, p > 0.05$). **No statistically meaningful difference** between AHP weights and Direct weights!
   - *Decision Rule Application*: Per research mandate Part 8 ("If performance differences are not statistically or practically meaningful, prefer the simpler, more interpretable configuration"), **Direct User Weights are strongly preferred** over complex AHP elicitation.
3. **Objective Shannon Entropy Weights**: Score **68.32**, Top-1: **9.04%** (collapses).
   - Confirms that objective variance-based weighting ignores citizen intent and life stage.
4. **Equal Weights (Uniform $1/n$)**: Score **67.89**, Top-1: **19.77%**.
   - Fails to personalize recommendations to liquidity or tax constraints.

---

## 5. Combined Pipeline Benchmark (Experiment C)

Cross-benchmarking all 15 combined pipelines established:
- **Top Pipeline**: `AHP__A1_WSM` (79.06/100) closely followed by `DIRECT__A1_WSM` (77.38/100).
- **Top TOPSIS Pipeline**: `DIRECT__A2_DIRECT_TOPSIS` (74.38/100).
- **Key Observation**: Direct User Weights combined with Direct TOPSIS or WSM outperform all Equal-weight, Entropy-weight, and ELECTRE configurations.
