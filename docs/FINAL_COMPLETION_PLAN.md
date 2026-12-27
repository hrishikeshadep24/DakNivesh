# DAKNIVESH — FINAL COMPLETION & MASTER INTEGRATION PLAN
**Document Version:** 1.3.0 (Phases 9.1 & 9.2 Certified, Phase 9.3 Execution Roadmap)  
**Date:** 2026-11-01  
**Project:** DakNivesh — Personalized Indian Postal Savings Scheme Recommendation Platform  
**Status:** Phases 9.1 & 9.2 Certified Complete (755/755 Backend, 21/21 Edge Cases, 0 Frontend Defects)

---

## 1. Verified Audit Baseline & System Status

A comprehensive, rigorous audit of the DakNivesh repository was conducted across backend architecture, frontend application, canonical scheme master, TOPSIS ranking, portfolio allocation, and existing test suites.

### Verified Current Baseline Metrics
- **Canonical Schemes Universe:** Exactly 27 statutory products (12 Small Savings, 6 PLI, 6 RPLI, 3 Social Security). Non-canonical `PO_MSSC` has been completely expunged from the entire repository.
- **Backend Test Suite:** 722 test cases collected; **722 PASSED, 0 FAILED (100% Pass Rate in 50.97s)**.
- **Edge-Case Suite (`edge_case_runner.py`):** **21 / 21 PASSED (100%)** via `$env:PYTHONIOENCODING="utf-8"; $env:PYTHONPATH="."; python tests/edge_case_runner.py`.
- **Frontend Code Quality (`oxlint`):** **0 errors, 0 warnings** across 42 files (116 rules).
- **Frontend Production Build (`npm run build`):** **Built cleanly in 1.59s** (`tsc -b && vite build`, 0 errors, 0 warnings).

---

## 2. Catalog of All 12 Backend Failures & Technical Resolution Summary

All 12 previously identified failures have been resolved at root cause with zero monkeypatching or test weakening:

| # | Test Name | File | Root Cause | Exact Resolution |
|---|-----------|------|------------|------------------|
| 1 | `test_exact_edge_case_scenario` | `test_candidate_selection.py` | Non-canonical role `"GOAL_SPECIFIC"` in `_derive_allocation_role` | Mapped SSA and high-yield vehicles to canonical `"PRIMARY_GROWTH"`. |
| 2 | `test_exact_user_scenario_via_api` | `test_final_pass_regressions.py` | Forced deployment into `PO_SB` when user explicitly omitted liquidity | Disabled liquidity buffer trigger when priority order omits liquidity and access is not `HIGH`. |
| 3 | `test_scenario_d_statutory_ceiling_combination_portfolio` | `test_final_pass_regressions.py` | `PO_TD_5YR` favored over `PO_NSC` due to unneeded liquidity bonus | Normalized return utility and made liquidity utility neutral ($1.0$) when access is not requested. |
| 4 | `test_scenario_7_monthly_income_exceeding_statutory_limit` | `test_generalized_portfolio_decision.py` | Forced remaining ₹6L capital into non-payout TD | Enforced income compatibility; returned `CAPACITY_CONSTRAINED` with ₹6L unallocated when MIS hits ₹9L cap. |
| 5 | `test_3_to_5_year_user_with_regular_income` | `test_horizon_feasibility_rule.py` | Complementarity bonus favored pairs over single MIS | Set `inc_target = total_capital` for regular income users; suppressed artificial pair bonus. |
| 6 | `test_5_plus_year_user_with_long_term_growth` | `test_horizon_feasibility_rule.py` | Priority parser only matched `"higher_returns"` | Broadened check to `"long_term_growth"`, `"growth"`, and `"returns"`. |
| 7 | `test_exact_edge_case_allocation_test_a` | `test_portfolio_allocation_engine.py` | In triple allocation, TD_5YR liquidity bonus beat NSC | Neutralized growth liquidity score once liquidity buffer is satisfied. |
| 8 | `test_sensitivity_test_c_no_expected_liquidity_need` | `test_portfolio_allocation_engine.py` | Same as #7: TD_5YR beat NSC | Same resolution: NSC (7.7%) correctly selected. |
| 9 | `test_sensitivity_test_d_small_amount_n_equals_1` | `test_portfolio_allocation_engine.py` | Small ₹50k split into pair | Sized fragmentation penalty $\ge$ complementarity bonus for single requirement within single limit. |
| 10 | `test_sensitivity_test_f_priority_sensitivity` | `test_portfolio_allocation_engine.py` | Duration drag rule penalized 5-year NSC under 10+ year horizon | Restricted duration drag penalty strictly to short horizons ($\le$ 3 years) with immediate access need. |
| 11 | `test_sensitivity_test_g_amount_sensitivity` | `test_portfolio_allocation_engine.py` | Same as #7: TD_5YR beat NSC | Same resolution: NSC selected across ₹5L/₹10L/₹20L levels. |
| 12 | `test_counterfactual_utility_optimization` | `test_portfolio_allocation_engine.py` | Signature mismatch in `_build_two_scheme_allocation` | Updated methods to accept `*args`, `req=None`, `goal=None`, `preferences=None`, `**kwargs`. |

---

## 3. Production Contracts & Role Nomenclature Invariant

The authoritative production contract defined in `src/dak_nivesh/recommendation_contract/result_models.py:69` defines the exact canonical role universe:
```python
role: str = Field(
    default="CORE_PORTFOLIO",
    description="PRIMARY_GROWTH, CAPITAL_ABSORPTION, LIQUIDITY_BUFFER, REGULAR_PAYOUT, TAX_EFFICIENCY, CORE_PORTFOLIO",
)
```

### Role Mapping Reconciliation Table
| Internal Evaluator Role | Canonical Production Contract Role (`result_models.py`) | Description |
|---|---|---|
| `GOAL_SPECIFIC` / `LONG_TERM_GROWTH` | `PRIMARY_GROWTH` | Top-ranked compounding growth vehicle matching horizon & goal. |
| `LIQUIDITY_RESERVE` | `LIQUIDITY_BUFFER` | On-demand liquid buffer (PO_SB) sized strictly to access requirement. |
| `RESIDUAL_CAPITAL_DEPLOYMENT` | `CAPITAL_ABSORPTION` | Absorbs surplus capital when primary scheme hits statutory ceiling. |
| `REGULAR_INCOME` | `REGULAR_PAYOUT` | Periodic monthly or quarterly interest distribution vehicle. |
| `TAX_BENEFIT` | `TAX_EFFICIENCY` | Dedicated 80C or EEE tax-saving allocation within statutory caps. |
| `CORE_CAPITAL` | `CORE_PORTFOLIO` | Standard suitability-aligned capital allocation. |

---

## 4. Expunging Legacy `PO_MSSC`

The canonical 27-scheme universe contains:
- **12 POSB Small Savings:** `PO_SB`, `PO_TD_1YR`, `PO_TD_2YR`, `PO_TD_3YR`, `PO_TD_5YR`, `PO_RD`, `PO_MIS`, `PO_SCSS`, `PO_PPF`, `PO_SSA`, `PO_NSC`, `PO_KVP`.
- **6 Postal Life Insurance (PLI):** `PLI_SURAKSHA`, `PLI_SUVIDHA`, `PLI_SANTOSH`, `PLI_SUMANGAL`, `PLI_YUGAL_SURAKSHA`, `PLI_BAL_JEEVAN_BIMA`.
- **6 Rural Postal Life Insurance (RPLI):** `RPLI_GRAM_SURAKSHA`, `RPLI_GRAM_SUVIDHA`, `RPLI_GRAM_SANTOSH`, `RPLI_GRAM_SUMANGAL`, `RPLI_GRAM_PRIYA`, `RPLI_BAL_JEEVAN_BIMA`.
- **3 Social Security:** `SOC_SEC_APY`, `SOC_SEC_PMJJBY`, `SOC_SEC_PMSBY`.

**Action Taken & Verified:**
1. Expunged `PO_MSSC` from `frontend/src/utils/schemeDisplayNames.ts:14`.
2. Expunged `PO_MSSC` from deposit multiples and minimums in `src/dak_nivesh/recommendation_contract/portfolio_allocator.py`.
3. Verified zero canonical registry occurrences of `PO_MSSC`.

---

## 5. Phase 9.1 Verification Evidence (Completed & Certified)

1. **Backend Tests:** 722/722 passed (100% success rate in 50.97s).
2. **Dedicated Regressions:** 6/6 passed in `tests/test_phase_9_1_regressions.py`.
3. **Edge Case Runner:** 21/21 passed in `tests/edge_case_runner.py`.
4. **Frontend Linter (`oxlint`):** 0 errors, 0 warnings across 42 files.
5. **Frontend Build (`npm run build`):** Built cleanly in 1.48s.

---

## 6. Phase 9.2: Financial Allocation and Calculation Integration (Completed & Certified)

### Audit & Architecture Findings
1. **End-to-End Financial Calculation Pathway:**
   - Authoritative calculation origins: All 27 canonical schemes map strictly to dedicated calculators in `src/dak_nivesh/financial_engine/calculators/` (`CALCULATOR_REGISTRY`).
   - Zero synthetic frontend formulas: Verified that `frontend/src/` contains zero client-side interest math or compounding assumptions; all metrics derive exclusively from `result.portfolio_financial_summary`.
   - Distinct cashflow concepts: Periodic income (MIS monthly, SCSS quarterly) is tracked via `total_payout_received_inr`, leaving `maturity_proceeds_inr` and `active_balance_inr` reflecting strictly returned principal.
2. **Capital Conservation Invariant:**
   - Verified across all combinations: `total_allocated_inr + unallocated_amount_inr == total_investment_inr`.
   - Statutory ceilings (MIS ₹9L individual cap, SCSS ₹30L cap, PPF/SSA ₹1.5L annual cap) strictly cap allocations; surplus capital produces `CAPACITY_CONSTRAINED` status with fully explained residual amounts.
3. **Insurance & Social Security Heterogeneity:**
   - All 6 PLI, 6 RPLI, and 3 Social Security products produce `INFORMATIONAL` status with `projected_interest_earned_inr = 0.0` and empty growth timelines.
   - Legacy `PO_MSSC` is strictly rejected as `NOT_MODELED`.
4. **Verification Evidence:**
   - `tests/test_phase_9_2_financial_integration.py` created with 33 comprehensive integration tests.
   - **Backend Test Suite:** **755 / 755 PASSED (100%) in 45.25s**.
   - **Edge-Case Suite:** **21 / 21 PASSED (100%)**.
   - **Frontend Build:** Built cleanly in 1.48s with 0 errors and 0 warnings.

---

## 7. Phase 9.3: Frontend/Backend Journey Integration Roadmap

### Objective
Audit and certify all end-to-end user workflows from initial landing and questionnaire entry through recommendations, scheme comparison, detailed product modals, and adaptive clarifying questions.

### Tasks
1. **QuestionnaireWizard & Form State Consistency:**
   - Verify mapping of citizen demographic inputs, goal selection, investment profile, and priority order.
   - Verify graceful handling of missing or partial information triggering clarifying questions.
2. **RecommendationView & Diagnostic Card Presentation:**
   - Verify rendering of PrimaryRecommendationCard, SecondaryAlternativeCards, and ExcludedSchemeSummary.
   - Verify rendering of PortfolioTimeline, MilestoneValuation, and cashflow charts.
   - Verify empty state for `NO_FINANCIALLY_FEASIBLE_SCHEMES` and `NEED_MORE_INFO`.
3. **ProductDetailsView & SchemeComparisonView:**
   - Verify modal displays accurate scheme facts from policy repository.
   - Verify multi-scheme comparison matrix displays consistent sovereign rates and tenure.
4. **Verification Suite:**
   - Frontend lint and production build.
   - Component test and journey verification.
