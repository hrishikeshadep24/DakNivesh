# DAKNIVESH — RECOMMENDATION ENGINE ARCHITECTURE & SPECIFICATION

**Document Version:** 1.0.0 (Final Deployment Certified)  
**Date:** 2026-11-01  
**Status:** Certified Complete (788/788 Backend Tests, 21/21 Edge Cases)  

---

## 1. Recommendation Pipeline Lifecycle

The DakNivesh recommendation engine coordinates a 6-stage deterministic pipeline:

```
Citizen Session Input (Demographics, Goal, Priorities, Capital)
   ↓
[Stage 1] Statutory Eligibility Gate (27 Schemes)
   ↓
[Stage 2] Financial Feasibility & Headroom Evaluation
   ↓
[Stage 3] Hard Investment Horizon Feasibility Gate
   ↓
[Stage 4] Multi-Criteria Suitability Scoring (AHP Weights + Direct TOPSIS)
   ↓
[Stage 5] Generalized Automatic Portfolio Optimization (Singles, Pairs, Triples)
   ↓
[Stage 6] Closed-Form Financial Outcome Calculation & Grounded AI Explanation
```

---

## 2. Stage 1: Statutory Eligibility Gate

Evaluates statutory eligibility rules parsed directly from Gazette notifications:
- **Residency:** Resident Indians vs NRIs (NRIs strictly ineligible for small savings under statutory rules).
- **Age Boundaries:**
  - `PO_SCSS`: Age $\ge 60$; early entry at 55–59 for superannuation/VRS retirees; early entry at 50 for retired defence personnel.
  - `PO_SSA`: Eligible girl child under age 10.
  - `SOC_SEC_APY`: Ages 18–40, non-taxpayer.
  - `SOC_SEC_PMJJBY`: Ages 18–50 with savings account.
  - `SOC_SEC_PMSBY`: Ages 18–70 with savings account.
- **Gender & Beneficiary:**
  - `PO_SSA`: Beneficiary must be a girl child.
- **Handling of Incomplete Information:**
  - If a required attribute is unknown (e.g., VRS status for a 58-year-old), the scheme is assigned status `UNKNOWN`.
  - An `UNKNOWN` scheme is **never marked as INELIGIBLE**. Instead, it triggers an adaptive clarifying question (`NEED_MORE_INFO`).

---

## 3. Stage 2 & 3: Financial & Horizon Feasibility Gates

- **Financial Feasibility:**
  - Compares deployable lump-sum capital or recurring monthly capacity against scheme minimums and maximums.
  - Accounts for existing holdings (e.g., SCSS ₹30L aggregate ceiling less existing balance).
  - Evaluates account configurations (e.g., MIS ₹9L individual vs ₹15L joint).
- **Hard Horizon Feasibility:**
  - If a citizen specifies a hard investment horizon $H$, schemes with lock-in $L > H$ that prohibit premature exit are strictly excluded from actual capital deployment.
  - For example, a citizen requiring funds in 2 years will not be deployed into 5-year NSC or 15-year PPF.

---

## 4. Stage 4: Multi-Criteria Suitability & Direct TOPSIS

Suitability is evaluated across 8 canonical dimensions:
1. `SAFETY`: Sovereign capital backing and default risk protection.
2. `RETURN`: Statutory nominal interest rate and compounding yield.
3. `LIQUIDITY`: Availability of premature withdrawal, partial loan facilities, or on-demand access.
4. `TAX_BENEFIT`: Section 80C rebate, tax-free interest, and EEE status.
5. `PAYOUT`: Alignment with regular monthly, quarterly, or maturity distribution preferences.
6. `DURATION`: Closeness of statutory maturity to citizen target horizon.
7. `FLEXIBILITY`: Partial contribution adjustments and installment flexibility.
8. `GOAL_ALIGNMENT`: Structural alignment with stated goal (Retirement, Child Education, Wealth Growth).

### AHP Criterion Weighting
Citizen priorities (e.g. `["higher_returns", "safety"]`) are transformed into an AHP pairwise comparison matrix, verified for transitivity ($CR < 0.10$), yielding normalized criterion weights $w_j$.

### TOPSIS Mathematics
- **Normalized Decision Matrix:** $r_{ij} = \frac{x_{ij}}{\sqrt{\sum_{k} x_{kj}^2}}$
- **Weighted Matrix:** $v_{ij} = w_j \cdot r_{ij}$
- **Ideal Solutions:** $A^* = (\max_i v_{ij}), \quad A^- = (\min_i v_{ij})$
- **Euclidean Separation:** $S_i^* = \sqrt{\sum_j (v_{ij} - v_j^*)^2}, \quad S_i^- = \sqrt{\sum_j (v_{ij} - v_j^-)^2}$
- **Closeness Coefficient:** $C_i^* = \frac{S_i^-}{S_i^* + S_i^-} \in [0, 1]$

TOPSIS mathematics are strictly preserved without alteration.

---

## 5. Candidate Selection & Adaptive Triggers

The `CandidateSelector` synthesizes the scored schemes into candidate pools using three principled triggers:
- **Trigger A (Statutory Ceiling Saturation):** Activates a second absorption scheme when deployable capital exceeds the statutory cap of the primary scheme (e.g., ₹15L deployed with MIS ₹9L cap or ₹30L deployed with PPF ₹1.5L cap).
- **Trigger B (Liquidity Reserve Duality):** Activates `PO_SB` as a dedicated liquidity buffer when the citizen explicitly prioritizes access and the primary growth vehicle is locked. Disabled when the citizen explicitly prioritizes pure growth over access.
- **Trigger C (Dual Requirement Goal Coverage):** Activates complementary pairs when distinct financial requirements cannot be fulfilled by a single product (e.g., Regular Income + 80C Tax Saving).

---

## 6. Decision States Contract

The recommendation engine outputs one of 5 canonical decision states:
1. `RECOMMEND`: Exactly one primary recommendation with high suitability, accompanied by clearly marked secondary alternatives.
2. `ELIGIBLE_WITH_TRADEOFFS`: Eligible products are available, but require clear trade-off acknowledgment (e.g., duration mismatch).
3. `NEED_MORE_INFO`: Critical statutory information is missing; triggers targeted clarifying questions.
4. `NO_FINANCIALLY_FEASIBLE_SCHEMES`: Statutorily eligible products exist, but the deployable amount falls outside permissible statutory deposit limits.
5. `NO_ELIGIBLE_SCHEMES`: Citizen is statutorily ineligible for all postal schemes (e.g., Non-Resident Indian).
