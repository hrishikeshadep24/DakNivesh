"""
DakNivesh - Tests for Phase 2.4 Financial Feasibility & Headroom

Validates scheme-specific financial feasibility, statutory headroom calculations,
product heterogeneity handling, and strict architectural boundaries.
"""

import pytest

from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile
from src.dak_nivesh.citizen_domain.goals import CitizenGoal, GoalCategory
from src.dak_nivesh.citizen_domain.citizen_financial_profile import (
    CitizenFinancialProfile,
    ExistingHolding,
    AccountHoldingConfiguration,
)
from src.dak_nivesh.financial_feasibility import (
    FinancialFeasibilityEngine,
    FinancialFeasibilityStatus,
    FeasibilityReasonCode,
    SchemeFinancialFeasibility,
    FeasibilityEvaluationReport,
)


@pytest.fixture
def engine():
    return FinancialFeasibilityEngine()


def test_1_thirty_lakh_lump_sum_scss_aggregate_limit(engine):
    """₹30L lump sum with SCSS ₹30L aggregate limit without prior holdings is FEASIBLE."""
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        intended_postal_allocation_inr=3000000.0,
        notes="no_existing_holdings",
    )
    res = engine.evaluate_scheme("PO_SCSS", profile, fin_profile)
    assert res.status == FinancialFeasibilityStatus.FEASIBLE
    assert res.remaining_headroom == 3000000.0
    assert res.headroom_after_allocation == 0.0
    assert res.available_amount == 3000000.0


def test_2_existing_scss_25L_intended_5L_feasible(engine):
    """Existing SCSS ₹25L + intended ₹5L is FEASIBLE (headroom after = ₹0)."""
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=500000.0,
        intended_postal_allocation_inr=500000.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=2500000.0)
        ],
    )
    res = engine.evaluate_scheme("PO_SCSS", profile, fin_profile)
    assert res.status == FinancialFeasibilityStatus.FEASIBLE
    assert res.remaining_headroom == 500000.0
    assert res.headroom_after_allocation == 0.0
    assert FeasibilityReasonCode.EXISTING_HOLDING_REDUCES_HEADROOM in res.reason_codes


def test_3_existing_scss_25L_intended_10L_infeasible(engine):
    """Existing SCSS ₹25L + intended ₹10L is INFEASIBLE (headroom ₹5L exceeded)."""
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=1000000.0,
        intended_postal_allocation_inr=1000000.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=2500000.0)
        ],
    )
    res = engine.evaluate_scheme("PO_SCSS", profile, fin_profile)
    assert res.status == FinancialFeasibilityStatus.INFEASIBLE
    assert res.remaining_headroom == 500000.0
    assert FeasibilityReasonCode.AGGREGATE_LIMIT_EXCEEDED in res.reason_codes
    assert FeasibilityReasonCode.EXISTING_HOLDING_REDUCES_HEADROOM in res.reason_codes


def test_4_existing_scss_unknown_returns_unknown(engine):
    """When existing SCSS balance is UNKNOWN, engine returns UNKNOWN (does not assume zero)."""
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=500000.0,
        intended_postal_allocation_inr=500000.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=None)  # UNKNOWN balance!
        ],
    )
    res = engine.evaluate_scheme("PO_SCSS", profile, fin_profile)
    assert res.status == FinancialFeasibilityStatus.UNKNOWN
    assert FeasibilityReasonCode.EXISTING_HOLDING_UNKNOWN in res.reason_codes
    assert res.remaining_headroom is None


def test_5_mis_individual_limit_respected(engine):
    """MIS individual account limit (₹9 Lakh) is respected."""
    profile = CitizenProfile(age_years=40, is_resident_indian=True)
    # Intended ₹9 Lakh is feasible under INDIVIDUAL configuration
    fin_ok = CitizenFinancialProfile(
        available_lump_sum_inr=900000.0,
        intended_mis_configuration=AccountHoldingConfiguration.INDIVIDUAL,
        notes="no_existing_holdings",
    )
    res_ok = engine.evaluate_scheme("PO_MIS", profile, fin_ok)
    assert res_ok.status == FinancialFeasibilityStatus.FEASIBLE
    assert res_ok.remaining_headroom == 900000.0

    # Intended ₹10 Lakh exceeds individual cap
    fin_bad = CitizenFinancialProfile(
        available_lump_sum_inr=1000000.0,
        intended_mis_configuration=AccountHoldingConfiguration.INDIVIDUAL,
        notes="no_existing_holdings",
    )
    res_bad = engine.evaluate_scheme("PO_MIS", profile, fin_bad)
    assert res_bad.status == FinancialFeasibilityStatus.INFEASIBLE
    assert FeasibilityReasonCode.AGGREGATE_LIMIT_EXCEEDED in res_bad.reason_codes


def test_6_mis_joint_configuration_limit(engine):
    """MIS joint configuration limit (₹15 Lakh) is respected when joint is indicated."""
    profile = CitizenProfile(age_years=40, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=1200000.0,
        intended_mis_configuration=AccountHoldingConfiguration.JOINT,
        notes="no_existing_holdings",
    )
    res = engine.evaluate_scheme("PO_MIS", profile, fin_profile)
    assert res.status == FinancialFeasibilityStatus.FEASIBLE
    assert res.remaining_headroom == 1500000.0
    assert res.headroom_after_allocation == 300000.0


def test_mis_unknown_configuration_limit_selection_required(engine):
    """When intended amount is between ₹9L and ₹15L and configuration is UNKNOWN, returns UNKNOWN."""
    profile = CitizenProfile(age_years=40, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=1200000.0,
        intended_mis_configuration=AccountHoldingConfiguration.UNKNOWN,
        notes="no_existing_holdings",
    )
    res = engine.evaluate_scheme("PO_MIS", profile, fin_profile)
    assert res.status == FinancialFeasibilityStatus.UNKNOWN
    assert FeasibilityReasonCode.ACCOUNT_CONFIGURATION_UNKNOWN in res.reason_codes
    assert res.remaining_headroom is None


def test_mis_unknown_configuration_exceeds_maximum_joint_limit(engine):
    """When intended amount exceeds ₹15L, it is INFEASIBLE even with UNKNOWN configuration."""
    profile = CitizenProfile(age_years=40, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=1600000.0,
        intended_mis_configuration=AccountHoldingConfiguration.UNKNOWN,
        notes="no_existing_holdings",
    )
    res = engine.evaluate_scheme("PO_MIS", profile, fin_profile)
    assert res.status == FinancialFeasibilityStatus.INFEASIBLE
    assert FeasibilityReasonCode.AGGREGATE_LIMIT_EXCEEDED in res.reason_codes


def test_mis_existing_holding_unknown_configuration_returns_unknown(engine):
    """If existing MIS holding configuration is UNKNOWN and affects headroom, returns UNKNOWN."""
    profile = CitizenProfile(age_years=40, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=500000.0,
        intended_mis_configuration=AccountHoldingConfiguration.INDIVIDUAL,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_MIS",
                current_balance_inr=500000.0,
                account_configuration=AccountHoldingConfiguration.UNKNOWN,
            )
        ],
    )
    res = engine.evaluate_scheme("PO_MIS", profile, fin_profile)
    assert res.status == FinancialFeasibilityStatus.UNKNOWN
    assert FeasibilityReasonCode.ACCOUNT_CONFIGURATION_UNKNOWN in res.reason_codes


def test_mis_existing_individual_vs_joint_holdings(engine):
    """Tests existing individual vs joint holdings against their proper limits."""
    profile = CitizenProfile(age_years=40, is_resident_indian=True)

    # 1. Existing individual ₹5L + intended ₹5L under INDIVIDUAL configuration:
    # 5L + 5L = 10L > 9L individual cap -> INFEASIBLE
    fin_ind = CitizenFinancialProfile(
        available_lump_sum_inr=500000.0,
        intended_mis_configuration=AccountHoldingConfiguration.INDIVIDUAL,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_MIS",
                current_balance_inr=500000.0,
                account_configuration=AccountHoldingConfiguration.INDIVIDUAL,
            )
        ],
    )
    res_ind = engine.evaluate_scheme("PO_MIS", profile, fin_ind)
    assert res_ind.status == FinancialFeasibilityStatus.INFEASIBLE
    assert FeasibilityReasonCode.AGGREGATE_LIMIT_EXCEEDED in res_ind.reason_codes

    # 2. Existing joint ₹5L + intended ₹5L under JOINT configuration:
    # 5L + 5L = 10L <= 15L joint cap -> FEASIBLE, remaining headroom = 10L
    fin_joint = CitizenFinancialProfile(
        available_lump_sum_inr=500000.0,
        intended_mis_configuration=AccountHoldingConfiguration.JOINT,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_MIS",
                current_balance_inr=500000.0,
                account_configuration=AccountHoldingConfiguration.JOINT,
            )
        ],
    )
    res_joint = engine.evaluate_scheme("PO_MIS", profile, fin_joint)
    assert res_joint.status == FinancialFeasibilityStatus.FEASIBLE
    assert res_joint.remaining_headroom == 1000000.0
    assert res_joint.headroom_after_allocation == 500000.0


def test_7_ppf_annual_contribution_ceiling(engine):
    """PPF annual contribution ceiling of ₹1.5 Lakh/year is enforced."""
    profile = CitizenProfile(age_years=35, is_resident_indian=True)
    # ₹1.5 Lakh is feasible
    fin_ok = CitizenFinancialProfile(available_lump_sum_inr=150000.0, notes="no_existing_holdings")
    res_ok = engine.evaluate_scheme("PO_PPF", profile, fin_ok)
    assert res_ok.status == FinancialFeasibilityStatus.FEASIBLE

    # ₹2.0 Lakh exceeds annual ceiling
    fin_bad = CitizenFinancialProfile(available_lump_sum_inr=200000.0, notes="no_existing_holdings")
    res_bad = engine.evaluate_scheme("PO_PPF", profile, fin_bad)
    assert res_bad.status == FinancialFeasibilityStatus.INFEASIBLE
    assert FeasibilityReasonCode.ANNUAL_LIMIT_EXCEEDED in res_bad.reason_codes


def test_8_ppf_existing_annual_contribution_reduces_capacity(engine):
    """PPF current-year contribution of ₹1.0L reduces remaining annual headroom to ₹50,000."""
    profile = CitizenProfile(age_years=35, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        annual_contribution_capacity_inr=50000.0,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_PPF",
                current_fy_contribution_inr=100000.0,  # Current financial year deposit
            )
        ],
    )
    res = engine.evaluate_scheme("PO_PPF", profile, fin_profile)
    assert res.status == FinancialFeasibilityStatus.FEASIBLE
    assert res.remaining_headroom == 50000.0
    assert res.headroom_after_allocation == 0.0

    # Attempting to contribute ₹60,000 exceeds the remaining ₹50,000
    fin_over = CitizenFinancialProfile(
        annual_contribution_capacity_inr=60000.0,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_PPF",
                current_fy_contribution_inr=100000.0,
            )
        ],
    )
    res_over = engine.evaluate_scheme("PO_PPF", profile, fin_over)
    assert res_over.status == FinancialFeasibilityStatus.INFEASIBLE
    assert FeasibilityReasonCode.ANNUAL_LIMIT_EXCEEDED in res_over.reason_codes


def test_9_ppf_current_year_contribution_unknown_returns_unknown(engine):
    """When PPF current-year contribution is UNKNOWN, incremental capacity is UNKNOWN."""
    profile = CitizenProfile(age_years=35, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        annual_contribution_capacity_inr=50000.0,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_PPF",
                current_fy_contribution_inr=None,
                annual_contribution_inr=None,
            )
        ],
    )
    res = engine.evaluate_scheme("PO_PPF", profile, fin_profile)
    assert res.status == FinancialFeasibilityStatus.UNKNOWN
    assert FeasibilityReasonCode.EXISTING_HOLDING_UNKNOWN in res.reason_codes


def test_ppf_current_fy_150k_remaining_capacity_zero(engine):
    """PPF current-FY contribution = ₹1,50,000 -> remaining capacity = ₹0."""
    profile = CitizenProfile(age_years=35, is_resident_indian=True)
    # 1. Inspect remaining capacity without specified incremental investment
    fin_query = CitizenFinancialProfile(
        existing_holdings=[
            ExistingHolding(scheme_id="PO_PPF", current_fy_contribution_inr=150000.0)
        ],
    )
    res_query = engine.evaluate_scheme("PO_PPF", profile, fin_query)
    assert res_query.remaining_headroom == 0.0

    # 2. Attempting to contribute ₹500 additional when limit is already reached is INFEASIBLE
    fin_attempt = CitizenFinancialProfile(
        annual_contribution_capacity_inr=500.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_PPF", current_fy_contribution_inr=150000.0)
        ],
    )
    res_attempt = engine.evaluate_scheme("PO_PPF", profile, fin_attempt)
    assert res_attempt.status == FinancialFeasibilityStatus.INFEASIBLE
    assert res_attempt.remaining_headroom == 0.0
    assert FeasibilityReasonCode.ANNUAL_LIMIT_EXCEEDED in res_attempt.reason_codes


def test_ppf_current_fy_exceeds_150k_infeasible(engine):
    """PPF current-FY contribution > ₹1,50,000 -> INFEASIBLE."""
    profile = CitizenProfile(age_years=35, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        annual_contribution_capacity_inr=500.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_PPF", current_fy_contribution_inr=160000.0)
        ],
    )
    res = engine.evaluate_scheme("PO_PPF", profile, fin_profile)
    assert res.status == FinancialFeasibilityStatus.INFEASIBLE
    assert res.remaining_headroom == 0.0
    assert FeasibilityReasonCode.ANNUAL_LIMIT_EXCEEDED in res.reason_codes


def test_ppf_historical_contribution_without_current_fy_confirmation(engine):
    """
    Historical contribution without current-FY confirmation returns UNKNOWN (cannot assume ₹0).
    When confirmed current-FY is ₹0, historical contribution does NOT reduce current-FY capacity.
    """
    profile = CitizenProfile(age_years=35, is_resident_indian=True)

    # 1. Historical contribution without current-FY confirmation -> UNKNOWN
    fin_unconfirmed = CitizenFinancialProfile(
        annual_contribution_capacity_inr=50000.0,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_PPF",
                annual_contribution_inr=100000.0,
                is_current_fy=False,  # Historical past year!
                current_fy_contribution_inr=None,  # Current FY unknown!
            )
        ],
    )
    res_unconfirmed = engine.evaluate_scheme("PO_PPF", profile, fin_unconfirmed)
    assert res_unconfirmed.status == FinancialFeasibilityStatus.UNKNOWN
    assert FeasibilityReasonCode.EXISTING_HOLDING_UNKNOWN in res_unconfirmed.reason_codes

    # 2. Historical contribution WITH current-FY confirmed as ₹0 -> does NOT reduce capacity
    fin_confirmed = CitizenFinancialProfile(
        annual_contribution_capacity_inr=150000.0,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_PPF",
                annual_contribution_inr=100000.0,
                is_current_fy=False,  # Historical
                current_fy_contribution_inr=0.0,  # Explicitly ₹0 this year
            )
        ],
    )
    res_confirmed = engine.evaluate_scheme("PO_PPF", profile, fin_confirmed)
    assert res_confirmed.status == FinancialFeasibilityStatus.FEASIBLE
    assert res_confirmed.remaining_headroom == 150000.0
    assert res_confirmed.headroom_after_allocation == 0.0


def test_ppf_contribution_year_unknown_returns_unknown(engine):
    """PPF contribution with unknown time period returns UNKNOWN."""
    profile = CitizenProfile(age_years=35, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        annual_contribution_capacity_inr=50000.0,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_PPF",
                annual_contribution_inr=50000.0,
                is_current_fy=None,  # Unspecified year
                current_fy_contribution_inr=None,
            )
        ],
    )
    res = engine.evaluate_scheme("PO_PPF", profile, fin_profile)
    assert res.status == FinancialFeasibilityStatus.UNKNOWN
    assert FeasibilityReasonCode.EXISTING_HOLDING_UNKNOWN in res.reason_codes


def test_ppf_lifetime_balance_not_treated_as_current_fy(engine):
    """Total lifetime balance (e.g. ₹20 Lakh) is NOT treated as current-year contribution."""
    profile = CitizenProfile(age_years=35, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        annual_contribution_capacity_inr=100000.0,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_PPF",
                current_balance_inr=2000000.0,  # ₹20 Lakh accumulated lifetime balance
                current_fy_contribution_inr=0.0,  # ₹0 deposited this year
            )
        ],
    )
    res = engine.evaluate_scheme("PO_PPF", profile, fin_profile)
    assert res.status == FinancialFeasibilityStatus.FEASIBLE
    assert res.remaining_headroom == 150000.0
    assert res.headroom_after_allocation == 50000.0


def test_ssa_temporal_evaluations_independent_of_ppf(engine):
    """SSA has its own minimum deposit (₹250) and independent temporal evaluations."""
    profile = CitizenProfile(age_years=35, is_resident_indian=True)

    # 1. SSA current-FY ₹1.0L -> remaining capacity = ₹50,000
    fin_50k = CitizenFinancialProfile(
        annual_contribution_capacity_inr=50000.0,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_SSA",
                current_fy_contribution_inr=100000.0,
            )
        ],
    )
    res_50k = engine.evaluate_scheme("PO_SSA", profile, fin_50k)
    assert res_50k.status == FinancialFeasibilityStatus.FEASIBLE
    assert res_50k.remaining_headroom == 50000.0
    assert res_50k.headroom_after_allocation == 0.0

    # 2. SSA current-FY ₹1.5L -> attempting to add min deposit ₹250 is INFEASIBLE
    fin_full = CitizenFinancialProfile(
        annual_contribution_capacity_inr=250.0,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_SSA",
                current_fy_contribution_inr=150000.0,
            )
        ],
    )
    res_full = engine.evaluate_scheme("PO_SSA", profile, fin_full)
    assert res_full.status == FinancialFeasibilityStatus.INFEASIBLE
    assert res_full.remaining_headroom == 0.0

    # 3. SSA current-FY > ₹1.5L -> INFEASIBLE
    fin_over = CitizenFinancialProfile(
        annual_contribution_capacity_inr=250.0,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_SSA",
                current_fy_contribution_inr=160000.0,
            )
        ],
    )
    res_over = engine.evaluate_scheme("PO_SSA", profile, fin_over)
    assert res_over.status == FinancialFeasibilityStatus.INFEASIBLE

    # 4. SSA contribution year unknown -> UNKNOWN
    fin_unk = CitizenFinancialProfile(
        annual_contribution_capacity_inr=5000.0,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_SSA",
                annual_contribution_inr=5000.0,
                is_current_fy=None,
                current_fy_contribution_inr=None,
            )
        ],
    )
    res_unk = engine.evaluate_scheme("PO_SSA", profile, fin_unk)
    assert res_unk.status == FinancialFeasibilityStatus.UNKNOWN
    assert FeasibilityReasonCode.EXISTING_HOLDING_UNKNOWN in res_unk.reason_codes


def test_10_ssa_does_not_blindly_reuse_ppf_rules(engine):
    """SSA has its own minimum deposit (₹250 vs PPF ₹500) and separate girl child mechanics."""
    profile = CitizenProfile(age_years=30, has_children=True, girl_child_age_years=5)
    # ₹300 is feasible for SSA (min ₹250), but infeasible for PPF (min ₹500)
    fin = CitizenFinancialProfile(annual_contribution_capacity_inr=300.0, notes="no_existing_holdings")
    res_ssa = engine.evaluate_scheme("PO_SSA", profile, fin)
    assert res_ssa.status == FinancialFeasibilityStatus.FEASIBLE

    res_ppf = engine.evaluate_scheme("PO_PPF", profile, fin)
    assert res_ppf.status == FinancialFeasibilityStatus.INFEASIBLE
    assert FeasibilityReasonCode.MINIMUM_AMOUNT_NOT_MET in res_ppf.reason_codes


def test_11_rd_monthly_capacity_sufficient_feasible(engine):
    """Recurring deposit (PO_RD) is FEASIBLE when monthly capacity >= min deposit (₹100/mo)."""
    profile = CitizenProfile(age_years=30)
    fin = CitizenFinancialProfile(monthly_contribution_capacity_inr=5000.0)
    res = engine.evaluate_scheme("PO_RD", profile, fin)
    assert res.status == FinancialFeasibilityStatus.FEASIBLE
    assert res.available_amount == 5000.0
    assert res.required_amount == 100.0


def test_12_rd_monthly_capacity_insufficient_infeasible(engine):
    """Recurring deposit (PO_RD) is INFEASIBLE when monthly capacity < min deposit (₹100/mo)."""
    profile = CitizenProfile(age_years=30)
    fin = CitizenFinancialProfile(monthly_contribution_capacity_inr=50.0)
    res = engine.evaluate_scheme("PO_RD", profile, fin)
    assert res.status == FinancialFeasibilityStatus.INFEASIBLE
    assert FeasibilityReasonCode.MONTHLY_CAPACITY_INSUFFICIENT in res.reason_codes


def test_13_rd_monthly_capacity_unknown_returns_unknown(engine):
    """Recurring deposit (PO_RD) is UNKNOWN when monthly capacity is None."""
    profile = CitizenProfile(age_years=30)
    fin = CitizenFinancialProfile(monthly_contribution_capacity_inr=None)
    res = engine.evaluate_scheme("PO_RD", profile, fin)
    assert res.status == FinancialFeasibilityStatus.UNKNOWN
    assert FeasibilityReasonCode.MONTHLY_CAPACITY_UNKNOWN in res.reason_codes


def test_14_lump_sum_not_treated_as_monthly_rd_capacity(engine):
    """A citizen with ₹10 Lakh lump sum but UNKNOWN monthly capacity evaluates RD as UNKNOWN."""
    profile = CitizenProfile(age_years=30)
    fin = CitizenFinancialProfile(
        available_lump_sum_inr=1000000.0,
        monthly_contribution_capacity_inr=None,
    )
    res = engine.evaluate_scheme("PO_RD", profile, fin)
    assert res.status == FinancialFeasibilityStatus.UNKNOWN
    assert FeasibilityReasonCode.MONTHLY_CAPACITY_UNKNOWN in res.reason_codes


def test_15_pli_does_not_treat_sum_assured_as_investment_amount(engine):
    """PLI sum assured (e.g. ₹50 Lakh) is life cover, not an investment deposit corpus."""
    profile = CitizenProfile(age_years=30, occupation_category="GOVERNMENT")
    fin = CitizenFinancialProfile(available_lump_sum_inr=5000000.0)
    res = engine.evaluate_scheme("PLI_SURAKSHA", profile, fin)
    # Must NOT treat ₹50L available capital as paying for ₹50L sum assured
    assert res.status == FinancialFeasibilityStatus.NOT_MODELED
    assert FeasibilityReasonCode.PREMIUM_SCHEDULE_NOT_MODELED in res.reason_codes


def test_16_pli_unknown_premium_schedule_not_modeled(engine):
    """PLI returns NOT_MODELED because actuarial periodic premium schedules are unmodeled."""
    profile = CitizenProfile(age_years=35, occupation_category="GOVERNMENT")
    fin = CitizenFinancialProfile(available_lump_sum_inr=3000000.0)
    res = engine.evaluate_scheme("PLI_SANTOSH", profile, fin)
    assert res.status == FinancialFeasibilityStatus.NOT_MODELED
    assert FeasibilityReasonCode.PREMIUM_SCHEDULE_NOT_MODELED in res.reason_codes


def test_17_rpli_same_insurance_distinction(engine):
    """RPLI life insurance policies return NOT_MODELED."""
    profile = CitizenProfile(age_years=28, is_rural_resident=True)
    fin = CitizenFinancialProfile(available_lump_sum_inr=500000.0)
    res = engine.evaluate_scheme("RPLI_GRAM_SURAKSHA", profile, fin)
    assert res.status == FinancialFeasibilityStatus.NOT_MODELED


def test_18_apy_is_not_treated_as_lump_sum_deposit(engine):
    """APY is a pension contribution program; returns NOT_MODELED rather than treating capital as deposit."""
    profile = CitizenProfile(age_years=25, is_income_tax_payer=False)
    fin = CitizenFinancialProfile(available_lump_sum_inr=100000.0)
    res = engine.evaluate_scheme("SOC_SEC_APY", profile, fin)
    assert res.status == FinancialFeasibilityStatus.NOT_MODELED
    assert FeasibilityReasonCode.PENSION_CONTRIBUTION_NOT_MODELED in res.reason_codes


def test_19_pmjjby_pmsby_fixed_premiums_evaluated(engine):
    """PMJJBY (₹436/yr) and PMSBY (₹20/yr) evaluate fixed statutory premiums against citizen capacity."""
    profile = CitizenProfile(age_years=25)
    fin_ok = CitizenFinancialProfile(annual_contribution_capacity_inr=1000.0)
    res_pmjjby = engine.evaluate_scheme("SOC_SEC_PMJJBY", profile, fin_ok)
    assert res_pmjjby.status == FinancialFeasibilityStatus.FEASIBLE
    assert res_pmjjby.required_amount == 436.0

    res_pmsby = engine.evaluate_scheme("SOC_SEC_PMSBY", profile, fin_ok)
    assert res_pmsby.status == FinancialFeasibilityStatus.FEASIBLE
    assert res_pmsby.required_amount == 20.0

    # Insufficient capacity
    fin_poor = CitizenFinancialProfile(annual_contribution_capacity_inr=10.0)
    res_pmjjby_poor = engine.evaluate_scheme("SOC_SEC_PMJJBY", profile, fin_poor)
    assert res_pmjjby_poor.status == FinancialFeasibilityStatus.INFEASIBLE
    assert FeasibilityReasonCode.ANNUAL_CAPACITY_INSUFFICIENT in res_pmjjby_poor.reason_codes


def test_20_unknown_user_amount_is_not_zero(engine):
    """When user amount is None, engine returns UNKNOWN and does not treat amount as ₹0."""
    profile = CitizenProfile(age_years=40)
    fin = CitizenFinancialProfile(available_lump_sum_inr=None)
    res = engine.evaluate_scheme("PO_TD_1YR", profile, fin)
    assert res.status == FinancialFeasibilityStatus.UNKNOWN
    assert FeasibilityReasonCode.USER_AMOUNT_UNKNOWN in res.reason_codes


def test_21_unknown_existing_holding_is_not_zero(engine):
    """Existing holding with None balance is not assumed to be ₹0."""
    profile = CitizenProfile(age_years=62)
    fin = CitizenFinancialProfile(
        available_lump_sum_inr=500000.0,
        existing_holdings=[ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=None)],
    )
    res = engine.evaluate_scheme("PO_SCSS", profile, fin)
    assert res.status == FinancialFeasibilityStatus.UNKNOWN


def test_22_negative_amounts_rejected(engine):
    """Negative financial amounts in profile are rejected during construction/evaluation."""
    with pytest.raises(ValueError):
        CitizenFinancialProfile(available_lump_sum_inr=-5000.0)


def test_23_no_artificial_wealth_ceiling(engine):
    """No artificial ceiling is imposed on schemes with LimitScope.NONE."""
    profile = CitizenProfile(age_years=40)
    # ₹5 Crore in Time Deposit (no upper statutory limit)
    fin = CitizenFinancialProfile(available_lump_sum_inr=50000000.0)
    res = engine.evaluate_scheme("PO_TD_5YR", profile, fin)
    assert res.status == FinancialFeasibilityStatus.FEASIBLE
    assert res.remaining_headroom is None


def test_24_aggregate_limit_uses_existing_holdings(engine):
    """Existing SCSS holding does not affect unrelated scheme (e.g. PO_TD_5YR or PO_MIS)."""
    profile = CitizenProfile(age_years=65)
    fin = CitizenFinancialProfile(
        available_lump_sum_inr=1000000.0,
        intended_mis_configuration=AccountHoldingConfiguration.INDIVIDUAL,
        existing_holdings=[ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=2500000.0)],
    )
    # PO_TD_5YR has no aggregate limit; unaffected by SCSS holding
    res_td = engine.evaluate_scheme("PO_TD_5YR", profile, fin)
    assert res_td.status == FinancialFeasibilityStatus.FEASIBLE

    # PO_MIS has its own aggregate limit, unaffected by SCSS holding
    res_mis = engine.evaluate_scheme("PO_MIS", profile, fin)
    assert res_mis.status == FinancialFeasibilityStatus.INFEASIBLE  # ₹10L exceeds MIS ₹9L cap, but MIS existing is 0
    assert res_mis.remaining_headroom == 900000.0


def test_25_per_financial_year_differs_from_aggregate_limit(engine):
    """PPF evaluates annual contribution ceiling (PER_FINANCIAL_YEAR), not accumulated balance."""
    profile = CitizenProfile(age_years=35)
    # Citizen has accumulated balance of ₹50 Lakh in PPF over 20 years, but 0 contributed this financial year
    fin = CitizenFinancialProfile(
        annual_contribution_capacity_inr=150000.0,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_PPF",
                current_balance_inr=5000000.0,  # ₹50 Lakh balance
                current_fy_contribution_inr=0.0,  # Explicitly ₹0 deposited in current financial year
                is_current_fy=True,
            )
        ],
    )
    res = engine.evaluate_scheme("PO_PPF", profile, fin)
    # Accumulated balance of ₹50L does NOT make PPF infeasible because the cap is PER_FINANCIAL_YEAR
    assert res.status == FinancialFeasibilityStatus.FEASIBLE
    assert res.remaining_headroom == 150000.0


def test_26_per_account_does_not_automatically_become_aggregate(engine):
    """A PER_ACCOUNT scheme limit does not aggregate across all accounts unless statutory rule requires it."""
    # PO_TD_1YR has deposit_limit_scope = LimitScope.NONE
    profile = CitizenProfile(age_years=40)
    fin = CitizenFinancialProfile(available_lump_sum_inr=2000000.0)
    res = engine.evaluate_scheme("PO_TD_1YR", profile, fin)
    assert res.status == FinancialFeasibilityStatus.FEASIBLE


def test_27_sum_assured_does_not_behave_like_deposit_limit(engine):
    """Insurance max_sum_assured is not treated as maximum cash deposit."""
    profile = CitizenProfile(age_years=30, occupation_category="GOVERNMENT")
    fin = CitizenFinancialProfile(available_lump_sum_inr=100000.0)
    res = engine.evaluate_scheme("PLI_SURAKSHA", profile, fin)
    assert res.status == FinancialFeasibilityStatus.NOT_MODELED
    # Sum assured is not assigned as required_amount or remaining_headroom
    assert res.remaining_headroom is None


def test_28_statutorily_ineligible_scheme_never_feasible(engine):
    """Statutorily ineligible schemes are immediately marked INFEASIBLE and never returned as feasible."""
    profile = CitizenProfile(age_years=25)
    fin = CitizenFinancialProfile(available_lump_sum_inr=1000000.0)
    res = engine.evaluate_scheme("PO_SCSS", profile, fin, is_statutorily_eligible=False)
    assert res.status == FinancialFeasibilityStatus.INFEASIBLE
    assert res.is_statutorily_eligible is False
    assert FeasibilityReasonCode.STATUTORILY_INELIGIBLE in res.reason_codes


def test_29_unknown_feasibility_preserved_not_converted_to_infeasible(engine):
    """UNKNOWN feasibility status is preserved and distinct from INFEASIBLE."""
    profile = CitizenProfile(age_years=40)
    fin = CitizenFinancialProfile(available_lump_sum_inr=None)
    res = engine.evaluate_scheme("PO_MIS", profile, fin)
    assert res.status == FinancialFeasibilityStatus.UNKNOWN
    assert res.status != FinancialFeasibilityStatus.INFEASIBLE


def test_30_no_ranking_scores_produced(engine):
    """Financial feasibility result produces zero ranking scores, weights, or TOPSIS values."""
    profile = CitizenProfile(age_years=40)
    fin = CitizenFinancialProfile(available_lump_sum_inr=100000.0)
    res = engine.evaluate_scheme("PO_TD_1YR", profile, fin)
    # Check that no ranking attributes exist
    assert not hasattr(res, "topsis_score")
    assert not hasattr(res, "rank")
    assert not hasattr(res, "weight")


def test_31_no_allocation_produced(engine):
    """Financial feasibility engine does not allocate or split capital across multiple schemes."""
    profile = CitizenProfile(age_years=40)
    fin = CitizenFinancialProfile(available_lump_sum_inr=3000000.0)
    report = engine.evaluate_candidate_pool(["PO_SCSS", "PO_MIS", "PO_TD_5YR"], profile, fin)
    # Check that report only assesses feasibility for each product individually
    assert not hasattr(report, "allocations")
    assert not hasattr(report, "recommended_portfolio")


def test_32_section_34_scenario_scss_headroom(engine):
    """
    Section 34 Scenario:
    Citizen Age: 65, Available lump sum: ₹30L, Intended postal: ₹30L,
    Existing SCSS: ₹25L, Monthly capacity: ₹20,000.
    SCSS: ₹30L limit - ₹25L existing = ₹5L headroom.
    Intended ₹30L > ₹5L headroom -> INFEASIBLE.
    """
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    fin = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        intended_postal_allocation_inr=3000000.0,
        monthly_contribution_capacity_inr=20000.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=2500000.0)
        ],
    )
    res = engine.evaluate_scheme("PO_SCSS", profile, fin)
    assert res.status == FinancialFeasibilityStatus.INFEASIBLE
    assert res.remaining_headroom == 500000.0
    assert FeasibilityReasonCode.AGGREGATE_LIMIT_EXCEEDED in res.reason_codes
    assert FeasibilityReasonCode.EXISTING_HOLDING_REDUCES_HEADROOM in res.reason_codes


def test_33_section_35_scenario_insurance_distinction(engine):
    """
    Section 35 Scenario:
    Citizen available_lump_sum = ₹30L.
    PLI product: sum assured modeled, premium schedule UNKNOWN/NOT_MODELED.
    Result must NOT say ₹30L makes PLI affordable; must return NOT_MODELED.
    """
    profile = CitizenProfile(age_years=35, occupation_category="GOVERNMENT")
    fin = CitizenFinancialProfile(available_lump_sum_inr=3000000.0)
    res = engine.evaluate_scheme("PLI_SURAKSHA", profile, fin)
    assert res.status == FinancialFeasibilityStatus.NOT_MODELED
    assert FeasibilityReasonCode.PREMIUM_SCHEDULE_NOT_MODELED in res.reason_codes
    assert "actuarial" in res.human_readable_reason.lower()


def test_34_section_36_scenario_unknown_inputs(engine):
    """
    Section 36 Scenario:
    Available lump sum: UNKNOWN, Intended: UNKNOWN, Existing SCSS: ₹10L.
    Must return UNKNOWN with a clear reason (neither FEASIBLE nor INFEASIBLE).
    """
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    fin = CitizenFinancialProfile(
        available_lump_sum_inr=None,
        intended_postal_allocation_inr=None,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=1000000.0)
        ],
    )
    res = engine.evaluate_scheme("PO_SCSS", profile, fin)
    assert res.status == FinancialFeasibilityStatus.UNKNOWN
    assert FeasibilityReasonCode.USER_AMOUNT_UNKNOWN in res.reason_codes


def test_35_candidate_pool_evaluation_report(engine):
    """Candidate pool report evaluates all schemes and tracks status counts correctly."""
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    fin = CitizenFinancialProfile(
        available_lump_sum_inr=500000.0,
        monthly_contribution_capacity_inr=5000.0,
        annual_contribution_capacity_inr=100000.0,
        notes="no_existing_holdings",
    )
    report = engine.evaluate_candidate_pool(
        candidate_schemes=["PO_SCSS", "PO_MIS", "PO_RD", "PLI_SURAKSHA", "SOC_SEC_APY"],
        citizen=profile,
        financial_profile=fin,
    )
    assert isinstance(report, FeasibilityEvaluationReport)
    assert report.evaluated_schemes_count == 5
    assert report.get("PO_SCSS").status == FinancialFeasibilityStatus.FEASIBLE
    assert report.get("PO_MIS").status == FinancialFeasibilityStatus.FEASIBLE
    assert report.get("PO_RD").status == FinancialFeasibilityStatus.FEASIBLE
    assert report.get("PLI_SURAKSHA").status == FinancialFeasibilityStatus.NOT_MODELED
    assert report.get("SOC_SEC_APY").status == FinancialFeasibilityStatus.NOT_MODELED


def test_36_intended_postal_allocation_preferred_over_available_lump_sum(engine):
    """When both available capital (₹30L) and intended allocation (₹5L) are specified, intended is evaluated."""
    profile = CitizenProfile(age_years=40)
    # MIS single limit is ₹9 Lakh. Available is ₹30L, but intended postal allocation is ₹5L.
    fin = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        intended_postal_allocation_inr=500000.0,
        intended_mis_configuration=AccountHoldingConfiguration.INDIVIDUAL,
        notes="no_existing_holdings",
    )
    res = engine.evaluate_scheme("PO_MIS", profile, fin)
    # ₹5L intended is evaluated -> FEASIBLE! (If available ₹30L was evaluated, it would be INFEASIBLE).
    assert res.status == FinancialFeasibilityStatus.FEASIBLE
    assert res.available_amount == 500000.0
    assert res.remaining_headroom == 900000.0
    assert res.headroom_after_allocation == 400000.0
