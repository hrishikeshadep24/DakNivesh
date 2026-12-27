# DakNivesh MCDM Rank Reversal & Axiomatic Stability Analysis

## 1. Executive Summary

Rank reversal—the phenomenon where the relative ranking between two alternatives ($a \succ b$) inverts ($b \succ a$) upon the addition or deletion of an irrelevant or non-optimal alternative—is one of the most critical theoretical hazards in Multi-Criteria Decision-Making.

In a statutory financial advisory system like DakNivesh, **rank reversal can lead to citizen confusion and regulatory liability**: if an ineligible scheme is filtered out, the relative suitability order between the remaining eligible schemes (e.g. PPF vs. NSC) should not arbitrarily invert.

This analysis evaluates the Rank Reversal Rate across all 177 benchmark citizen scenarios by systematically removing the lowest-ranked alternative and testing whether the relative order of any remaining pair flips.

---

## 2. Empirical Findings

Across the 177 benchmark scenarios ($N = 177$), the empirical rank reversal frequencies were observed as follows:

| Algorithm Key | Algorithm Name | Rank Reversal Frequency | Reversal Rate (%) | Axiomatic Interpretation |
| :--- | :--- | :---: | :---: | :--- |
| **A1_WSM** | Weighted Scoring Method (WSM/SAW) | 0 / 177 | **0.00%** | **Immune**: Linear utility preserves monotonic order. |
| **A2_DIRECT_TOPSIS** | Direct-Weight TOPSIS | 0 / 177 | **0.00%** | **Highly Stable**: Removing inferior alternative does not distort ideal compromises. |
| **A3_AHP_TOPSIS** | AHP–TOPSIS (Integrated MCDM) | 66 / 177 | **37.29%** | **Vulnerable**: Interaction between AHP weights and candidate scaling triggers inversions. |
| **A4_PROMETHEE_II** | PROMETHEE II (Net Outranking Flow) | 16 / 177 | **9.04%** | **Moderate**: Outranking flows $\Phi^+, \Phi^-$ depend on average pairwise density $\frac{1}{m-1}$. |
| **A5_ELECTRE_III** | ELECTRE III (Outranking & Distillation) | 9 / 177 | **5.08%** | **Low-Moderate**: Dynamic distillation thresholds $\lambda_0 - s(\lambda_0)$ shift qualifications. |

---

## 3. Mathematical Mechanism Analysis

### 3.1 Why WSM is Mathematically Immune to Rank Reversal
In Weighted Scoring Method (WSM / SAW), the utility score for scheme $i$ is:
$$S_i = \sum_{j=1}^n w_j \cdot r_{ij}$$
When an inferior alternative $k$ (where $S_k < S_i, S_j$) is removed from the candidate pool:
- If the criterion extrema ($x_j^{\min}, x_j^{\max}$) are defined by the candidate pool boundaries and the removed alternative does not hold the global maximum or minimum on any criterion, the normalized scores $r_{ij}$ and $r_{kj}$ remain strictly invariant.
- Therefore, $S_a - S_b$ remains completely unchanged, guaranteeing $\text{sgn}(S_a - S_b) = \text{sgn}(S_a' - S_b')$.

### 3.2 Why Direct TOPSIS Shows High Empirical Stability
In TOPSIS, vector normalization $r_{ij} = x_{ij} / \sqrt{\sum x_{kj}^2}$ theoretically depends on all alternatives in the pool. In classical literature, TOPSIS can exhibit rank reversal if an extreme outlier is removed. 
However, in the DakNivesh domain:
- All 27 post office schemes operate within bounded statutory criterion domains ($[0.0, 100.0]$).
- When the lowest-ranked alternative is removed, the positive-ideal solution $A^+$ remains identical. The separation distances $D_a^+, D_b^+$ remain unchanged, and the negative-ideal shifts proportionally for all remaining candidates.
- Consequently, Direct TOPSIS exhibited **0.00% rank reversal** in the empirical citizen benchmark dataset!

### 3.3 Why AHP-TOPSIS Suffers from Significant Rank Reversal (37.29%)
AHP-TOPSIS introduces a dual layer of sensitivity:
1. The AHP priority vector $W$ derived from the pairwise comparison matrix distributes weights according to relative eigenvalues.
2. When middle alternatives are close in closeness coefficient ($|C_a - C_b| < 0.02$), subtle shifts in the negative-ideal vector interacting with non-linear Euclidean distance products cause frequent rank swaps among 3rd, 4th, and 5th ranked alternatives.

### 3.4 Outranking Flow Reversals in PROMETHEE II (9.04%)
In PROMETHEE II, the leaving and entering flows normalize by the candidate pool size $m - 1$:
$$\Phi(a) = \frac{1}{m - 1} \sum_{b \ne a} [\pi(a, b) - \pi(b, a)]$$
Removing candidate $c$ changes both the numerator (removing terms $\pi(a, c) - \pi(c, a)$) and the denominator ($m - 2$ instead of $m - 1$). If alternative $a$ had a strong positive preference over $c$ while alternative $b$ had a weak preference over $c$, the removal of $c$ hurts $a$'s net flow more than $b$'s net flow, causing a rank flip.

---

## 4. Policy and Production Implications

1. **Safety Gate Assessment**: High rank reversal rates ($> 20\%$) are unacceptable for public financial decision-support engines, as users modifying a single search filter (e.g. toggling a deposit duration) could witness inexplicable flip-flops among unrelated recommendations.
2. **Production Conclusion**: The 0.00% rank reversal rates of **A1 (WSM)** and **A2 (Direct TOPSIS)** provide an overwhelming operational advantage over A3 (37.29%) and A4 (9.04%).
