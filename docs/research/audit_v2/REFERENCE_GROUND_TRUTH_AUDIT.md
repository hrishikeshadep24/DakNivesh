# DakNivesh Forensic Audit of Reference Ground Truth & Human Expert Claims

## 1. Executive Summary & Epistemic Verdict

In academic research, the integrity of the ground-truth benchmark determines the validity of all downstream evaluation metrics (such as Top-1 Agreement, Top-3 Relevance, and NDCG@3).

### The Epistemic Audit Verdict:
> **CRITICAL AUDIT FINDING**: 
> The reference labels in `src/dak_nivesh/mcdm_benchmark/dataset/reference_protocol.py` **were not created by live, independent human experts**. They are **deterministic, programmatic heuristic rules** encoded directly in Python code.
> 
> Presenting these labels in an academic paper as an "Independent Domain Review Panel" constitutes an **epistemic misrepresentation**. In this audit, all reference-agreement metrics are formally reclassified as **"Domain-Rule Statutory Heuristic Proxy Alignment (Tier 3)"**, and genuine human expert agreement is officially designated as **"NOT YET VALIDATED (Pending Live Expert Panel Study)"**.

---

## 2. Epistemic Classification of Research Data

To adhere strictly to academic standards, the DakNivesh benchmark data must be classified according to the following 5-tier taxonomy:

```mermaid
graph TD
    T1["Tier 1: Actual User-Study Observations<br/>(Live post office counter transactions, real citizen feedback)<br/>STATUS: Not collected in this lab benchmark"]
    T2["Tier 2: Independent Human Expert Assessments<br/>(Blind review by certified financial planners, actuaries, advocates)<br/>STATUS: NOT YET VALIDATED (Protocol & Template Designed)"]
    T3["Tier 3: Domain-Rule Statutory Heuristic Proxies<br/>(Deterministic reference rules derived from GoI gazettes & tax law)<br/>STATUS: FULLY IMPLEMENTED & AUDITED IN BENCHMARK"]
    T4["Tier 4: Synthetic Citizen Profiles<br/>(Deterministically generated personas with fixed random seeds)<br/>STATUS: 177 VALIDATED PROFILES ACROSS 11 COHORTS"]
    T5["Tier 5: Programmatically Generated Algorithmic Outputs<br/>(Raw solver rankings from WSM, TOPSIS, PROMETHEE, ELECTRE)<br/>STATUS: FULLY COMPUTED & AUDITED"]
    
    T4 --> T3
    T3 --> T5
```

### 2.1 What the Current Reference Protocol Actually Is:
In `src/dak_nivesh/mcdm_benchmark/dataset/reference_protocol.py`:
- `ReferenceProtocolEvaluator.evaluate_scenario_reference()` executes deterministic `if/elif` logic:
  - If a girl child $\le 10$ is present and goal is `CHILD_EDUCATION` $\rightarrow$ assign `PO_SSA` as Top-1.
  - If citizen is $\ge 60$ and seeks regular income $\rightarrow$ assign `PO_SCSS` as Top-1.
  - If liquidity requirement is `HIGH` $\rightarrow$ assign `PO_SB` / `PO_TD_1YR` as Top-1.
  - If tax saving is needed over long horizon $\rightarrow$ assign `PO_PPF` / `PO_NSC` as Top-1.
- The `ExpertAssessment` objects ("Certified Financial Planner", "Postal Actuary", "Citizen Welfare Advocate") are **hardcoded mock persona structures** instantiated by the script to document the statutory rationales.
- **Independence Audit**: The reference protocol **is independent of TOPSIS** (it contains zero calls to `TOPSSolver` and does not use vector normalization or Euclidean distance). Therefore, it avoids circular algorithmic validation.
- **Limitation**: It remains a **heuristic rule-based surrogate**, not an empirical consensus of human experts.

---

## 3. Necessary Re-labeling of Published Metrics

In all subsequent reports, papers, and tables:
1. **"Top-1 Expert Agreement"** must be re-labeled as:
   $$\text{Top-1 Statutory Rule Agreement (Proxy)}$$
2. **"Top-3 Relevance"** must be re-labeled as:
   $$\text{Top-3 Statutory Heuristic Relevance (Proxy)}$$
3. **"NDCG@3"** must be annotated with the disclosure:
   $$\text{NDCG@3 evaluated against statutory reference proxy grades } (3, 2, 1, 0)$$

---

## 4. Live Human Expert Review Protocol & Template

To bridge the gap between Tier 3 (Statutory Rule Proxy) and Tier 2 (Genuine Independent Expert Validation), a formal double-blind review protocol and standardized collection template have been established.

### 4.1 Panel Composition Requirements
- **Panelist 1 (CFP)**: Certified Financial Planner (minimum 5 years of retail wealth management experience).
- **Panelist 2 (Actuary)**: Associate/Fellow of the Institute of Actuaries of India (IAI) or Department of Posts gazetted regulatory auditor.
- **Panelist 3 (Advocate)**: Senior representative from a consumer financial protection NGO or citizen legal aid society.

### 4.2 Reviewer Blinding & Separation
- Reviewers are provided with the citizen scenario profile (demographics, financial amount, liquidity need, target horizon, statutory constraints) without any algorithm labels, scores, or rankings.
- Reviewers evaluate each scenario independently without cross-consultation.
- Inter-rater reliability must be calculated using **Fleiss' Kappa ($\kappa$)** across the three reviewers before aggregating consensus.
