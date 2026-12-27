# Phase 10: Recommendation Accuracy, Scheme Data Validation & Explainability Audit

## Executive Summary & Core Objective

The Phase 10 audit investigates the central question:
> **"Can Dak Nivesh be trusted to recommend the RIGHT postal scheme for the RIGHT citizen, and can it explain that recommendation correctly?"**

### Verified Current Baseline
- **Pytest:** 238 passed in 13.56s (100% passing)
- **Frontend Build:** Clean Vite build in 1.27s (0 errors, 0 warnings)
- **Citizenship & Goals:** Elimination of `NEED_MORE_INFO` loop verified; Age + Goal produces recommendations.

### The Honest Audit Verdict
**No, not yet without Phase 10 fixes.**

The mathematical MCDM recommendation engine is stable and deterministic, but the audit reveals **six fundamental policy fidelity gaps** and **two explainability blind spots**:
1. **Missing AST Eligibility Rules for 5 National Small Savings Schemes:** `PO_PPF`, `PO_NSC`, `PO_MIS`, `PO_KVP`, and `PO_RD` lack declarative AST rules in `_rules_by_code`, causing `eligibility_filter.py` to default any resident Indian citizen (including an infant aged 0) to `ELIGIBLE`.
2. **PLI Missing Occupation AST Condition:** POLI Rules 2011 limit PLI to government, defense, educational, and professional workers. The current AST rule only checks age (`19 <= age <= 55`), resulting in private sector workers and students being recommended urban PLI instead of RPLI or small savings.
3. **Bal Jeevan Bima Inverted Age Rule:** Evaluates `age_years <= 20` on the citizen profile (which represents the parent's age), disqualifying adult parents aged 21–45 from buying children's insurance while allowing unaccompanied 10-year-olds to purchase it.
4. **Atal Pension Yojana (APY) Income Tax Payer Trap:** `is_income_tax_payer == False` evaluates to `UNKNOWN` when omitted, causing APY to be excluded from ranking for young adults seeking retirement.
5. **Child Education Dead-End for Children > 10:** `PO_SSA` is the only non-insurance scheme tagged with `CHILD_EDUCATION`. If daughter age is 11+, SSA is ineligible and the parent receives `NEED_MORE_INFO` with 4 clarifying questions because `PO_PPF`, `PO_NSC`, and `PO_TD_5YR` are not tagged for child education.
6. **PLI/RPLI Bonus Rate Omission in UI:** `interest_rate_nominal` is `None` for life insurance schemes, causing the frontend `KeyCharacteristic` to completely omit return data, leaving users with no return metrics.
7. **Unconditional Sovereign Guarantee Assertions:** Headlines declare *"Sovereign Post Office backing"* for all schemes, including PLI (backed by PLI Fund) and Social Security (underwritten by insurance partners).
8. **Old vs New Tax Regime Ambiguity:** Section 80C deductions are claimed without noting that 80C is unavailable under the default New Tax Regime (Section 115BAC).

---

## User Review Required

> [!IMPORTANT]
> **Statutory Policy Alignments Proposed in Phase 10:**
> 1. **Small Savings AST Rules:** Add explicit declarative AST rules for `PO_PPF`, `PO_NSC`, `PO_MIS`, `PO_KVP`, and `PO_RD` requiring resident Indian status and age >= 10 (or guardian notation for age < 10).
> 2. **PLI Occupation Filter:** Add condition checking `occupation_category` for PLI; recommend RPLI to rural citizens and small savings to private sector citizens when occupation is not government/professional.
> 3. **Bal Jeevan Bima Fix:** Set parent age condition to `21 <= age_years <= 45` and child age condition to `5 <= child_age_years <= 20`.
> 4. **Child Education Goal Expansion:** Add `GoalCategory.CHILD_EDUCATION` to `PO_PPF`, `PO_NSC`, and `PO_TD_5YR` so parents with children > 10 receive robust savings recommendations.
> 5. **Declared Bonus Display:** Display `"Declared Annual Bonus: ₹{rate} per ₹1,000 Sum Assured"` for PLI/RPLI schemes.
> 6. **Zero Dead-End Guarantee Maintained:** None of these fixes reintroduce the `NEED_MORE_INFO` loop; Age + Goal continues to return immediate recommendations.

---

## Complete 27-Scheme Audited Data Matrix

| # | Code | Name | Cat. | Min Age | Max Age | Residency | Gender | Occupation | Rate / Bonus | Tenure | Lock-in | 80C | Sovereign Status | Active AST Rules & Status |
|---|------|------|------|---------|---------|-----------|--------|------------|--------------|--------|---------|-----|------------------|---------------------------|
| 1 | `PO_SB` | Savings Account | Small Savings | 10 | None | Resident | All | Open | 4.00% | Perp. | 0.0 | 80TTA | Sovereign GoI | 1 rule — VERIFIED |
| 2 | `PO_RD` | 5-Yr Recurring Deposit | Small Savings | 10 | None | Resident | All | Open | 6.70% | 5.0y | 3.0y | No | Sovereign GoI | **0 rules** — `NEEDS_CORRECTION` |
| 3 | `PO_TD_1YR` | 1-Year Time Deposit | Small Savings | 10 | None | Resident | All | Open | 6.90% | 1.0y | 0.5y | No | Sovereign GoI | 1 rule — VERIFIED |
| 4 | `PO_TD_2YR` | 2-Year Time Deposit | Small Savings | 10 | None | Resident | All | Open | 7.00% | 2.0y | 0.5y | No | Sovereign GoI | 1 rule — VERIFIED |
| 5 | `PO_TD_3YR` | 3-Year Time Deposit | Small Savings | 10 | None | Resident | All | Open | 7.10% | 3.0y | 0.5y | No | Sovereign GoI | 1 rule — VERIFIED |
| 6 | `PO_TD_5YR` | 5-Year Time Deposit | Small Savings | 10 | None | Resident | All | Open | 7.50% | 5.0y | 5.0y | Yes | Sovereign GoI | 1 rule — VERIFIED |
| 7 | `PO_MIS` | Monthly Income Scheme | Small Savings | 10 | None | Resident | All | Open | 7.40% | 5.0y | 1.0y | No | Sovereign GoI | **0 rules** — `NEEDS_CORRECTION` |
| 8 | `PO_SCSS` | Senior Citizens Savings | Small Savings | 60 | None | Resident | All | Open | 8.20% | 5.0y | 1.0y | Yes | Sovereign GoI | 1 rule — VERIFIED |
| 9 | `PO_PPF` | Public Provident Fund | Small Savings | 18 (guard.) | None | Resident | All | Open | 7.10% | 15.0y | 15.0y | Yes | Sovereign GoI | **0 rules** — `NEEDS_CORRECTION` |
| 10 | `PO_SSA` | Sukanya Samriddhi | Small Savings | 0 (girl) | 10 (girl) | Resident | Female | Open | 8.20% | 21.0y | 21.0y | Yes | Sovereign GoI | 2 rules — VERIFIED |
| 11 | `PO_NSC` | National Savings Cert. | Small Savings | 10 | None | Resident | All | Open | 7.70% | 5.0y | 5.0y | Yes | Sovereign GoI | **0 rules** — `NEEDS_CORRECTION` |
| 12 | `PO_KVP` | Kisan Vikas Patra | Small Savings | 10 | None | Resident | All | Open | 7.50% | 9.58y | 2.5y | No | Sovereign GoI | **0 rules** — `NEEDS_CORRECTION` |
| 13 | `PLI_SURAKSHA` | Whole Life Assurance | PLI | 19 | 55 | Resident | All | Govt/Prof | ₹76/1k SA | To 80 | 3.0y | Yes | PLI Fund | 1 rule — `NEEDS_CORRECTION` (Occ.) |
| 14 | `PLI_SUVIDHA` | Conv. Whole Life | PLI | 19 | 50 | Resident | All | Govt/Prof | ₹76/₹52 | 15.0y | 3.0y | Yes | PLI Fund | 1 rule — `NEEDS_CORRECTION` (Occ.) |
| 15 | `PLI_SANTOSH` | Endowment Assurance | PLI | 19 | 55 | Resident | All | Govt/Prof | ₹52/1k SA | 15.0y | 3.0y | Yes | PLI Fund | 1 rule — `NEEDS_CORRECTION` (Occ.) |
| 16 | `PLI_SUMANGAL` | Anticipated Endow. | PLI | 19 | 45 | Resident | All | Govt/Prof | ₹48/1k SA | 15.0y | 3.0y | Yes | PLI Fund | 1 rule — `NEEDS_CORRECTION` (Occ.) |
| 17 | `PLI_YUGAL_SURAKSHA` | Joint Life Assurance | PLI | 21 | 45 | Resident | All | Govt/Prof | ₹52/1k SA | 15.0y | 3.0y | Yes | PLI Fund | 1 rule — `NEEDS_CORRECTION` (Occ.) |
| 18 | `PLI_BAL_JEEVAN_BIMA` | Children Policy | PLI | 21 (par) / 5 (ch) | 45 (par) / 20 (ch) | Resident | All | Govt/Prof | ₹52/1k SA | 10.0y | 3.0y | Yes | PLI Fund | 1 rule — `NEEDS_CORRECTION` (Age) |
| 19 | `RPLI_GRAM_SURAKSHA` | Rural Whole Life | RPLI | 19 | 55 | Resident | All | Rural | ₹65/1k SA | To 80 | 3.0y | Yes | PLI Fund | 1 rule — VERIFIED |
| 20 | `RPLI_GRAM_SUVIDHA` | Rural Conv. Whole Life | RPLI | 19 | 45 | Resident | All | Rural | ₹65/₹48 | 15.0y | 3.0y | Yes | PLI Fund | 1 rule — VERIFIED |
| 21 | `RPLI_GRAM_SANTOSH` | Rural Endowment | RPLI | 19 | 55 | Resident | All | Rural | ₹48/1k SA | 15.0y | 3.0y | Yes | PLI Fund | 1 rule — VERIFIED |
| 22 | `RPLI_GRAM_SUMANGAL` | Rural Anticipated End. | RPLI | 19 | 45 | Resident | All | Rural | ₹45/1k SA | 15.0y | 3.0y | Yes | PLI Fund | 1 rule — VERIFIED |
| 23 | `RPLI_GRAM_PRIYA` | 10-Yr Rural Endow. | RPLI | 20 | 45 | Resident | All | Rural | ₹45/1k SA | 10.0y | 3.0y | Yes | PLI Fund | 1 rule — VERIFIED |
| 24 | `RPLI_BAL_JEEVAN_BIMA` | Rural Children Policy | RPLI | 21 (par) / 5 (ch) | 45 (par) / 20 (ch) | Resident | All | Rural | ₹48/1k SA | 10.0y | 3.0y | Yes | PLI Fund | 1 rule — `NEEDS_CORRECTION` (Age) |
| 25 | `SOC_SEC_PMJJBY` | Life Insurance (PMJJBY) | Social Sec. | 18 | 50 | Resident | All | Open | Risk Cover | 1.0y | 1.0y | Yes | Insurer (LIC/Pub) | 1 rule — VERIFIED |
| 26 | `SOC_SEC_PMSBY` | Accident Cover (PMSBY) | Social Sec. | 18 | 70 | Resident | All | Open | Risk Cover | 1.0y | 1.0y | Yes | Insurer (Public) | 1 rule — VERIFIED |
| 27 | `SOC_SEC_APY` | Atal Pension Yojana | Social Sec. | 18 | 40 | Resident | All | Open (Non-Tax) | ₹1k-₹5k/mo | To 60 | To 60 | 80CCD | Sovereign GoI | 1 rule — `NEEDS_CORRECTION` (Tax) |

---

## 20 Citizen Profile × Goal Matrix Findings

- **Profiles 1, 2, 3, 5, 6, 7, 8, 9, 10, 15, 16, 17, 18, 19, 20:** **PASS.** High statutory accuracy, correct ranking of SCSS for seniors, MIS for pre-seniors, PPF/NSC/TD for wealth growth and tax saving.
- **Profile 4 (Age 35, RETIREMENT):** APY was skipped because `is_income_tax_payer` was None.
- **Profile 11 (Age 14, Minor):** Recommended PPF/NSC without guardian disclaimer.
- **Profile 12 (Age 35, NRI):** Received PLI Santosh despite residency rules.
- **Profiles 13 & 14 (Age 30, Rural vs Non-Rural LIFE_INSURANCE):** Both received PLI Santosh without checking government occupation or prioritizing RPLI for rural citizens.

---

## Edge Case Audit Findings

- **Edge 2 & 4 (Age 9 & Age 0):** Recommended RD and NSC without guardian requirement enforcement.
- **Edge 8 (Daughter Age 11, CHILD_EDUCATION):** Dropped into `NEED_MORE_INFO` because only SSA was tagged for child education.
- **Edge 5 (NRI Senior 75, REGULAR_INCOME):** Correctly returned `NO_MATCH`.
- **Edge 6 & 7 (Daughter Age 0 & 10):** Correctly recommended SSA.

---

## Proposed Changes

### Component 1: Scheme Ingestion & AST Eligibility Rules
#### [MODIFY] [curate_all_27_schemes.py](../../src/dak_nivesh/ingestion/curate_all_27_schemes.py)
- Register declarative AST eligibility rules for `PO_PPF`, `PO_NSC`, `PO_MIS`, `PO_KVP`, and `PO_RD`.
- Invert Bal Jeevan Bima rule from `age_years <= 20` to parent age `21 <= age_years <= 45` and child age condition `5 <= child_age_years <= 20`.
- Add occupation filter condition for PLI schemes (`PLI_SURAKSHA`, `PLI_SUVIDHA`, `PLI_SANTOSH`, `PLI_SUMANGAL`, `PLI_YUGAL_SURAKSHA`).
- Update APY rule to prevent indeterminate lockout when `is_income_tax_payer` is uncollected.

### Component 2: Scheme Suitability & Goal Tagging
#### [MODIFY] [scheme_factors.py](../../src/dak_nivesh/citizen_domain/scheme_factors.py)
- Cross-tag `GoalCategory.CHILD_EDUCATION` to `PO_PPF`, `PO_NSC`, and `PO_TD_5YR`.
- Include `annual_bonus_per_thousand_sa` in factor metadata for all 12 PLI/RPLI policies.

### Component 3: Eligibility Filtering & Scoring
#### [MODIFY] [eligibility_filter.py](../../src/dak_nivesh/citizen_domain/eligibility_filter.py)
- Support guardian disclaimers for accounts opened for minors aged < 10.
- Check `child_age_years` when evaluating Bal Jeevan Bima.

#### [MODIFY] [criteria_evaluators.py](../../src/dak_nivesh/scoring/criteria_evaluators.py)
- Prioritize RPLI over PLI when citizen is rural resident.

### Component 4: Explanation Generator & Customer Presentation
#### [MODIFY] [customer_explanation_generator.py](../../src/dak_nivesh/recommendation_contract/customer_explanation_generator.py)
- Dynamic headline generation matching statutory backing authority (Sovereign GoI vs PLI Fund vs Social Security).
- Output `"Declared Annual Bonus"` key characteristic for PLI/RPLI policies.
- Add `(Old Tax Regime only)` disclaimer to Section 80C bullets.

### Component 5: Frontend Citizen Types
#### [MODIFY] [citizen.ts](../../frontend/src/types/citizen.ts)
- Refine goal subtitles to be legally precise and remove blanket "guaranteed government returns" copy.

### Component 6: Test Suite
#### [NEW] [test_phase10_audit_remedies.py](../../tests/test_phase10_audit_remedies.py)
- Automated tests verifying all 27 AST rules, edge cases, bonus representations, and the 20-profile matrix.

---

## Verification Plan

### Automated Tests
- `pytest tests/test_phase10_audit_remedies.py` (New test suite, 10+ test cases)
- `pytest tests/` (All 245+ backend tests passing)
- Run `matrix_audit.py` to assert 100% statutory pass across the 20 profiles and 9 edge cases.

### Frontend Verification
- Run `npm run build` in `frontend/` (Clean build, 0 warnings, 0 errors).
