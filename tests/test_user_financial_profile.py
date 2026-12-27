"""
DakNivesh - Tests for Phase 2.2 User Financial Profile
Validates CitizenFinancialProfile, ExistingHolding, zero-inference semantics (None vs 0),
validation of non-negative and finite amounts, and decoupling of available capital from allocation intent.
"""

import math
import pytest
from pydantic import ValidationError

from src.dak_nivesh.citizen_domain.financial_model import (
    ProductFamily,
    ProductType,
    CANONICAL_FINANCIAL_PROFILES,
)
from src.dak_nivesh.citizen_domain.goals import (
    CitizenGoal,
    GoalCategory,
    LiquidityRequirement,
)
from src.dak_nivesh.citizen_domain.citizen_financial_profile import (
    CitizenFinancialProfile,
    ExistingHolding,
    ExistingHoldingSource,
    RegularIncomeRequirement,
)


def test_1_empty_financial_profile_is_valid():
    """An empty financial profile with all fields unspecified is completely valid."""
    profile = CitizenFinancialProfile()
    assert profile.available_lump_sum_inr is None
    assert profile.monthly_contribution_capacity_inr is None
    assert profile.annual_contribution_capacity_inr is None
    assert profile.intended_postal_allocation_inr is None
    assert profile.liquidity_requirement == LiquidityRequirement.UNKNOWN
    assert profile.regular_income_requirement == RegularIncomeRequirement.UNKNOWN
    assert profile.existing_holdings == []
    assert profile.has_lump_sum_capacity() is False
    assert profile.has_monthly_capacity() is False
    assert profile.has_annual_capacity() is False


def test_2_thirty_lakh_lump_sum_profile_is_valid():
    """A ₹30,00,000 lump-sum capital profile is valid and preserves exact amount."""
    profile = CitizenFinancialProfile(available_lump_sum_inr=3000000.0)
    assert profile.available_lump_sum_inr == 3000000.0
    assert profile.has_lump_sum_capacity() is True
    assert profile.monthly_contribution_capacity_inr is None
    assert profile.annual_contribution_capacity_inr is None


def test_3_twenty_thousand_monthly_contribution_profile_is_valid():
    """A ₹20,000 recurring monthly contribution profile is valid."""
    profile = CitizenFinancialProfile(monthly_contribution_capacity_inr=20000.0)
    assert profile.monthly_contribution_capacity_inr == 20000.0
    assert profile.has_monthly_capacity() is True
    assert profile.available_lump_sum_inr is None
    assert profile.annual_contribution_capacity_inr is None


def test_4_two_lakh_annual_contribution_profile_is_valid():
    """A ₹2,00,000 recurring annual contribution profile is valid."""
    profile = CitizenFinancialProfile(annual_contribution_capacity_inr=200000.0)
    assert profile.annual_contribution_capacity_inr == 200000.0
    assert profile.has_annual_capacity() is True
    assert profile.available_lump_sum_inr is None
    assert profile.monthly_contribution_capacity_inr is None


def test_5_lump_sum_and_monthly_capacity_coexist():
    """Lump-sum capital and monthly capacity can coexist independently."""
    profile = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        monthly_contribution_capacity_inr=20000.0,
    )
    assert profile.available_lump_sum_inr == 3000000.0
    assert profile.monthly_contribution_capacity_inr == 20000.0
    assert profile.has_lump_sum_capacity() is True
    assert profile.has_monthly_capacity() is True
    # Neither overwrites nor implies the other
    assert profile.annual_contribution_capacity_inr is None


def test_6_monthly_and_annual_capacity_coexist_without_overwrite():
    """Monthly and annual capacity coexist without silently overwriting each other (no 12x assumption)."""
    profile = CitizenFinancialProfile(
        monthly_contribution_capacity_inr=20000.0,
        annual_contribution_capacity_inr=200000.0,
    )
    assert profile.monthly_contribution_capacity_inr == 20000.0
    assert profile.annual_contribution_capacity_inr == 200000.0
    # 20,000 * 12 = 240,000 != 200,000; the engine respects user's explicit distinction


def test_7_unknown_monthly_capacity_is_different_from_zero():
    """Unknown monthly capacity (None) is strictly distinct from explicit ₹0."""
    profile_unknown = CitizenFinancialProfile(monthly_contribution_capacity_inr=None)
    profile_zero = CitizenFinancialProfile(monthly_contribution_capacity_inr=0.0)

    assert profile_unknown.monthly_contribution_capacity_inr is None
    assert profile_zero.monthly_contribution_capacity_inr == 0.0
    assert profile_unknown.monthly_contribution_capacity_inr != profile_zero.monthly_contribution_capacity_inr
    assert profile_unknown.has_monthly_capacity() is False
    assert profile_zero.has_monthly_capacity() is False


def test_8_unknown_lump_sum_is_different_from_zero():
    """Unknown lump-sum capital (None) is strictly distinct from explicit ₹0."""
    profile_unknown = CitizenFinancialProfile(available_lump_sum_inr=None)
    profile_zero = CitizenFinancialProfile(available_lump_sum_inr=0.0)

    assert profile_unknown.available_lump_sum_inr is None
    assert profile_zero.available_lump_sum_inr == 0.0
    assert profile_unknown.available_lump_sum_inr != profile_zero.available_lump_sum_inr
    assert profile_unknown.has_lump_sum_capacity() is False
    assert profile_zero.has_lump_sum_capacity() is False


def test_9_existing_postal_holdings_represented():
    """Existing postal holdings can be structured and aggregated."""
    holding_scss = ExistingHolding(
        scheme_id="PO_SCSS",
        product_family=ProductFamily.SMALL_SAVINGS,
        product_type=ProductType.SAVINGS_DEPOSIT,
        source=ExistingHoldingSource.POSTAL,
        current_balance_inr=500000.0,
        accounts_count=1,
    )
    holding_ppf = ExistingHolding(
        scheme_id="PO_PPF",
        product_family=ProductFamily.SMALL_SAVINGS,
        product_type=ProductType.PROVIDENT_FUND,
        source=ExistingHoldingSource.POSTAL,
        current_balance_inr=300000.0,
        annual_contribution_inr=50000.0,
        accounts_count=1,
    )
    profile = CitizenFinancialProfile(
        available_lump_sum_inr=2500000.0,
        existing_holdings=[holding_scss, holding_ppf],
    )
    assert len(profile.existing_holdings) == 2
    assert profile.get_total_existing_postal_balance() == 800000.0
    assert profile.get_existing_holding_by_scheme("PO_SCSS") is not None
    assert profile.get_existing_holding_by_scheme("PO_SCSS").current_balance_inr == 500000.0
    assert profile.get_existing_holding_by_scheme("PO_PPF").annual_contribution_inr == 50000.0
    assert profile.get_existing_holding_by_scheme("PO_RD") is None


def test_10_existing_holdings_contain_canonical_27_scheme_ids():
    """Existing holdings can represent any of the canonical 27 scheme IDs."""
    for s_id in CANONICAL_FINANCIAL_PROFILES.keys():
        h = ExistingHolding(scheme_id=s_id, current_balance_inr=10000.0)
        assert h.scheme_id == s_id
        assert h.current_balance_inr == 10000.0


def test_11_negative_financial_amounts_rejected():
    """Negative financial amounts in CitizenFinancialProfile must raise ValidationError."""
    with pytest.raises(ValidationError):
        CitizenFinancialProfile(available_lump_sum_inr=-100.0)

    with pytest.raises(ValidationError):
        CitizenFinancialProfile(monthly_contribution_capacity_inr=-500.0)

    with pytest.raises(ValidationError):
        CitizenFinancialProfile(annual_contribution_capacity_inr=-5000.0)

    with pytest.raises(ValidationError):
        CitizenFinancialProfile(intended_postal_allocation_inr=-1000.0)


def test_12_invalid_existing_holding_amounts_rejected():
    """Negative or non-finite amounts in ExistingHolding must raise ValidationError."""
    with pytest.raises(ValidationError):
        ExistingHolding(scheme_id="PO_PPF", current_balance_inr=-5000.0)

    with pytest.raises(ValidationError):
        ExistingHolding(scheme_id="PO_PPF", annual_contribution_inr=-1000.0)

    with pytest.raises(ValidationError):
        ExistingHolding(scheme_id="PO_RD", monthly_contribution_inr=-200.0)

    with pytest.raises(ValidationError):
        ExistingHolding(scheme_id="PO_PPF", current_balance_inr=float("nan"))

    with pytest.raises(ValidationError):
        ExistingHolding(scheme_id="PO_PPF", current_balance_inr=float("inf"))

    with pytest.raises(ValidationError):
        ExistingHolding(scheme_id="PO_PPF", accounts_count=0)


def test_13_liquidity_requirement_supports_unknown():
    """Liquidity requirement supports HIGH, MEDIUM, LOW, and UNKNOWN."""
    for req in [LiquidityRequirement.HIGH, LiquidityRequirement.MEDIUM, LiquidityRequirement.LOW, LiquidityRequirement.UNKNOWN]:
        p = CitizenFinancialProfile(liquidity_requirement=req)
        assert p.liquidity_requirement == req

    # String parsing
    p_str = CitizenFinancialProfile(liquidity_requirement="high")
    assert p_str.liquidity_requirement == LiquidityRequirement.HIGH

    p_none = CitizenFinancialProfile(liquidity_requirement=None)
    assert p_none.liquidity_requirement == LiquidityRequirement.UNKNOWN


def test_14_regular_income_requirement_supports_unknown():
    """Regular-income requirement supports YES, NO, and UNKNOWN."""
    for req in [RegularIncomeRequirement.YES, RegularIncomeRequirement.NO, RegularIncomeRequirement.UNKNOWN]:
        p = CitizenFinancialProfile(regular_income_requirement=req)
        assert p.regular_income_requirement == req

    # String parsing and bool parsing
    assert CitizenFinancialProfile(regular_income_requirement="yes").regular_income_requirement == RegularIncomeRequirement.YES
    assert CitizenFinancialProfile(regular_income_requirement="no").regular_income_requirement == RegularIncomeRequirement.NO
    assert CitizenFinancialProfile(regular_income_requirement=True).regular_income_requirement == RegularIncomeRequirement.YES
    assert CitizenFinancialProfile(regular_income_requirement=False).regular_income_requirement == RegularIncomeRequirement.NO
    assert CitizenFinancialProfile(regular_income_requirement=None).regular_income_requirement == RegularIncomeRequirement.UNKNOWN


def test_15_available_capital_distinct_from_intended_allocation():
    """Available capital is not automatically treated as intended investment amount."""
    # Scenario: Citizen has ₹30,00,000 total available capital, but intends to allocate only ₹10,00,000 into postal schemes
    profile = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        intended_postal_allocation_inr=1000000.0,
    )
    assert profile.available_lump_sum_inr == 3000000.0
    assert profile.intended_postal_allocation_inr == 1000000.0
    assert profile.available_lump_sum_inr != profile.intended_postal_allocation_inr

    # Intended allocation cannot exceed available lump-sum capital
    with pytest.raises(ValidationError):
        CitizenFinancialProfile(
            available_lump_sum_inr=500000.0,
            intended_postal_allocation_inr=1000000.0,
        )


def test_16_bridging_from_legacy_citizen_goal():
    """CitizenGoal.to_financial_profile bridges legacy fields into CitizenFinancialProfile cleanly."""
    legacy_goal = CitizenGoal(
        primary_goal=GoalCategory.WEALTH_GROWTH,
        approximate_investment_amount=500000.0,
        monthly_investment_inr=15000.0,
        required_liquidity=LiquidityRequirement.MEDIUM,
        regular_income_desired=True,
    )
    fin_profile = legacy_goal.to_financial_profile()
    assert isinstance(fin_profile, CitizenFinancialProfile)
    assert fin_profile.available_lump_sum_inr == 500000.0
    assert fin_profile.monthly_contribution_capacity_inr == 15000.0
    assert fin_profile.liquidity_requirement == LiquidityRequirement.MEDIUM
    assert fin_profile.regular_income_requirement == RegularIncomeRequirement.YES
    assert fin_profile.intended_postal_allocation_inr is None
