# DakNivesh MCDM Visual Benchmark & Comparison Charts

## 1. Overall Composite Score Leaderboard (out of 100)

The chart below visualizes the composite score achieved by each ranking algorithm in Experiment A across the six mandated evaluation dimensions:
- **Recommendation Quality** (30%)
- **Robustness** (20%)
- **Explainability** (15%)
- **Personalization & Fairness** (15%)
- **Computational Efficiency** (10%)
- **Operational Reliability** (10%)

```mermaid
xychart-beta
    title "Overall Composite Score Leaderboard (out of 100)"
    x-axis ["A1 (WSM)", "A2 (Direct TOPSIS)", "A3 (AHP-TOPSIS)", "A4 (PROMETHEE II)", "A5 (ELECTRE III)"]
    y-axis "Composite Score (/100)" 0 --> 100
    bar [77.63, 76.15, 75.48, 74.27, 59.82]
```

---

## 2. Recommendation Quality vs. Robustness Trade-Off Matrix

```mermaid
quadrantChart
    title "Quality vs. Robustness Quadrant Analysis"
    x-axis "Lower Quality" --> "Higher Recommendation Quality"
    y-axis "Lower Robustness (High Reversal / Instability)" --> "Higher Robustness (Low Reversal / High Tau)"
    quadrant-1 "Ideal Production Zone (High Quality, High Robustness)"
    quadrant-2 "Conservative Stable Zone (High Robustness, Lower Quality)"
    quadrant-3 "Sub-optimal Zone (Low Quality, Low Robustness)"
    quadrant-4 "Fragile Precision Zone (High Quality, Low Robustness)"
    "A1: WSM": [0.65, 0.88]
    "A2: Direct TOPSIS": [0.63, 0.92]
    "A3: AHP-TOPSIS": [0.63, 0.58]
    "A4: PROMETHEE II": [0.82, 0.72]
    "A5: ELECTRE III": [0.45, 0.40]
```

### Analysis:
- **Quadrant 1 (Ideal Production Zone)**: **A1 (WSM)** and **A2 (Direct TOPSIS)** sit firmly in the optimal trade-off zone. They balance strong recommendation quality ($> 88\%$ pairwise agreement, $> 50\%$ Top-1 agreement) with **zero rank reversal** and robust perturbation stability ($\tau > 0.83$).
- **Quadrant 4 (Fragile Precision)**: **A4 (PROMETHEE II)** achieves the highest raw Top-1 agreement ($76.84\%$) and highest NDCG@3 ($0.6269$), but exhibits a $9.04\%$ rank reversal vulnerability and higher runtime ($22.87$ ms).
- **Quadrant 3 (Sub-optimal)**: **A5 (ELECTRE III)** suffers from low Top-3 relevance ($23.79\%$), $46.33\%$ weight perturbation instability, and severe computational overhead ($69.74$ ms).

---

## 3. Computational Latency Profile (Milliseconds)

Logarithmic comparison of mean execution runtime across the 177 citizen benchmark scenarios:

```mermaid
xychart-beta
    title "Mean Execution Runtime (ms per citizen recommendation)"
    x-axis ["A1 (WSM)", "A2 (Direct TOPSIS)", "A3 (AHP-TOPSIS)", "A4 (PROMETHEE II)", "A5 (ELECTRE III)"]
    y-axis "Runtime (ms)" 0 --> 80
    bar [1.83, 3.63, 3.83, 22.87, 69.74]
```

---

## 4. Rank Reversal Rate Comparison (%)

Empirical frequency of rank inversion among remaining candidates upon removal of the lowest-ranked alternative:

```mermaid
xychart-beta
    title "Rank Reversal Vulnerability Rate (%) - Lower is Better"
    x-axis ["A1 (WSM)", "A2 (Direct TOPSIS)", "A3 (AHP-TOPSIS)", "A4 (PROMETHEE II)", "A5 (ELECTRE III)"]
    y-axis "Rank Reversal Rate (%)" 0 --> 40
    bar [0.0, 0.0, 37.29, 9.04, 5.08]
```

---

## 5. Personalization & Top-1 Diversity Distribution

Normalized Shannon Entropy of #1 Recommendations (measuring freedom from monopolar bias):

| Algorithm | Entropy ($H / \log_2 K$) | Top-1 Scheme Diversity Count | Monopolar Bias Risk |
| :--- | :---: | :---: | :--- |
| **A2: Direct TOPSIS** | **0.9643** | **8 Schemes** | **Extremely Low**: Recommends SSA, SCSS, PPF, NSC, SB, TD1, RPLI, MIS. |
| **A3: AHP-TOPSIS** | **0.9643** | **8 Schemes** | **Extremely Low**: Equal distribution across life stages. |
| **A5: ELECTRE III** | **0.9495** | **7 Schemes** | **Low**: Broad spread, but distorted by discordance vetoes. |
| **A1: WSM** | **0.9290** | **7 Schemes** | **Low**: Highly differentiated across demographic cohorts. |
| **A4: PROMETHEE II** | **0.8952** | **5 Schemes** | **Moderate**: Shows concentration bias toward middle compromise options. |
