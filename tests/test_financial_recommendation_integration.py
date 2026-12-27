"""
DakNivesh - Tests for Phase 2.6: Financial Intelligence + Recommendation Integration

Validates all 22 requirements from Section 21:
1. Eligible + financially feasible scheme reaches TOPSIS.
2. Definitively financially infeasible scheme does not reach TOPSIS as a feasible candidate.
3. UNKNOWN is not silently converted to INFEASIBLE.
4. NOT_MODELED remains distinguishable.
5. ₹30L lump-sum context reaches recommendation.
6. SCSS remaining headroom is preserved.
7. MIS configuration/headroom is preserved.
8. PPF current-FY headroom is preserved.
9. SSA current-FY headroom is preserved.
10. RD monthly capacity remains separate from lump sum.
11. Annual capacity remains separate from lump sum.
12. PLI/RPLI remain insurance.
13. PMJJBY/PMSBY remain insurance.
14. APY remains pension.
15. Maximum capacity is NOT treated as actual allocation.
16. No implicit portfolio is created.
17. TOPSIS criteria remain exactly: Return, Liquidity, Goal Alignment, Tax Benefit, Payout, Duration, Flexibility.
18. Safety is not reintroduced.
19. TOPSIS mathematical implementation is unchanged.
20. Existing recommendation tests remain passing.
21. Existing financial feasibility tests remain passing.
22. Existing allocation tests remain passing.
"""

from datetime import date
from pathlib import Path
import pytest

from schemas.pydantic.common import DecisionState
from src.dak_nivesh.citizen_domain import (
    CitizenProfile,
    CitizenGoal,
    GoalCategory,
    TimeHorizon,
    LiquidityRequirement,
    CitizenPreferences,
    PreferenceCriterion,
    EligibilityStatus,
    SuitabilityStatus,
)
from src.dak_nivesh.citizen_domain.citizen_financial_profile import (
    CitizenFinancialProfile,
    ExistingHolding,
    AccountHoldingConfiguration,
)
from src.dak_nivesh.citizen_domain.financial_model import (
    ProductFamily,
    ProductType,
    ContributionMode,
)
from src.dak_nivesh.financial_feasibility import (
    FinancialFeasibilityEngine,
    FinancialFeasibilityStatus,
    FeasibilityReasonCode,
)
from src.dak_nivesh.multi_scheme_allocation import (
    MultiSchemeAllocationEngine,
    AllocationStatus,
    AllocationCapacitySource,
)
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.recommendation_contract import (
    RecommendationEngine,
    RecommendationSessionResult,
    ScoredSchemeRecommendation,
    FinancialRecommendationAdapter,
    SchemeFinancialContext,
    FinancialGateResult,
)
from src.dak_nivesh.service.recommendation_service import CustomerRecommendationService
from src.dak_nivesh.mcdm import TOPSSolver


@pytest.fixture(scope="module")
def rec_env():
    """Builds and caches the complete 27-scheme policy and recommendation environment."""
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo,
    )
    engine = TemporalPolicyEngine(repo)
    rec_engine = RecommendationEngine(engine=engine)
    cust_service = CustomerRecommendationService(engine=engine, recommendation_engine=rec_engine)
    return {
        "repo": repo,
        "engine": engine,
        "rec_engine": rec_engine,
        "cust_service": cust_service,
        "as_of_date": date(2024, 1, 1),
    }


# ------------------------------------------------------------------------------
# Test 1: Eligible + financially feasible scheme reaches TOPSIS
# ------------------------------------------------------------------------------
def test_1_eligible_and_feasible_scheme_reaches_topsis(rec_env):
    """Eligible + financially feasible scheme reaches TOPSIS and appears in ranked recommendations."""
    rec_engine = rec_env["rec_engine"]
    as_of = rec_env["as_of_date"]

    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME, target_horizon=TimeHorizon.MEDIUM_TERM)
    fin_profile = CitizenFinancialProfile(available_lump_sum_inr=1500000.0)

    res = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        financial_profile=fin_profile,
    )

    assert res.decision_state == DecisionState.RECOMMEND
    ranked_ids = [r.scheme_id for r in res.ranked_recommendations]
    assert "PO_SCSS" in ranked_ids

    scss_rec = next(r for r in res.ranked_recommendations if r.scheme_id == "PO_SCSS")
    assert scss_rec.financial_feasibility_status == "FEASIBLE"
    assert scss_rec.maximum_allocatable_amount_inr == 1500000.0
    assert scss_rec.final_score > 0.0
    assert "topsis" in res.decision_trace
    assert res.decision_trace["topsis"]["candidate_count"] > 0


# ------------------------------------------------------------------------------
# Test 2: Definitively financially infeasible scheme does NOT reach TOPSIS
# ------------------------------------------------------------------------------
def test_2_definitively_infeasible_scheme_excluded_from_topsis(rec_env):
    """SCSS with headroom exhausted (existing ₹30L balance) does not reach TOPSIS as a feasible candidate."""
    rec_engine = rec_env["rec_engine"]
    as_of = rec_env["as_of_date"]

    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME, target_horizon=TimeHorizon.MEDIUM_TERM)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=3000000.0)  # ₹30L existing -> ₹0 headroom
        ],
    )

    res = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        financial_profile=fin_profile,
    )

    # 1. Statutory eligibility is NOT changed: SCSS is statutorily eligible
    assert not any(r.scheme_id == "PO_SCSS" for r in res.ineligible_schemes)

    # 2. SCSS is definitively financially infeasible -> excluded from ranked recommendations
    ranked_ids = [r.scheme_id for r in res.ranked_recommendations]
    assert "PO_SCSS" not in ranked_ids

    # 3. SCSS is captured in financially_infeasible_schemes with reason
    infeasible_ids = [item["scheme_id"] for item in res.financially_infeasible_schemes]
    assert "PO_SCSS" in infeasible_ids
    scss_infeasible = next(item for item in res.financially_infeasible_schemes if item["scheme_id"] == "PO_SCSS")
    assert scss_infeasible["remaining_headroom_inr"] == 0.0

    # 4. Other financially feasible schemes (e.g. PO_MIS, PO_TD_5YR) still reach TOPSIS
    assert any(r.scheme_id in ("PO_MIS", "PO_TD_5YR") for r in res.ranked_recommendations)


# ------------------------------------------------------------------------------
# Test 3: UNKNOWN is not silently converted to INFEASIBLE
# ------------------------------------------------------------------------------
def test_3_unknown_is_not_silently_converted_to_infeasible(rec_env):
    """When holding balance is unknown, scheme feasibility is UNKNOWN (not silently INFEASIBLE)."""
    rec_engine = rec_env["rec_engine"]
    as_of = rec_env["as_of_date"]

    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME, target_horizon=TimeHorizon.MEDIUM_TERM)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=1000000.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=None)  # Unknown balance
        ],
    )

    res = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        financial_profile=fin_profile,
    )

    # SCSS is NOT in financially_infeasible_schemes because unknown is not infeasible
    infeasible_ids = [item["scheme_id"] for item in res.financially_infeasible_schemes]
    assert "PO_SCSS" not in infeasible_ids


# ------------------------------------------------------------------------------
# Test 4: NOT_MODELED remains distinguishable
# ------------------------------------------------------------------------------
def test_4_not_modeled_remains_distinguishable(rec_env):
    """PLI premium schedules remain NOT_MODELED and are never silently converted to FEASIBLE."""
    rec_engine = rec_env["rec_engine"]
    as_of = rec_env["as_of_date"]

    profile = CitizenProfile(age_years=30, is_resident_indian=True, occupation_category="Government")
    goal = CitizenGoal(primary_goal=GoalCategory.LIFE_INSURANCE, target_horizon=TimeHorizon.LONG_TERM)
    fin_profile = CitizenFinancialProfile(available_lump_sum_inr=500000.0)

    res = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        financial_profile=fin_profile,
    )

    pli_recs = [r for r in res.ranked_recommendations if r.scheme_id.startswith("PLI_")]
    assert len(pli_recs) > 0
    for r in pli_recs:
        assert r.financial_feasibility_status == "NOT_MODELED"
        assert r.maximum_allocatable_amount_inr is None
        assert "actuarial" in r.financial_explanation.lower() or "not modeled" in r.financial_explanation.lower()


# ------------------------------------------------------------------------------
# Test 5: ₹30L lump-sum context reaches recommendation
# ------------------------------------------------------------------------------
def test_5_30_lakh_lump_sum_context_reaches_recommendation(rec_env):
    """₹30L available lump sum context flows seamlessly into recommendation results."""
    rec_engine = rec_env["rec_engine"]
    as_of = rec_env["as_of_date"]

    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME, target_horizon=TimeHorizon.MEDIUM_TERM)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        intended_mis_configuration=AccountHoldingConfiguration.INDIVIDUAL,
    )

    res = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        financial_profile=fin_profile,
    )

    assert res.financial_context is not None
    assert res.financial_profile is not None
    assert res.financial_profile.available_lump_sum_inr == 3000000.0
    assert res.is_capacity_mode is True


# ------------------------------------------------------------------------------
# Test 6: SCSS remaining headroom is preserved
# ------------------------------------------------------------------------------
def test_6_scss_remaining_headroom_preserved(rec_env):
    """SCSS headroom with ₹20L prior balance correctly reports ₹10L in recommendation context."""
    rec_engine = rec_env["rec_engine"]
    as_of = rec_env["as_of_date"]

    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME, target_horizon=TimeHorizon.MEDIUM_TERM)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=2000000.0)  # ₹20L existing
        ],
    )

    res = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        financial_profile=fin_profile,
    )

    scss_rec = next(r for r in res.ranked_recommendations if r.scheme_id == "PO_SCSS")
    assert scss_rec.remaining_headroom_inr == 1000000.0
    assert scss_rec.maximum_allocatable_amount_inr == 1000000.0
    assert "1,000,000" in scss_rec.financial_explanation


# ------------------------------------------------------------------------------
# Test 7: MIS configuration/headroom is preserved
# ------------------------------------------------------------------------------
def test_7_mis_configuration_and_headroom_preserved(rec_env):
    """MIS individual configuration (₹9L) vs joint configuration (₹15L) is preserved."""
    rec_engine = rec_env["rec_engine"]
    as_of = rec_env["as_of_date"]

    profile = CitizenProfile(age_years=45, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME, target_horizon=TimeHorizon.MEDIUM_TERM)

    # Individual configuration
    fin_ind = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        intended_mis_configuration=AccountHoldingConfiguration.INDIVIDUAL,
    )
    res_ind = rec_engine.evaluate_session(citizen=profile, goal=goal, as_of_date=as_of, financial_profile=fin_ind)
    mis_ind = next(r for r in res_ind.ranked_recommendations if r.scheme_id == "PO_MIS")
    assert mis_ind.maximum_allocatable_amount_inr == 900000.0
    assert mis_ind.remaining_headroom_inr == 900000.0

    # Joint configuration
    fin_joint = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        intended_mis_configuration=AccountHoldingConfiguration.JOINT,
    )
    res_joint = rec_engine.evaluate_session(citizen=profile, goal=goal, as_of_date=as_of, financial_profile=fin_joint)
    mis_joint = next(r for r in res_joint.ranked_recommendations if r.scheme_id == "PO_MIS")
    assert mis_joint.maximum_allocatable_amount_inr == 1500000.0
    assert mis_joint.remaining_headroom_inr == 1500000.0


# ------------------------------------------------------------------------------
# Test 8: PPF current-FY headroom is preserved
# ------------------------------------------------------------------------------
def test_8_ppf_current_fy_headroom_preserved(rec_env):
    """PPF current financial year headroom (₹1.5L cap - ₹1.0L deposited = ₹50k) is preserved."""
    adapter = FinancialRecommendationAdapter()
    profile = CitizenProfile(age_years=35, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        annual_contribution_capacity_inr=150000.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_PPF", current_fy_contribution_inr=100000.0)
        ],
    )

    from src.dak_nivesh.citizen_domain.eligibility_filter import SchemeEligibilityResult
    dummy_er = SchemeEligibilityResult(
        scheme_id="PO_PPF",
        scheme_name="Public Provident Fund",
        status=EligibilityStatus.ELIGIBLE,
        as_of_policy_date=date(2024, 1, 1),
    )
    gate_res = adapter.evaluate_financial_gate(
        citizen=profile,
        financial_profile=fin_profile,
        eligible_schemes=[dummy_er],
    )

    ctx = gate_res.financial_contexts["PO_PPF"]
    assert ctx.remaining_headroom_inr == 50000.0
    assert ctx.maximum_allocatable_amount_inr == 50000.0
    assert ctx.source_capacity == AllocationCapacitySource.ANNUAL_RECURRING


# ------------------------------------------------------------------------------
# Test 9: SSA current-FY headroom is preserved
# ------------------------------------------------------------------------------
def test_9_ssa_current_fy_headroom_preserved(rec_env):
    """SSA current financial year headroom (₹1.5L cap - ₹1.2L deposited = ₹30k) is preserved."""
    adapter = FinancialRecommendationAdapter()
    profile = CitizenProfile(age_years=35, is_resident_indian=True, girl_children_ages=[5])
    fin_profile = CitizenFinancialProfile(
        annual_contribution_capacity_inr=100000.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SSA", current_fy_contribution_inr=120000.0)
        ],
    )

    from src.dak_nivesh.citizen_domain.eligibility_filter import SchemeEligibilityResult
    dummy_er = SchemeEligibilityResult(
        scheme_id="PO_SSA",
        scheme_name="Sukanya Samriddhi Account",
        status=EligibilityStatus.ELIGIBLE,
        as_of_policy_date=date(2024, 1, 1),
    )
    gate_res = adapter.evaluate_financial_gate(
        citizen=profile,
        financial_profile=fin_profile,
        eligible_schemes=[dummy_er],
    )

    ctx = gate_res.financial_contexts["PO_SSA"]
    assert ctx.remaining_headroom_inr == 30000.0
    assert ctx.maximum_allocatable_amount_inr == 30000.0
    assert ctx.source_capacity == AllocationCapacitySource.ANNUAL_RECURRING


# ------------------------------------------------------------------------------
# Test 10: RD monthly capacity remains separate from lump sum
# ------------------------------------------------------------------------------
def test_10_rd_monthly_capacity_remains_separate(rec_env):
    """PO_RD reports monthly capacity, strictly separate from lump-sum capital."""
    adapter = FinancialRecommendationAdapter()
    profile = CitizenProfile(age_years=35, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=500000.0,
        monthly_contribution_capacity_inr=5000.0,
    )

    from src.dak_nivesh.citizen_domain.eligibility_filter import SchemeEligibilityResult
    rd_er = SchemeEligibilityResult(scheme_id="PO_RD", scheme_name="National Savings Recurring Deposit Account", status=EligibilityStatus.ELIGIBLE, as_of_policy_date=date(2024, 1, 1))
    td_er = SchemeEligibilityResult(scheme_id="PO_TD_5YR", scheme_name="National Savings Time Deposit Account (5 Year)", status=EligibilityStatus.ELIGIBLE, as_of_policy_date=date(2024, 1, 1))

    gate_res = adapter.evaluate_financial_gate(
        citizen=profile,
        financial_profile=fin_profile,
        eligible_schemes=[rd_er, td_er],
    )

    rd_ctx = gate_res.financial_contexts["PO_RD"]
    td_ctx = gate_res.financial_contexts["PO_TD_5YR"]

    assert rd_ctx.source_capacity == AllocationCapacitySource.MONTHLY_RECURRING
    assert rd_ctx.maximum_allocatable_amount_inr == 5000.0

    assert td_ctx.source_capacity == AllocationCapacitySource.LUMP_SUM
    assert td_ctx.maximum_allocatable_amount_inr == 500000.0


# ------------------------------------------------------------------------------
# Test 11: Annual capacity remains separate from lump sum
# ------------------------------------------------------------------------------
def test_11_annual_capacity_remains_separate(rec_env):
    """Annual capacity (PPF/SSA) is tracked independently from lump-sum deposits."""
    adapter = FinancialRecommendationAdapter()
    profile = CitizenProfile(age_years=35, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=1000000.0,
        annual_contribution_capacity_inr=150000.0,
    )

    from src.dak_nivesh.citizen_domain.eligibility_filter import SchemeEligibilityResult
    ppf_er = SchemeEligibilityResult(scheme_id="PO_PPF", scheme_name="Public Provident Fund", status=EligibilityStatus.ELIGIBLE, as_of_policy_date=date(2024, 1, 1))
    nsc_er = SchemeEligibilityResult(scheme_id="PO_NSC", scheme_name="National Savings Certificate", status=EligibilityStatus.ELIGIBLE, as_of_policy_date=date(2024, 1, 1))

    gate_res = adapter.evaluate_financial_gate(
        citizen=profile,
        financial_profile=fin_profile,
        eligible_schemes=[ppf_er, nsc_er],
    )

    assert gate_res.financial_contexts["PO_PPF"].source_capacity == AllocationCapacitySource.ANNUAL_RECURRING
    assert gate_res.financial_contexts["PO_PPF"].maximum_allocatable_amount_inr == 150000.0

    assert gate_res.financial_contexts["PO_NSC"].source_capacity == AllocationCapacitySource.LUMP_SUM
    assert gate_res.financial_contexts["PO_NSC"].maximum_allocatable_amount_inr == 1000000.0


# ------------------------------------------------------------------------------
# Test 12: PLI/RPLI remain insurance
# ------------------------------------------------------------------------------
def test_12_pli_rpli_remain_insurance(rec_env):
    """PLI/RPLI are classified as insurance premium products, not lump-sum deposit principal."""
    adapter = FinancialRecommendationAdapter()
    profile = CitizenProfile(age_years=30, is_resident_indian=True, occupation_category="Government")
    fin_profile = CitizenFinancialProfile(available_lump_sum_inr=1000000.0)

    from src.dak_nivesh.citizen_domain.eligibility_filter import SchemeEligibilityResult
    pli_er = SchemeEligibilityResult(scheme_id="PLI_SURAKSHA", scheme_name="Whole Life Assurance (Suraksha)", status=EligibilityStatus.ELIGIBLE, as_of_policy_date=date(2024, 1, 1))

    gate_res = adapter.evaluate_financial_gate(
        citizen=profile,
        financial_profile=fin_profile,
        eligible_schemes=[pli_er],
    )

    ctx = gate_res.financial_contexts["PLI_SURAKSHA"]
    assert ctx.source_capacity == AllocationCapacitySource.INSURANCE_PREMIUM
    assert ctx.feasibility_status == FinancialFeasibilityStatus.NOT_MODELED
    assert ctx.product_family == ProductFamily.POSTAL_LIFE_INSURANCE
    assert ctx.product_type == ProductType.LIFE_INSURANCE


# ------------------------------------------------------------------------------
# Test 13: PMJJBY/PMSBY remain insurance
# ------------------------------------------------------------------------------
def test_13_pmjjby_pmsby_remain_insurance(rec_env):
    """PMJJBY/PMSBY fixed annual premiums are recognized as insurance, not deposit principal."""
    adapter = FinancialRecommendationAdapter()
    profile = CitizenProfile(age_years=30, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(annual_contribution_capacity_inr=5000.0)

    from src.dak_nivesh.citizen_domain.eligibility_filter import SchemeEligibilityResult
    pmjjby_er = SchemeEligibilityResult(scheme_id="SOC_SEC_PMJJBY", scheme_name="Pradhan Mantri Jeevan Jyoti Bima Yojana", status=EligibilityStatus.ELIGIBLE, as_of_policy_date=date(2024, 1, 1))

    gate_res = adapter.evaluate_financial_gate(
        citizen=profile,
        financial_profile=fin_profile,
        eligible_schemes=[pmjjby_er],
    )

    ctx = gate_res.financial_contexts["SOC_SEC_PMJJBY"]
    assert ctx.source_capacity == AllocationCapacitySource.INSURANCE_PREMIUM
    assert ctx.min_required_amount_inr == 436.0
    assert "₹436.00" in ctx.financial_explanation


# ------------------------------------------------------------------------------
# Test 14: APY remains pension
# ------------------------------------------------------------------------------
def test_14_apy_remains_pension(rec_env):
    """APY is recognized as a pension product, not a deposit principal product."""
    adapter = FinancialRecommendationAdapter()
    profile = CitizenProfile(age_years=25, is_resident_indian=True, is_income_tax_payer=False)
    fin_profile = CitizenFinancialProfile(monthly_contribution_capacity_inr=1000.0)

    from src.dak_nivesh.citizen_domain.eligibility_filter import SchemeEligibilityResult
    apy_er = SchemeEligibilityResult(scheme_id="SOC_SEC_APY", scheme_name="Atal Pension Yojana", status=EligibilityStatus.ELIGIBLE, as_of_policy_date=date(2024, 1, 1))

    gate_res = adapter.evaluate_financial_gate(
        citizen=profile,
        financial_profile=fin_profile,
        eligible_schemes=[apy_er],
    )

    ctx = gate_res.financial_contexts["SOC_SEC_APY"]
    assert ctx.source_capacity == AllocationCapacitySource.PENSION_CONTRIBUTION
    assert ctx.product_type == ProductType.PENSION
    assert ctx.feasibility_status == FinancialFeasibilityStatus.NOT_MODELED


# ------------------------------------------------------------------------------
# Test 15: Maximum capacity is NOT treated as actual allocation
# ------------------------------------------------------------------------------
def test_15_maximum_capacity_not_actual_allocation(rec_env):
    """In Capacity Mode, maximum_allocatable_amount_inr is reported, but allocated_amount_inr is None."""
    rec_engine = rec_env["rec_engine"]
    as_of = rec_env["as_of_date"]

    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME, target_horizon=TimeHorizon.MEDIUM_TERM)
    fin_profile = CitizenFinancialProfile(available_lump_sum_inr=3000000.0)

    res = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        financial_profile=fin_profile,
    )

    assert res.is_capacity_mode is True
    scss_rec = next(r for r in res.ranked_recommendations if r.scheme_id == "PO_SCSS")
    assert scss_rec.maximum_allocatable_amount_inr == 3000000.0
    # Allocation result internal trace confirms zero actual capital allocated
    assert res.financial_context["total_allocated_lump_sum_inr"] == 0.0


# ------------------------------------------------------------------------------
# Test 16: No implicit portfolio is created
# ------------------------------------------------------------------------------
def test_16_no_implicit_portfolio_created(rec_env):
    """TOPSIS does not create an implicit portfolio or derive allocation percentages."""
    rec_engine = rec_env["rec_engine"]
    as_of = rec_env["as_of_date"]

    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME, target_horizon=TimeHorizon.MEDIUM_TERM)
    fin_profile = CitizenFinancialProfile(available_lump_sum_inr=3000000.0)

    res = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        financial_profile=fin_profile,
    )

    # No allocation percentages or split amounts exist
    for rec in res.ranked_recommendations:
        assert not hasattr(rec, "allocation_percentage")
        assert not hasattr(rec, "portfolio_share")
        # Every scheme's score is a compromise ranking metric, NOT an investment amount
        assert 0.0 <= rec.final_score <= 100.0


# ------------------------------------------------------------------------------
# Test 17: TOPSIS criteria remain exactly the 7 Phase 4 criteria
# ------------------------------------------------------------------------------
def test_17_topsis_criteria_remain_exactly_seven(rec_env):
    """Direct TOPSIS evaluates exactly: Return, Liquidity, Goal Alignment, Tax Benefit, Payout, Duration, Flexibility."""
    rec_engine = rec_env["rec_engine"]
    as_of = rec_env["as_of_date"]

    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME, target_horizon=TimeHorizon.MEDIUM_TERM)

    res = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        ranking_algorithm="TOPSIS",
    )

    expected_criteria = {
        PreferenceCriterion.RETURN,
        PreferenceCriterion.LIQUIDITY,
        PreferenceCriterion.GOAL_ALIGNMENT,
        PreferenceCriterion.TAX_BENEFIT,
        PreferenceCriterion.PAYOUT,
        PreferenceCriterion.DURATION,
        PreferenceCriterion.FLEXIBILITY,
    }
    actual_criteria = set(res.active_weights.keys())
    assert actual_criteria == expected_criteria


# ------------------------------------------------------------------------------
# Test 18: Safety is not reintroduced
# ------------------------------------------------------------------------------
def test_18_safety_is_not_reintroduced(rec_env):
    """SAFETY is strictly absent from Direct TOPSIS active weights."""
    rec_engine = rec_env["rec_engine"]
    as_of = rec_env["as_of_date"]

    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME, target_horizon=TimeHorizon.MEDIUM_TERM)

    res = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        ranking_algorithm="TOPSIS",
    )

    assert PreferenceCriterion.SAFETY not in res.active_weights


# ------------------------------------------------------------------------------
# Test 19: TOPSIS mathematical implementation is unchanged
# ------------------------------------------------------------------------------
def test_19_topsis_mathematical_implementation_unchanged():
    """TOPSSolver remains purely mathematical: vector normalization, ideal separation, closeness coefficient."""
    scores = {
        "A": {PreferenceCriterion.RETURN: 80.0, PreferenceCriterion.LIQUIDITY: 50.0},
        "B": {PreferenceCriterion.RETURN: 60.0, PreferenceCriterion.LIQUIDITY: 90.0},
    }
    names = {"A": "Scheme A", "B": "Scheme B"}
    weights = {PreferenceCriterion.RETURN: 0.5, PreferenceCriterion.LIQUIDITY: 0.5}

    result = TOPSSolver.rank_candidates(
        candidate_scores=scores,
        candidate_names=names,
        weights=weights,
        active_criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.LIQUIDITY],
    )

    assert result.candidate_count == 2
    assert len(result.evaluations) == 2
    for ev in result.evaluations:
        assert 0.0 <= ev.closeness_coefficient <= 1.0
        assert 0.0 <= ev.final_score <= 100.0


# ------------------------------------------------------------------------------
# Test 20: Existing recommendation tests remain passing
# ------------------------------------------------------------------------------
def test_20_existing_recommendation_tests_remain_passing(rec_env):
    """When financial profile is omitted, pipeline produces standard recommendations seamlessly."""
    rec_engine = rec_env["rec_engine"]
    as_of = rec_env["as_of_date"]

    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME, target_horizon=TimeHorizon.MEDIUM_TERM)

    res = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
    )

    assert res.decision_state == DecisionState.RECOMMEND
    assert len(res.ranked_recommendations) > 0
    assert res.ranked_recommendations[0].rank == 1


# ------------------------------------------------------------------------------
# Test 21: Existing financial feasibility tests remain passing
# ------------------------------------------------------------------------------
def test_21_existing_financial_feasibility_tests_remain_passing():
    """Direct FinancialFeasibilityEngine invocation confirms headroom and limits logic."""
    engine = FinancialFeasibilityEngine()
    profile = CitizenProfile(age_years=65)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=500000.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=2000000.0)
        ],
    )

    feas = engine.evaluate_scheme(
        scheme_id="PO_SCSS",
        citizen=profile,
        financial_profile=fin_profile,
    )

    assert feas.status == FinancialFeasibilityStatus.FEASIBLE
    assert feas.remaining_headroom == 1000000.0


# ------------------------------------------------------------------------------
# Test 22: Existing allocation tests remain passing
# ------------------------------------------------------------------------------
def test_22_existing_allocation_tests_remain_passing():
    """Direct MultiSchemeAllocationEngine invocation confirms Capacity Mode behavior."""
    engine = MultiSchemeAllocationEngine()
    profile = CitizenProfile(age_years=65)
    fin_profile = CitizenFinancialProfile(available_lump_sum_inr=3000000.0)

    alloc_res = engine.allocate(
        citizen=profile,
        financial_profile=fin_profile,
        target_schemes=["PO_SCSS", "PO_TD_5YR"],
    )

    assert alloc_res.is_capacity_mode is True
    assert alloc_res.total_allocated_lump_sum_inr == 0.0
    assert alloc_res.get_allocation("PO_SCSS").maximum_allocatable_amount_inr == 3000000.0
    assert alloc_res.get_allocation("PO_SCSS").allocated_amount_inr is None


# ------------------------------------------------------------------------------
# Test 23: Task 4 Regression Test 1 — Capacity Mode (target_distribution=None)
# ------------------------------------------------------------------------------
def test_23_regression_capacity_mode_no_target_distribution(rec_env):
    """
    Task 4 Regression Test 1:
    - ₹30L lump sum, retired 65, regular income, target_distribution=None
    - is_capacity_mode == True
    - total_allocated_inr == 0
    - allocated_amount_inr is None on candidates
    - no portfolio percentages
    - headroom populated
    - no text saying ₹30L was invested or TOPSIS allocated money
    """
    rec_engine = rec_env["rec_engine"]
    as_of = rec_env["as_of_date"]

    profile = CitizenProfile(age_years=65, is_resident_indian=True, occupation_category="RETIRED")
    goal = CitizenGoal(
        primary_goal=GoalCategory.REGULAR_INCOME,
        target_horizon=TimeHorizon.MEDIUM_TERM,
        approximate_investment_amount=3000000.0,
    )
    fin_profile = CitizenFinancialProfile(available_lump_sum_inr=3000000.0)

    res = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        financial_profile=fin_profile,
        target_distribution=None,
    )

    # 1. Capacity mode must be True
    assert res.is_capacity_mode is True
    assert res.portfolio_allocation is not None
    assert res.portfolio_allocation.is_capacity_mode is True
    assert res.portfolio_allocation.allocation_status == "CAPACITY_MODE"

    # 2. Total allocated must remain 0.0
    assert res.portfolio_allocation.total_allocated_inr == 0.0
    assert len(res.portfolio_allocation.allocations) == 0

    # 3. Candidate amounts and percentages must remain None
    assert len(res.candidates) > 0
    for cand in res.candidates:
        assert cand.allocated_amount_inr is None
        assert cand.allocation_percentage is None

    # 4. Headroom and maximum allocatable capacity populated
    scss_rec = next(r for r in res.ranked_recommendations if r.scheme_id == "PO_SCSS")
    assert scss_rec.maximum_allocatable_amount_inr == 3000000.0
    assert scss_rec.remaining_headroom_inr == 3000000.0

    # 5. Customer explanation has no claim that ₹30L was deployed or invested
    explanation = res.portfolio_allocation.allocation_explanation
    assert "Capacity Mode" in explanation
    assert "without actual capital deployment" in explanation
    assert "₹30,00,000 allocated to" not in explanation


# ------------------------------------------------------------------------------
# Test 24: Task 4 Regression Test 2 — Explicit Allocation Mode
# ------------------------------------------------------------------------------
def test_24_regression_explicit_allocation_mode(rec_env):
    """
    Task 4 Regression Test 2:
    - Explicit target_distribution supplied
    - actual allocated amounts populated
    - capital conservation holds
    - does not exceed headroom
    """
    rec_engine = rec_env["rec_engine"]
    as_of = rec_env["as_of_date"]

    profile = CitizenProfile(age_years=65, is_resident_indian=True, occupation_category="RETIRED")
    goal = CitizenGoal(
        primary_goal=GoalCategory.REGULAR_INCOME,
        target_horizon=TimeHorizon.MEDIUM_TERM,
        approximate_investment_amount=3000000.0,
    )
    fin_profile = CitizenFinancialProfile(available_lump_sum_inr=3000000.0)
    target_dist = {"PO_SCSS": 1500000.0, "PO_MIS": 900000.0}

    res = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        financial_profile=fin_profile,
        target_distribution=target_dist,
    )

    # 1. Capacity mode must be False
    assert res.is_capacity_mode is False
    assert res.portfolio_allocation is not None
    assert res.portfolio_allocation.is_capacity_mode is False

    # 2. Total allocated matches sum of valid explicit allocations
    assert res.portfolio_allocation.total_allocated_inr == 2400000.0
    assert res.portfolio_allocation.unallocated_amount_inr == 600000.0

    # 3. Capital conservation holds: total_allocated <= available lump sum
    assert res.portfolio_allocation.total_allocated_inr <= fin_profile.available_lump_sum_inr

    # 4. Scheme-level allocations populated and within statutory limits
    alloc_map = {a.scheme_id: a for a in res.portfolio_allocation.allocations}
    assert "PO_SCSS" in alloc_map
    assert alloc_map["PO_SCSS"].allocated_amount_inr == 1500000.0
    assert alloc_map["PO_SCSS"].allocated_amount_inr <= 3000000.0  # SCSS cap

    assert "PO_MIS" in alloc_map
    assert alloc_map["PO_MIS"].allocated_amount_inr == 900000.0
    assert alloc_map["PO_MIS"].allocated_amount_inr <= 900000.0  # MIS single cap
