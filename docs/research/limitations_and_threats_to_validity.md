# Threats to Validity and Research Limitations

## Abstract

This document outlines the methodological boundaries, theoretical assumptions, and threats to validity inherent in the MCDM comparative evaluation of Dak Nivesh. Documenting these limitations is essential for ensuring that publication claims remain scientifically honest, defensible, and methodologically sound.

---

## 1. Construct Validity

### 1.1 Absence of Real Customer Outcome "Ground Truth"
In financial advisory and multi-criteria decision analysis, there is **no external, objective ground truth** that proves one scheme recommendation is definitively "correct". A recommendation represents a mathematical compromise across conflicting criteria (yield, liquidity, safety, accessibility).
- *Implication*: An algorithm cannot be validated by "accuracy against ground truth". Consensus among algorithms reflects methodological overlap, not absolute truth.
- *Mitigation*: The evaluation explicitly focuses on **empirical stability**, **consensus rates**, **applicability**, and **explainability**, rather than claiming mathematical superiority.

### 1.2 Synthetic & Curated Scenarios
The 18 benchmark scenarios are carefully designed to represent real-world Indian demographic cohorts (senior citizens, girl child parents, low-income micro-savers, tax optimizers). However, they are curated by system architects rather than mined from post-office counter transaction logs.
- *Threat*: The distribution of preferences in our catalog may not mirror the exact empirical frequency of citizen queries across 1.5 lakh post offices.

---

## 2. Internal Validity

### 2.1 Candidate-Set Dependence & Rank Reversal in TOPSIS
TOPSIS relies on vector normalization:
$$r_{ij} = \frac{x_{ij}}{\sqrt{\sum_{k=1}^m x_{kj}^2}}$$
Because the denominator depends on all alternatives in the evaluated candidate pool, adding an irrelevant alternative or filtering out an unsuitable scheme changes the normalized values of all surviving candidates.
- *Threat*: TOPSIS is susceptible to **rank reversal**—an established phenomenon in MCDM literature where the relative order of alternatives $A$ and $B$ can invert when alternative $C$ is added or removed.
- *Mitigation*: Upstream statutory eligibility and suitability filtering are executed **prior** to TOPSIS evaluation, ensuring that candidate pools are deterministic and static for each session.

### 2.2 Sensitivity Perturbation Mechanics
The simplex perturbation method shifts the primary criterion by $\delta \in \{-0.10, -0.05, +0.05, +0.10\}$ and proportionally adjusts the remaining weights:
$$w_k' = \text{clamp}(w_k \cdot (1 + \delta), 0, 1), \quad w_j' = (1 - w_k') \cdot \frac{w_j}{\sum_{i \neq k} w_i}$$
- *Limitation*: This assumes directional perturbation along the primary axis. It does not evaluate simultaneous multi-dimensional random noise (e.g. Monte Carlo Dirichlet sampling), though it provides reproducible, deterministic sensitivity gradients.

---

## 3. Statistical Conclusion Validity

### 3.1 Small Candidate Pools ($n < 3$)
In public savings advisory, narrow statutory criteria often restrict the candidate pool to very few options:
- In `SCEN_02` (Girl Child Education), Sukanya Samriddhi Account (`PO_SSA`) is the sole earmarked statutory instrument ($n = 1$). All algorithms trivially agree on the winner.
- In `SCEN_03` and `SCEN_04`, exactly 2 schemes qualify ($n = 2$).
- *Statistical Artifact*: For $n = 1$, rank correlation is undefined ($\frac{0}{0}$). For $n = 2$, degrees of freedom $df = 0$, meaning Spearman $\rho$ can only take extreme values $\pm 1.0000$ with zero statistical power.
- *Mitigation*: Dak Nivesh explicitly flags $n \le 1$ as `NOT_APPLICABLE`, flags $n = 2$ as `LOW_POWER (n=2)`, and restricts aggregate correlation metrics strictly to scenarios where $n \ge 3$.

### 3.2 Sample Size Limitation (18 Scenarios)
With 18 scenarios, descriptive metrics (means, medians, percentages) are highly informative for architectural decisions. However, performing formal inferential hypothesis testing (such as paired t-tests or bootstrap confidence intervals) across 18 non-random scenarios would manufacture false statistical significance.
- *Reporting Standard*: All results are reported as **empirical descriptive evidence**, not inferential population statistics.

---

## 4. External Validity

### 4.1 Policy Snapshot & Quarterly Interest Rate Cycles
All evaluations are conducted against policy records effective as of `2024-06-01`. The Government of India (Ministry of Finance, Department of Economic Affairs) revises small savings interest rates on a quarterly basis.
- *Threat*: If interest rate spreads change significantly (e.g., if 5-Year Time Deposit rates rise above Senior Citizen Savings Scheme), optimal candidate orderings will shift.
- *Mitigation*: Temporal policy records are date-versioned in `PolicyRepository`, allowing the benchmark to be re-evaluated across historical or future policy dates.

### 4.2 Cognitive Feasibility of AHP in Field Deployments
AHP requires pairwise comparison intensities using Saaty's 1–9 fundamental scale. In research settings, structured questionnaires produce consistent matrices ($CR \le 0.10$). In rural postal branches with semi-literate citizens, eliciting 6 to 10 pairwise comparisons is often unviable.
- *Implication*: AHP is suited for specialized advisory, assisted financial counseling, or institutional research, rather than unassisted self-service kiosks.
