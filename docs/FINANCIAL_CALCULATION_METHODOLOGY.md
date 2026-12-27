# DakNivesh Financial Calculation Methodology & Actuarial Specification

## 1. Core Architectural Invariants

The financial calculation layer in **DakNivesh** adheres to four strict architectural principles:

1. **Authoritative Backend Provenance:** All financial projections, cashflow schedules, interest figures, and maturity valuations originate exclusively from dedicated calculators in `src/dak_nivesh/financial_engine/calculators/`. Frontend components render API responses verbatim with **zero synthetic interest calculations or compounding formulas**.
2. **Behavioral Differentiation:** Financial products are categorized into strict **Product Behavior Classes**. No generic fixed-deposit calculation is ever applied to an unmodeled scheme, insurance policy, or recurring commitment.
3. **Strict Non-Double-Counting:** In periodic payout schemes (MIS, SCSS, TD), distributed interest cash flows are strictly separated from returned principal. Total economic value ($P + \text{Interest}$) is never conflated with terminal maturity proceeds ($P$).
4. **Actuarial and Pension Integrity:** Postal Life Insurance (PLI), Rural Postal Life Insurance (RPLI), and Atal Pension Yojana (APY) are treated as insurance indemnity and defined-benefit pension instruments. The engine returns structured statutory schedules marked `INFORMATIONAL` rather than fabricating deposit returns.

---

## 2. Product Behavior Classes & Scheme Mapping

Every one of the 27 canonical schemes is registered in `CALCULATOR_REGISTRY` (`src/dak_nivesh/financial_engine/calculators/__init__.py`) under an authoritative behavior class:

```mermaid
flowchart TD
    Universe["27 Canonical Postal Schemes"]
    
    Universe --> C1["PERIODIC_PAYOUT (6 Schemes)"]
    Universe --> C2["LUMP_SUM_ACCUMULATION (2 Schemes)"]
    Universe --> C3["FLEXIBLE_ANNUAL (2 Schemes)"]
    Universe --> C4["RECURRING_CONTRIBUTION (1 Scheme)"]
    Universe --> C5["FLEXIBLE_ON_DEMAND (1 Scheme)"]
    Universe --> C6["INSURANCE_INDEMNITY (14 Schemes)"]
    Universe --> C7["PENSION_BENEFIT (1 Scheme)"]

    C1 --> C1_List["PO_TD_1YR, PO_TD_2YR, PO_TD_3YR, PO_TD_5YR, PO_MIS, PO_SCSS"]
    C2 --> C2_List["PO_NSC, PO_KVP"]
    C3 --> C3_List["PO_PPF, PO_SSA"]
    C4 --> C4_List["PO_RD"]
    C5 --> C5_List["PO_SB"]
    C6 --> C6_List["PLI (6), RPLI (6), PMJJBY, PMSBY"]
    C7 --> C7_List["SOC_SEC_APY"]
```

---

## 3. Mathematical Specifications by Scheme

### 3.1 Post Office Monthly Income Scheme (`PO_MIS`)
- **Behavior Class:** `ProductBehaviorClass.PERIODIC_PAYOUT`
- **Tenure:** 5 Years (60 Months).
- **Statutory Limits:** Min ₹1,000; Max ₹9,00,000 (Single) / ₹15,00,000 (Joint). Multiples of ₹1,000.
- **Interest Mechanism:** Simple monthly interest payout at gazetted rate $r$ (currently 7.40% p.a.).

**Formulas:**
$$\text{Monthly Payout} = \text{round}\left(\frac{P \cdot r}{12}, 2\right)$$
$$\text{Annual Payout} = \text{round}(\text{Monthly Payout} \cdot 12, 2)$$
$$\text{Total Interest Over 5 Years} = \text{round}(\text{Monthly Payout} \cdot 60, 2)$$
$$\text{Maturity Proceeds Returned} = P$$
$$\text{Total Economic Value} = P + \text{Total Interest Over 5 Years}$$

**Accounting Distinction:** At Year 5 maturity, the investor receives their original principal $P$ back. The cumulative ₹ payouts received monthly across the 60 months are tracked as `total_payout_received_inr`.

---

### 3.2 Senior Citizen Savings Scheme (`PO_SCSS`)
- **Behavior Class:** `ProductBehaviorClass.PERIODIC_PAYOUT`
- **Tenure:** 5 Years (extendable by 3 years upon application).
- **Statutory Limits:** Min ₹1,000; Max ₹30,00,000 cumulative across all accounts per citizen. Multiples of ₹1,000.
- **Interest Mechanism:** Simple quarterly interest payout at gazetted rate $r$ (currently 8.20% p.a.).

**Formulas:**
$$\text{Quarterly Payout} = \text{round}\left(\frac{P \cdot r}{4}, 2\right)$$
$$\text{Annual Payout} = \text{round}(\text{Quarterly Payout} \cdot 4, 2)$$
$$\text{Total Interest Over 5 Years} = \text{round}(\text{Quarterly Payout} \cdot 20, 2)$$
$$\text{Maturity Proceeds Returned} = P$$
$$\text{Total Economic Value} = P + \text{Total Interest Over 5 Years}$$

---

### 3.3 Post Office Time Deposit Accounts (`PO_TD_1YR`, `PO_TD_2YR`, `PO_TD_3YR`, `PO_TD_5YR`)
- **Behavior Class:** `ProductBehaviorClass.PERIODIC_PAYOUT`
- **Tenures:** 1, 2, 3, or 5 Years.
- **Statutory Limits:** Min ₹1,000; No maximum ceiling. Multiples of ₹100.
- **Interest Mechanism:** Compounded quarterly per statutory rules, but paid/credited annually to the investor's linked savings account.

**Effective Annual Compounding Formula:**
$$r_{\text{eff}} = \left(1 + \frac{r}{4}\right)^4 - 1$$
$$\text{Annual Interest Credited} = \text{round}(P \cdot r_{\text{eff}}, 2)$$
$$\text{Total Interest Paid} = \text{round}(\text{Annual Interest} \cdot T, 2)$$
$$\text{Maturity Proceeds Returned} = P$$
$$\text{Total Economic Value} = P + \text{Total Interest Paid}$$

*Tax Note:* Only the 5-Year Time Deposit (`PO_TD_5YR`) qualifies for tax deduction under Section 80C. 1Y, 2Y, and 3Y Time Deposits do not offer 80C benefits.

---

### 3.4 National Savings Certificate (VIII Issue) (`PO_NSC`)
- **Behavior Class:** `ProductBehaviorClass.LUMP_SUM_ACCUMULATION`
- **Tenure:** 5 Years (60 Months).
- **Statutory Limits:** Min ₹1,000; No maximum ceiling. Multiples of ₹100.
- **Interest Mechanism:** Annual compounding (currently 7.70% p.a.). Interest is deemed reinvested for Years 1 through 4 and qualifies for Section 80C deduction; interest earned in Year 5 is taxable.

**Compounding Formula:**
$$\text{Balance}_0 = P$$
$$\text{Balance}_y = \text{Balance}_{y-1} \cdot (1 + r), \quad \text{for } y \in \{1, 2, 3, 4, 5\}$$
$$\text{Maturity Proceeds} = \text{round}(P \cdot (1 + r)^5, 2)$$
$$\text{Total Cumulative Interest} = \text{Maturity Proceeds} - P$$
$$\text{Periodic Payouts Received} = ₹0.00 \quad (\text{all proceeds paid at terminal maturity})$$

---

### 3.5 Kisan Vikas Patra (`PO_KVP`)
- **Behavior Class:** `ProductBehaviorClass.LUMP_SUM_ACCUMULATION`
- **Tenure:** 115 Months (9 Years and 7 Months).
- **Statutory Limits:** Min ₹1,000; No maximum ceiling. Multiples of ₹1,000.
- **Statutory Rule:** Guaranteed sovereign doubling certificate ($M = 2 \cdot P$).

**Formulas:**
$$\text{Maturity Proceeds} = 2 \cdot P$$
$$\text{Total Interest Earned} = P$$
$$\text{Effective Annual Growth Rate} = 2^{\frac{12}{115}} - 1 \approx 7.50\% \text{ p.a.}$$
$$\text{Periodic Payouts Received} = ₹0.00$$

---

### 3.6 5-Year Recurring Deposit (`PO_RD`)
- **Behavior Class:** `ProductBehaviorClass.RECURRING_CONTRIBUTION`
- **Tenure:** 60 Months (5 Years).
- **Statutory Limits:** Min ₹100 per month; No maximum ceiling. Multiples of ₹10.
- **Compounding Rule:** Quarterly compounding per National Savings Recurring Deposit Rules, 2019.

**Installment-by-Installment Compounding Formulation:**
Each monthly installment $R$ deposited at month $m \in \{1, 2, \dots, 60\}$ compounds quarterly for $(61 - m)$ months:

$$\text{Maturity Value } M = \sum_{m=1}^{60} R \cdot \left(1 + \frac{r}{4}\right)^{\frac{61 - m}{3}}$$
$$\text{Total Principal Invested} = 60 \cdot R$$
$$\text{Total Interest Earned} = M - 60 \cdot R$$

---

### 3.7 Public Provident Fund (`PO_PPF`)
- **Behavior Class:** `ProductBehaviorClass.FLEXIBLE_ANNUAL`
- **Tenure:** 15 Years statutory lock-in (extendable in 5-year blocks).
- **Statutory Limits:** Min ₹500/year; Max ₹1,50,000/year per individual. Multiples of ₹50.
- **Tax Classification:** Triple Exempt-Exempt-Exempt (EEE) under Section 80C and Section 10(11).
- **Compounding Rule:** Annual compounding at quarterly gazetted floating rate (currently 7.10% p.a.). Interest calculated on lowest balance between the 5th and end of each month.

---

### 3.8 Sukanya Samriddhi Account (`PO_SSA`)
- **Behavior Class:** `ProductBehaviorClass.FLEXIBLE_ANNUAL`
- **Tenure:** 21 Years from account opening (contributions required for first 15 years).
- **Statutory Limits:** Min ₹250/year; Max ₹1,50,000/year per girl child. Multiples of ₹50.
- **Tax Classification:** Triple Exempt-Exempt-Exempt (EEE) under Section 10(11A) and Section 80C.
- **Compounding Rule:** Annual compounding at highest small savings rate (currently 8.20% p.a.).

---

### 3.9 Post Office Savings Account (`PO_SB`)
- **Behavior Class:** `ProductBehaviorClass.FLEXIBLE_ON_DEMAND`
- **Tenure:** Open-ended on demand.
- **Statutory Limits:** Min balance ₹500; No maximum balance.
- **Interest Mechanism:** 4.00% p.a. calculated on minimum balance between the 10th and end of each month, credited annually.
- **Tax Classification:** Interest exempt up to ₹10,000 per financial year under Section 80TTA (₹50,000 for senior citizens under Section 80TTB).

---

## 4. Informational Scheme Benefit Specifications

The 15 insurance and pension schemes are modeled through `InformationalBenefitCalculator` without synthetic compounding:

### 4.1 Postal Life Insurance (PLI) & Rural Postal Life Insurance (RPLI)
Operated directly by the Directorate of Postal Life Insurance:
- **Sum Assured Limits:**
  - PLI: ₹20,000 to ₹50,00,000.
  - RPLI: ₹10,000 to ₹10,00,000.
- **Declared Simple Reversionary Bonus (per ₹1,000 Sum Assured per annum):**
  - Whole Life Assurance (`PLI_SURAKSHA` / `RPLI_GRAM_SURAKSHA`): ₹76 (PLI) / ₹65 (RPLI).
  - Endowment Assurance (`PLI_SANTOSH` / `RPLI_GRAM_SANTOSH`): ₹52 (PLI) / ₹50 (RPLI).
  - Anticipated Endowment (`PLI_SUMANGAL` / `RPLI_GRAM_SUMANGAL`): ₹48 (PLI) / ₹45 (RPLI).
- **Terminal Benefits:**
  $$\text{Death Benefit} = \text{Sum Assured} + \text{Accrued Reversionary Bonus}$$
  $$\text{Endowment Maturity} = \text{Sum Assured} + \text{Accrued Bonus}$$
- **Tax Relief:** Deductible under Section 80C; maturity proceeds completely exempt under Section 10(10D).

### 4.2 Atal Pension Yojana (`SOC_SEC_APY`)
- **Behavior Class:** `ProductBehaviorClass.PENSION_BENEFIT`
- **Eligibility:** Indian citizens aged 18 to 40 years.
- **Guaranteed Pension:** Guaranteed monthly pension of ₹1,000, ₹2,000, ₹3,000, ₹4,000, or ₹5,000 from age 60 until death.
- **Spousal & Nominee Benefit:** 100% pension continues to spouse upon subscriber death; return of complete pension corpus (₹1.7 Lakh to ₹8.5 Lakh) to nominee upon spouse's death.

### 4.3 Pradhan Mantri Jeevan Jyoti Bima Yojana (`SOC_SEC_PMJJBY`) & PMSBY (`SOC_SEC_PMSBY`)
- **PMJJBY:** ₹436/year premium; ₹2,00,000 renewable term life death cover.
- **PMSBY:** ₹20/year premium; ₹2,00,000 accidental death/permanent total disability cover (₹1,00,000 permanent partial disability).

---

## 5. Non-Double-Counting Cashflow Contract

To protect citizens from misleading financial dashboards, every `SchemeFinancialOutcome` strictly partitions cash flows:

| Data Field | Economic Definition | Behavior in `PO_MIS` (₹9,00,000 @ 7.4%) | Behavior in `PO_NSC` (₹1,00,000 @ 7.7%) |
| :--- | :--- | :--- | :--- |
| `invested_principal_inr` | Initial principal deployed | ₹9,00,000.00 | ₹1,00,000.00 |
| `active_balance_inr` | Capital currently held in sovereign vault | ₹9,00,000.00 | ₹1,00,000.00 |
| `total_payout_received_inr` | Sum of all interim periodic cash distributions paid to user | ₹3,33,000.00 (60 monthly payouts) | ₹0.00 (no interim payouts) |
| `maturity_principal_returned_inr`| Original principal returned at account maturity | ₹9,00,000.00 | ₹1,00,000.00 |
| `maturity_proceeds_inr` | Net funds disbursed at terminal maturity date | ₹9,00,000.00 | ₹1,44,903.00 (Principal + Interest) |
| `total_economic_value_inr` | Total lifecycle economic wealth created ($P + \sum \text{Interest}$) | ₹12,33,000.00 | ₹1,44,903.00 |

### Invariant Equations Enforced by Test Suite:
1. For Periodic Payouts (`PO_MIS`, `PO_SCSS`, `PO_TD`):
   $$\text{total\_economic\_value\_inr} = \text{invested\_principal\_inr} + \text{total\_payout\_received\_inr}$$
   $$\text{maturity\_proceeds\_inr} == \text{maturity\_principal\_returned\_inr} == \text{invested\_principal\_inr}$$
2. For Accumulation Certificates (`PO_NSC`, `PO_KVP`):
   $$\text{total\_payout\_received\_inr} == 0.0$$
   $$\text{maturity\_proceeds\_inr} == \text{total\_economic\_value\_inr} == \text{invested\_principal\_inr} + \text{projected\_interest\_earned\_inr}$$

---

## 6. Verification and Regression Testing

The methodology is verified by:
1. `tests/test_phase_9_2_financial_integration.py` (33 tests validating exact closed-form calculations across all 27 schemes, headroom deductions, existing holdings, and timeline projections).
2. `tests/test_financial_calculators.py` (22 tests validating compounding precision and leap-year boundaries).
3. Live customer API integration tests: 788/788 passed.
