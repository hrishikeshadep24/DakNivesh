# DakNivesh Known Limitations & Operational Boundaries

## 1. Purpose and Philosophy

In compliance with strict architectural principles, **DakNivesh** maintains full transparency regarding its operational scope, mathematical assumptions, and real-world boundaries. Rather than fabricating speculative approximations or hiding limitations behind synthetic formulas, this document catalogs the authentic boundaries of the current production release.

---

## 2. Technical & Mathematical Boundaries

### 2.1 Actuarial Underwriting for PLI and RPLI Policies
- **Boundary:** The platform models statutory parameters, entry age ranges, maximum/minimum sums assured, loan/surrender timelines, and declared reversionary bonus rates (e.g., ₹76/₹1,000 for PLI Whole Life, ₹52/₹1,000 for PLI Santosh) across all 12 Postal Life Insurance (PLI) and Rural Postal Life Insurance (RPLI) schemes.
- **Operational Reality:** The platform does not incorporate the proprietary Department of Posts actuarial premium rate tables. Exact premium quotes depend on medical examination underwriting, occupational hazard classifications, table factors, and policy term choices.
- **System Behavior:** These schemes are designated with `FinancialCalculationStatus.INFORMATIONAL` and `ProductBehaviorClass.INSURANCE_INDEMNITY`. Citizens are provided with clear policy terms and directed to post office counters or the official PLI portal (`postallifeinsurance.gov.in`) for medical underwriting.

---

### 2.2 Income Tax Optimization vs. Comprehensive Tax Return Filing
- **Boundary:** DakNivesh models statutory tax classifications:
  - Section 80C deductions (up to ₹1,50,000 across eligible schemes).
  - Triple Exempt-Exempt-Exempt (EEE) status for `PO_PPF` and `PO_SSA`.
  - Section 80TTA (up to ₹10,000) and Section 80TTB (up to ₹50,000 for senior citizens) exemptions on savings account interest.
  - TDS applicability on deposit interest.
- **Operational Reality:** DakNivesh is a postal investment decision-support platform, not a comprehensive income tax filing utility. It does not compute a citizen's aggregate personal tax liability across Old vs. New Tax Regimes, capital gains, or non-postal income deductions (e.g., Section 24 home loan interest, 80D health insurance).
- **System Behavior:** Tax-related recommendations are framed in terms of sovereign deduction eligibility and tax-free compounding rather than end-of-year tax liabilities.

---

### 2.3 Quarterly Gazette Floating Interest Rate Dependencies
- **Boundary:** The Department of Economic Affairs, Ministry of Finance, Government of India, reviews and gazettes National Small Savings Scheme interest rates quarterly.
- **Operational Reality:** For floating rate instruments (`PO_PPF`, `PO_SSA`), future projections assume current active gazette rates across the multi-year tenure (e.g., 7.1% for PPF, 8.2% for SSA). The platform does not speculate on macroeconomic rate cycles or predict future quarterly adjustments.
- **System Behavior:** Long-term projections are classified as `ValueClassification.PROJECTED`, accompanied by the audit disclaimer: *"Floating sovereign rate subject to periodic Ministry of Finance quarterly gazette notifications."*

---

### 2.4 Lump-Sum Deployment vs. Recurring Monthly Commitments
- **Boundary:** The Generalized Portfolio Allocator optimizes lump-sum capital deployment.
- **Operational Reality:** Certain postal instruments require recurring monthly installments (`PO_RD`), monthly pension contributions (`SOC_SEC_APY`), or periodic life insurance premiums (`PLI`, `RPLI`).
- **System Behavior:** When a citizen specifies lump-sum investable capital, recurring-contribution products are filtered out of the lump-sum portfolio allocator to preserve capital conservation. They are recommended separately as ongoing savings options.

---

### 2.5 Account Ownership & Joint Ceilings
- **Boundary:** Post Office Monthly Income Scheme (`PO_MIS`) allows a maximum deposit of ₹9,00,000 for single accounts, but expands to ₹15,00,000 for joint accounts held by two or three individuals.
- **Operational Reality:** Unless the citizen explicitly specifies a joint holding structure during profiling, the system defaults to single-account statutory ceilings to prevent over-allocation.
- **System Behavior:** Allocations to `PO_MIS` enforce the conservative ₹9,00,000 ceiling, with advisory notes indicating that joint account opening permits expansion up to ₹15,00,000.

---

### 2.6 Minor Account Guardianship & Biometric KYC
- **Boundary:** Indian Post Office rules permit accounts to be opened on behalf of minors under 10 years by a legal guardian, and directly by minors aged 10 years and above.
- **Operational Reality:** Digital decision-support cannot perform physical signature verification, guardian birth certificate validation, or Aadhaar-based biometric e-KYC.
- **System Behavior:** The recommendation engine verifies statutory age eligibility and specifies guardian requirements in the recommendation audit notes, while physical fulfillment remains with India Post branches.

---

## 3. Summary of Mitigations & Disclaimers

| Limitation | Technical Mitigation in Platform |
| :--- | :--- |
| **Actuarial Life Tables** | Marked `INFORMATIONAL`; displays official declared bonus rates and death benefits. |
| **Floating Interest Rates** | Displayed as `PROJECTED` with transparent quarterly gazette metadata. |
| **Personal Tax Slabs** | Highlights 80C and EEE deduction ceilings without computing individual tax liabilities. |
| **Single vs Joint Caps** | Applies conservative single-holder caps with joint expansion notices. |
| **Physical KYC / Passbook** | Provides citizen guidance checklists for post office counter verification. |
