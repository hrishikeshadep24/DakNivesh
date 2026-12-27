# Phase 2 Step 4C — TOPSIS Ranking Engine & Multi-MCDM Integration Architecture

## 1. Executive Summary & Master Blueprint Context

Phase 2 Step 4C completes the Multi-Criteria Decision-Making (MCDM) framework of **Dak Nivesh** by implementing the **TOPSIS (Technique for Order Preference by Similarity to Ideal Solution)** ranking engine.

In the Master Blueprint (Section 13.2 and Research Question 4.4):
- **AHP (Analytic Hierarchy Process)** is dedicated solely to deriving citizen preference weights through structured pairwise comparisons over criteria.
- **TOPSIS** operates as the compromise ranking engine that orders eligible and suitable investment schemes based on their Euclidean distance to the ideal positive solution and distance from the negative-ideal solution.
- The core invariant of the system is strictly preserved:
  $$\text{Eligibility} \neq \text{Suitability} \neq \text{Preference}$$
  - **Eligibility Filter** (Hard Gate): Determines statutory right to invest. Non-eligible schemes are immediately eliminated and never enter the MCDM decision matrix.
  - **Suitability Filter** (Context Gate): Evaluates alignment with goal horizon, regular income requirements, and statutory contribution ceilings. Unsuitable schemes are classified as `UNSUITABLE_ALTERNATIVES` with actionable remediation reasons.
  - **Preference & Ranking Layer** (MCDM): Evaluates suitable schemes across 8 canonical criteria (`RETURN`, `LIQUIDITY`, `TAX_BENEFIT`, `PAYOUT`, `DURATION`, `FLEXIBILITY`, `SAFETY`, `GOAL_ALIGNMENT`) and ranks them using either Simple Additive Weighting (Weighted Scoring) or TOPSIS compromise programming.

---

## 2. Mathematical Formulations

Given $m$ eligible and suitable candidate schemes and $n$ active criteria with criteria weights $w_j \in [0, 1]$ such that $\sum_{j=1}^n w_j = 1.0$:

### 2.1 Decision Matrix $X$
The decision matrix contains the raw criterion scores $x_{ij} \in [0.0, 100.0]$ evaluated by deterministic criteria evaluators:
$$X = [x_{ij}]_{m \times n}$$
In Dak Nivesh, all 8 criteria represent utility/benefit dimensions where higher is strictly better.

### 2.2 Vector Normalization
Vector normalization projects the raw scores onto an orthonormalized scale:
$$r_{ij} = \frac{x_{ij}}{\sqrt{\sum_{k=1}^m x_{kj}^2}}$$
**Zero-Norm Boundary Guard:** If $\sqrt{\sum_{k=1}^m x_{kj}^2} = 0.0$ (i.e., all schemes score 0 on criterion $j$), the normalized value is defined as:
$$r_{ij} = 0.0$$

### 2.3 Weighted Normalized Matrix
The weighted normalized decision matrix $V = [v_{ij}]$ applies criterion weights $w_j$:
$$v_{ij} = w_j \times r_{ij}$$

### 2.4 Positive-Ideal ($A^+$) and Negative-Ideal ($A^-$) Solutions
Because all criteria in Dak Nivesh are benefit dimensions:
$$A^+ = (v_1^+, v_2^+, \dots, v_n^+) \quad \text{where} \quad v_j^+ = \max_{i=1}^m v_{ij}$$
$$A^- = (v_1^-, v_2^-, \dots, v_n^-) \quad \text{where} \quad v_j^- = \min_{i=1}^m v_{ij}$$

### 2.5 Euclidean Separation Distances
The distance of each candidate $i$ to the positive-ideal solution $D_i^+$ and negative-ideal solution $D_i^-$:
$$D_i^+ = \sqrt{\sum_{j=1}^n (v_{ij} - v_j^+)^2}$$
$$D_i^- = \sqrt{\sum_{j=1}^n (v_{ij} - v_j^-)^2}$$

### 2.6 Relative Closeness Coefficient ($C_i$)
The relative closeness to the ideal solution is calculated as:
$$C_i = \frac{D_i^-}{D_i^+ + D_i^-}$$
**Boundary & Degenerate Cases:**
- If $D_i^+ + D_i^- = 0.0$ (e.g., $m = 1$, or all candidates have identical scores across all criteria), $C_i$ is neutrally assigned:
  $$C_i = 0.5$$
- By construction, $C_i \in [0.0, 1.0]$. A candidate identical to $A^+$ has $D_i^+ = 0 \implies C_i = 1.0$. A candidate identical to $A^-$ has $D_i^- = 0 \implies C_i = 0.0$.

### 2.7 Display & Ranking Score
For consistent user presentation and ranking contract compatibility:
$$\text{final\_score}_i = \text{round}(C_i \times 100.0, 4)$$
Schemes are sorted descending by $\text{final\_score}_i$ (with ties broken deterministically by alphabetical scheme ID).

---

## 3. Four Supported MCDM Modes

The `RecommendationEngine` now supports four distinct combinations:

| Weight Method (`weight_method`) | Ranking Algorithm (`ranking_algorithm`) | Mode Description | Use Case |
|---|---|---|---|
| `BASELINE_WEIGHTED` *(default)* | `WEIGHTED_SCORING` *(default)* | Direct user sliders / uniform weights + Simple Additive Weighting | Default baseline; transparent linear scoring |
| `AHP_WEIGHTED` | `WEIGHTED_SCORING` | AHP pairwise comparison matrix + Simple Additive Weighting | Rigorous preference derivation + linear aggregation |
| `BASELINE_WEIGHTED` | `TOPSIS` | Direct user sliders / uniform weights + TOPSIS compromise ranking | Direct TOPSIS without requiring pairwise AHP |
| `AHP_WEIGHTED` | `TOPSIS` | AHP pairwise comparison matrix + TOPSIS compromise ranking | Full integrated MCDM pipeline (RQ 4.4) |

---

## 4. Architectural Invariants Preserved

1. **Eligibility Isolation:**
   Ineligible schemes are **strictly barred** from entering the TOPSIS decision matrix. They cannot warp $A^+$ or $A^-$ or influence the normalization denominator.
2. **Suitability Segregation:**
   Unsuitable schemes remain segregated in `unsuitable_alternatives` with specific remediation feedback (e.g., ceiling breaches, liquidity mismatches).
3. **Immutability of Policy Knowledge Base:**
   `PolicyRepository` remains strictly read-only. Neither AHP nor TOPSIS modifies statutory parameters or rules.
4. **Zero LLM Involvement:**
   Every normalization, distance, and closeness calculation is purely deterministic floating-point mathematics in Python.
5. **Explainability Contract:**
   Full intermediate TOPSIS artifacts ($C_i, D_i^+, D_i^-, A^+, A^-$) are persisted in `RecommendationSessionResult` and available for transparent explanation.

---

## 5. Candidate-Set Dependence & Rank Reversal Characteristics

In multi-attribute decision theory (e.g., Belton & Gear, 1983; Triantaphyllou, 2000), it is well established that compromise algorithms like TOPSIS exhibit **candidate-set dependence**:
- The positive-ideal ($A^+$) and negative-ideal ($A^-$) points are defined dynamically based on the extrema of the evaluated candidate set:
  $$v_j^+ = \max_{i} v_{ij}, \quad v_j^- = \min_{i} v_{ij}$$
- Adding or removing an eligible candidate can shift $A^+$ or $A^-$, thereby slightly altering Euclidean separation distances and relative closeness $C_i$ for other candidates.
- This is **not a bug**; it is an inherent mathematical property of relative compromise programming where candidates are compared against the best and worst in the current viable cohort.
- In **Dak Nivesh**, statutory eligibility and contextual suitability are resolved **prior** to constructing the candidate set. Therefore, ineligible or unsuitable schemes are never included in the set, preventing spurious shifts in $A^+$ and $A^-$.

---

## 6. Verification & Test Summary

- **Total Test Count:** 177 tests across the entire repository.
- **Passing Count:** 177 passed (100%), 0 failed, 0 skipped.
- **Tests in `tests/test_topsis_ranking.py` (26 tests):**
  - Vector normalization calculation accuracy (Test A)
  - Weighted normalized matrix verification (Test B)
  - Positive-ideal & negative-ideal identification (Tests C, D)
  - Euclidean separation distances $D^+, D^-$ (Tests E, F)
  - Closeness coefficient $C_i$ within $[0.0, 1.0]$ (Tests G, H)
  - Perfect positive-ideal candidate yields $C_i = 1.0$ (Test I)
  - Perfect anti-ideal candidate yields $C_i = 0.0$ (Test J)
  - Single candidate edge case ($m=1$) yields $C_1 = 0.5$ (Test K)
  - Zero-norm criterion handling ($r_{ij}=0.0$) (Test L)
  - Identical candidates handling ($C_i = 0.5$) (Test M)
  - Repeated execution determinism (Test N)
  - Ineligible scheme exclusion from decision matrix (Test O)
  - Unsuitable schemes preserved in `unsuitable_alternatives` (Test P)
  - PolicyRepository immutability guarantee (Test Q)
  - AHP + TOPSIS end-to-end integration (Test R)
  - Baseline + TOPSIS direct integration (Test S)
  - Backward compatibility of default `WEIGHTED_SCORING` (Test T)
  - Backward compatibility of `AHP_WEIGHTED` + `WEIGHTED_SCORING` (Test U)
  - Comparative ranking behavior analysis (Test V)
  - Zero LLM involvement validation (Test W)
  - Hardening Test: Input validation rejects negative criterion scores
  - Hardening Test: Input validation rejects negative criteria weights
  - Hardening Test: Safe handling of empty candidate pools ($m=0$)
  - Hardening Test: Strict rejection of invalid `ranking_algorithm`
  - Hardening Test: Strict rejection of invalid `weight_method`
  - Hardening Test: Candidate strictly dominating across all criteria ranks higher
