"""
Dak Nivesh: Test Suite for Phase 2 Step 2.
Verifies Goals, Horizons, Liquidity, Preferences, Scheme Factors, and Suitability Assessment.
Validates zero-inference uncertainty, strict domain separation, and immutability.
"""
import math
from datetime import date
from pathlib import Path
import pytest
from pydantic import ValidationError

from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.citizen_domain import (
    GoalCategory,
    TimeHorizon,
    horizon_years_to_category,
    LiquidityRequirement,
    CitizenGoal,
    PreferenceCriterion,
    CitizenPreferences,
    SchemeSuitabilityFactors,
    SchemeSuitabilityRegistry,
    SuitabilityStatus,
    SuitabilityEngine,
    SuitabilityAssessment,
)


@pytest.fixture(scope="module")
def suitability_env():
    """Builds and caches the complete 27-scheme verified policy environment."""
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo
    )
    engine = TemporalPolicyEngine(repo)
    suit_engine = SuitabilityEngine(engine=engine)
    return {
        "repo": repo,
        "engine": engine,
        "suitability_engine": suit_engine,
        "as_of_date": date(2024, 1, 1)
    }


# =====================================================================
# A. GOAL MODEL TESTS
# =====================================================================
def test_valid_goal_creation():
    goal = CitizenGoal(
        primary_goal=GoalCategory.RETIREMENT,
        secondary_goals=[GoalCategory.TAX_SAVING, GoalCategory.WEALTH_GROWTH],
        approximate_investment_amount=100000.0,
        regular_income_desired=False
    )
    assert goal.primary_goal == GoalCategory.RETIREMENT
    assert len(goal.secondary_goals) == 2
    assert goal.approximate_investment_amount == 100000.0
    assert goal.regular_income_desired is False


def test_missing_goal_fields_remain_unknown():
    """Zero-inference mandate: unsupplied fields remain None."""
    goal = CitizenGoal()
    assert goal.primary_goal is None
    assert goal.secondary_goals == []
    assert goal.target_horizon is None
    assert goal.target_horizon_years is None
    assert goal.approximate_investment_amount is None
    assert goal.required_liquidity is None
    assert goal.preferred_duration_years is None
    assert goal.regular_income_desired is None


def test_invalid_goal_category_rejected():
    with pytest.raises(ValidationError):
        CitizenGoal(primary_goal="CRYPTO_SPECULATION")


# =====================================================================
# B. HORIZON MODEL TESTS
# =====================================================================
def test_valid_horizon_categories():
    g1 = CitizenGoal(target_horizon=TimeHorizon.SHORT_TERM)
    assert g1.target_horizon == TimeHorizon.SHORT_TERM

    g2 = CitizenGoal(target_horizon=TimeHorizon.LONG_TERM)
    assert g2.target_horizon == TimeHorizon.LONG_TERM


def test_numerical_horizon_years_and_sync():
    # <= 3 years -> SHORT_TERM
    g_short = CitizenGoal(target_horizon_years=2)
    assert g_short.target_horizon == TimeHorizon.SHORT_TERM

    # 4 to 5 years -> MEDIUM_TERM
    g_med = CitizenGoal(target_horizon_years=5)
    assert g_med.target_horizon == TimeHorizon.MEDIUM_TERM

    # > 5 years -> LONG_TERM
    g_long = CitizenGoal(target_horizon_years=15)
    assert g_long.target_horizon == TimeHorizon.LONG_TERM


def test_invalid_numerical_horizon_rejected():
    with pytest.raises(ValidationError):
        CitizenGoal(target_horizon_years=0)  # Must be >= 1

    with pytest.raises(ValidationError):
        CitizenGoal(target_horizon_years=-5)

    with pytest.raises(ValidationError):
        CitizenGoal(target_horizon_years=75)  # Bounded <= 50


def test_horizon_years_helper_function():
    assert horizon_years_to_category(1) == TimeHorizon.SHORT_TERM
    assert horizon_years_to_category(3) == TimeHorizon.SHORT_TERM
    assert horizon_years_to_category(4) == TimeHorizon.MEDIUM_TERM
    assert horizon_years_to_category(5) == TimeHorizon.MEDIUM_TERM
    assert horizon_years_to_category(6) == TimeHorizon.LONG_TERM
    assert horizon_years_to_category(25) == TimeHorizon.LONG_TERM

    with pytest.raises(ValueError):
        horizon_years_to_category(-1)


# =====================================================================
# C. LIQUIDITY REQUIREMENT TESTS
# =====================================================================
def test_liquidity_requirement_values():
    for req in [LiquidityRequirement.HIGH, LiquidityRequirement.MEDIUM, LiquidityRequirement.LOW, LiquidityRequirement.UNKNOWN]:
        g = CitizenGoal(required_liquidity=req)
        assert g.required_liquidity == req


def test_invalid_liquidity_rejected():
    with pytest.raises(ValidationError):
        CitizenGoal(required_liquidity="INSTANT_CASH")


# =====================================================================
# D. PREFERENCE MODEL TESTS
# =====================================================================
def test_valid_preference_weights():
    pref = CitizenPreferences(
        return_priority=85.0,
        liquidity_priority=30.0,
        tax_benefit_priority=95.0,
        safety_priority=100.0
    )
    assert pref.get_weight(PreferenceCriterion.RETURN) == 85.0
    assert pref.get_weight(PreferenceCriterion.LIQUIDITY) == 30.0
    assert pref.get_weight(PreferenceCriterion.TAX_BENEFIT) == 95.0
    assert pref.get_weight(PreferenceCriterion.SAFETY) == 100.0
    assert pref.get_weight(PreferenceCriterion.PAYOUT) is None  # UNKNOWN
    assert pref.has_any_preferences is True
    assert len(pref.known_criteria) == 4
    assert len(pref.unknown_criteria) == 4


def test_missing_preferences_remain_unknown_no_equal_weights():
    """Zero-inference mandate: missing preferences are NOT defaulted to equal weights."""
    pref = CitizenPreferences()
    assert pref.has_any_preferences is False
    assert len(pref.known_criteria) == 0
    assert len(pref.unknown_criteria) == 8
    for crit in PreferenceCriterion:
        assert pref.get_weight(crit) is None


def test_negative_preference_weight_rejected():
    with pytest.raises(ValidationError):
        CitizenPreferences(return_priority=-10.0)

    pref = CitizenPreferences()
    with pytest.raises(ValueError):
        pref.set_weight(PreferenceCriterion.LIQUIDITY, -5.0)


def test_over_maximum_preference_weight_rejected():
    with pytest.raises(ValidationError):
        CitizenPreferences(tax_benefit_priority=105.0)

    pref = CitizenPreferences()
    with pytest.raises(ValueError):
        pref.set_weight(PreferenceCriterion.SAFETY, 100.1)


def test_nan_and_inf_preference_weight_rejected():
    with pytest.raises(ValidationError):
        CitizenPreferences(return_priority=float("nan"))

    with pytest.raises(ValidationError):
        CitizenPreferences(return_priority=float("inf"))


# =====================================================================
# E. SUITABILITY ASSESSMENT DIMENSIONS TESTS
# =====================================================================
def test_fully_known_and_suitable_scheme(suitability_env):
    se: SuitabilityEngine = suitability_env["suitability_engine"]
    as_of: date = suitability_env["as_of_date"]

    # PPF is suitable for long-term retirement wealth growth with 80C
    goal = CitizenGoal(
        primary_goal=GoalCategory.RETIREMENT,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=150000.0,
        regular_income_desired=False
    )
    pref = CitizenPreferences(
        tax_benefit_priority=80.0,
        safety_priority=90.0
    )

    assessment = se.assess_scheme(goal, pref, "PO_PPF", as_of)
    assert assessment.overall_status == SuitabilityStatus.SUITABLE
    assert assessment.goal_alignment.status == SuitabilityStatus.SUITABLE
    assert assessment.horizon_alignment.status == SuitabilityStatus.SUITABLE
    assert assessment.liquidity_alignment.status == SuitabilityStatus.SUITABLE
    assert assessment.amount_alignment.status == SuitabilityStatus.SUITABLE
    assert assessment.payout_alignment.status == SuitabilityStatus.SUITABLE


def test_fully_known_and_unsuitable_scheme_due_to_lockin(suitability_env):
    se: SuitabilityEngine = suitability_env["suitability_engine"]
    as_of: date = suitability_env["as_of_date"]

    # Citizen requires short term emergency funds; PPF has 15y lockin
    goal = CitizenGoal(
        primary_goal=GoalCategory.EMERGENCY_SAVINGS,
        target_horizon=TimeHorizon.SHORT_TERM,
        required_liquidity=LiquidityRequirement.HIGH,
        approximate_investment_amount=25000.0,
        regular_income_desired=False
    )

    assessment = se.assess_scheme(goal, None, "PO_PPF", as_of)
    assert assessment.overall_status == SuitabilityStatus.UNSUITABLE
    assert assessment.horizon_alignment.status == SuitabilityStatus.UNSUITABLE
    assert assessment.liquidity_alignment.status == SuitabilityStatus.UNSUITABLE
    assert any("SHORT_TERM" in r for r in assessment.reasons)


def test_missing_goal_information_produces_unknown_suitability(suitability_env):
    se: SuitabilityEngine = suitability_env["suitability_engine"]
    as_of: date = suitability_env["as_of_date"]

    # Completely empty goal
    goal = CitizenGoal()
    assessment = se.assess_scheme(goal, None, "PO_PPF", as_of)
    assert assessment.overall_status == SuitabilityStatus.UNKNOWN
    assert "primary_goal" in assessment.missing_information
    assert "target_horizon" in assessment.missing_information
    assert "required_liquidity" in assessment.missing_information


def test_amount_exceeding_statutory_ceiling_is_unsuitable(suitability_env):
    se: SuitabilityEngine = suitability_env["suitability_engine"]
    as_of: date = suitability_env["as_of_date"]

    # PPF statutory annual limit is ₹1,50,000. Attempting ₹5,00,000 is unsuitable
    goal = CitizenGoal(
        primary_goal=GoalCategory.RETIREMENT,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=500000.0,
        regular_income_desired=False
    )

    assessment = se.assess_scheme(goal, None, "PO_PPF", as_of)
    assert assessment.overall_status == SuitabilityStatus.UNSUITABLE
    assert assessment.amount_alignment.status == SuitabilityStatus.UNSUITABLE
    assert any("statutory ceiling" in r for r in assessment.reasons)


def test_regular_income_mismatch(suitability_env):
    se: SuitabilityEngine = suitability_env["suitability_engine"]
    as_of: date = suitability_env["as_of_date"]

    # Citizen explicitly requires regular periodic income
    goal = CitizenGoal(
        primary_goal=GoalCategory.REGULAR_INCOME,
        target_horizon=TimeHorizon.MEDIUM_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=500000.0,
        regular_income_desired=True
    )

    # SCSS provides quarterly regular income -> SUITABLE payout
    res_scss = se.assess_scheme(goal, None, "PO_SCSS", as_of)
    assert res_scss.payout_alignment.status == SuitabilityStatus.SUITABLE

    # NSC pays strictly at maturity -> UNSUITABLE payout
    res_nsc = se.assess_scheme(goal, None, "PO_NSC", as_of)
    assert res_nsc.payout_alignment.status == SuitabilityStatus.UNSUITABLE
    assert res_nsc.overall_status == SuitabilityStatus.UNSUITABLE


# =====================================================================
# F. DOMAIN SEPARATION & REPOSITORY IMMUTABILITY
# =====================================================================
def test_suitability_and_preferences_cannot_mutate_policy_repository(suitability_env):
    """
    CRITICAL ARCHITECTURAL SAFEGUARD:
    Citizen preferences and suitability evaluation must NEVER mutate PolicyRepository.
    """
    repo: PolicyRepository = suitability_env["repo"]
    se: SuitabilityEngine = suitability_env["suitability_engine"]
    as_of: date = suitability_env["as_of_date"]

    params_count_before = len(repo._parameters)
    rules_count_before = len(repo._rules_by_code)
    sources_count_before = len(repo._sources)
    docs_count_before = len(repo._source_documents)

    # Run suitability analysis for all 27 schemes under varied goals & preferences
    goals = [
        CitizenGoal(primary_goal=GoalCategory.RETIREMENT, target_horizon=TimeHorizon.LONG_TERM),
        CitizenGoal(primary_goal=GoalCategory.EMERGENCY_SAVINGS, required_liquidity=LiquidityRequirement.HIGH),
        CitizenGoal(primary_goal=GoalCategory.CHILD_EDUCATION, target_horizon=TimeHorizon.LONG_TERM),
    ]
    prefs = [
        CitizenPreferences(return_priority=90.0, tax_benefit_priority=80.0),
        CitizenPreferences(liquidity_priority=100.0),
        CitizenPreferences(),
    ]

    for g in goals:
        for p in prefs:
            se.assess_all_schemes(g, p, as_of)

    assert len(repo._parameters) == params_count_before
    assert len(repo._rules_by_code) == rules_count_before
    assert len(repo._sources) == sources_count_before
    assert len(repo._source_documents) == docs_count_before


# =====================================================================
# G. REALISTIC CITIZEN INTEGRATION SCENARIOS (5 PROFILES)
# =====================================================================
def test_scenario_1_young_adult_saving_for_retirement(suitability_env):
    """Profile 1: 28-year-old software engineer saving long-term with 80C focus."""
    se: SuitabilityEngine = suitability_env["suitability_engine"]
    as_of: date = suitability_env["as_of_date"]

    goal = CitizenGoal(
        primary_goal=GoalCategory.RETIREMENT,
        secondary_goals=[GoalCategory.TAX_SAVING, GoalCategory.WEALTH_GROWTH],
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=100000.0,
        regular_income_desired=False
    )
    pref = CitizenPreferences(
        tax_benefit_priority=85.0,
        return_priority=75.0,
        liquidity_priority=20.0
    )

    all_res = se.assess_all_schemes(goal, pref, as_of)
    assert len(all_res) == 27

    ppf_res = next(r for r in all_res if r.scheme_id == "PO_PPF")
    assert ppf_res.overall_status == SuitabilityStatus.SUITABLE

    # Savings account is unsuitable (no retirement, no tax benefit)
    sb_res = next(r for r in all_res if r.scheme_id == "PO_SB")
    assert sb_res.overall_status == SuitabilityStatus.UNSUITABLE


def test_scenario_2_parent_saving_for_child_education(suitability_env):
    """Profile 2: Parent with newborn girl child saving long-term for education."""
    se: SuitabilityEngine = suitability_env["suitability_engine"]
    as_of: date = suitability_env["as_of_date"]

    goal = CitizenGoal(
        primary_goal=GoalCategory.CHILD_EDUCATION,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=50000.0,
        regular_income_desired=False
    )
    pref = CitizenPreferences(tax_benefit_priority=80.0)

    ssa_res = se.assess_scheme(goal, pref, "PO_SSA", as_of)
    assert ssa_res.overall_status == SuitabilityStatus.SUITABLE
    assert ssa_res.goal_alignment.status == SuitabilityStatus.SUITABLE


def test_scenario_3_senior_citizen_seeking_regular_income(suitability_env):
    """Profile 3: Senior citizen looking for safe quarterly income with ₹15L lump sum."""
    se: SuitabilityEngine = suitability_env["suitability_engine"]
    as_of: date = suitability_env["as_of_date"]

    goal = CitizenGoal(
        primary_goal=GoalCategory.REGULAR_INCOME,
        target_horizon=TimeHorizon.MEDIUM_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=1500000.0,
        regular_income_desired=True
    )
    pref = CitizenPreferences(safety_priority=100.0, payout_priority=90.0)

    scss_res = se.assess_scheme(goal, pref, "PO_SCSS", as_of)
    assert scss_res.overall_status == SuitabilityStatus.SUITABLE
    assert scss_res.payout_alignment.status == SuitabilityStatus.SUITABLE

    # PPF is unsuitable because regular income is desired
    ppf_res = se.assess_scheme(goal, pref, "PO_PPF", as_of)
    assert ppf_res.overall_status == SuitabilityStatus.UNSUITABLE


def test_scenario_4_citizen_requiring_high_liquidity(suitability_env):
    """Profile 4: Citizen parking emergency buffer needing instant access."""
    se: SuitabilityEngine = suitability_env["suitability_engine"]
    as_of: date = suitability_env["as_of_date"]

    goal = CitizenGoal(
        primary_goal=GoalCategory.EMERGENCY_SAVINGS,
        target_horizon=TimeHorizon.SHORT_TERM,
        required_liquidity=LiquidityRequirement.HIGH,
        approximate_investment_amount=30000.0,
        regular_income_desired=False
    )
    pref = CitizenPreferences(liquidity_priority=95.0)

    # Post Office Savings Bank account provides high liquidity
    sb_res = se.assess_scheme(goal, pref, "PO_SB", as_of)
    assert sb_res.overall_status == SuitabilityStatus.SUITABLE

    # 15-yr PPF or 5-yr NSC are strictly unsuitable
    nsc_res = se.assess_scheme(goal, pref, "PO_NSC", as_of)
    assert nsc_res.overall_status == SuitabilityStatus.UNSUITABLE


def test_scenario_5_citizen_with_incomplete_preferences(suitability_env):
    """Profile 5: Citizen with primary goal specified but missing preferences and horizon."""
    se: SuitabilityEngine = suitability_env["suitability_engine"]
    as_of: date = suitability_env["as_of_date"]

    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH)
    pref = CitizenPreferences()  # No preferences provided

    res = se.assess_scheme(goal, pref, "PO_NSC", as_of)
    # Overall must be UNKNOWN due to missing critical dimensions (horizon, liquidity, amount)
    assert res.overall_status == SuitabilityStatus.UNKNOWN
    assert "target_horizon" in res.missing_information
    assert "required_liquidity" in res.missing_information
    assert "approximate_investment_amount" in res.missing_information
