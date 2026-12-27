"""
Phase 9.2: Financial Allocation and Calculation Integration Regression Suite.
Exhaustively verifies:
1. All 27 canonical schemes under varying financial inputs.
2. Complete capital conservation (allocated + unallocated == total capital).
3. Statutory limit enforcement (SCSS ₹30L, MIS ₹9L/₹15L, PPF/SSA ₹1.5L).
4. Strict separation between maturity principal returned and periodic income cashflows.
5. Invariant of zero double-counting in multi-scheme portfolios.
6. Informational/Insurance/Social Security zero fabricated compounding.
7. Existing holdings headroom reduction.
8. Explicit milestone dates without silent reinvestment.
9. Strict exclusion of legacy PO_MSSC.
"""
from datetime import date
from pathlib import Path
import json
import pytest
from typing import Dict, Any

from src.dak_nivesh.financial_engine.models import (
    FinancialCalculationStatus,
    ProductBehaviorClass,
    PayoutFrequency,
    ValueClassification,
)
from src.dak_nivesh.financial_engine.calculators import (
    CALCULATOR_REGISTRY,
    InformationalBenefitCalculator,
)
from src.dak_nivesh.financial_engine.engine import FinancialOutcomeEngine
from src.dak_nivesh.financial_engine.parameters import resolve_scheme_rate
from src.dak_nivesh.recommendation_contract.result_models import (
    PortfolioAllocation,
    SchemeAllocation,
)
from src.dak_nivesh.recommendation_contract.portfolio_allocator import PortfolioAllocator
from src.dak_nivesh.citizen_domain.portfolio_requirements import PortfolioRequirements
from src.dak_nivesh.citizen_domain.scheme_factors import SchemeSuitabilityRegistry
from src.dak_nivesh.citizen_domain.citizen_financial_profile import (
    CitizenFinancialProfile,
    ExistingHolding,
    AccountHoldingConfiguration,
)
from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile
from src.dak_nivesh.citizen_domain.goals import CitizenGoal
from src.dak_nivesh.citizen_domain.preferences import CitizenPreferences
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.recommendation_contract.recommendation_engine import RecommendationEngine
from src.dak_nivesh.service.recommendation_service import CustomerRecommendationService
from src.dak_nivesh.api import DakNiveshAPI
from src.dak_nivesh.financial_feasibility import (
    FinancialFeasibilityEngine,
    FinancialFeasibilityStatus,
    FeasibilityReasonCode,
)


# ==============================================================================
# Fixtures
# ==============================================================================

@pytest.fixture(scope="module")
def app_env():
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo,
    )
    temporal_engine = TemporalPolicyEngine(repository=repo)
    rec_engine = RecommendationEngine(engine=temporal_engine)
    service = CustomerRecommendationService(recommendation_engine=rec_engine)
    api = DakNiveshAPI(service=service)
    return {
        "engine": rec_engine,
        "service": service,
        "api": api,
    }


# ==============================================================================
# 1. Exhaustive Verification Across All 27 Canonical Schemes
# ==============================================================================

CANONICAL_27_SCHEMES = [
    # 12 Small Savings
    "PO_SB", "PO_TD_1YR", "PO_TD_2YR", "PO_TD_3YR", "PO_TD_5YR",
    "PO_RD", "PO_MIS", "PO_SCSS", "PO_PPF", "PO_SSA", "PO_NSC", "PO_KVP",
    # 6 PLI
    "PLI_SURAKSHA", "PLI_SUVIDHA", "PLI_SANTOSH", "PLI_SUMANGAL",
    "PLI_YUGAL_SURAKSHA", "PLI_BAL_JEEVAN_BIMA",
    # 6 RPLI
    "RPLI_GRAM_SURAKSHA", "RPLI_GRAM_SUVIDHA", "RPLI_GRAM_SANTOSH",
    "RPLI_GRAM_SUMANGAL", "RPLI_GRAM_PRIYA", "RPLI_BAL_JEEVAN_BIMA",
    # 3 Social Security
    "SOC_SEC_APY", "SOC_SEC_PMJJBY", "SOC_SEC_PMSBY",
]


@pytest.mark.parametrize("scheme_id", CANONICAL_27_SCHEMES)
def test_all_27_schemes_financial_outcome_integrity(scheme_id: str):
    """
    Every canonical scheme must execute through FinancialOutcomeEngine without
    unhandled exceptions, maintaining strict mathematical invariants.
    """
    engine = FinancialOutcomeEngine()
    test_amount = 100000.0  # ₹1 Lakh
    alloc = SchemeAllocation(
        scheme_id=scheme_id,
        scheme_name=scheme_id,
        role="CORE_PORTFOLIO",
        allocated_amount_inr=test_amount,
        allocation_percentage=100.0,
        topsis_score=0.90,
        allocation_reason="Test allocation for canonical scheme",
    )
    port_alloc = PortfolioAllocation(
        total_investment_inr=test_amount,
        total_allocated_inr=test_amount,
        unallocated_amount_inr=0.0,
        allocation_status="FULLY_ALLOCATED",
        allocation_method="TEST",
        allocation_explanation="Test explanation",
        allocations=[alloc],
    )

    summary = engine.calculate_portfolio_outcome(
        portfolio_allocation=port_alloc,
        investment_date=date(2025, 4, 1),
    )

    assert summary.schemes_count == 1
    assert summary.total_investment_inr == test_amount
    outcome = summary.scheme_outcomes[0]
    assert outcome.scheme_id == scheme_id

    # Branch by product behavior class
    if scheme_id.startswith("PLI_") or scheme_id.startswith("RPLI_"):
        assert outcome.calculation_status == FinancialCalculationStatus.INFORMATIONAL
        assert outcome.product_behavior_class == ProductBehaviorClass.INSURANCE_INDEMNITY
        assert outcome.projected_interest_earned_inr == 0.0
        assert len(outcome.yearly_projections) == 0
        assert len(outcome.policy_benefits) > 0
    elif scheme_id == "SOC_SEC_APY":
        assert outcome.calculation_status == FinancialCalculationStatus.INFORMATIONAL
        assert outcome.product_behavior_class == ProductBehaviorClass.PENSION_BENEFIT
        assert outcome.projected_interest_earned_inr == 0.0
        assert len(outcome.policy_benefits) > 0
    elif scheme_id in ("SOC_SEC_PMJJBY", "SOC_SEC_PMSBY"):
        assert outcome.calculation_status == FinancialCalculationStatus.INFORMATIONAL
        assert outcome.product_behavior_class == ProductBehaviorClass.INSURANCE_INDEMNITY
        assert outcome.projected_interest_earned_inr == 0.0
        assert len(outcome.policy_benefits) > 0
    elif scheme_id in ("PO_MIS", "PO_SCSS"):
        assert outcome.calculation_status == FinancialCalculationStatus.CALCULATED
        assert outcome.product_behavior_class == ProductBehaviorClass.PERIODIC_PAYOUT
        assert outcome.maturity_proceeds_inr == test_amount  # Principal returned, NOT principal + interest
        assert outcome.maturity_principal_returned_inr == test_amount
        assert outcome.total_payout_received_inr > 0.0
        assert outcome.total_economic_value_inr == pytest.approx(
            outcome.invested_principal_inr + outcome.total_payout_received_inr, abs=0.01
        )
    elif scheme_id in ("PO_TD_1YR", "PO_TD_2YR", "PO_TD_3YR", "PO_TD_5YR"):
        assert outcome.calculation_status == FinancialCalculationStatus.CALCULATED
        assert outcome.product_behavior_class == ProductBehaviorClass.PERIODIC_PAYOUT
        assert outcome.maturity_principal_returned_inr == test_amount
        assert outcome.total_payout_received_inr > 0.0
        assert outcome.total_economic_value_inr == pytest.approx(
            outcome.invested_principal_inr + outcome.total_payout_received_inr, abs=0.01
        )
    elif scheme_id in ("PO_NSC", "PO_KVP"):
        assert outcome.calculation_status == FinancialCalculationStatus.CALCULATED
        assert outcome.product_behavior_class == ProductBehaviorClass.LUMP_SUM_ACCUMULATION
        assert outcome.maturity_proceeds_inr > test_amount
        assert outcome.projected_interest_earned_inr == pytest.approx(
            outcome.maturity_proceeds_inr - outcome.invested_principal_inr, abs=0.01
        )
    elif scheme_id in ("PO_PPF", "PO_SSA"):
        assert outcome.calculation_status == FinancialCalculationStatus.CALCULATED
        assert outcome.product_behavior_class == ProductBehaviorClass.FLEXIBLE_ANNUAL
        assert outcome.maturity_proceeds_inr > test_amount
    elif scheme_id == "PO_RD":
        assert outcome.calculation_status == FinancialCalculationStatus.CALCULATED
        assert outcome.product_behavior_class == ProductBehaviorClass.RECURRING_CONTRIBUTION
    elif scheme_id == "PO_SB":
        assert outcome.calculation_status == FinancialCalculationStatus.CALCULATED
        assert outcome.product_behavior_class == ProductBehaviorClass.FLEXIBLE_ON_DEMAND


def test_legacy_po_mssc_strictly_unmodeled():
    """Verify that PO_MSSC is strictly forbidden and produces NOT_MODELED."""
    assert "PO_MSSC" not in CALCULATOR_REGISTRY
    engine = FinancialOutcomeEngine()
    alloc = SchemeAllocation(
        scheme_id="PO_MSSC",
        scheme_name="Mahila Samman Savings Certificate",
        role="CORE_PORTFOLIO",
        allocated_amount_inr=100000.0,
        allocation_percentage=100.0,
        topsis_score=0.5,
        allocation_reason="Legacy test",
    )
    port_alloc = PortfolioAllocation(
        total_investment_inr=100000.0,
        total_allocated_inr=100000.0,
        unallocated_amount_inr=0.0,
        allocation_status="FULLY_ALLOCATED",
        allocation_method="TEST",
        allocation_explanation="Test explanation",
        allocations=[alloc],
    )
    summary = engine.calculate_portfolio_outcome(port_alloc)
    outcome = summary.scheme_outcomes[0]
    assert outcome.calculation_status == FinancialCalculationStatus.NOT_MODELED
    assert outcome.projected_interest_earned_inr == 0.0


# ==============================================================================
# 2. Capital Conservation & Statutory Limit Enforcement (via Full API)
# ==============================================================================

def test_mis_statutory_cap_unallocated_capital_accounting(app_env):
    """
    When a citizen provides ₹15,00,000 deployable capital and mandates regular income:
    - MIS individual statutory limit is ₹9,00,000.
    - Exactly ₹9,00,000 must be allocated to PO_MIS.
    - Remaining ₹6,00,000 must be tracked as unallocated capital.
    - Allocator status must be CAPACITY_CONSTRAINED.
    - Capital conservation must hold: total_allocated + unallocated == 15,00,000.
    - Financial outcome engine calculates monthly income for exactly ₹9,00,000.
    """
    api: DakNiveshAPI = app_env["api"]
    payload = {
        "userProfile": {
            "age": 58,
            "employmentSector": "Retired",
            "investorType": "Self",
            "hasGirlChild": False,
        },
        "investmentProfile": {
            "totalAmount": 1500000.0,
            "accessRequirement": "I don't expect to need this money soon",
            "investmentHorizon": "3-5 years",
        },
        "preferences": {
            "priorityOrder": ["regular_income", "safety", "higher_returns"],
        },
    }
    status, _, body = api.handle_request("POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8"))
    assert status == 200
    data = json.loads(body)

    pa = data["portfolio_allocation"]
    assert pa["allocation_status"] == "CAPACITY_CONSTRAINED"
    assert pa["total_allocated_inr"] == 900000.0
    assert pa["unallocated_amount_inr"] == 600000.0
    assert round(pa["total_allocated_inr"] + pa["unallocated_amount_inr"], 2) == 1500000.0

    alloc_map = {a["scheme_id"]: a["allocated_amount_inr"] for a in pa["allocations"]}
    assert alloc_map.get("PO_MIS") == 900000.0

    # Verify authoritative financial outcome integration
    pfs = data["portfolio_financial_summary"]
    assert pfs is not None
    assert pfs["total_investment_inr"] == 900000.0
    assert pfs["total_periodic_income_per_month_inr"] == pytest.approx(5550.00, abs=0.01)

    mis_outcome = next(o for o in pfs["scheme_outcomes"] if o["scheme_id"] == "PO_MIS")
    assert mis_outcome["maturity_proceeds_inr"] == 900000.0
    assert mis_outcome["total_payout_received_inr"] == pytest.approx(333000.00, abs=1.0)


def test_ppf_annual_limit_spillover_into_nsc(app_env):
    """
    When ₹30,00,000 is deployed with tax efficiency + long-term growth:
    - PPF statutory annual cap is ₹1,50,000.
    - NSC absorbs remaining ₹28,50,000.
    - Total allocated == ₹30,00,000 (100% capital conservation).
    - Roles: PPF is TAX_EFFICIENCY, NSC is CAPITAL_ABSORPTION.
    - Financial summary reflects both schemes.
    """
    api: DakNiveshAPI = app_env["api"]
    payload = {
        "userProfile": {
            "age": 40,
            "employmentSector": "Professional",
            "investorType": "Individual",
        },
        "investmentProfile": {
            "totalAmount": 3000000.0,
            "investmentHorizon": "5+ years",
            "accessRequirement": "I do not need access; looking for maximum growth",
        },
        "preferences": {
            "priorityOrder": ["tax_benefits", "higher_returns"],
        },
    }
    status, _, body = api.handle_request("POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8"))
    assert status == 200
    data = json.loads(body)

    pa = data["portfolio_allocation"]
    alloc_map = {a["scheme_id"]: a["allocated_amount_inr"] for a in pa["allocations"]}
    assert "PO_PPF" in alloc_map
    assert alloc_map["PO_PPF"] == 150000.0
    assert "PO_NSC" in alloc_map
    assert alloc_map["PO_NSC"] == 2850000.0
    assert pa["total_allocated_inr"] == 3000000.0
    assert pa["unallocated_amount_inr"] == 0.0

    roles_map = {a["scheme_id"]: a["role"] for a in pa["allocations"]}
    assert roles_map["PO_PPF"] == "TAX_EFFICIENCY"
    assert roles_map["PO_NSC"] == "CAPITAL_ABSORPTION"

    pfs = data["portfolio_financial_summary"]
    assert pfs is not None
    assert pfs["total_investment_inr"] == 3000000.0
    assert pfs["schemes_count"] == 2


# ==============================================================================
# 3. Principal Separation & Zero Double-Counting Invariants
# ==============================================================================

def test_portfolio_timeline_cashflow_separation_no_double_counting():
    """
    Multi-scheme portfolio combining periodic payout (PO_MIS) and compounding (PO_NSC):
    Total capital: ₹10,00,000 (₹5L in MIS, ₹5L in NSC).
    Verify:
    1. Beginning active balance == ₹10,00,000.
    2. MIS periodic payouts are collected in cumulative payouts received, NOT added into active balance.
    3. At Year 5 maturity:
       - MIS returns principal of ₹5,00,000 as matured cash.
       - NSC returns maturity proceeds of ~₹7,24,516 as matured cash.
       - Cumulative cash payouts collected over 5 years == ₹1,85,000.
       - Total cumulative earnings == (Matured Cash - Total Inception Capital) + Cumulative Payouts.
    """
    alloc_mis = SchemeAllocation(
        scheme_id="PO_MIS",
        scheme_name="Monthly Income Scheme",
        role="REGULAR_PAYOUT",
        allocated_amount_inr=500000.0,
        allocation_percentage=50.0,
        topsis_score=0.9,
        allocation_reason="Income",
    )
    alloc_nsc = SchemeAllocation(
        scheme_id="PO_NSC",
        scheme_name="National Savings Certificate",
        role="PRIMARY_GROWTH",
        allocated_amount_inr=500000.0,
        allocation_percentage=50.0,
        topsis_score=0.9,
        allocation_reason="Growth",
    )
    port = PortfolioAllocation(
        total_investment_inr=1000000.0,
        total_allocated_inr=1000000.0,
        unallocated_amount_inr=0.0,
        allocation_status="FULLY_ALLOCATED",
        allocation_method="TEST",
        allocation_explanation="Balanced income and growth test",
        allocations=[alloc_mis, alloc_nsc],
    )

    engine = FinancialOutcomeEngine()
    summary = engine.calculate_portfolio_outcome(port, investment_date=date(2025, 1, 1))

    assert summary.total_investment_inr == 1000000.0
    timeline = summary.portfolio_timeline
    assert len(timeline) == 5

    # Check Year 1: Active balance of MIS stays ₹5L, NSC compounds
    y1 = timeline[0]
    assert y1.year_index == 1
    assert y1.scheme_balances["PO_MIS"] == 500000.0  # MIS does not compound
    assert y1.scheme_balances["PO_NSC"] > 500000.0  # NSC compounds
    assert y1.annual_payout_inr == pytest.approx(37000.0, abs=1.0)  # 500k * 7.4%
    assert y1.total_payouts_received_to_date_inr == pytest.approx(37000.0, abs=1.0)

    # Check Year 5 Milestone
    mv5 = next(m for m in summary.milestone_valuations if m.year_index == 5)
    assert mv5.matured_cash_available_inr > 1200000.0  # ₹5L + ~₹7.24L
    assert mv5.cumulative_payouts_received_inr == pytest.approx(185000.0, abs=1.0)
    # Total economic benefit = matured cash + cumulative payouts = ~14,09,516
    assert mv5.matured_cash_available_inr + mv5.cumulative_payouts_received_inr > 1400000.0


# ==============================================================================
# 4. Existing Holdings Headroom Reduction Integration
# ==============================================================================

def test_scss_existing_holdings_headroom_deduction():
    """
    Senior Citizen with ₹10,00,000 existing SCSS holdings:
    - Statutory SCSS ceiling is ₹30,00,000.
    - Remaining headroom is ₹20,00,000.
    - Feasibility evaluation must approve ₹15,00,000 and reject ₹25,00,000.
    """
    feas_engine = FinancialFeasibilityEngine()

    holding = ExistingHolding(
        scheme_id="PO_SCSS",
        current_balance_inr=1000000.0,
        account_configuration=AccountHoldingConfiguration.INDIVIDUAL,
    )
    fin_profile_15 = CitizenFinancialProfile(
        available_lump_sum_inr=1500000.0,
        intended_postal_allocation_inr=1500000.0,
        existing_holdings=[holding],
    )
    citizen = CitizenProfile(age_years=65, is_resident_indian=True)

    # 1. Test ₹15L (feasible within ₹20L headroom)
    res_15 = feas_engine.evaluate_scheme("PO_SCSS", citizen, fin_profile_15)
    assert res_15.status == FinancialFeasibilityStatus.FEASIBLE
    assert res_15.remaining_headroom == 2000000.0
    assert FeasibilityReasonCode.EXISTING_HOLDING_REDUCES_HEADROOM in res_15.reason_codes

    # 2. Test ₹25L (infeasible because it exceeds ₹20L headroom)
    fin_profile_25 = CitizenFinancialProfile(
        available_lump_sum_inr=2500000.0,
        intended_postal_allocation_inr=2500000.0,
        existing_holdings=[holding],
    )
    res_25 = feas_engine.evaluate_scheme("PO_SCSS", citizen, fin_profile_25)
    assert res_25.status == FinancialFeasibilityStatus.INFEASIBLE
    assert FeasibilityReasonCode.AGGREGATE_LIMIT_EXCEEDED in res_25.reason_codes
    assert FeasibilityReasonCode.EXISTING_HOLDING_REDUCES_HEADROOM in res_25.reason_codes


# ==============================================================================
# 5. End-to-End Service Pipeline Outcome Verification
# ==============================================================================

def test_service_pipeline_financial_summary_presence(app_env):
    """
    Executes full customer recommendation session via CustomerRecommendationService
    and verifies that CustomerRecommendationView contains authoritative portfolio_financial_summary
    with complete scheme outcomes, milestone valuations, and disclosures.
    """
    service: CustomerRecommendationService = app_env["service"]
    citizen = CitizenProfile(
        age_years=45,
        is_resident_indian=True,
    )
    goal = CitizenGoal(
        primary_goal="WEALTH_GROWTH",
        target_horizon_years=5.0,
        approximate_investment_amount=500000.0,
    )
    preferences = CitizenPreferences(
        priority_order=["higher_returns", "safety"],
    )
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=500000.0,
    )

    view = service.evaluate_customer_session(
        citizen=citizen,
        goal=goal,
        preferences=preferences,
        financial_profile=fin_profile,
        is_capacity_mode=False,
    )

    assert view.portfolio_allocation is not None
    assert view.portfolio_financial_summary is not None
    pfs = view.portfolio_financial_summary
    assert pfs.total_investment_inr == 500000.0
    assert len(pfs.scheme_outcomes) > 0
    assert len(pfs.milestone_valuations) > 0
    assert len(pfs.key_portfolio_assumptions) > 0
    assert any("No Silent Reinvestment" in a for a in pfs.key_portfolio_assumptions)
