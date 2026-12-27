"""
Unit and Integration Tests for Step 5: Scheme-Level Financial Outcome & Projection Engine.

Test Matrix:
- Test A: Single Scheme Financial Outcome (NSC 5Y compounding)
- Test B: Multiple Scheme Portfolio Financial Summary (SSA + NSC + SB aggregation)
- Test C: Minimum Investment Bounds and Validation
- Test D: Statutory Ceiling Boundary Handling
- Test E: Maturity Date Calculation and Leap-Year Clamping
- Test F: Rate Changes and Temporal Metadata Verification
- Test G: Zero and Negative Amount Handling
- Test H: Strict Capital Conservation Invariant (Sum(Allocated) == Total Capital)
- Test I: End-to-End Pipeline Integration with Step 4.1 and CustomerRecommendationView
"""

import json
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
    STATUTORY_SCHEME_SPECS,
    resolve_scheme_rate,
)
from src.dak_nivesh.financial_engine.calculators.base import BaseSchemeCalculator, add_calendar_years
from src.dak_nivesh.financial_engine.calculators.nsc import NSCCalculator
from src.dak_nivesh.financial_engine.calculators.ssa import SSACalculator
from src.dak_nivesh.financial_engine.calculators.savings_account import SavingsAccountCalculator
from src.dak_nivesh.financial_engine.calculators.regular_income import RegularIncomeCalculator
from src.dak_nivesh.financial_engine.calculators.kvp import KVPCalculator
from src.dak_nivesh.financial_engine.calculators.time_deposit import TimeDepositCalculator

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
def rec_system():
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo,
    )
    engine = TemporalPolicyEngine(repo)
    rec_engine = RecommendationEngine(engine)
    api = DakNiveshAPI(rec_engine)
    return {
        "repo": repo,
        "engine": engine,
        "rec_engine": rec_engine,
        "api": api,
    }


# =========================================================================
# TEST A: Single Scheme Financial Outcome (NSC 5Y Compounding)
# =========================================================================
def test_single_scheme_nsc_outcome(rec_system):
    """Verify NSC 5-year compounding deemed reinvested interest and maturity."""
    calc = NSCCalculator()
    as_of = date(2026, 1, 1)
    rate_meta = resolve_scheme_rate("PO_NSC", rec_system["engine"], as_of)
    assert rate_meta.nominal_rate_pct == 7.7
    assert rate_meta.compounding_frequency == "ANNUAL"

    outcome = calc.calculate(
        scheme_id="PO_NSC",
        allocated_amount_inr=100000.0,
        rate_metadata=rate_meta,
        investment_date=as_of,
    )

    # 100,000 * (1.077)^5 = 144,903.38
    expected_maturity = 100000.0 * ((1 + 0.077) ** 5)
    assert outcome.scheme_id == "PO_NSC"
    assert outcome.allocated_amount_inr == 100000.0
    assert outcome.tenure_months == 60
    assert outcome.maturity_date == date(2031, 1, 1)
    assert outcome.value_classification == ValueClassification.SCHEME_DEFINED
    assert math.isclose(outcome.maturity_amount_inr, expected_maturity, abs_tol=1.0)
    assert math.isclose(outcome.total_interest_earned_inr, expected_maturity - 100000.0, abs_tol=1.0)
    assert outcome.total_payout_received_inr == 0.0
    assert len(outcome.yearly_projection) == 5
    # Check yearly progression
    assert outcome.yearly_projection[0].opening_balance_inr == 100000.0
    assert math.isclose(outcome.yearly_projection[0].interest_earned_inr, 7700.0, abs_tol=0.1)
    assert math.isclose(outcome.yearly_projection[4].closing_balance_inr, expected_maturity, abs_tol=1.0)


# =========================================================================
# TEST B: Multiple Scheme Portfolio Financial Summary (SSA + NSC + SB)
# =========================================================================
def test_multiple_scheme_portfolio_summary(rec_system):
    """Verify multi-scheme allocation aggregation into portfolio financial summary."""
    allocations = [
        SchemeAllocation(
            scheme_id="PO_SSA",
            scheme_name="Sukanya Samriddhi Account",
            role="PRIMARY_GROWTH",
            topsis_score=90.0,
            allocated_amount_inr=150000.0,
            allocation_percentage=15.0,
            allocation_reason="Long term girl child welfare",
        ),
        SchemeAllocation(
            scheme_id="PO_NSC",
            scheme_name="National Savings Certificate",
            role="CAPITAL_ABSORPTION",
            topsis_score=85.0,
            allocated_amount_inr=750000.0,
            allocation_percentage=75.0,
            allocation_reason="Core sovereign compounding",
        ),
        SchemeAllocation(
            scheme_id="PO_SB",
            scheme_name="Post Office Savings Account",
            role="LIQUIDITY_BUFFER",
            topsis_score=70.0,
            allocated_amount_inr=100000.0,
            allocation_percentage=10.0,
            allocation_reason="Emergency liquidity buffer",
        ),
    ]
    port_alloc = PortfolioAllocation(
        total_investment_inr=1000000.0,
        total_allocated_inr=1000000.0,
        unallocated_amount_inr=0.0,
        allocation_explanation="Optimal multi-scheme portfolio",
        allocations=allocations,
    )

    fin_engine = FinancialOutcomeEngine(temporal_engine=rec_system["engine"])
    as_of = date(2026, 1, 1)
    summary = fin_engine.calculate_portfolio_outcome(
        portfolio_allocation=port_alloc,
        investment_date=as_of,
        as_of_date=as_of,
    )

    assert summary.total_invested_inr == 1000000.0
    assert summary.has_long_term_projections is True  # Due to SSA 21Y
    assert summary.max_horizon_years == 21
    assert len(summary.scheme_outcomes) == 3
    assert len(summary.timeline) == 21

    # Scheme outcome validation
    outcomes_by_id = {o.scheme_id: o for o in summary.scheme_outcomes}
    assert outcomes_by_id["PO_SSA"].value_classification == ValueClassification.PROJECTED
    assert outcomes_by_id["PO_NSC"].value_classification == ValueClassification.SCHEME_DEFINED
    assert outcomes_by_id["PO_SB"].value_classification == ValueClassification.SCHEME_DEFINED

    # Invariant: total outcome == total invested + total interest
    assert math.isclose(
        summary.total_projected_outcome_inr,
        summary.total_invested_inr + summary.total_projected_interest_inr,
        abs_tol=0.01,
    )


# =========================================================================
# TEST C: Minimum Investment Bounds and Validation
# =========================================================================
def test_minimum_investment_bounds():
    """Verify schemes below statutory minimum deposit throw ValueError."""
    calc = NSCCalculator()
    rate_meta = resolve_scheme_rate("PO_NSC")
    # NSC statutory min is 1000
    with pytest.raises(ValueError, match="below statutory minimum"):
        calc.calculate("PO_NSC", 500.0, rate_meta)


# =========================================================================
# TEST D: Statutory Ceiling Boundary Handling
# =========================================================================
def test_statutory_ceiling_boundary():
    """Verify schemes exceeding statutory ceiling throw ValueError."""
    calc = SSACalculator()
    rate_meta = resolve_scheme_rate("PO_SSA")
    # SSA statutory cap is 1.5 Lakhs annual
    with pytest.raises(ValueError, match="exceeds statutory annual ceiling"):
        calc.calculate("PO_SSA", 200000.0, rate_meta)

    # Exactly 1.5 Lakhs should succeed
    outcome = calc.calculate("PO_SSA", 150000.0, rate_meta)
    assert outcome.allocated_amount_inr == 150000.0


# =========================================================================
# TEST E: Maturity Date Calculation and Leap-Year Clamping
# =========================================================================
def test_maturity_date_leap_year_clamping():
    """Verify leap day (Feb 29) + tenure correctly clamps to Feb 28."""
    leap_date = date(2024, 2, 29)
    # 5 years after 2024-02-29 is 2029-02-28 (non leap year)
    result_5y = BaseSchemeCalculator.add_calendar_years(leap_date, 5)
    assert result_5y == date(2029, 2, 28)

    # 4 years after 2024-02-29 is 2028-02-29 (leap year)
    result_4y = BaseSchemeCalculator.add_calendar_years(leap_date, 4)
    assert result_4y == date(2028, 2, 29)

    calc = NSCCalculator()
    rate_meta = resolve_scheme_rate("PO_NSC")
    outcome = calc.calculate("PO_NSC", 10000.0, rate_meta, investment_date=leap_date)
    assert outcome.maturity_date == date(2029, 2, 28)


# =========================================================================
# TEST F: Rate Changes and Temporal Metadata Verification
# =========================================================================
def test_rate_changes_and_temporal_metadata(rec_system):
    """Verify gazette rates and metadata reflect active policy from temporal engine."""
    rate_nsc = resolve_scheme_rate("PO_NSC", rec_system["engine"], date(2026, 1, 1))
    assert rate_nsc.nominal_rate_pct == 7.7
    assert rate_nsc.source_gazette_ref is not None

    rate_mis = resolve_scheme_rate("PO_MIS", rec_system["engine"], date(2026, 1, 1))
    assert rate_mis.nominal_rate_pct == 7.4
    assert rate_mis.payout_frequency == "MONTHLY"

    rate_scss = resolve_scheme_rate("PO_SCSS", rec_system["engine"], date(2026, 1, 1))
    assert rate_scss.nominal_rate_pct == 8.2
    assert rate_scss.payout_frequency == "QUARTERLY"


# =========================================================================
# TEST G: Zero and Negative Amount Handling
# =========================================================================
def test_zero_and_negative_amounts():
    """Verify zero amounts produce zero outcome and negative raises ValueError."""
    calc = NSCCalculator()
    rate_meta = resolve_scheme_rate("PO_NSC")

    with pytest.raises(ValueError, match="cannot be negative"):
        calc.calculate("PO_NSC", -5000.0, rate_meta)

    zero_outcome = calc.calculate("PO_NSC", 0.0, rate_meta)
    assert zero_outcome.allocated_amount_inr == 0.0
    assert zero_outcome.total_interest_earned_inr == 0.0
    assert zero_outcome.total_financial_benefit_inr == 0.0


# =========================================================================
# TEST H: Strict Capital Conservation Invariant
# =========================================================================
def test_capital_conservation_invariant(rec_system):
    """Verify sum of allocated amounts in financial outcome exactly equals input capital."""
    allocations = [
        SchemeAllocation(scheme_id="PO_NSC", scheme_name="NSC", role="GROWTH", topsis_score=80.0, allocated_amount_inr=300000.0, allocation_percentage=30.0, allocation_reason="Reason"),
        SchemeAllocation(scheme_id="PO_TD_5Y", scheme_name="TD 5Y", role="TERM", topsis_score=75.0, allocated_amount_inr=400000.0, allocation_percentage=40.0, allocation_reason="Reason"),
        SchemeAllocation(scheme_id="PO_SB", scheme_name="SB", role="BUFFER", topsis_score=70.0, allocated_amount_inr=300000.0, allocation_percentage=30.0, allocation_reason="Reason"),
    ]
    port_alloc = PortfolioAllocation(
        total_investment_inr=1000000.0,
        total_allocated_inr=1000000.0,
        unallocated_amount_inr=0.0,
        allocation_explanation="Portfolio",
        allocations=allocations,
    )

    fin_engine = FinancialOutcomeEngine(temporal_engine=rec_system["engine"])
    summary = fin_engine.calculate_portfolio_outcome(port_alloc)

    sum_outcomes_allocated = sum(o.allocated_amount_inr for o in summary.scheme_outcomes)
    assert sum_outcomes_allocated == 1000000.0
    assert summary.total_invested_inr == 1000000.0
    assert sum_outcomes_allocated == port_alloc.total_allocated_inr


# =========================================================================
# TEST I: End-to-End Integration with Step 4.1 and CustomerRecommendationView
# =========================================================================
def test_e2e_pipeline_with_step5_financial_outcomes(rec_system):
    """Verify that a full recommendation request produces Step 5 financial outcomes."""
    api = rec_system["api"]

    req_payload = {
        "user_profile": {
            "age": 35,
            "employment_sector": "private",
            "investor_type": "child",
            "has_girl_child": True,
            "girl_child_age": 8,
        },
        "investment_profile": {
            "total_amount": 1000000.0,
            "access_requirement": "may_need_some",
            "investment_horizon": "10_plus_years",
        },
        "preferences": {
            "selected_needs": ["wealth_growth", "safety"],
            "priority_order": ["returns", "safety", "growth", "liquidity"],
        },
        "as_of_date": "2026-01-01",
    }

    code, headers, body = api.handle_request(
        method="POST",
        path="/api/recommend",
        body_bytes=json.dumps(req_payload).encode("utf-8"),
    )

    assert code == 200
    data = json.loads(body)
    assert data["status"] == "RECOMMEND"
    assert "portfolio_financial_summary" in data
    assert data["portfolio_financial_summary"] is not None
    assert "financial_outcomes" in data
    assert len(data["financial_outcomes"]) > 0

    p_summary = data["portfolio_financial_summary"]
    assert p_summary["total_investment_inr"] == 1000000.0
    assert p_summary["total_projected_interest_inr"] > 0.0
    assert p_summary["total_outcome_value_inr"] > 1000000.0
    assert len(p_summary["portfolio_timeline"]) > 0

    # Ensure capital conservation holds across allocated scheme outcomes only
    # (financial_outcomes may also include indicative outcomes for trade-off candidates)
    allocated_ids = {a["scheme_id"] for a in data.get("portfolio_allocation", {}).get("allocations", [])}
    sum_scheme_allocations = sum(o["allocated_amount_inr"] for o in data["financial_outcomes"] if o["scheme_id"] in allocated_ids)
    assert sum_scheme_allocations == 1000000.0

    # Verify classifications exist
    classes = {o["maturity_value_classification"] for o in data["financial_outcomes"]}
    assert "scheme_defined" in classes or "projected" in classes
