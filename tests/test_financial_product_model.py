"""
DakNivesh - Tests for Phase 2.1 Financial / Product Model
Validates domain classification, contribution mechanisms, statutory ceilings,
and decoupling of insurance sum assured / pension contributions from cash deposits.
"""

from datetime import date
import pytest

from src.dak_nivesh.citizen_domain.financial_model import (
    ProductFamily,
    ProductType,
    ContributionMode,
    ContributionFrequency,
    LimitScope,
    CANONICAL_FINANCIAL_PROFILES,
    SchemeFinancialProfile,
)
from src.dak_nivesh.citizen_domain.scheme_factors import (
    SchemeSuitabilityRegistry,
    CANONICAL_SCHEME_FACTORS,
)
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.service.recommendation_service import CustomerRecommendationService


@pytest.fixture(scope="module")
def temporal_engine():
    repo = PolicyRepository()
    return TemporalPolicyEngine(repo)


@pytest.fixture(scope="module")
def rec_service(temporal_engine):
    return CustomerRecommendationService(engine=temporal_engine)


def test_all_27_canonical_schemes_exist():
    """All 27 canonical schemes must exist in CANONICAL_FINANCIAL_PROFILES."""
    assert len(CANONICAL_FINANCIAL_PROFILES) == 27
    assert set(CANONICAL_FINANCIAL_PROFILES.keys()) == set(CANONICAL_SCHEME_FACTORS.keys())


def test_every_scheme_has_non_null_enums():
    """Every scheme has valid non-null family, product_type, contribution_mode, and limit_scope."""
    for scheme_id, profile in CANONICAL_FINANCIAL_PROFILES.items():
        assert profile.scheme_id == scheme_id, f"Mismatched scheme_id for {scheme_id}"
        assert profile.family in ProductFamily, f"Invalid family for {scheme_id}"
        assert profile.product_type in ProductType, f"Invalid product_type for {scheme_id}"
        assert profile.contribution_mode in ContributionMode, f"Invalid contribution_mode for {scheme_id}"
        assert profile.contribution_frequency in ContributionFrequency, f"Invalid contribution_frequency for {scheme_id}"
        assert profile.limit_scope in LimitScope, f"Invalid limit_scope for {scheme_id}"
        assert profile.sovereign_guarantee is True, f"Sovereign guarantee must be True for {scheme_id}"
        assert profile.is_market_linked is False, f"Non-market-linked must hold for {scheme_id}"


def test_scss_financial_profile():
    """PO_SCSS max is 30 lakh and LimitScope is AGGREGATE_ACROSS_ACCOUNTS."""
    scss = CANONICAL_FINANCIAL_PROFILES["PO_SCSS"]
    assert scss.family == ProductFamily.SMALL_SAVINGS
    assert scss.product_type == ProductType.SAVINGS_DEPOSIT
    assert scss.contribution_mode == ContributionMode.LUMP_SUM
    assert scss.limit_scope == LimitScope.AGGREGATE_ACROSS_ACCOUNTS
    assert scss.deposit_profile is not None
    assert scss.deposit_profile.max_deposit == 3000000.0
    assert scss.deposit_profile.min_deposit == 1000.0
    assert scss.deposit_profile.deposit_limit_scope == LimitScope.AGGREGATE_ACROSS_ACCOUNTS
    assert scss.deposit_profile.is_tax_deductible_80c is True


def test_mis_financial_profile():
    """PO_MIS single max is 9 lakh, joint max is 15 lakh, and LimitScope is AGGREGATE_ACROSS_ACCOUNTS."""
    mis = CANONICAL_FINANCIAL_PROFILES["PO_MIS"]
    assert mis.family == ProductFamily.SMALL_SAVINGS
    assert mis.product_type == ProductType.SAVINGS_DEPOSIT
    assert mis.contribution_mode == ContributionMode.LUMP_SUM
    assert mis.limit_scope == LimitScope.AGGREGATE_ACROSS_ACCOUNTS
    assert mis.deposit_profile is not None
    assert mis.deposit_profile.max_deposit == 900000.0
    assert mis.deposit_profile.min_deposit == 1000.0
    assert mis.deposit_profile.deposit_limit_scope == LimitScope.AGGREGATE_ACROSS_ACCOUNTS
    assert "15,00,000" in mis.deposit_profile.notes


def test_ppf_financial_profile():
    """PO_PPF max is 1.5 lakh and LimitScope is PER_FINANCIAL_YEAR."""
    ppf = CANONICAL_FINANCIAL_PROFILES["PO_PPF"]
    assert ppf.family == ProductFamily.SMALL_SAVINGS
    assert ppf.product_type == ProductType.PROVIDENT_FUND
    assert ppf.contribution_mode == ContributionMode.FLEXIBLE_ANNUAL
    assert ppf.limit_scope == LimitScope.PER_FINANCIAL_YEAR
    assert ppf.deposit_profile is not None
    assert ppf.deposit_profile.max_deposit == 150000.0
    assert ppf.deposit_profile.min_deposit == 500.0
    assert ppf.deposit_profile.deposit_limit_scope == LimitScope.PER_FINANCIAL_YEAR
    assert ppf.deposit_profile.is_tax_deductible_80c is True
    assert ppf.deposit_profile.is_tax_free_interest is True


def test_ssa_financial_profile():
    """PO_SSA max is 1.5 lakh and LimitScope is PER_FINANCIAL_YEAR."""
    ssa = CANONICAL_FINANCIAL_PROFILES["PO_SSA"]
    assert ssa.family == ProductFamily.SMALL_SAVINGS
    assert ssa.product_type == ProductType.PROVIDENT_FUND
    assert ssa.contribution_mode == ContributionMode.FLEXIBLE_ANNUAL
    assert ssa.limit_scope == LimitScope.PER_FINANCIAL_YEAR
    assert ssa.deposit_profile is not None
    assert ssa.deposit_profile.max_deposit == 150000.0
    assert ssa.deposit_profile.min_deposit == 250.0
    assert ssa.deposit_profile.deposit_limit_scope == LimitScope.PER_FINANCIAL_YEAR
    assert ssa.deposit_profile.is_tax_deductible_80c is True
    assert ssa.deposit_profile.is_tax_free_interest is True


def test_rd_financial_profile():
    """PO_RD is RECURRING_MONTHLY, has no max deposit limit."""
    rd = CANONICAL_FINANCIAL_PROFILES["PO_RD"]
    assert rd.family == ProductFamily.SMALL_SAVINGS
    assert rd.product_type == ProductType.RECURRING_DEPOSIT
    assert rd.contribution_mode == ContributionMode.RECURRING_MONTHLY
    assert rd.contribution_frequency == ContributionFrequency.MONTHLY
    assert rd.limit_scope == LimitScope.NONE
    assert rd.deposit_profile is not None
    assert rd.deposit_profile.min_deposit == 100.0
    assert rd.deposit_profile.max_deposit is None


def test_pli_rpli_sum_assured_limit_scope():
    """PLI / RPLI schemes have SUM_ASSURED limit scope, not deposit limit scope."""
    pli_schemes = [
        "PLI_SURAKSHA", "PLI_SUVIDHA", "PLI_SANTOSH",
        "PLI_SUMANGAL", "PLI_YUGAL_SURAKSHA", "PLI_BAL_JEEVAN_BIMA"
    ]
    rpli_schemes = [
        "RPLI_GRAM_SURAKSHA", "RPLI_GRAM_SUVIDHA", "RPLI_GRAM_SANTOSH",
        "RPLI_GRAM_SUMANGAL", "RPLI_GRAM_PRIYA", "RPLI_BAL_JEEVAN_BIMA"
    ]

    for s_id in pli_schemes:
        p = CANONICAL_FINANCIAL_PROFILES[s_id]
        assert p.family == ProductFamily.POSTAL_LIFE_INSURANCE
        assert p.product_type == ProductType.LIFE_INSURANCE
        assert p.contribution_mode == ContributionMode.INSURANCE_PREMIUM
        assert p.limit_scope == LimitScope.SUM_ASSURED
        assert p.insurance_profile is not None
        assert p.deposit_profile is None

    for s_id in rpli_schemes:
        p = CANONICAL_FINANCIAL_PROFILES[s_id]
        assert p.family == ProductFamily.RURAL_POSTAL_LIFE_INSURANCE
        assert p.product_type == ProductType.LIFE_INSURANCE
        assert p.contribution_mode == ContributionMode.INSURANCE_PREMIUM
        assert p.limit_scope == LimitScope.SUM_ASSURED
        assert p.insurance_profile is not None
        assert p.deposit_profile is None


def test_pli_rpli_sum_assured_caps():
    """PLI max sum assured is 50 lakh, RPLI max sum assured is 10 lakh (except children policies)."""
    assert CANONICAL_FINANCIAL_PROFILES["PLI_SURAKSHA"].insurance_profile.max_sum_assured == 5000000.0
    assert CANONICAL_FINANCIAL_PROFILES["PLI_SUVIDHA"].insurance_profile.max_sum_assured == 5000000.0
    assert CANONICAL_FINANCIAL_PROFILES["PLI_SANTOSH"].insurance_profile.max_sum_assured == 5000000.0
    assert CANONICAL_FINANCIAL_PROFILES["PLI_SUMANGAL"].insurance_profile.max_sum_assured == 5000000.0
    assert CANONICAL_FINANCIAL_PROFILES["PLI_YUGAL_SURAKSHA"].insurance_profile.max_sum_assured == 5000000.0
    assert CANONICAL_FINANCIAL_PROFILES["PLI_BAL_JEEVAN_BIMA"].insurance_profile.max_sum_assured == 300000.0

    assert CANONICAL_FINANCIAL_PROFILES["RPLI_GRAM_SURAKSHA"].insurance_profile.max_sum_assured == 1000000.0
    assert CANONICAL_FINANCIAL_PROFILES["RPLI_GRAM_SUVIDHA"].insurance_profile.max_sum_assured == 1000000.0
    assert CANONICAL_FINANCIAL_PROFILES["RPLI_GRAM_SANTOSH"].insurance_profile.max_sum_assured == 1000000.0
    assert CANONICAL_FINANCIAL_PROFILES["RPLI_GRAM_SUMANGAL"].insurance_profile.max_sum_assured == 1000000.0
    assert CANONICAL_FINANCIAL_PROFILES["RPLI_GRAM_PRIYA"].insurance_profile.max_sum_assured == 1000000.0
    assert CANONICAL_FINANCIAL_PROFILES["RPLI_BAL_JEEVAN_BIMA"].insurance_profile.max_sum_assured == 100000.0


def test_pli_rpli_premium_schedule_unmodeled():
    """PLI / RPLI periodic premium schedules are marked UNKNOWN_NOT_MODELED."""
    for s_id, p in CANONICAL_FINANCIAL_PROFILES.items():
        if p.family in (ProductFamily.POSTAL_LIFE_INSURANCE, ProductFamily.RURAL_POSTAL_LIFE_INSURANCE):
            assert p.insurance_profile.has_modeled_premium_table is False
            assert p.insurance_profile.premium_schedule_status == "UNKNOWN_NOT_MODELED"


def test_apy_contribution_schedule_unmodeled():
    """APY contribution schedule is marked UNKNOWN_NOT_MODELED."""
    apy = CANONICAL_FINANCIAL_PROFILES["SOC_SEC_APY"]
    assert apy.family == ProductFamily.SOCIAL_SECURITY
    assert apy.product_type == ProductType.PENSION
    assert apy.contribution_mode == ContributionMode.PENSION_CONTRIBUTION
    assert apy.contribution_frequency == ContributionFrequency.AGE_GRADED_PERIODIC
    assert apy.pension_profile is not None
    assert apy.pension_profile.min_monthly_pension == 1000.0
    assert apy.pension_profile.max_monthly_pension == 5000.0
    assert apy.pension_profile.pension_options == [1000.0, 2000.0, 3000.0, 4000.0, 5000.0]
    assert apy.pension_profile.vesting_age == 60
    assert apy.pension_profile.has_modeled_contribution_table is False
    assert apy.pension_profile.contribution_schedule_status == "UNKNOWN_NOT_MODELED"


def test_pmjjby_pmsby_fixed_premiums():
    """PMJJBY / PMSBY fixed premiums are 436 and 20 respectively."""
    pmjjby = CANONICAL_FINANCIAL_PROFILES["SOC_SEC_PMJJBY"]
    assert pmjjby.family == ProductFamily.SOCIAL_SECURITY
    assert pmjjby.product_type == ProductType.SOCIAL_SECURITY_INSURANCE
    assert pmjjby.limit_scope == LimitScope.PREMIUM_FIXED
    assert pmjjby.insurance_profile is not None
    assert pmjjby.insurance_profile.fixed_annual_premium == 436.0
    assert pmjjby.insurance_profile.min_sum_assured == 200000.0
    assert pmjjby.insurance_profile.max_sum_assured == 200000.0
    assert pmjjby.insurance_profile.has_modeled_premium_table is True
    assert pmjjby.insurance_profile.premium_schedule_status == "FIXED_STATUTORY"

    pmsby = CANONICAL_FINANCIAL_PROFILES["SOC_SEC_PMSBY"]
    assert pmsby.family == ProductFamily.SOCIAL_SECURITY
    assert pmsby.product_type == ProductType.ACCIDENT_INSURANCE
    assert pmsby.limit_scope == LimitScope.PREMIUM_FIXED
    assert pmsby.insurance_profile is not None
    assert pmsby.insurance_profile.fixed_annual_premium == 20.0
    assert pmsby.insurance_profile.min_sum_assured == 200000.0
    assert pmsby.insurance_profile.max_sum_assured == 200000.0
    assert pmsby.insurance_profile.has_modeled_premium_table is True
    assert pmsby.insurance_profile.premium_schedule_status == "FIXED_STATUTORY"


def test_scheme_suitability_factors_has_financial_profile(temporal_engine):
    """SchemeSuitabilityRegistry.get_factors enriches SchemeSuitabilityFactors with SchemeFinancialProfile."""
    as_of = date(2025, 1, 1)
    for s_id in CANONICAL_SCHEME_FACTORS.keys():
        factors = SchemeSuitabilityRegistry.get_factors(s_id, s_id, temporal_engine, as_of)
        assert factors.financial_profile is not None, f"factors.financial_profile missing for {s_id}"
        assert factors.financial_profile.scheme_id == s_id


def test_insurance_schemes_do_not_populate_deposit_cap_as_max_investment(temporal_engine):
    """Insurance schemes (PLI/RPLI) must NOT have max_investment_inr set to sum assured."""
    as_of = date(2025, 1, 1)
    pli_factors = SchemeSuitabilityRegistry.get_factors("PLI_SURAKSHA", "Suraksha", temporal_engine, as_of)
    assert pli_factors.max_investment_inr is None, (
        f"PLI_SURAKSHA max_investment_inr should be None (not sum assured), got {pli_factors.max_investment_inr}"
    )
    assert pli_factors.financial_profile.insurance_profile.max_sum_assured == 5000000.0

    rpli_factors = SchemeSuitabilityRegistry.get_factors("RPLI_GRAM_SURAKSHA", "Gram Suraksha", temporal_engine, as_of)
    assert rpli_factors.max_investment_inr is None, (
        f"RPLI_GRAM_SURAKSHA max_investment_inr should be None, got {rpli_factors.max_investment_inr}"
    )
    assert rpli_factors.financial_profile.insurance_profile.max_sum_assured == 1000000.0


def test_recommendation_service_exposes_product_model_fields(rec_service):
    """RecommendationService.get_scheme_details exposes product_family, product_type, contribution_mode, limit_scope."""
    details = rec_service.get_scheme_details("PO_PPF", as_of_date=date(2025, 1, 1))
    assert details["product_family"] == "SMALL_SAVINGS"
    assert details["product_type"] == "PROVIDENT_FUND"
    assert details["contribution_mode"] == "FLEXIBLE_ANNUAL"
    assert details["limit_scope"] == "PER_FINANCIAL_YEAR"

    pli_details = rec_service.get_scheme_details("PLI_SURAKSHA", as_of_date=date(2025, 1, 1))
    assert pli_details["product_family"] == "POSTAL_LIFE_INSURANCE"
    assert pli_details["product_type"] == "LIFE_INSURANCE"
    assert pli_details["contribution_mode"] == "INSURANCE_PREMIUM"
    assert pli_details["limit_scope"] == "SUM_ASSURED"
