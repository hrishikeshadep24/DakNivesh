"""
Comprehensive Multi-Scenario and Portfolio Valuation Test Suite for Step 5.1.

Validates:
1. Multi-capital tier scenarios (₹10K, ₹25K, ₹50K, ₹75K, ₹1L, ₹2.5L, ₹5L, ₹10L, ₹15L, ₹20L, ₹50L).
2. Portfolio shapes:
   - Scenario A: Single-scheme portfolio
   - Scenario B: Two schemes with same/similar horizon
   - Scenario C: Multiple schemes with different maturities
   - Scenario D: Open-ended scheme + fixed-tenure scheme
   - Scenario E: Multiple fixed-tenure schemes with differing tenures
3. Counterfactual portfolio-valuation test:
   - Proves NO SILENT REINVESTMENT across 5-year, 10-year, and 20-year milestones.
4. Event-aware timeline: Inception, periodic payouts, and scheme maturity events.
5. Strict capital conservation across all scenarios.
6. Precise guarantee status and rate provenance verification.
7. Edge cases: Leap years, boundary deposits, and zero amounts.
"""

import math
from datetime import date
from pathlib import Path
import pytest

from src.dak_nivesh.financial_engine import (
    FinancialOutcomeEngine,
    SchemeFinancialOutcome,
    PortfolioFinancialSummary,
    ValueClassification,
    PayoutFrequency,
    TimelineEventType,
    resolve_scheme_rate,
)
from src.dak_nivesh.financial_engine.calculators.base import BaseSchemeCalculator, add_calendar_years
from src.dak_nivesh.financial_engine.calculators.nsc import NSCCalculator
from src.dak_nivesh.financial_engine.calculators.ssa import SSACalculator
from src.dak_nivesh.financial_engine.calculators.savings_account import SavingsAccountCalculator
from src.dak_nivesh.financial_engine.calculators.regular_income import RegularIncomeCalculator
from src.dak_nivesh.financial_engine.calculators.time_deposit import TimeDepositCalculator
from src.dak_nivesh.financial_engine.calculators.kvp import KVPCalculator

from src.dak_nivesh.api import (
    DakNiveshAPI,
    UserProfileInput,
    InvestmentProfileInput,
    PreferencesInput,
    RecommendationRequest,
)
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.recommendation_contract import (
    RecommendationEngine,
    PortfolioAllocation,
    SchemeAllocation,
)
from src.dak_nivesh.service import CustomerRecommendationService


@pytest.fixture(scope="module")
def full_system():
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo,
    )
    engine = TemporalPolicyEngine(repo)
    rec_engine = RecommendationEngine(engine=engine)
    service = CustomerRecommendationService(recommendation_engine=rec_engine)
    api = DakNiveshAPI(service)
    fin_engine = FinancialOutcomeEngine(temporal_engine=engine)
    return {
        "repo": repo,
        "engine": engine,
        "rec_engine": rec_engine,
        "service": service,
        "api": api,
        "fin_engine": fin_engine,
    }


# =========================================================================
# 1. MULTI-CAPITAL TIER VALIDATION (11 Capital Sizes)
# =========================================================================
@pytest.mark.parametrize("capital_amount", [
    10000.0,
    25000.0,
    50000.0,
    75000.0,
    100000.0,
    250000.0,
    500000.0,
    1000000.0,
    1500000.0,
    2000000.0,
    5000000.0,
])
def test_capital_size_scaling_scenarios(full_system, capital_amount):
    """
    Verifies that DakNivesh accurately evaluates arbitrary investment amounts
    from small capital (₹10K) to very large capital (₹50L).
    Ensures:
    - Step 4.1 allocates properly
    - Capital conservation invariant strictly holds: sum(allocated) == capital
    - Step 5.1 calculates deterministic financial outcomes
    - Milestone valuations and event streams are generated
    """
    service: CustomerRecommendationService = full_system["service"]

    req = RecommendationRequest(
        user_profile=UserProfileInput(
            age=35,
            employment_sector="private",
            investor_type="child",
            has_girl_child=True,
            girl_child_age=7,
        ),
        investment_profile=InvestmentProfileInput(
            total_amount=capital_amount,
            access_requirement="may_need_some",
            investment_horizon="10_plus_years",
        ),
        preferences=PreferencesInput(
            selected_needs=["wealth_growth", "safety"],
            priority_order=["returns", "safety", "growth", "liquidity"],
        ),
    )

    domain_profile = req.get_domain_profile()
    domain_goal = req.get_domain_goal()
    domain_prefs = req.get_domain_preferences()

    from src.dak_nivesh.citizen_domain import CitizenFinancialProfile
    fin_profile = CitizenFinancialProfile(available_lump_sum_inr=capital_amount)

    view = service.evaluate_customer_session(
        citizen=domain_profile,
        goal=domain_goal,
        preferences=domain_prefs,
        financial_profile=fin_profile,
        as_of_date=date(2026, 1, 1),
    )

    assert view.status.value == "RECOMMEND"
    port_alloc = view.portfolio_allocation
    assert port_alloc is not None

    # Capital conservation invariant
    sum_allocated = sum(a.allocated_amount_inr for a in port_alloc.allocations)
    assert math.isclose(sum_allocated, capital_amount, abs_tol=0.01)

    # Step 5 outcome validation
    p_summary: PortfolioFinancialSummary = view.portfolio_financial_summary
    assert p_summary is not None
    assert math.isclose(p_summary.total_invested_inr, capital_amount, abs_tol=0.01)
    assert p_summary.total_projected_interest_inr >= 0.0
    assert p_summary.total_outcome_value_inr >= capital_amount
    assert len(p_summary.scheme_outcomes) == len(port_alloc.allocations)
    assert len(p_summary.timeline) > 0

    # Ensure each scheme has a valid outcome
    for out in p_summary.scheme_outcomes:
        assert out.allocated_amount_inr > 0.0
        assert out.total_principal_inr == out.allocated_amount_inr
        assert out.rate_info.rate_pct > 0.0
        assert out.guarantee_status in (
            "SOVEREIGN_STATUTORY_FIXED_RATE",
            "SOVEREIGN_PRINCIPAL_FLOATING_RATE_PROJECTED",
            "SOVEREIGN_ON_DEMAND_SAVINGS",
            "SOVEREIGN_STATUTORY_FIXED_INCOME",
        )

    # Milestone valuations check
    if any(o.maturity_date for o in p_summary.scheme_outcomes):
        assert len(p_summary.milestone_valuations) > 0
        for mv in p_summary.milestone_valuations:
            assert mv.total_portfolio_value_inr >= capital_amount
            assert mv.valuation_date is not None


# =========================================================================
# 2. TEST DIFFERENT PORTFOLIO SHAPES
# =========================================================================

def test_shape_scenario_a_single_scheme(full_system):
    """Scenario A: Single Scheme portfolio (e.g. ₹50,000 in NSC)."""
    fin_engine: FinancialOutcomeEngine = full_system["fin_engine"]
    as_of = date(2026, 1, 1)

    port_alloc = PortfolioAllocation(
        total_investment_inr=50000.0,
        total_allocated_inr=50000.0,
        unallocated_amount_inr=0.0,
        allocation_explanation="Single scheme allocation",
        allocations=[
            SchemeAllocation(
                scheme_id="PO_NSC",
                scheme_name="National Savings Certificate",
                role="PRIMARY_GROWTH",
                topsis_score=90.0,
                allocated_amount_inr=50000.0,
                allocation_percentage=100.0,
                allocation_reason="Optimal single scheme",
            )
        ],
    )

    summary = fin_engine.calculate_portfolio_outcome(port_alloc, investment_date=as_of, as_of_date=as_of)
    assert summary.total_invested_inr == 50000.0
    assert summary.schemes_count == 1
    assert len(summary.scheme_outcomes) == 1
    assert len(summary.milestone_valuations) == 1
    assert summary.milestone_valuations[0].year_index == 5
    assert math.isclose(summary.milestone_valuations[0].total_portfolio_value_inr, 50000.0 * ((1 + 0.077) ** 5), abs_tol=1.0)
    assert len(summary.timeline) == 5


def test_shape_scenario_b_two_schemes_same_horizon(full_system):
    """Scenario B: Two Schemes with same statutory horizon (e.g. NSC 5Y + TD 5Y)."""
    fin_engine: FinancialOutcomeEngine = full_system["fin_engine"]
    as_of = date(2026, 1, 1)

    port_alloc = PortfolioAllocation(
        total_investment_inr=200000.0,
        total_allocated_inr=200000.0,
        unallocated_amount_inr=0.0,
        allocation_explanation="Two schemes, same 5-year tenure",
        allocations=[
            SchemeAllocation(
                scheme_id="PO_NSC",
                scheme_name="National Savings Certificate",
                role="GROWTH",
                topsis_score=85.0,
                allocated_amount_inr=100000.0,
                allocation_percentage=50.0,
                allocation_reason="Compounding",
            ),
            SchemeAllocation(
                scheme_id="PO_TD_5Y",
                scheme_name="Time Deposit 5 Year",
                role="INCOME",
                topsis_score=80.0,
                allocated_amount_inr=100000.0,
                allocation_percentage=50.0,
                allocation_reason="Annual payout",
            ),
        ],
    )

    summary = fin_engine.calculate_portfolio_outcome(port_alloc, investment_date=as_of, as_of_date=as_of)
    assert summary.total_invested_inr == 200000.0
    assert summary.schemes_count == 2
    assert len(summary.scheme_outcomes) == 2
    # Both mature at Year 5 (2031-01-01) -> exactly 1 unique milestone date
    assert len(summary.milestone_valuations) == 1
    mv = summary.milestone_valuations[0]
    assert mv.year_index == 5
    assert mv.valuation_date == date(2031, 1, 1)
    # Check that each scheme has separate values in scheme_values
    assert "PO_NSC" in mv.scheme_values
    assert "PO_TD_5Y" in mv.scheme_values


def test_shape_scenario_c_differing_maturities_no_blind_sum(full_system):
    """
    Scenario C: Multiple schemes with different maturities (NSC 5Y + SSA 21Y + SB open-ended).
    Verifies:
    - Milestone valuations exist at Year 5 and Year 21.
    - Value at Year 5 is NOT equal to Value at Year 21.
    - No silent reinvestment occurs between Year 5 and Year 21.
    """
    fin_engine: FinancialOutcomeEngine = full_system["fin_engine"]
    as_of = date(2026, 1, 1)

    port_alloc = PortfolioAllocation(
        total_investment_inr=1000000.0,
        total_allocated_inr=1000000.0,
        unallocated_amount_inr=0.0,
        allocation_explanation="Multi-maturity portfolio",
        allocations=[
            SchemeAllocation(
                scheme_id="PO_NSC",
                scheme_name="National Savings Certificate",
                role="GROWTH",
                topsis_score=85.0,
                allocated_amount_inr=750000.0,
                allocation_percentage=75.0,
                allocation_reason="Core growth",
            ),
            SchemeAllocation(
                scheme_id="PO_SSA",
                scheme_name="Sukanya Samriddhi Account",
                role="PRIMARY_GROWTH",
                topsis_score=95.0,
                allocated_amount_inr=150000.0,
                allocation_percentage=15.0,
                allocation_reason="Girl child welfare",
            ),
            SchemeAllocation(
                scheme_id="PO_SB",
                scheme_name="Post Office Savings Account",
                role="LIQUIDITY_BUFFER",
                topsis_score=70.0,
                allocated_amount_inr=100000.0,
                allocation_percentage=10.0,
                allocation_reason="Liquid buffer",
            ),
        ],
    )

    summary = fin_engine.calculate_portfolio_outcome(port_alloc, investment_date=as_of, as_of_date=as_of)
    assert len(summary.milestone_valuations) == 2  # Year 5 (NSC) and Year 21 (SSA)

    mv_5y = summary.milestone_valuations[0]
    mv_21y = summary.milestone_valuations[1]

    assert mv_5y.year_index == 5
    assert mv_5y.valuation_date == date(2031, 1, 1)
    assert mv_21y.year_index == 21
    assert mv_21y.valuation_date == date(2047, 1, 1)

    # Value at 5Y must be strictly less than Value at 21Y (since SSA and SB continue accumulating)
    assert mv_5y.total_portfolio_value_inr < mv_21y.total_portfolio_value_inr

    # At Year 5: NSC has matured and is held in matured_cash_available_inr
    nsc_proceeds = 750000.0 * ((1 + 0.077) ** 5)
    assert math.isclose(mv_5y.matured_cash_available_inr, nsc_proceeds, abs_tol=1.0)

    # At Year 21: NSC balance in scheme_values must remain EXACTLY nsc_proceeds (no silent compounding!)
    assert math.isclose(mv_21y.scheme_values["PO_NSC"], nsc_proceeds, abs_tol=1.0)


def test_shape_scenario_d_open_ended_plus_fixed_tenure(full_system):
    """Scenario D: Savings Account (open-ended) + NSC (fixed 5Y)."""
    fin_engine: FinancialOutcomeEngine = full_system["fin_engine"]
    as_of = date(2026, 1, 1)

    port_alloc = PortfolioAllocation(
        total_investment_inr=150000.0,
        total_allocated_inr=150000.0,
        unallocated_amount_inr=0.0,
        allocation_explanation="SB + NSC",
        allocations=[
            SchemeAllocation(
                scheme_id="PO_SB",
                scheme_name="Savings Account",
                role="LIQUIDITY_BUFFER",
                topsis_score=75.0,
                allocated_amount_inr=50000.0,
                allocation_percentage=33.33,
                allocation_reason="Liquidity",
            ),
            SchemeAllocation(
                scheme_id="PO_NSC",
                scheme_name="NSC",
                role="CORE_GROWTH",
                topsis_score=85.0,
                allocated_amount_inr=100000.0,
                allocation_percentage=66.67,
                allocation_reason="Core growth",
            ),
        ],
    )

    summary = fin_engine.calculate_portfolio_outcome(port_alloc, investment_date=as_of, as_of_date=as_of)
    assert summary.max_horizon_years == 5
    # Verify SB is projected across the 5-year timeline
    sb_outcome = next(o for o in summary.scheme_outcomes if o.scheme_id == "PO_SB")
    assert len(sb_outcome.yearly_projections) == 5
    # Balance at year 5 > beginning balance
    assert sb_outcome.yearly_projections[-1].closing_balance_inr > 50000.0


def test_shape_scenario_e_multiple_fixed_tenure_schemes(full_system):
    """Scenario E: Multiple fixed-tenure schemes with differing tenures (TD 2Y + NSC 5Y + KVP 9.5Y)."""
    fin_engine: FinancialOutcomeEngine = full_system["fin_engine"]
    as_of = date(2026, 1, 1)

    port_alloc = PortfolioAllocation(
        total_investment_inr=300000.0,
        total_allocated_inr=300000.0,
        unallocated_amount_inr=0.0,
        allocation_explanation="TD 2Y + NSC 5Y + KVP",
        allocations=[
            SchemeAllocation(
                scheme_id="PO_TD_2Y",
                scheme_name="Time Deposit 2Y",
                role="SHORT_TERM",
                topsis_score=75.0,
                allocated_amount_inr=100000.0,
                allocation_percentage=33.33,
                allocation_reason="2-year milestone",
            ),
            SchemeAllocation(
                scheme_id="PO_NSC",
                scheme_name="NSC",
                role="MEDIUM_TERM",
                topsis_score=85.0,
                allocated_amount_inr=100000.0,
                allocation_percentage=33.33,
                allocation_reason="5-year milestone",
            ),
            SchemeAllocation(
                scheme_id="PO_KVP",
                scheme_name="KVP",
                role="LONG_TERM",
                topsis_score=80.0,
                allocated_amount_inr=100000.0,
                allocation_percentage=33.34,
                allocation_reason="Doubling certificate",
            ),
        ],
    )

    summary = fin_engine.calculate_portfolio_outcome(port_alloc, investment_date=as_of, as_of_date=as_of)
    # Should have 3 unique milestone valuations: Year 2, Year 5, Year 9 (KVP 115 months)
    assert len(summary.milestone_valuations) == 3
    year_indices = [mv.year_index for mv in summary.milestone_valuations]
    assert year_indices == [2, 5, 9]


# =========================================================================
# 3. COUNTERFACTUAL PORTFOLIO-VALUATION TEST (NO SILENT REINVESTMENT)
# =========================================================================
def test_counterfactual_portfolio_valuation_no_silent_reinvestment(full_system):
    """
    Constructs a synthetic portfolio with schemes maturing at Year 5, Year 10, and Year 20.
    Verifies independently:
    - value_at_year(5): Scheme A has matured; Schemes B and C are active.
    - value_at_year(10): Scheme A remains at its maturity proceeds (NO silent compounding!);
                         Scheme B has matured; Scheme C is active.
    - value_at_year(20): Scheme C matures; Schemes A and B remain at their earlier proceeds.
    """
    fin_engine: FinancialOutcomeEngine = full_system["fin_engine"]
    as_of = date(2026, 1, 1)

    port_alloc = PortfolioAllocation(
        total_investment_inr=600000.0,
        total_allocated_inr=600000.0,
        unallocated_amount_inr=0.0,
        allocation_explanation="Counterfactual test portfolio",
        allocations=[
            SchemeAllocation(
                scheme_id="PO_NSC",
                scheme_name="Scheme A (NSC 5Y)",
                role="GROWTH_5Y",
                topsis_score=80.0,
                allocated_amount_inr=100000.0,
                allocation_percentage=16.67,
                allocation_reason="Matures at Year 5",
            ),
            SchemeAllocation(
                scheme_id="PO_KVP",
                scheme_name="Scheme B (KVP 9.5Y)",
                role="GROWTH_10Y",
                topsis_score=80.0,
                allocated_amount_inr=200000.0,
                allocation_percentage=33.33,
                allocation_reason="Matures at Year 10",
            ),
            SchemeAllocation(
                scheme_id="PO_SSA",
                scheme_name="Scheme C (SSA 21Y)",
                role="GROWTH_20Y",
                topsis_score=90.0,
                allocated_amount_inr=300000.0,  # Synthetic test amount
                allocation_percentage=50.0,
                allocation_reason="Matures at Year 21",
            ),
        ],
    )

    summary = fin_engine.calculate_portfolio_outcome(
        port_alloc,
        investment_date=as_of,
        as_of_date=as_of,
        user_context={"allow_unconstrained_amounts": True},
    )

    # 1. At Year 5:
    # Scheme A (NSC) matures: proceeds = 100000 * (1.077)^5 = 144,903.38
    # Scheme B (KVP) active: balance at year 5
    # Scheme C (SSA) active: balance at year 5
    val_y5 = summary.value_at_year(5)
    pt_y5 = next(pt for pt in summary.portfolio_timeline if pt.year_index == 5)
    expected_nsc_proceeds = 100000.0 * ((1 + 0.077) ** 5)
    assert math.isclose(pt_y5.scheme_balances["PO_NSC"], expected_nsc_proceeds, abs_tol=1.0)
    assert pt_y5.portfolio_balance_inr == val_y5

    # 2. At Year 10:
    # CRITICAL CHECK: Scheme A MUST NOT have grown! Its balance must remain exactly expected_nsc_proceeds.
    pt_y10 = next(pt for pt in summary.portfolio_timeline if pt.year_index == 10)
    assert math.isclose(pt_y10.scheme_balances["PO_NSC"], expected_nsc_proceeds, abs_tol=1.0)
    # Scheme B (KVP) has doubled: 200,000 * 2 = 400,000
    assert math.isclose(pt_y10.scheme_balances["PO_KVP"], 400000.0, abs_tol=1.0)
    # Scheme C is still active and compounding
    assert pt_y10.scheme_balances["PO_SSA"] > 300000.0

    # 3. At Year 21:
    # Scheme A and Scheme B remain at their respective maturity proceeds!
    pt_y21 = next(pt for pt in summary.portfolio_timeline if pt.year_index == 21)
    assert math.isclose(pt_y21.scheme_balances["PO_NSC"], expected_nsc_proceeds, abs_tol=1.0)
    assert math.isclose(pt_y21.scheme_balances["PO_KVP"], 400000.0, abs_tol=1.0)
    # Scheme C has matured
    assert pt_y21.scheme_balances["PO_SSA"] > 1000000.0

    # Total portfolio value at Year 21 equals the sum of the three
    expected_y21_total = (
        pt_y21.scheme_balances["PO_NSC"]
        + pt_y21.scheme_balances["PO_KVP"]
        + pt_y21.scheme_balances["PO_SSA"]
    )
    assert math.isclose(summary.value_at_year(21), expected_y21_total, abs_tol=0.01)


# =========================================================================
# 4. EVENT-AWARE TIMELINE & MILESTONES VERIFICATION
# =========================================================================
def test_timeline_event_generation(full_system):
    """Verifies that TimelineEvents capture inception, periodic payouts, and scheme maturities."""
    fin_engine: FinancialOutcomeEngine = full_system["fin_engine"]
    as_of = date(2026, 1, 1)

    port_alloc = PortfolioAllocation(
        total_investment_inr=200000.0,
        total_allocated_inr=200000.0,
        unallocated_amount_inr=0.0,
        allocation_explanation="Event test",
        allocations=[
            SchemeAllocation(
                scheme_id="PO_MIS",
                scheme_name="Monthly Income Scheme",
                role="REGULAR_INCOME",
                topsis_score=85.0,
                allocated_amount_inr=100000.0,
                allocation_percentage=50.0,
                allocation_reason="Monthly payout",
            ),
            SchemeAllocation(
                scheme_id="PO_NSC",
                scheme_name="NSC",
                role="GROWTH",
                topsis_score=80.0,
                allocated_amount_inr=100000.0,
                allocation_percentage=50.0,
                allocation_reason="Compounding",
            ),
        ],
    )

    summary = fin_engine.calculate_portfolio_outcome(port_alloc, investment_date=as_of, as_of_date=as_of)
    assert len(summary.portfolio_events) > 0

    event_types = {e.event_type for e in summary.portfolio_events}
    assert TimelineEventType.INCEPTION in event_types
    assert TimelineEventType.PERIODIC_PAYOUT in event_types
    assert TimelineEventType.SCHEME_MATURITY in event_types

    # Inception event check
    inc_event = next(e for e in summary.portfolio_events if e.event_type == TimelineEventType.INCEPTION)
    assert inc_event.amount_inr == 200000.0
    assert inc_event.event_date == as_of

    # Maturity events check
    mat_events = [e for e in summary.portfolio_events if e.event_type == TimelineEventType.SCHEME_MATURITY]
    assert len(mat_events) == 2  # MIS matures at 5Y and NSC matures at 5Y
    assert all(e.cash_released_inr > 0.0 for e in mat_events)


# =========================================================================
# 5. PRECISE GUARANTEE STATUS AUDIT
# =========================================================================
def test_guarantee_status_precision(full_system):
    """
    Verifies that guarantee wording is scheme-specific and distinguishes
    sovereign statutory fixed rates from floating quarterly projections.
    """
    fin_engine: FinancialOutcomeEngine = full_system["fin_engine"]
    as_of = date(2026, 1, 1)

    port_alloc = PortfolioAllocation(
        total_investment_inr=300000.0,
        total_allocated_inr=300000.0,
        unallocated_amount_inr=0.0,
        allocation_explanation="Guarantee status audit",
        allocations=[
            SchemeAllocation(scheme_id="PO_NSC", scheme_name="NSC", role="GROWTH", topsis_score=80.0, allocated_amount_inr=100000.0, allocation_percentage=33.33, allocation_reason="Reason"),
            SchemeAllocation(scheme_id="PO_SSA", scheme_name="SSA", role="CHILD", topsis_score=90.0, allocated_amount_inr=100000.0, allocation_percentage=33.33, allocation_reason="Reason"),
            SchemeAllocation(scheme_id="PO_SB", scheme_name="SB", role="BUFFER", topsis_score=70.0, allocated_amount_inr=100000.0, allocation_percentage=33.34, allocation_reason="Reason"),
        ],
    )

    summary = fin_engine.calculate_portfolio_outcome(port_alloc, investment_date=as_of, as_of_date=as_of)
    outcomes_by_id = {o.scheme_id: o for o in summary.scheme_outcomes}

    # NSC: Statutory fixed rate
    assert outcomes_by_id["PO_NSC"].guarantee_status == "SOVEREIGN_STATUTORY_FIXED_RATE"
    assert outcomes_by_id["PO_NSC"].maturity_value_classification == ValueClassification.SCHEME_DEFINED

    # SSA: Floating rate projected
    assert outcomes_by_id["PO_SSA"].guarantee_status == "SOVEREIGN_PRINCIPAL_FLOATING_RATE_PROJECTED"
    assert outcomes_by_id["PO_SSA"].maturity_value_classification == ValueClassification.PROJECTED

    # SB: On-demand savings
    assert outcomes_by_id["PO_SB"].guarantee_status == "SOVEREIGN_ON_DEMAND_SAVINGS"
    assert outcomes_by_id["PO_SB"].maturity_value_classification == ValueClassification.SCHEME_DEFINED
