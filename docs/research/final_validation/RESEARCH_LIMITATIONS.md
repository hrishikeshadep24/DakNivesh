# Research Limitations & Epistemic Boundaries
**Project:** DakNivesh MCDM Benchmark Final Validation  
**Document ID:** LIMIT-FREEZE-2026-V1  
**Classification:** Scientific Methodology & Epistemic Limitations Statement  
**Date:** November 2026  
**Auditor:** Independent Research Auditor & Statistical Reviewer  

---

## 1. Executive Summary & Epistemic Humility

To preserve scientific integrity and prevent unjustified academic claims, this document explicitly articulates the methodological boundaries, data limitations, and epistemic assumptions governing the DakNivesh MCDM benchmark.

Every research paper originating from this benchmark must transparently disclose these eight fundamental limitations.

---

## 2. Detailed Methodological Limitations

### 2.1 Synthetic Scenario Population ($N = 177$)
* **Design:** The benchmark utilizes 177 synthetically generated citizen profiles stratified across 11 demographic cohorts (e.g. Young Accumulator, Pre-Retiree, Rural Daily Wage Earner, Parent of Girl Child).
* **Limitation:** While cohort parameters were calibrated against National Sample Survey Office (NSSO) household income brackets and Reserve Bank of India (RBI) financial inclusion reports, synthetic profiles cannot replicate the full behavioral and cash-flow complexity of real Indian households.
* **Real-World Gaps:** Real rural families frequently experience irregular seasonal cash flows (e.g. agricultural harvest cycles), informal private credit obligations, intra-household financial bargaining, and asymmetric digital literacy that are absent from static tabular vectors.

### 2.2 Deterministic Rule-Based Heuristic Reference Evaluator
* **Implementation:** Reference ground truth rankings were generated programmatically using `src/dak_nivesh/mcdm_benchmark/dataset/reference_protocol.py`.
* **Limitation:** The evaluator is a statutory heuristic proxy, **NOT an independent human expert panel**.
* **Epistemic Classification:** Under the four-tier epistemic hierarchy, this constitutes **Tier 3 (Domain-Rule Statutory Heuristic Proxy)**, not Tier 2 (Empirical Human Expert Consensus).
* **Consequence on Metrics:** Algorithms with sharp non-compensatory or outranking mechanisms (such as PROMETHEE II) achieve higher agreement with these rules (76.84%) because the heuristic proxy itself relies on discrete condition checks (e.g. *"if citizen has girl child under 10 $\rightarrow$ prioritize Sukanya Samriddhi Account"*). High proxy concordance reflects rule mimicry, not proven real-world optimality.

### 2.3 Absence of Live Human Expert Validation
* **Status:** No live human financial planners, SEBI-registered investment advisers (RIAs), Department of Posts (DoP) gazetted officers, or microfinance economists have validated the recommendations.
* **Prospective Protocol:** A formal, double-blind prospective human expert elicitation protocol has been authored ([`EXPERT_REVIEW_PROTOCOL_TEMPLATE.md`](../audit_v2/EXPERT_REVIEW_PROTOCOL_TEMPLATE.md)) with an accompanying blank data collection template (`blank_expert_review_template.csv`). This study is prospective and **has not yet been conducted**.

### 2.4 Lack of Empirical User-Study Evidence
* **Status:** No field trials, randomized controlled trials (RCTs), or interactive usability studies have been conducted with real citizens or frontline postal Gramin Dak Sevaks (GDS).
* **Limitation:** Claims regarding citizen trust, cognitive comprehension of TOPSIS relative closeness vs WSM percentage scores, or usability on low-cost smartphones cannot be asserted without formal human-subject empirical evidence.

### 2.5 Inherent Subjectivity of Composite Dimension Weights
* **Formulation:** The multi-dimensional evaluation rubric is defined as:
  $$S = 0.30 Q + 0.20 R + 0.15 E + 0.15 P + 0.10 C + 0.10 O$$
* **Limitation:** The weights assigned to Recommendation Quality (30%), Robustness (20%), Explainability (15%), Personalization & Fairness (15%), Computational Efficiency (10%), and Operational Reliability (10%) are researcher-defined evaluation priorities, **not objective scientific constants**.
* **Sensitivity:** If Explainability and Efficiency are weighted lower while raw proxy match is weighted higher, PROMETHEE II would rank higher than WSM. All conclusions regarding an "overall winner" are contingent upon this specific evaluation rubric.

### 2.6 Temporal Sensitivity to Sovereign Policy Revisions
* **Context:** Interest rates, loan eligibility rules, and deposit ceilings for Indian postal schemes are determined quarterly by the Ministry of Finance (Department of Economic Affairs).
* **Limitation:** Performance matrices reflect policy rates as of January 2025. If sovereign rates shift (e.g., Senior Citizen Savings Scheme rate adjusted from 8.2% to 7.8%), relative distances and outranking flows will dynamically alter.

### 2.7 Generalizability Beyond Sovereign Postal Products
* **Context:** DakNivesh specifically evaluates the 27 postal savings, insurance, pension, and social-security schemes administered by India Post.
* **Limitation:** In open retail finance, citizens compare post office schemes with commercial bank fixed deposits, equity mutual funds (SIPs), Sovereign Gold Bonds (SGB), and the National Pension System (NPS). Results from this benchmark cannot be generalized to unconstrained retail wealth management.

### 2.8 Cross-Category Product Comparison Boundaries
* **Context:** The scheme catalog spans three fundamentally distinct financial vehicles:
  1. Sovereign small savings schemes (e.g. PPF, SCSS, SSA, TD, RD, MIS, KVP, NSC)
  2. Postal Life Insurance and Rural Postal Life Insurance (e.g. PLI Suraksha, RPLI Gram Santosh)
  3. Micro-insurance and social security schemes (e.g. PMJJBY, PMSBY, APY)
* **Limitation:** Evaluating term life insurance or accidental disability cover on the same 7-criterion scale as a high-interest savings bond introduces conceptual trade-offs. Insurance schemes provide mortality protection, not capital accumulation. While statutory pre-filters gate these schemes by citizen goal, researchers must avoid claiming that a savings bond is "better" than a life insurance policy purely on financial return.
