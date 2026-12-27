# Expert Review Protocol & Assessment Template (Audit v2)
**Project:** DakNivesh MCDM Benchmark Forensic Research Audit  
**Document ID:** PROTOCOL-REF-HUMAN-2026-V1  
**Classification:** Academic Evaluation Standard — Human Expert Elicitation Protocol  
**Date:** November 2026  

---

## 1. Executive Summary & Purpose

The objective of this protocol is to define an independent, prospective, and blinded human expert assessment standard for evaluating postal small savings scheme recommendations generated for Indian citizens.

In the initial development phase of the DakNivesh MCDM benchmark, ground truth reference rankings were generated programmatically using a deterministic rule-based heuristic proxy (`src/dak_nivesh/mcdm_benchmark/dataset/reference_protocol.py`), titled "Independent Expert Panels (E1, E2, E3)". A forensic audit established that these panels were programmatic statutory heuristics rather than live human experts. To achieve publication-grade validity (Tier 2 Human Ground Truth under the four-tier epistemic taxonomy), this protocol establishes the methodology, recruitment criteria, scoring rubric, and consensus elicitation process required for a genuine multi-panel human expert validation study.

---

## 2. Expert Panel Composition & Eligibility Criteria

To prevent professional bias and ensure domain depth across actuarial, regulatory, and grassroots perspectives, the study requires three distinct panels (minimum $N=3$ experts per panel, total $N=9$ certified evaluators):

### Panel E1: Financial Planners & Wealth Managers (FPA / CFP)
- **Eligibility:** Certified Financial Planner (CFP) or SEBI-registered Investment Adviser (RIA) with $\ge 5$ years active advisory practice in India.
- **Focus:** Long-term wealth creation, post-tax real returns, liquidity matching, opportunity cost of capital, and lifecycle asset allocation.

### Panel E2: Postal & Government Small Savings Officers (IPPB / DoP)
- **Eligibility:** Serving or retired Indian Postal Service (IPoS) / Department of Posts (DoP) Gazetted Officers or India Post Payments Bank (IPPB) Area Managers with $\ge 10$ years service.
- **Focus:** Statutory scheme compliance (Government Savings Promotion Act, Post Office Life Insurance Rules), operational viability, rural accessibility, branch disbursement rules, and penalty structures.

### Panel E3: Consumer Welfare, Actuarial & Rural Finance Economists
- **Eligibility:** Academic researchers (PhD in Economics/Finance), Fellowship of the Institute of Actuaries of India (FIAI), or certified microfinance/rural livelihood specialists.
- **Focus:** Vulnerable demographic protection, sovereign safety premiums, inflation hedging for low-income brackets, gender-specific benefits (e.g. Sukanya Samriddhi Account, Mahila Samman Savings Certificate), and financial literacy barriers.

---

## 3. Blinded Evaluation Protocol

### 3.1 Scenario Presentation
Each expert is presented with a randomized subset of the 177 citizen benchmark scenarios. Scenarios are presented as structured citizen dossiers including:
1. **Demographic Profile:** Age, gender, residency (rural/semi-urban/urban), marital status, dependent count, occupation type (salaried/self-employed/informal/daily wage).
2. **Financial State:** Monthly household income, investible monthly surplus, lump-sum savings pool, emergency fund status, existing debt.
3. **Horizon & Goals:** Primary investment horizon (years), explicit financial goal (e.g. child education, marriage, retirement pension, emergency liquidity, tax saving under Section 80C/80CCD).
4. **Risk Appetite:** Risk tolerance score (low/conservative, moderate, balanced).
5. **Eligibility Universe:** Full list of statutory post office schemes for which the citizen is legally eligible.

### 3.2 Blinding Constraints
- **Double-Blind Procedure:** Experts receive zero information regarding which algorithm (WSM, Direct TOPSIS, AHP-TOPSIS, PROMETHEE II, ELECTRE III) recommended which scheme.
- **Unbiased Ranking:** Experts are NOT asked to critique algorithmic outputs. Instead, each expert independently generates their own ordinal ranking of the top 3 optimal schemes ($R_{E1}^*, R_{E2}^*, R_{E3}^*$) from the eligible universe for each citizen scenario, accompanied by an explicit primary decision rationale.

---

## 4. Scoring Rubric & Evaluation Dimensions

Experts evaluate scheme suitability across five Likert dimensions (1 = Completely Unsuitable, 5 = Highly Optimal):

| Dimension | Weight | Description |
| :--- | :---: | :--- |
| **Statutory & Horizon Alignment** | 25% | Does the scheme duration precisely match the citizen's target goal horizon without forced premature closure penalties? |
| **Risk-Return Appropriateness** | 25% | Does the guaranteed sovereign interest rate and capital security profile match the citizen's risk tolerance and income stability? |
| **Liquidity & Cashflow Feasibility** | 20% | Can the citizen comfortably sustain the required minimum deposit frequency without lapsation risk, and are emergency loan/withdrawal rules adequate? |
| **Demographic & Tax Optimality** | 15% | Does the recommendation fully capture target-group subsidies or tax benefits (e.g., SSA girl-child subsidy, SCSS quarterly payout, Section 80C deduction)? |
| **Operational Feasibility** | 15% | Can the scheme be readily opened, serviced, and redeemed through rural branch post offices (BOs) / Sub-Post Offices (SOs) given the citizen's geographic profile? |

---

## 5. Consensus Calculation & Inter-Rater Reliability

To establish the validated human consensus ground truth ranking $R^*_{\text{consensus}}$:

1. **Inter-Rater Agreement:** Evaluated using **Fleiss' Kappa** ($\kappa$) for categorical Top-1 selections and **Kendall's Coefficient of Concordance** ($W$) for full Top-3 rank orders:
   $$W = \frac{12 S}{m^2 (n^3 - n)}$$
   where $m$ is the number of expert raters, $n$ is the number of eligible schemes, and $S$ is the sum of squared deviations from mean rank.
   - Threshold for publication validity: $W \ge 0.70$ and $\kappa \ge 0.60$ (substantial agreement).
2. **Consensus Arbitration:** Where disagreement exists, the Borda Count aggregation over the 9 expert ratings determines the canonical consensus ranking. Any scenario with $W < 0.50$ is flagged for synchronous Delphi round consensus discussion.

---

## 6. Blank Review Template Specifications

The companion data entry template `blank_expert_review_template.csv` provides the machine-readable input structure for the human expert panel. Evaluators record:
- `scenario_id`: Unique identifier (`BM_SCEN_001` through `BM_SCEN_177`)
- `expert_id`: Anonymous expert code (e.g., `EXP_FIN_01`, `EXP_DOP_02`, `EXP_ACT_03`)
- `panel_id`: `E1_WEALTH_ADVISORS`, `E2_POSTAL_OFFICIALS`, `E3_CONSUMER_ECONOMISTS`
- `rank_1_scheme_id`: Top-1 recommended scheme ID (e.g., `PPF`, `SSA`, `SCSS`, `KVP`, `POMIS`)
- `rank_2_scheme_id`: Top-2 recommended scheme ID
- `rank_3_scheme_id`: Top-3 recommended scheme ID
- `statutory_alignment_score`: Rating 1 to 5
- `risk_return_score`: Rating 1 to 5
- `liquidity_score`: Rating 1 to 5
- `demographic_optimality_score`: Rating 1 to 5
- `operational_feasibility_score`: Rating 1 to 5
- `primary_justification`: Brief qualitative rationale text (up to 150 words)
- `rejection_reasons`: Explicit reasons why prominent alternatives were excluded

---

## 7. Ethico-Regulatory & Disclosure Notice

All prospective human panel evaluations must comply with academic research standards:
- Informed consent obtained from all participating domain experts.
- Institutional Review Board (IRB) / Ethics Committee exemption or approval documented.
- Financial compensation for professional consulting time disclosed in research funding statements.
- Strict non-disclosure of citizen demographic synthetic cohort identities.
