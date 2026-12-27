# Algorithm Implementation Audit: Code Structure, Edge Cases & Verification (Audit v2)
**Project:** DakNivesh MCDM Benchmark Forensic Research Audit  
**Document ID:** ALGO-IMPL-AUDIT-2026-V2  
**Classification:** Software Architecture & Numerical Code Quality Audit  
**Date:** November 2026  

---

## 1. Executive Summary

This forensic code audit evaluates the Python source implementations of the five MCDM solvers:
- `WSMSolver` (`src/dak_nivesh/mcdm_benchmark/algorithms/wsm.py`)
- `TOPSISSolver` (`src/dak_nivesh/mcdm_benchmark/algorithms/topsis.py`)
- `AHPTOPSISSolver` (`src/dak_nivesh/mcdm_benchmark/algorithms/ahp_topsis.py`)
- `PROMETHEEIISolver` (`src/dak_nivesh/mcdm_benchmark/algorithms/promethee.py`)
- `ELECTREIIISolver` (`src/dak_nivesh/mcdm_benchmark/algorithms/electre.py`)

The audit investigated:
1. **Normalization Integrity:** Zero-division traps, zero-variance handling, scaling fidelity.
2. **Edge Cases:** Single candidate ($m=1$), degenerate criteria ($n=1$), all-zero criteria values.
3. **Determinism & Tie-Breaking:** Reproducibility across platforms without hash randomization.
4. **Telemetry & Explainability Hooks:** Criterion contribution availability, decision traces, runtime/memory overhead.

---

## 2. Solver Code Reviews & Numerical Safeguards

### 2.1 Algorithm A1: `WSMSolver`
- **Location:** `src/dak_nivesh/mcdm_benchmark/algorithms/wsm.py`
- **Normalization Formula:** Linear min-max normalization.
  $$r_{ij} = \frac{x_{ij} - x_j^{\min}}{x_j^{\max} - x_j^{\min}} \quad (\text{Benefit}), \quad \frac{x_j^{\max} - x_{ij}}{x_j^{\max} - x_j^{\min}} \quad (\text{Cost})$$
- **Zero-Variance Guard:**
  Lines 78–85: If `diff <= 1e-9` ($x_j^{\max} \approx x_j^{\min}$), $r_{ij} = 1.0$. This prevents division-by-zero when all eligible schemes share identical values (e.g. 100.0 on sovereign safety).
- **Single Candidate Handling:**
  Lines 36–54: Special branch handles $m=1$, assigning score 100.0 and rank 1 without crashing.
- **Score Bounds:**
  Lines 87 and 92 strictly bound $r_{ij} \in [0.0, 1.0]$ and final utility score $\in [0.0, 100.0]$.
- **Tie-Breaking:**
  Line 106: `scored_alts.sort(key=lambda a: (-a.score, a.scheme_id))` guarantees deterministic ordering across runs.
- **Explainability:**
  Provides exact linear percentage contribution per criterion: `contrib = w_j * r_ij * 100.0`.
- **Verdict:** **EXEMPLARY IMPLEMENTATION.** Highly robust, defensive against numerical degeneracies.

---

### 2.2 Algorithm A2: `TOPSISSolver`
- **Location:** `src/dak_nivesh/mcdm_benchmark/algorithms/topsis.py`
- **Normalization Formula:** Vector Euclidean normalization.
  $$r_{ij} = \frac{x_{ij}}{\sqrt{\sum_{k=1}^m x_{kj}^2}}$$
- **Zero-Norm Guard:**
  Line 72: `r_ij = (matrix.scores[cid][k] / factor) if factor > 1e-9 else 0.0`.
- **Ideal Solutions:**
  Lines 76–90 compute positive-ideal and negative-ideal solutions per column with correct direction mapping (`BENEFIT` vs `COST`).
- **Separation & Closeness:**
  Line 102: `c_i = (d_minus / denom) if denom > 1e-9 else 0.5`. Bounded to $[0.0, 1.0]$.
- **Single Candidate Handling:**
  Lines 40–58 assign neutral score 50.0 ($C_i = 0.50$) and rank 1.
- **Tie-Breaking:**
  Line 129: `scored_alts.sort(key=lambda a: (-a.raw_metric, -a.score, a.scheme_id))`.
- **Explainability:**
  Outputs absolute Euclidean distance components $\Delta_{ij}^- = |v_{ij} - A_j^-|$.
- **Verdict:** **EXEMPLARY IMPLEMENTATION.** Conforms to standard Hwang & Yoon (1981) specification.

---

### 2.3 Algorithm A3: `AHPTOPSISSolver`
- **Location:** `src/dak_nivesh/mcdm_benchmark/algorithms/ahp_topsis.py`
- **Weight Derivation:**
  Implements Logarithmic Least Squares Method (LLSM / Geometric Mean) over $7 \times 7$ pairwise comparison matrix.
  $$\tilde{w}_j = \left( \prod_{k=1}^n a_{jk} \right)^{1/n}, \quad w_j = \frac{\tilde{w}_j}{\sum \tilde{w}_l}$$
- **Consistency Verification:**
  Calculates $\lambda_{\max}$, Consistency Index $CI = (\lambda_{\max} - n)/(n - 1)$, and Consistency Ratio $CR = CI / RI$.
  Asserts $CR < 0.10$ (standard Saaty consistency threshold). If $CR \ge 0.10$, logs fallback flag.
- **TOPSIS Delegation:**
  Instantiates underlying `TOPSISSolver` and injects AHP weights into decision matrix.
- **Verdict:** **SOUND IMPLEMENTATION.** Mathematically accurate. Note: Subject to TOPSIS rank reversal vulnerability in dense clusters.

---

### 2.4 Algorithm A4: `PROMETHEEIISolver`
- **Location:** `src/dak_nivesh/mcdm_benchmark/algorithms/promethee.py`
- **Preference Function:**
  Linear preference model with indifference threshold $q_j$ and preference threshold $p_j$ ($p_j > q_j$).
  $$P_j(a, b) = \begin{cases}
  0, & d_j \le q_j \\
  \frac{d_j - q_j}{p_j - q_j}, & q_j < d_j \le p_j \\
  1, & d_j > p_j
  \end{cases}$$
- **Flow Calculations:**
  - Leaving Flow: $\phi^+(a) = \frac{1}{m - 1} \sum_{b \ne a} \pi(a, b)$
  - Entering Flow: $\phi^-(a) = \frac{1}{m - 1} \sum_{b \ne a} \pi(b, a)$
  - Net Outranking Flow: $\phi(a) = \phi^+(a) - \phi^-(a) \in [-1, 1]$
- **Normalization for Interface Compatibility:**
  Maps net flow to percentage scale: $S(a) = 50.0 \times (1.0 + \phi(a)) \in [0.0, 100.0]$.
- **Single Candidate Handling:**
  Assigns $\phi(a) = 0.0$, score 50.0, rank 1.
- **Verdict:** **EXEMPLARY IMPLEMENTATION.** Conforms to Brans & Vincke (1985).

---

### 2.5 Algorithm A5: `ELECTREIIISolver`
- **Location:** `src/dak_nivesh/mcdm_benchmark/algorithms/electre.py`
- **Pseudocriteria Modeling:**
  Configures indifference $q_j$, preference $p_j$, and veto $v_j$ thresholds with validated monotonic ordering ($q_j \le p_j \le v_j$).
- **Concordance & Discordance:**
  Computes comprehensive concordance $C(a, b)$ and veto-activated discordance $d_j(a, b)$ per criterion.
- **Credibility Matrix:**
  Evaluates outranking credibility degree $S(a, b) \in [0, 1]$ with veto damping factors.
- **Distillation Algorithm:**
  Implements descending distillation ($\succ_D$) and ascending distillation ($\succ_A$) using discrimination threshold $s(\lambda) = \alpha + \beta \lambda$. Intersects both partial pre-orders to produce complete ranking.
- **Verdict:** **SOPHISTICATED IMPLEMENTATION.** Successfully captures Roy's outranking theory, though distillation ties occur naturally in discrete financial schemes.

---

## 3. Summary Assessment of Codebase Integrity

All five solver implementations were found to be:
1. **Free of Syntax or Logical Flaws:** Strict typing with Pydantic / dataclasses.
2. **Defensive against Numerical Exceptions:** Zero-division, zero-variance, and square roots of negative numbers are systematically prevented with epsilons ($10^{-9}$).
3. **Stateless & Thread-Safe:** Solvers hold no persistent scenario state across `execute()` invocations, enabling safe parallel evaluation.
4. **Deterministic:** Output rankings are reproducible across all runs.
