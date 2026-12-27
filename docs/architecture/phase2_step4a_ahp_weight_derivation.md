# Phase 2 Step 4A Architecture Specification: AHP Weight Derivation

## 1. Executive Summary

Phase 2 Step 4A introduces the **Analytic Hierarchy Process (AHP)** pairwise-comparison weight derivation engine within the new Multi-Criteria Decision Making (`mcdm`) package of Dak Nivesh.

In financial decision support, direct subjective weighting can suffer from cognitive bias or arbitrary number selection. AHP provides a mathematically grounded, pairwise comparative framework where a decision-maker or structured preference questionnaire compares relative criteria importance two at a time. The engine derives an optimal, normalized priority vector while rigorously measuring the logical consistency of those judgements.

> [!IMPORTANT]
> **Cardinal Safeguards**:
> 1. **Zero-Inference & Zero-LLM**: All derivations rely strictly on closed-form linear algebra and logarithmic least squares. No generative models or probabilistic estimations are involved.
> 2. **Immutability of Policy KB**: AHP operates purely at the criteria preference layer; it does **not** read or modify scheme statutory facts in `PolicyRepository`.
> 3. **Non-Disruption of Step 3**: Existing Step 3 weighted scoring and decision contracts remain completely intact.

---

## 2. Mathematical Formulations

### 2.1 The Reciprocal Pairwise Comparison Matrix $A$

For $n$ criteria $C_1, C_2, \dots, C_n \in \text{PreferenceCriterion}$, judgements are recorded in an $n \times n$ matrix $A = (a_{ij})$:

$$A = \begin{pmatrix}
a_{11} & a_{12} & \cdots & a_{1n} \\
a_{21} & a_{22} & \cdots & a_{2n} \\
\vdots & \vdots & \ddots & \vdots \\
a_{n1} & a_{n2} & \cdots & a_{nn}
\end{pmatrix}$$

The matrix is validated against 5 mathematical axioms:
1. **Dimension**: Non-empty, square $n \times n$ matching the criteria count $n$.
2. **Positivity**: $a_{ij} > 0$ and finite for all $i, j \in \{1, \dots, n\}$.
3. **Unit Diagonal (Identity)**: $a_{ii} = 1.0$ for all $i \in \{1, \dots, n\}$.
4. **Reciprocity**:
   $$a_{ji} = \frac{1}{a_{ij}} \iff |a_{ij} \times a_{ji} - 1.0| < \epsilon \quad (\epsilon = 10^{-4})$$
5. **Criteria Uniqueness**: Criteria list contains no duplicate elements.

### 2.2 Saaty Fundamental 1–9 Scale Reference (`AHPScale`)

Pairwise ratios $a_{ij}$ reflect relative importance:
- $1.0$: Equal importance
- $3.0$: Moderate importance of $C_i$ over $C_j$
- $5.0$: Strong importance of $C_i$ over $C_j$
- $7.0$: Very strong importance of $C_i$ over $C_j$
- $9.0$: Extreme importance of $C_i$ over $C_j$
- Intermediate values: $2.0, 4.0, 6.0, 8.0$ (and reciprocal fractions $\frac{1}{2}, \frac{1}{3}, \dots, \frac{1}{9}$).

---

### 2.3 Priority Vector Derivation: Row Geometric Mean Method (LLSM)

To derive the normalized criteria weights $w = (w_1, \dots, w_n)^T$, Dak Nivesh implements the **Row Geometric Mean Method** (Logarithmic Least Squares Method). This method is scale-invariant, optimal under log-quadratic error, and deterministic:

1. **Row Geometric Mean**:
   For each criterion row $i \in \{1, \dots, n\}$:
   $$r_i = \left( \prod_{j=1}^n a_{ij} \right)^{1/n} = \exp\left( \frac{1}{n} \sum_{j=1}^n \ln(a_{ij}) \right)$$
   *(Computed in log-space to prevent numerical underflow/overflow).*

2. **Normalized Priority Vector**:
   $$w_i = \frac{r_i}{\sum_{k=1}^n r_k}$$
   Enforces $\sum_{i=1}^n w_i = 1.0$ and $w_i > 0$.

---

### 2.4 Maximum Eigenvalue ($\lambda_{\max}$) Calculation

Given priority vector $w$, the engine computes the matrix-vector product $v = A w$:
$$v_i = \sum_{j=1}^n a_{ij} w_j$$

The eigenvalue estimate per row is:
$$\lambda_i = \frac{v_i}{w_i}$$

The principal eigenvalue $\lambda_{\max}$ is the arithmetic mean:
$$\lambda_{\max} = \frac{1}{n} \sum_{i=1}^n \lambda_i$$

*(Note: For reciprocal positive matrices, $\lambda_{\max} \ge n$. A numerical clamp $\lambda_{\max} = \max(\lambda_{\max}, float(n))$ guards against floating-point inaccuracies).*

---

### 2.5 Consistency Index ($CI$) and Consistency Ratio ($CR$)

To ensure that pairwise comparisons do not contain severe logical contradictions (e.g. $A > B$, $B > C$, and $C > A$):

1. **Consistency Index ($CI$)**:
   - For $n \le 2$: $CI = 0.0$ (any $2 \times 2$ reciprocal matrix is algebraically perfectly consistent).
   - For $n > 2$:
     $$CI = \frac{\lambda_{\max} - n}{n - 1}$$

2. **Random Index ($RI$)**:
   Standard Saaty (1980) empirical average consistency indices for random reciprocal matrices of dimension $n$:

   | $n$ | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
   | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
   | **$RI$** | 0.00 | 0.00 | 0.58 | 0.90 | 1.12 | 1.24 | 1.32 | 1.41 | 1.45 | 1.49 |

3. **Consistency Ratio ($CR$)**:
   - For $n \le 2$ or $RI = 0.0$: $CR = 0.0$.
   - For $n > 2$:
     $$CR = \frac{CI}{RI}$$

4. **Acceptance Threshold**:
   - If $CR \le 0.10$: Matrix is **CONSISTENT** (`is_consistent = True`).
   - If $CR > 0.10$: Matrix is **INCONSISTENT** (`is_consistent = False`). An explicit diagnostic warning is emitted.

---

## 3. Package Structure

The new MCDM layer resides in `src/dak_nivesh/mcdm/`:

```
src/dak_nivesh/mcdm/
├── __init__.py           # Clean package exports
├── ahp_models.py         # AHPWeightResult, AHPScale, SAATY_RANDOM_INDEX
└── ahp.py                # AHPPairwiseMatrix and AHPWeightDeriver
```

### Key Classes

1. **`AHPPairwiseMatrix`**:
   - Encapsulates the criteria list and comparison grid.
   - `validate()`: Comprehensive sanity checking.
   - `from_matrix(criteria, matrix)`: Constructor from 2D float list.
   - `from_comparisons(criteria, comparisons)`: Constructor from upper-triangle `(c_i, c_j) -> ratio` dict.
   - `from_citizen_preferences(preferences, criteria)`: Constructs a consistent pairwise matrix directly from known citizen weights.

2. **`AHPWeightDeriver`**:
   - `derive_weights(matrix)`: Pure mathematical calculation returning `AHPWeightResult`.

3. **`AHPWeightResult`**:
   - Holds normalized priority vector `weights: Dict[PreferenceCriterion, float]`.
   - Stores $\lambda_{\max}$, $CI$, $RI$, $CR$, and `is_consistent`.
   - `to_citizen_preferences()`: Bridges AHP normalized weights directly into the citizen domain `CitizenPreferences` (0–100 scale).

---

## 4. Verification and Regression Test Suite

The module is verified by 19 dedicated unit tests in [`tests/test_ahp_weight_derivation.py`](../../tests/test_ahp_weight_derivation.py):

1. **Matrix Creation & Validation**:
   - Valid 3x3 creation via full matrix and comparison dict.
   - Rejection of empty criteria, duplicate criteria, dimension mismatches, diagonal $\neq 1.0$, negative/zero values, NaN/Inf, and reciprocity violations.
2. **Edge Cases**:
   - $n=1$: Single criterion trivially yields $w=1.0$, $\lambda_{\max}=1.0$, $CI=0.0$, $CR=0.0$.
   - $n=2$: Two criteria yield exact algebraic solution with $CI=0.0$, $CR=0.0$.
3. **Consistency Verification**:
   - Perfectly consistent synthetic matrix yields $CI=0.0$, $CR=0.0$.
   - Classic Saaty 3x3 benchmark ($A = [[1, 3, 7], [1/3, 1, 5], [1/7, 1/5, 1]]$) yields $CR \approx 0.055 \le 0.10$.
   - Strongly contradictory matrix ($A > B$, $B > C$, $C \gg A$) fails with $CR > 0.10$ and diagnostic warnings.
   - Full 8-criteria set across all `PreferenceCriterion` enums executes smoothly with monotonic weight preservation.
4. **Determinism & Immutability**:
   - Repeated runs produce identical floating point weights.
   - Zero mutation of `PolicyRepository` internal state.
5. **Citizen Domain Integration**:
   - `from_citizen_preferences` and `to_citizen_preferences` round-trip accurately.

### Test Suite Execution
Total repository test count: **131 tests passing** (112 baseline + 19 AHP tests).
