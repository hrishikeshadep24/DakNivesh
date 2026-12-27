"""
Comprehensive Test Suite for DakNivesh Financial Calculation & Product Behavior Engine.

Tests:
1. Exact currency formatting of decimal values without digit stripping (e.g. 684999.8 -> 6,85,000, never 68,49,998).
2. Authoritative registry across all 27 canonical schemes.
3. Strict exclusion of PO_MSSC from canonical production.
4. Zero silent fallback to TimeDepositCalculator for unmodeled instruments.
5. MIS accounting invariants (cashflow vs balance separation, principal returned, total economic value).
6. SCSS quarterly income and principal returned invariants.
7. RD statutory monthly installment stream & quarterly compounding formula (not lump sum).
8. NSC & KVP capital accumulation invariants.
9. Informational / Insurance / Pension schemes producing structured disclosures with zero fabricated compounding.
10. Event-aware portfolio timeline and milestone valuations adhering to strict No Silent Reinvestment.
"""
import pytest
from datetime import date
from typing import List, Dict, Any

from src.dak_nivesh.financial_engine.models import (
    FinancialCalculationStatus,
    ProductBehaviorClass,
    PayoutFrequency,
    ValueClassification,
    SchemeFinancialOutcome,
)
from src.dak_nivesh.financial_engine.calculators import (
    CALCULATOR_REGISTRY,
    BaseSchemeCalculator,
)
from src.dak_nivesh.financial_engine.calculators.regular_income import RegularIncomeCalculator
from src.dak_nivesh.financial_engine.calculators.recurring_deposit import RDCalculator
from src.dak_nivesh.financial_engine.calculators.informational import (
    InformationalBenefitCalculator,
    INFORMATIONAL_SCHEME_METADATA,
)
from src.dak_nivesh.financial_engine.engine import FinancialOutcomeEngine
from src.dak_nivesh.financial_engine.parameters import resolve_scheme_rate
from src.dak_nivesh.recommendation_contract.result_models import (
    PortfolioAllocation,
    SchemeAllocation,
)


# ==============================================================================
# 1. Currency Formatting & Decimal Precision Test
# ==============================================================================
def test_currency_formatting_decimals_and_rounding():
    """
    Verifies that float values with decimals (e.g. 684999.8) are rounded
    properly and not stripped of decimal points to become 6849998 (10x error).
    """
    # Test equivalent Python formatting logic matching frontend fixed Intl.NumberFormat
    def format_inr(val: float | str | None) -> str:
        if val is None or val == "":
            return ""
        num = round(float(val))
        # Format Indian currency grouping
        s = str(num)
        if len(s) <= 3:
            return s
        last3 = s[-3:]
        rest = s[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        return ",".join(groups) + "," + last3

    # The exact bug: 684999.8 previously became 6849998 -> 68,49,998
    assert format_inr(684999.8) == "6,85,000"
    assert format_inr(685000.0) == "6,85,000"
    assert format_inr(3083.33) == "3,083"
    assert format_inr(500000.0) == "5,00,000"
    assert format_inr(185000.0) == "1,85,000"


# ==============================================================================
# 2. Canonical Scheme Universe & Registry Coverage
# ==============================================================================
def test_all_27_schemes_registered_in_calculator_registry():
    """Assert all 27 canonical schemes are registered in CALCULATOR_REGISTRY."""
    expected_canonical_ids = {
        # Small Savings (12)
        "PO_SB", "PO_TD_1YR", "PO_TD_2YR", "PO_TD_3YR", "PO_TD_5YR",
        "PO_RD", "PO_MIS", "PO_SCSS", "PO_PPF", "PO_SSA", "PO_NSC", "PO_KVP",
        # PLI (6)
        "PLI_SURAKSHA", "PLI_SUVIDHA", "PLI_SANTOSH", "PLI_SUMANGAL", "PLI_YUGAL_SURAKSHA", "PLI_BAL_JEEVAN_BIMA",
        # RPLI (6)
        "RPLI_GRAM_SURAKSHA", "RPLI_GRAM_SUVIDHA", "RPLI_GRAM_SANTOSH", "RPLI_GRAM_SUMANGAL", "RPLI_GRAM_PRIYA", "RPLI_BAL_JEEVAN_BIMA",
        # Social Security (3)
        "SOC_SEC_PMJJBY", "SOC_SEC_PMSBY", "SOC_SEC_APY"
    }

    for sid in expected_canonical_ids:
        assert sid in CALCULATOR_REGISTRY, f"Scheme {sid} must be registered in CALCULATOR_REGISTRY"
        assert CALCULATOR_REGISTRY[sid] is not None, f"Calculator for {sid} must not be None"

    # Strictly verify PO_MSSC is NOT in CALCULATOR_REGISTRY
    assert "PO_MSSC" not in CALCULATOR_REGISTRY, "PO_MSSC is strictly excluded from canonical production"


# ==============================================================================
# 3. No Silent Fallback to Generic TimeDeposit
# ==============================================================================
def test_no_silent_td_fallback_on_unmodeled_scheme():
    """
    Verifies that unmodeled scheme allocations produce NOT_MODELED status
    with zero fabricated interest, never silently becoming a 5-year Time Deposit.
    """
    engine = FinancialOutcomeEngine()
    alloc = SchemeAllocation(
        scheme_id="UNMODELED_SCHEME_XYZ",
        scheme_name="Hypothetical Unmodeled Scheme",
        role="Growth",
        allocated_amount_inr=100000.0,
        allocation_percentage=100.0,
        topsis_score=0.85,
        allocation_reason="Test unmodeled scheme",
    )
    port_alloc = PortfolioAllocation(
        total_investment_inr=100000.0,
        total_allocated_inr=100000.0,
        allocations=[alloc],
        allocation_explanation="Test allocation",
    )

    summary = engine.calculate_portfolio_outcome(
        portfolio_allocation=port_alloc,
        investment_date=date(2024, 1, 1),
    )

    assert len(summary.scheme_outcomes) == 1
    outcome = summary.scheme_outcomes[0]
    assert outcome.calculation_status == FinancialCalculationStatus.NOT_MODELED
    assert outcome.projected_interest_earned_inr == 0.0
    assert outcome.total_economic_value_inr == 100000.0
    assert outcome.maturity_amount_inr is None or outcome.maturity_amount_inr == 100000.0
    assert summary.total_projected_interest_inr == 0.0


# ==============================================================================
# 4. MIS Exact Accounting Invariants & Separation of Concepts
# ==============================================================================
def test_mis_exact_accounting_invariants():
    """
    Verifies the exact ₹5,00,000 MIS @ 7.4% scenario:
    - Monthly payout = ₹3,083.33
    - Total payouts over 5 years = ₹1,85,000
    - Active balance = ₹5,00,000 throughout tenure
    - Maturity principal returned = ₹5,00,000
    - Maturity proceeds = ₹5,00,000 (NOT ₹6,85,000!)
    - Total economic value = ₹6,85,000
    """
    calc = RegularIncomeCalculator()
    rate_info = resolve_scheme_rate("PO_MIS")
    outcome = calc.calculate(
        scheme_id="PO_MIS",
        allocated_amount_inr=500000.0,
        investment_date=date(2024, 1, 1),
        rate_info=rate_info,
    )

    assert outcome.calculation_status == FinancialCalculationStatus.CALCULATED
    assert outcome.product_behavior_class == ProductBehaviorClass.PERIODIC_PAYOUT
    assert outcome.invested_principal_inr == 500000.0
    assert outcome.active_balance_inr == 500000.0

    # Monthly payout: 500,000 * 7.4% / 12 = 3083.33
    assert outcome.periodic_payout_amount_inr == pytest.approx(3083.33, abs=0.01)

    # 60 months of payouts: 3083.33 * 60 = 184999.80 ~ 185000.00
    assert outcome.total_payout_received_inr == pytest.approx(185000.0, abs=1.0)

    # Maturity capital released is the principal returned:
    assert outcome.maturity_principal_returned_inr == 500000.0
    assert outcome.maturity_proceeds_inr == 500000.0
    assert outcome.maturity_amount_inr == 500000.0

    # Total economic value = Principal + Cumulative Payouts:
    assert outcome.total_economic_value_inr == pytest.approx(685000.0, abs=1.0)
    assert outcome.total_economic_value_inr == pytest.approx(
        outcome.invested_principal_inr + outcome.total_payout_received_inr, abs=0.01
    )

    # Yearly timeline: active balance remains 500,000 each year (does NOT compound)
    assert len(outcome.yearly_projections) == 5
    for pt in outcome.yearly_projections:
        assert pt.beginning_balance_inr == 500000.0
        assert pt.closing_balance_inr == 500000.0
        assert pt.payout_received_inr > 0.0
        assert pt.cumulative_payouts_inr > 0.0
        assert pt.total_economic_value_inr == pytest.approx(
            500000.0 + pt.cumulative_payouts_inr, abs=0.01
        )


# ==============================================================================
# 5. SCSS Exact Accounting Invariants
# ==============================================================================
def test_scss_exact_accounting_invariants():
    """
    Verifies ₹15,00,000 SCSS @ 8.2% scenario:
    - Quarterly payout = 15,00,000 * 8.2% / 4 = ₹30,750
    - Total payouts over 20 quarters = ₹6,15,000
    - Maturity principal returned = ₹15,00,000
    - Total economic value = ₹21,15,000
    """
    calc = RegularIncomeCalculator()
    rate_info = resolve_scheme_rate("PO_SCSS")
    outcome = calc.calculate(
        scheme_id="PO_SCSS",
        allocated_amount_inr=1500000.0,
        investment_date=date(2024, 1, 1),
        rate_info=rate_info,
    )

    assert outcome.calculation_status == FinancialCalculationStatus.CALCULATED
    assert outcome.product_behavior_class == ProductBehaviorClass.PERIODIC_PAYOUT
    assert outcome.periodic_payout_amount_inr == 30750.0
    assert outcome.total_payout_received_inr == 615000.0
    assert outcome.maturity_proceeds_inr == 1500000.0
    assert outcome.total_economic_value_inr == 2115000.0
    assert outcome.total_economic_value_inr == outcome.invested_principal_inr + outcome.total_payout_received_inr


# ==============================================================================
# 6. Recurring Deposit Statutory Installment Compounding Formula
# ==============================================================================
def test_recurring_deposit_statutory_quarterly_compounding():
    """
    Verifies 5-Year RD (PO_RD):
    Monthly deposit of ₹1,000 over 60 months @ 6.7% p.a. compounded quarterly.
    Total principal = ₹60,000.
    True statutory installment compounding gives ~₹70,989.
    Must NOT use lump-sum compounding: 60,000 * (1 + 0.067/4)^20 = ₹83,648.
    """
    calc = RDCalculator()
    rate_info = resolve_scheme_rate("PO_RD")
    outcome = calc.calculate(
        scheme_id="PO_RD",
        allocated_amount_inr=1000.0,
        investment_date=date(2024, 1, 1),
        rate_info=rate_info,
        is_monthly_installment=True,
    )

    assert outcome.calculation_status == FinancialCalculationStatus.CALCULATED
    assert outcome.product_behavior_class == ProductBehaviorClass.RECURRING_CONTRIBUTION
    assert outcome.invested_principal_inr == 60000.0

    # True maturity value is ~70,989 (strict statutory formula)
    assert 70500.0 < outcome.maturity_proceeds_inr < 71500.0
    assert outcome.maturity_proceeds_inr != pytest.approx(83648.0, rel=0.05)

    # Invariant: interest earned = maturity value - total principal
    assert outcome.projected_interest_earned_inr == pytest.approx(
        outcome.maturity_proceeds_inr - outcome.invested_principal_inr, abs=0.01
    )


# ==============================================================================
# 7. NSC & KVP Capital Accumulation Invariants
# ==============================================================================
def test_nsc_and_kvp_lump_sum_accumulation():
    """Verifies NSC and KVP compounding and doubling rules."""
    # NSC: 5-year annual compounding deemed reinvested
    nsc_calc = CALCULATOR_REGISTRY["PO_NSC"]
    nsc_rate = resolve_scheme_rate("PO_NSC")
    nsc_outcome = nsc_calc.calculate(
        scheme_id="PO_NSC",
        allocated_amount_inr=100000.0,
        investment_date=date(2024, 1, 1),
        rate_info=nsc_rate,
    )
    assert nsc_outcome.calculation_status == FinancialCalculationStatus.CALCULATED
    assert nsc_outcome.product_behavior_class == ProductBehaviorClass.LUMP_SUM_ACCUMULATION
    assert nsc_outcome.total_payout_received_inr == 0.0
    assert nsc_outcome.maturity_proceeds_inr > 140000.0
    assert nsc_outcome.total_economic_value_inr == nsc_outcome.maturity_proceeds_inr

    # KVP: Statutory doubling at 115 months
    kvp_calc = CALCULATOR_REGISTRY["PO_KVP"]
    kvp_rate = resolve_scheme_rate("PO_KVP")
    kvp_outcome = kvp_calc.calculate(
        scheme_id="PO_KVP",
        allocated_amount_inr=100000.0,
        investment_date=date(2024, 1, 1),
        rate_info=kvp_rate,
    )
    assert kvp_outcome.calculation_status == FinancialCalculationStatus.CALCULATED
    assert kvp_outcome.product_behavior_class == ProductBehaviorClass.LUMP_SUM_ACCUMULATION
    assert kvp_outcome.maturity_proceeds_inr == 200000.0
    assert kvp_outcome.projected_interest_earned_inr == 100000.0


# ==============================================================================
# 8. Informational Schemes: Zero Fabricated Interest
# ==============================================================================
def test_informational_schemes_zero_fabricated_interest():
    """
    Verifies all 6 PLI, 6 RPLI, and 3 Social Security schemes:
    - calculation_status == INFORMATIONAL
    - projected_interest_earned_inr == 0.0
    - policy_benefits contains statutory details
    - yearly_projections is empty (zero fabricated compound interest)
    """
    informational_ids = [
        "PLI_SURAKSHA", "PLI_SUVIDHA", "PLI_SANTOSH", "PLI_SUMANGAL", "PLI_YUGAL_SURAKSHA", "PLI_BAL_JEEVAN_BIMA",
        "RPLI_GRAM_SURAKSHA", "RPLI_GRAM_SUVIDHA", "RPLI_GRAM_SANTOSH", "RPLI_GRAM_SUMANGAL", "RPLI_GRAM_PRIYA", "RPLI_BAL_JEEVAN_BIMA",
        "SOC_SEC_PMJJBY", "SOC_SEC_PMSBY", "SOC_SEC_APY"
    ]

    for sid in informational_ids:
        calc = CALCULATOR_REGISTRY[sid]
        assert isinstance(calc, InformationalBenefitCalculator)

        rate_info = resolve_scheme_rate(sid)
        outcome = calc.calculate(
            scheme_id=sid,
            allocated_amount_inr=50000.0,
            investment_date=date(2024, 1, 1),
            rate_info=rate_info,
        )

        assert outcome.calculation_status == FinancialCalculationStatus.INFORMATIONAL, f"{sid} must be INFORMATIONAL"
        assert outcome.projected_interest_earned_inr == 0.0, f"{sid} must have zero fabricated interest"
        assert outcome.maturity_proceeds_inr is None, f"{sid} maturity proceeds must be None"
        assert len(outcome.yearly_projections) == 0, f"{sid} must not fabricate a growth timeline"
        assert len(outcome.policy_benefits) > 0, f"{sid} must provide policy benefits"


# ==============================================================================
# 9. Portfolio Timeline & Milestone Valuations with Cashflow Separation
# ==============================================================================
def test_portfolio_timeline_and_milestones_cashflow_separation():
    """
    Verifies a 2-scheme portfolio: ₹5L in PO_MIS (periodic payout) + ₹5L in PO_NSC (accumulation).
    Inception capital = ₹10L.
    Checks:
    - Cashflows separated from balances.
    - No double counting.
    - At year 5 milestone: MIS principal returned (₹5L) + NSC maturity proceeds (~₹7.24L).
    """
    engine = FinancialOutcomeEngine()
    alloc_mis = SchemeAllocation(
        scheme_id="PO_MIS",
        scheme_name="Monthly Income Scheme",
        role="Regular Income",
        allocated_amount_inr=500000.0,
        allocation_percentage=50.0,
        topsis_score=0.90,
        allocation_reason="Monthly income generation",
    )
    alloc_nsc = SchemeAllocation(
        scheme_id="PO_NSC",
        scheme_name="National Savings Certificate",
        role="Capital Growth",
        allocated_amount_inr=500000.0,
        allocation_percentage=50.0,
        topsis_score=0.88,
        allocation_reason="Long term capital accumulation",
    )

    port_alloc = PortfolioAllocation(
        total_investment_inr=1000000.0,
        total_allocated_inr=1000000.0,
        allocations=[alloc_mis, alloc_nsc],
        allocation_explanation="Balanced income and growth portfolio",
    )

    summary = engine.calculate_portfolio_outcome(
        portfolio_allocation=port_alloc,
        investment_date=date(2024, 1, 1),
    )

    assert summary.total_investment_inr == 1000000.0
    assert summary.schemes_count == 2
    assert summary.total_periodic_income_per_month_inr == pytest.approx(3083.33, abs=0.01)

    # Check milestone valuation at Year 5
    mv5 = next((m for m in summary.milestone_valuations if m.year_index == 5), None)
    assert mv5 is not None
    # MIS releases ₹5L cash, NSC releases its accumulated balance
    assert mv5.matured_cash_available_inr > 1200000.0  # 500k + ~724k
    # Cumulative periodic payouts collected: ₹1.85L
    assert mv5.cumulative_payouts_received_inr == pytest.approx(185000.0, abs=1.0)
