# Research Limitations, Epistemic Validity & Academic Readiness (Audit v2)
**Project:** DakNivesh MCDM Benchmark Forensic Research Audit  
**Document ID:** LIMIT-VAL-REPORT-2026-V2  
**Classification:** Epistemic Taxonomy, Research Ethics & Academic Validity  
**Date:** November 2026  

---

## 1. Executive Summary & Epistemic Classification

A rigorous scientific paper must maintain transparent epistemic humility regarding what has been mathematically proven, what has been empirically observed, and what remains a proxy assumption.

The initial benchmark implementation inadvertently labeled programmatic rule-based heuristic functions as "Independent Expert Panels (E1, E2, E3)". This forensic audit explicitly rectifies this misattribution, categorizes the benchmark evidence under a formal Four-Tier Epistemic Hierarchy, evaluates threats to internal and external validity, and delivers an objective Academic Publication Readiness Verdict.

---

## 2. The Four-Tier Epistemic Hierarchy of MCDM Ground Truth

In Multi-Criteria Decision-Making (MCDM), "ground truth" does not exist in nature; optimal choice is inherently subjective and preference-dependent. We establish a four-tier classification to govern scientific claims:

```
+-------------------------------------------------------------------------+
| TIER 1: Mathematical Axiomatic Truth                                    |
| (Formal proofs of Monotonicity, Scale Invariance, IIA Compliance, Pareto) |
+-------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------+
| TIER 2: Empirical Human Expert Consensus                                |
| (Double-blind prospective elicitation from certified financial planners, |
| postal officers, and economists with verified inter-rater concordance)   |
+-------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------+
| TIER 3: Domain-Rule Statutory Heuristic Proxy                           |
| (Deterministic programmatic rules encoding government savings statutes,  |
| tax laws, scheme tenures, and eligibility gates)                         |
+-------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------+
| TIER 4: Self-Referential Algorithmic Consensus                          |
| (Evaluating an MCDM solver against its own objective function or another|
| algorithm's output without external statutory grounding)                |
+-------------------------------------------------------------------------+
```

### Current Status of DakNivesh MCDM Benchmark:
- **Tier 1 (Mathematical Proofs):** **ACHIEVED.** Normalization proofs, zero-variance stability guards, and hand-calculated matrix verifications are fully verified.
- **Tier 2 (Human Expert Panels):** **NOT YET CONDUCTED (PROSPECTIVE).** A comprehensive human evaluation protocol and blank data collection template have been authored (`docs/research/audit_v2/EXPERT_REVIEW_PROTOCOL_TEMPLATE.md`).
- **Tier 3 (Statutory Heuristic Proxy):** **CURRENT OPERATIONAL BASELINE.** The 177 reference ground truth rankings are deterministic statutory rule proxies implemented in `dataset/reference_protocol.py`.
- **Tier 4 (Self-Referential):** **AVOIDED.** The benchmark does NOT use an algorithm to score itself.

---

## 3. Threats to Internal Validity

### 3.1 Heuristic Proxy Alignment Bias
- **Description:** The statutory heuristic proxy in `reference_protocol.py` relies on targeted condition checks (e.g., if citizen has girl child under 10 $\rightarrow$ prioritize `SSA`; if senior citizen needing quarterly income $\rightarrow$ prioritize `SCSS`).
- **Impact on Evaluation:** Algorithms with strong non-compensatory or outranking dynamics (such as PROMETHEE II) achieve higher agreement with these rules (76.84%) than compromise methods (TOPSIS 49.15%) because the heuristic proxy itself mimics a discrete lexicographic rule.
- **Scientific Mitigation:** The aggregate composite score balances proxy match ($30\%$) with axiomatic robustness ($20\%$), explainability ($15\%$), and computational efficiency ($10\%$) to prevent overfitting to the heuristic proxy.

### 3.2 Weight Perturbation Boundary
- **Description:** Robustness was tested using uniform $\pm 10\%$ weight jitter.
- **Limitation:** In real-world citizen advisory sessions, citizen weights may exhibit non-linear shocks or extreme shifts (e.g. catastrophic health expense suddenly increasing liquidity priority by $+50\%$).
- **Mitigation:** Extreme boundary edge cases ($N=16$) and conflicting priority scenarios ($N=17$) are included in the 177-scenario suite to evaluate extreme trade-offs.

### 3.3 Product Homogeneity & Clustered Alternatives
- **Description:** Postal Life Insurance (PLI) and Rural Postal Life Insurance (RPLI) offer 10 schemes with similar payout structures, identical sovereign guarantees, and minor premium differences.
- **Impact:** Clustered points in 7D criteria space produce near-tied scores ($|\Delta| < 10^{-6}$), triggering rank reversals under Euclidean norm shifts (37.29% in AHP-TOPSIS).

---

## 4. Threats to External Validity

### 4.1 Synthetic Cohort Realism
- **Description:** Scenarios were synthetically generated across 11 archetypal cohorts to span demographic and financial diversity.
- **Limitation:** Real Indian rural and semi-urban households often operate with informal, seasonal income (e.g. agricultural harvest cycles), multi-generational dependent structures, and varying levels of digital literacy that cannot be fully captured in static tabular vectors.
- **Mitigation:** Cohort parameters were calibrated against National Sample Survey (NSSO) and RBI financial inclusion survey benchmarks.

### 4.2 Product Universe Boundary
- **Description:** The benchmark evaluates the 23 core small savings schemes and postal life insurance policies administered by India Post.
- **Limitation:** In an open wealth advisory landscape, post office schemes compete with commercial bank fixed deposits, mutual fund systematic investment plans (SIPs), Sovereign Gold Bonds (SGB), and government social security schemes (PMSBY, PMJJBY, APY).
- **Justification:** India Post's statutory mandate focuses on sovereign small savings; isolating this domain provides exact statutory boundaries.

---

## 5. Academic Publication Readiness Verdict

### Verdict: **CONDITIONALLY READY**

#### Path A: Immediate Submission as an Applied Systems & Decision Engineering Paper
- **Target Venues:** *Decision Support Systems*, *IEEE Transactions on Engineering Management*, *Computers & Industrial Engineering*, or *Expert Systems with Applications*.
- **Required Framing:**
  1. Clearly declare the evaluation baseline as a **Statutory Rule-Based Heuristic Benchmark (Tier 3)**, derived from India Post statutory operating guidelines.
  2. Fully disclose that human expert panel validation is prospective, referencing the provided protocol template.
  3. Frame the paper's primary contributions around:
     * First comprehensive multi-criteria decision benchmarking across all 23 Indian postal small savings schemes.
     * Mathematical discovery and empirical quantification of AHP-TOPSIS rank reversals ($37.29\%$) in clustered financial catalogs.
     * Trade-off analysis between WSM (provable stability, explainability) and PROMETHEE II (high rule concordance, opacity).
     * Decoupling MCDM scheme ranking from portfolio capital allocation.
- **Verdict:** **READY FOR SUBMISSION UNDER PATH A.**

#### Path B: Submission to Flagship Operational Research Journals
- **Target Venues:** *European Journal of Operational Research (EJOR)* or *Management Science*.
- **Requirement:** Must execute the prospective human expert panel study ($N \ge 9$ certified experts across Panels E1, E2, E3) as specified in `docs/research/audit_v2/EXPERT_REVIEW_PROTOCOL_TEMPLATE.md` to establish Tier 2 Ground Truth before final submission.
- **Verdict:** **CONDITIONALLY READY PENDING HUMAN PANEL DATA.**
