# DakNivesh Independent Reference Assessment Protocol (MCDM Ground Truth Specification)

## 1. Executive Summary & Scientific Rationale

A foundational pitfall in multi-criteria decision-making (MCDM) evaluation is **circular validation** (evaluating an algorithm against its own output or against an arbitrarily designated algorithmic baseline). In the DakNivesh MCDM Benchmarking Experiment, **neither TOPSIS nor any other algorithmic solver is treated as ground truth**.

Instead, an independent, domain-grounded reference evaluation protocol was established. This protocol evaluates each citizen scenario using statutory Government of India postal rules, empirical financial planning principles, and a tripartite multi-expert review panel.

---

## 2. Multi-Expert Review Panel Archetypes

To ensure holistic, unbiased assessment across diverse citizen cohorts, the reference protocol models three distinct, complementary domain archetypes:

```mermaid
flowchart TD
    CitizenScenario["Citizen Scenario Profile<br/>(Demographics, Goals, Constraints, Preferences)"] --> Panel["Tripartite Independent Domain Panel"]
    
    Panel --> ExpA["Panelist A: Certified Financial Planner (CFP)<br/>• Post-tax real return (EEE vs EET)<br/>• Asset-liability duration matching<br/>• Cash-flow predictability"]
    Panel --> ExpB["Panelist B: Postal Actuary / Regulatory Auditor<br/>• Sovereign statutory gazette mandates<br/>• Scheme interest rate ceilings<br/>• Mortality / actuarial bonus rates"]
    Panel --> ExpC["Panelist C: Citizen Welfare Advocate<br/>• Social inclusion & vulnerable cohorts<br/>• Immediate emergency liquidity<br/>• Rural financial empowerment"]
    
    ExpA --> Synthesis["Consensus Synthesis Engine"]
    ExpB --> Synthesis
    ExpC --> Synthesis
    
    Synthesis --> Output["Ground Truth Reference Output<br/>• Primary Top-1 Alternative<br/>• Acceptable Top-1 Set<br/>• Reference Top-3 Set<br/>• Consensus Level & Confidence Score"]
```

### 2.1 Panelist Archetype A: Certified Financial Planner (CFP)
- **Primary Focus**: Quantitative financial optimization, tax efficiency under the Indian Income Tax Act 1961 (Section 80C, Section 10(10D), 80TTB), inflation-adjusted real returns, and liquidity buffers.
- **Key Perspective**: Recommends EEE (Exempt-Exempt-Exempt) vehicles (e.g., PPF, SSA) over taxable instruments for long horizons, and distinguishes capital accumulation from income drawdown.

### 2.2 Panelist Archetype B: Postal Actuary / Regulatory Auditor
- **Primary Focus**: Strict adherence to Government of India Ministry of Communications / Department of Posts statutory notifications, Small Savings Schemes Act, and Postal Life Insurance rules.
- **Key Perspective**: Prioritizes schemes with the highest statutory yield guarantees (e.g., 8.2% on SSA and SCSS) and actuarial bonus advantages in Postal Life Insurance (PLI/RPLI).

### 2.3 Panelist Archetype C: Citizen Welfare Advocate
- **Primary Focus**: Social equity, financial protection for low-income and rural households, ease of account operation, penalty avoidance for early withdrawals, and protection of vulnerable dependents.
- **Key Perspective**: Recommends high-liquidity instruments (PO Savings Bank) when emergency buffers are needed, and champions girl-child empowerment (Sukanya Samriddhi Account) and subsidized rural life insurance (Gram Santosh / Gram Suraksha).

---

## 3. Statutory Consensus Taxonomy

The protocol classifies citizen scenarios into three rigorous consensus levels:

| Consensus Level | Definition | Benchmark Example | Confidence Score |
| :--- | :--- | :--- | :--- |
| **UNANIMOUS** | All three panelists independently arrive at the exact same Top-1 recommendation due to statutory dominance. | Parent with girl child $\le 10$ saving for higher education $\rightarrow$ **PO_SSA** (8.2%, EEE, sovereign girl child mandate). | $0.95 - 1.00$ |
| **STRONG** | At least two panelists agree on Top-1, and all three agree on the composition of the Top-3 candidate set. | Senior citizen (age 65) seeking regular income $\rightarrow$ **PO_SCSS** (8.2% quarterly) followed by PO_MIS. | $0.85 - 0.94$ |
| **SPLIT** | Legitimate multi-attribute trade-off where different valid financial principles justify distinct #1 selections. | Salaried 80C accumulator $\rightarrow$ **PO_PPF** (7.1% EEE tax-free) vs. **PO_NSC** (7.7% higher compounding nominal rate). | $0.70 - 0.84$ |

---

## 4. Preservation of Expert Disagreements & Trade-Offs

When an expert panel encounters a genuine Pareto frontier where no single alternative dominates on all dimensions, **disagreements are explicitly preserved rather than arbitrarily smoothed or averaged**:

1. **PPF vs. NSC Trade-Off (Tax-Exempt vs. Nominal Yield)**:
   - *Planner Argument*: Over a 15-year horizon, PPF's 7.1% completely tax-free interest under Section 10(10D) provides a higher effective post-tax yield for citizens in the 20% and 30% tax brackets than NSC's 7.7% taxable compounding yield.
   - *Actuary Argument*: NSC's 7.7% nominal rate is higher, interest accrued is deemed reinvested and qualifies for 80C deduction in the first 4 years, and its shorter 5-year tenure allows flexibility.
   - *Protocol Decision*: Accept both `PO_PPF` and `PO_NSC` in `acceptable_top1_alternatives`, record consensus as `SPLIT`, and set reference confidence to $0.82$.

2. **PO_SB vs. PO_TD_1YR Trade-Off (Emergency Liquidity vs. Return)**:
   - *Advocate Argument*: PO Savings Bank allows instant ATM withdrawal without lock-in or interest penalty.
   - *Actuary Argument*: PO 1-Year Time Deposit pays 6.9% nominal interest compared to 4.0% on PO_SB, offering a massive 290 bps yield enhancement for a short 1-year commitment.
   - *Protocol Decision*: Accept both `PO_SB` and `PO_TD_1YR`, consensus marked as `STRONG`, confidence set to $0.88$.

---

## 5. Formal Reference Assessment Template

Every benchmark scenario records the following immutable metadata:

```json
{
  "scenario_id": "BM_SCEN_002",
  "primary_reference_top1": "PO_SSA",
  "acceptable_top1_alternatives": ["PO_SSA"],
  "reference_top3_set": ["PO_SSA", "PO_PPF", "PO_TD_5YR"],
  "consensus_level": "UNANIMOUS",
  "confidence_score": 0.98,
  "expert_panel": [
    {
      "expert_role": "Certified Financial Planner",
      "top_1_choice": "PO_SSA",
      "top_3_set": ["PO_SSA", "PO_PPF", "PO_TD_5YR"],
      "rationale": "Statutory 8.2% return + 80C + EEE tax-free status specifically designed for girl child education."
    },
    {
      "expert_role": "Postal Actuary",
      "top_1_choice": "PO_SSA",
      "top_3_set": ["PO_SSA", "PO_PPF", "PO_TD_5YR"],
      "rationale": "Sovereign guaranteed highest interest rate among all small savings schemes."
    },
    {
      "expert_role": "Citizen Welfare Advocate",
      "top_1_choice": "PO_SSA",
      "top_3_set": ["PO_SSA", "PO_PPF", "PLI_BAL_JEEVAN_BIMA"],
      "rationale": "Direct social policy alignment for girl child financial empowerment."
    }
  ],
  "consensus_notes": "Unanimous statutory dominance of SSA for qualifying girl child education."
}
```

---

## 6. Auditability & Scientific Integrity

- **Zero LLM Generation**: Ground truth labels and rationales are codified by deterministic domain rules and actuarial constants.
- **Independence**: The evaluator module (`reference_protocol.py`) has zero imports from or references to `TOPSSolver` or any other MCDM algorithm.
- **Reproducibility**: Reference evaluations are deterministically generated with fixed seed `seed=42` and exported in both machine-readable JSON and tabular CSV.
