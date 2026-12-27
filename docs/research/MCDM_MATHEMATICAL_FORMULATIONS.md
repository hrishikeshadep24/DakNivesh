# DakNivesh MCDM Mathematical Formulations & Algorithmic Specifications

## 1. Introduction and Scope

This document provides complete, closed-form mathematical specifications for the five Multi-Criteria Decision-Making (MCDM) configurations benchmarked in the DakNivesh research evaluation:

- **A1**: Weighted Scoring Method (WSM / Simple Additive Weighting - SAW)
- **A2**: Existing Direct-Weight TOPSIS (Baseline Engine)
- **A3**: AHP–TOPSIS (Integrated MCDM)
- **A4**: PROMETHEE II (Preference Ranking Organization METHod for Enrichment Evaluations)
- **A5**: ELECTRE III (Elimination and Choice Expressing Reality III)

Every formulation documents its normalization method, utility aggregation, threshold definitions, tie-breaking policy, numerical edge-case guards, computational complexity, and theoretical limitations.

---

## 2. Algorithm A1: Weighted Scoring Method (WSM / SAW)

### 2.1 Mathematical Formulation
Let $X = [x_{ij}]_{m \times n}$ denote the evaluation matrix, where $x_{ij} \in [0.0, 100.0]$ is the score of alternative $i \in \{1, \dots, m\}$ on criterion $j \in \{1, \dots, n\}$. Let $W = [w_1, \dots, w_n]$ denote the normalized criterion weight vector where $w_j \ge 0$ and $\sum_{j=1}^n w_j = 1.0$.

#### Min-Max Normalization:
To map heterogeneous criteria onto a scale-invariant interval $[0.0, 1.0]$, linear min-max normalization is applied:
- **Benefit Criteria** (higher is better):
  $$r_{ij} = \begin{cases} \frac{x_{ij} - x_j^{\min}}{x_j^{\max} - x_j^{\min}}, & \text{if } x_j^{\max} > x_j^{\min} \\ 1.0, & \text{if } x_j^{\max} = x_j^{\min} \end{cases}$$
- **Cost Criteria** (lower is better):
  $$r_{ij} = \begin{cases} \frac{x_j^{\max} - x_{ij}}{x_j^{\max} - x_j^{\min}}, & \text{if } x_j^{\max} > x_j^{\min} \\ 1.0, & \text{if } x_j^{\max} = x_j^{\min} \end{cases}$$

#### Additive Utility Aggregation:
The overall score $S_i$ is computed via linear additive utility:
$$S_i = \left( \sum_{j=1}^n w_j \cdot r_{ij} \right) \times 100.0$$

### 2.2 Operational Specifications
- **Missing Data**: Handled upstream by the `CriteriaEvaluator`; missing attributes receive neutral default scores or dynamic criterion masking.
- **Tie-Breaking**: If $S_a = S_b$, tied alternatives are deterministically broken by unique statutory `scheme_id` in lexicographical ascending order.
- **Numerical Edge Cases**: When all candidates have identical scores on a criterion ($x_j^{\max} = x_j^{\min}$), the denominator guard assigns $r_{ij} = 1.0$, avoiding division by zero.
- **Complexity**: Time complexity $\mathcal{O}(m \cdot n)$, space complexity $\mathcal{O}(m \cdot n)$.
- **Known Limitations**: Assumes strict linear compensability (a massive deficit in liquidity can be fully compensated by an excess in return). Does not capture non-linear trade-offs or geometric distance to ideal compromises.

---

## 3. Algorithm A2: Existing Direct-Weight TOPSIS (Baseline)

### 3.1 Mathematical Formulation
TOPSIS ranks alternatives based on their geometric Euclidean proximity to a Positive-Ideal Solution ($A^+$) and Euclidean distance from a Negative-Ideal Solution ($A^-$).

#### Vector Normalization:
$$r_{ij} = \frac{x_{ij}}{\sqrt{\sum_{k=1}^m x_{kj}^2}}$$

#### Weighted Normalized Matrix:
$$v_{ij} = w_j \cdot r_{ij}$$

#### Ideal Solutions:
- **Positive-Ideal Solution ($A^+$)**:
  $$A^+ = (v_1^+, v_2^+, \dots, v_n^+), \quad v_j^+ = \begin{cases} \max_i v_{ij}, & \text{if } j \in \text{Benefit} \\ \min_i v_{ij}, & \text{if } j \in \text{Cost} \end{cases}$$
- **Negative-Ideal Solution ($A^-$)**:
  $$A^- = (v_1^-, v_2^-, \dots, v_n^-), \quad v_j^- = \begin{cases} \min_i v_{ij}, & \text{if } j \in \text{Benefit} \\ \max_i v_{ij}, & \text{if } j \in \text{Cost} \end{cases}$$

#### Euclidean Separation Distances:
$$D_i^+ = \sqrt{\sum_{j=1}^n (v_{ij} - v_j^+)^2}, \quad D_i^- = \sqrt{\sum_{j=1}^n (v_{ij} - v_j^-)^2}$$

#### Relative Closeness Coefficient:
$$C_i = \frac{D_i^-}{D_i^+ + D_i^-} \in [0.0, 1.0]$$
The final scaled score is $S_i = C_i \times 100.0$. Alternatives are ranked in descending order of $C_i$.

### 3.2 Operational Specifications
- **Candidate Pool Boundary**: Requires $m \ge 2$ for non-trivial distance separation. If $m = 1$, $C_1 = 0.5$ (or falls back deterministically to WSM).
- **Tie-Breaking**: Descending by $C_i$, then descending by $S_i$, then ascending by `scheme_id`.
- **Complexity**: Time complexity $\mathcal{O}(m \cdot n)$, space complexity $\mathcal{O}(m \cdot n)$.
- **Known Limitations**: Susceptible to Rank Reversal when an irrelevant alternative is added or removed, because vector normalization depends on the entire candidate pool.

---

## 4. Algorithm A3: AHP–TOPSIS (Integrated MCDM)

### 4.1 Mathematical Formulation
AHP-TOPSIS decouples preference elicitation from alternative ranking. Preference weights are derived through structured pairwise comparisons, which are then fed into the TOPSIS ranking engine.

#### Reciprocal Pairwise Comparison Matrix:
An $n \times n$ matrix $A = [a_{jk}]$ is constructed where $a_{jk}$ denotes the relative importance of criterion $j$ over criterion $k$:
$$a_{jk} > 0, \quad a_{kj} = \frac{1}{a_{jk}}, \quad a_{jj} = 1.0$$

#### Logarithmic Least Squares / Row Geometric Mean Method (LLSM):
The priority vector $W = (w_1, \dots, w_n)$ is derived via the geometric mean of each row:
$$g_j = \left( \prod_{k=1}^n a_{jk} \right)^{1/n}, \quad w_j = \frac{g_j}{\sum_{l=1}^n g_l}$$

#### Consistency Verification:
1. Principal Eigenvalue $\lambda_{\max}$:
   $$\lambda_{\max} = \frac{1}{n} \sum_{j=1}^n \frac{(A \cdot W)_j}{w_j}$$
2. Consistency Index (CI):
   $$CI = \frac{\lambda_{\max} - n}{n - 1} \quad (n > 1)$$
3. Consistency Ratio (CR):
   $$CR = \frac{CI}{RI_n}$$
   where $RI_n$ is Saaty's empirical Random Index ($RI_7 = 1.32$).

#### Inconsistency Handling Policy:
- If $CR \le 0.10$, the judgments are mathematically consistent and $W$ is directly applied.
- If $CR > 0.10$, **the engine does not fabricate or autofix consistent judgments**. An explicit logged fallback applies direct normalized citizen preference weights, transparently recording $CR$ in decision metadata.

---

## 5. Algorithm A4: PROMETHEE II (Net Outranking Flow)

### 5.1 Mathematical Formulation
PROMETHEE II builds a complete outranking pre-order based on pairwise preference degree functions and net outranking flows.

#### Pairwise Preference Function:
For each pair of alternatives $(a, b)$ and each criterion $j$, let $d_j(a, b) = x_j(a) - x_j(b)$ (for benefit criteria). The generalized preference function $P_j(a, b)$ is defined using a Type V Linear function with indifference threshold $q_j$ and preference threshold $p_j$ ($0 \le q_j < p_j$):
$$P_j(a, b) = \begin{cases} 
0.0, & \text{if } d_j(a, b) \le q_j \\
\frac{d_j(a, b) - q_j}{p_j - q_j}, & \text{if } q_j < d_j(a, b) \le p_j \\
1.0, & \text{if } d_j(a, b) > p_j 
\end{cases}$$

Calibrated postal thresholds: $q_j = 5.0$ (5% indifference band), $p_j = 20.0$ (20% decisive advantage).

#### Multi-Criteria Preference Index:
$$\pi(a, b) = \sum_{j=1}^n w_j \cdot P_j(a, b), \quad \pi(a, a) = 0.0$$

#### Outranking Flows:
- **Positive (Leaving) Flow**: How much $a$ outranks all other alternatives:
  $$\Phi^+(a) = \frac{1}{m - 1} \sum_{b \ne a} \pi(a, b)$$
- **Negative (Entering) Flow**: How much all other alternatives outrank $a$:
  $$\Phi^-(a) = \frac{1}{m - 1} \sum_{b \ne a} \pi(b, a)$$
- **Net Outranking Flow**:
  $$\Phi(a) = \Phi^+(a) - \Phi^-(a) \in [-1.0, +1.0]$$

#### Exact Linear Decomposability for Explanations:
The net flow decomposes additively across individual criteria net flows:
$$\Phi_j(a) = \frac{1}{m - 1} \sum_{b \ne a} [P_j(a, b) - P_j(b, a)], \quad \Phi(a) = \sum_{j=1}^n w_j \cdot \Phi_j(a)$$

---

## 6. Algorithm A5: ELECTRE III (Outranking & Dual Distillation)

### 6.1 Mathematical Formulation
ELECTRE III evaluates alternatives using pseudo-criteria with indifference ($q_j$), preference ($p_j$), and veto ($v_j$) thresholds ($0 \le q_j < p_j \le v_j$), yielding a partial pre-order that explicitly recognizes incomparability ($a R b$).

#### Partial Concordance Index $c_j(a, b)$:
$$c_j(a, b) = \begin{cases}
1.0, & \text{if } x_j(b) - x_j(a) \le q_j \\
\frac{p_j - (x_j(b) - x_j(a))}{p_j - q_j}, & \text{if } q_j < x_j(b) - x_j(a) < p_j \\
0.0, & \text{if } x_j(b) - x_j(a) \ge p_j
\end{cases}$$

#### Comprehensive Concordance Index $C(a, b)$:
$$C(a, b) = \sum_{j=1}^n w_j \cdot c_j(a, b)$$

#### Discordance Index $d_j(a, b)$:
$$d_j(a, b) = \begin{cases}
0.0, & \text{if } x_j(b) - x_j(a) \le p_j \\
\frac{(x_j(b) - x_j(a)) - p_j}{v_j - p_j}, & \text{if } p_j < x_j(b) - x_j(a) < v_j \\
1.0, & \text{if } x_j(b) - x_j(a) \ge v_j \quad (\text{Veto Active})
\end{cases}$$

#### Credibility Matrix $\sigma(a, b)$:
$$\sigma(a, b) = \begin{cases}
C(a, b), & \text{if } \forall j, \, d_j(a, b) \le C(a, b) \\
C(a, b) \prod_{j \in \bar{F}(a, b)} \frac{1 - d_j(a, b)}{1 - C(a, b)}, & \text{otherwise, where } \bar{F}(a, b) = \{j : d_j(a, b) > C(a, b)\}
\end{cases}$$

#### Dual Distillation and Incomparability:
- **Descending Distillation ($O_1$)**: Iteratively selects alternatives with maximal qualification $Q(a) = \text{Power}(a) - \text{Weakness}(a)$ from top to bottom.
- **Ascending Distillation ($O_2$)**: Iteratively selects alternatives with minimal qualification from bottom to top.
- **Incomparability ($a R b$)**: Detected whenever $a$ is ranked above $b$ in $O_1$ but $b$ is ranked above $a$ in $O_2$.
- **Benchmark Complete Ranking**: The average distillation rank $R_{\text{avg}}(a) = \frac{R_{O_1}(a) + R_{O_2}(a)}{2.0}$ provides total ordering while faithfully logging all incomparable pairs in the decision metadata.
