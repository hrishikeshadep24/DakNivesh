from datetime import date
from pathlib import Path
import pytest

from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile
from src.dak_nivesh.citizen_domain.goals import CitizenGoal, GoalCategory, TimeHorizon, LiquidityRequirement
from src.dak_nivesh.citizen_domain.preferences import CitizenPreferences
from src.dak_nivesh.citizen_domain.eligibility_filter import EligibilityFilter, EligibilityStatus
from src.dak_nivesh.recommendation_contract.recommendation_engine import RecommendationEngine
from src.dak_nivesh.service.recommendation_service import CustomerRecommendationService
from src.dak_nivesh.recommendation_contract.customer_models import CustomerRecommendationStatus


@pytest.fixture(scope="module")
def env():
    raw_dir = Path("data/raw_sources")
    config_yaml = Path("config/sources_registry.yaml")
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(raw_sources_dir=raw_dir, config_sources_yaml=config_yaml, policy_repository=repo)
    engine = TemporalPolicyEngine(repository=repo)
    rec_engine = RecommendationEngine(engine=engine)
    service = CustomerRecommendationService(recommendation_engine=rec_engine)
    return {
        "repo": repo,
        "engine": engine,
        "filter": rec_engine.eligibility_filter,
        "assessor": rec_engine.suitability_engine,
        "rec_engine": rec_engine,
        "service": service,
    }


# ==============================================================================
# SECTION 1: SSA Exact Age Boundary Tests
# ==============================================================================

def test_ssa_girl_child_age_exactly_10(env):
    """Girl child age exactly 10 in completed years is ELIGIBLE under Rule 3(1) GSR 914(E)."""
    f = env["filter"]
    profile = CitizenProfile(
        age_years=35,
        is_resident_indian=True,
        girl_child_age_years=10,
        girl_children_ages=[10],
    )
    res = f.evaluate_scheme(profile, "PO_SSA", date(2025, 1, 1))
    assert res.status == EligibilityStatus.ELIGIBLE, f"SSA should be ELIGIBLE for child age 10, got {res.reasons}"


def test_ssa_girl_child_age_11_ineligible(env):
    """Girl child age 11 in completed years (having attained age > 10) is INELIGIBLE."""
    f = env["filter"]
    profile = CitizenProfile(
        age_years=35,
        is_resident_indian=True,
        girl_child_age_years=11,
        girl_children_ages=[11],
    )
    res = f.evaluate_scheme(profile, "PO_SSA", date(2025, 1, 1))
    assert res.status == EligibilityStatus.INELIGIBLE, f"SSA should be INELIGIBLE for child age 11, got {res.status}"
    assert any("RULE_SSA_GIRL_AGE_LIMIT" in r for r in res.reasons)


# ==============================================================================
# SECTION 2: Residency Default Audit Tests
# ==============================================================================

def test_residency_explicit_true(env):
    """Explicit resident = True -> citizen is eligible for small savings."""
    f = env["filter"]
    profile = CitizenProfile(age_years=30, is_resident_indian=True)
    res = f.evaluate_scheme(profile, "PO_PPF", date(2025, 1, 1))
    assert res.status == EligibilityStatus.ELIGIBLE


def test_residency_explicit_false_nri(env):
    """Explicit resident = False (NRI) -> citizen is INELIGIBLE for small savings and PLI."""
    f = env["filter"]
    profile = CitizenProfile(age_years=30, is_resident_indian=False)
    
    res_ppf = f.evaluate_scheme(profile, "PO_PPF", date(2025, 1, 1))
    assert res_ppf.status == EligibilityStatus.INELIGIBLE
    assert any("NRI" in r or "Non-Resident" in r for r in res_ppf.reasons)

    res_pli = f.evaluate_scheme(profile, "PLI_SURAKSHA", date(2025, 1, 1))
    assert res_pli.status == EligibilityStatus.INELIGIBLE

    res_posb = f.evaluate_scheme(profile, "PO_SB", date(2025, 1, 1))
    assert res_posb.status == EligibilityStatus.INELIGIBLE


def test_residency_omitted(env):
    """
    Omitted residency (is_resident_indian=None) represents UNKNOWN epistemic state.
    Under the simplified citizen journey, it does not assume verified Indian residency,
    nor does it reintroduce a blocking NEED_MORE_INFO trap for general POSB accounts.
    It proceeds on an assumption-based recommendation path where statutory residency
    must be confirmed before transactional account opening.
    """
    f = env["filter"]
    profile = CitizenProfile(age_years=30, is_resident_indian=None)
    res_posb = f.evaluate_scheme(profile, "PO_SB", date(2025, 1, 1))
    assert res_posb.status == EligibilityStatus.ELIGIBLE


# ==============================================================================
# SECTION 4: End-to-End Recommendation Validation Scenarios (Top 10 Flows)
# ==============================================================================

def test_e2e_flow_1_young_private_growth(env):
    service = env["service"]
    profile = CitizenProfile(
        age_years=23,
        is_resident_indian=True,
        occupation_category="PRIVATE",
        is_rural_resident=False,
    )
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH, approximate_investment_amount=5000)
    view = service.evaluate_customer_session(citizen=profile, goal=goal, as_of_date=date(2025, 1, 1), ranking_algorithm="WEIGHTED_SCORING")
    assert view.status == CustomerRecommendationStatus.RECOMMEND
    assert view.primary_recommendation is not None
    top_id = view.primary_recommendation.scheme_id
    assert top_id in ["PO_PPF", "PO_RD", "PO_NSC"]
    # No PLI scheme
    assert not top_id.startswith("PLI_")
    for sec in view.secondary_alternatives:
        assert not sec.scheme_id.startswith("PLI_")


def test_e2e_flow_2_senior_regular_income(env):
    service = env["service"]
    profile = CitizenProfile(age_years=63, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME, approximate_investment_amount=1500000)
    view = service.evaluate_customer_session(citizen=profile, goal=goal, as_of_date=date(2025, 1, 1))
    assert view.status == CustomerRecommendationStatus.RECOMMEND
    assert view.primary_recommendation is not None
    assert view.primary_recommendation.scheme_id == "PO_SCSS"


def test_e2e_flow_3_parent_girl_age_6_education(env):
    service = env["service"]
    profile = CitizenProfile(
        age_years=34,
        is_resident_indian=True,
        girl_child_age_years=6,
        girl_children_ages=[6],
    )
    goal = CitizenGoal(primary_goal=GoalCategory.CHILD_EDUCATION)
    view = service.evaluate_customer_session(citizen=profile, goal=goal, as_of_date=date(2025, 1, 1), ranking_algorithm="WEIGHTED_SCORING")
    assert view.status == CustomerRecommendationStatus.RECOMMEND
    assert view.primary_recommendation is not None
    assert view.primary_recommendation.scheme_id == "PO_SSA"


def test_e2e_flow_4_parent_boy_age_12_education(env):
    service = env["service"]
    profile = CitizenProfile(
        age_years=41,
        is_resident_indian=True,
        has_children=True,
        child_age_years=12,
        is_rural_resident=True,
    )
    goal = CitizenGoal(primary_goal=GoalCategory.CHILD_EDUCATION)
    view = service.evaluate_customer_session(citizen=profile, goal=goal, as_of_date=date(2025, 1, 1))
    assert view.status == CustomerRecommendationStatus.RECOMMEND
    assert view.primary_recommendation is not None
    assert view.primary_recommendation.scheme_id != "PO_SSA"
    rec_ids = [view.primary_recommendation.scheme_id] + [s.scheme_id for s in view.secondary_alternatives]
    assert "PO_SSA" not in rec_ids


def test_e2e_flow_5_rural_user_life_insurance(env):
    service = env["service"]
    profile = CitizenProfile(
        age_years=29,
        is_resident_indian=True,
        is_rural_resident=True,
        occupation_category="FARMER",
    )
    goal = CitizenGoal(primary_goal=GoalCategory.LIFE_INSURANCE, approximate_investment_amount=1000)
    view = service.evaluate_customer_session(citizen=profile, goal=goal, as_of_date=date(2025, 1, 1))
    assert view.status == CustomerRecommendationStatus.RECOMMEND
    assert view.primary_recommendation is not None
    top_id = view.primary_recommendation.scheme_id
    assert top_id.startswith("RPLI_") or top_id == "SOC_SEC_PMJJBY"
    assert not top_id.startswith("PLI_")


def test_e2e_flow_6_government_employee_life_insurance(env):
    service = env["service"]
    profile = CitizenProfile(
        age_years=32,
        is_resident_indian=True,
        occupation_category="GOVERNMENT",
    )
    goal = CitizenGoal(primary_goal=GoalCategory.LIFE_INSURANCE)
    view = service.evaluate_customer_session(citizen=profile, goal=goal, as_of_date=date(2025, 1, 1))
    assert view.status == CustomerRecommendationStatus.RECOMMEND
    assert view.primary_recommendation is not None
    top_id = view.primary_recommendation.scheme_id
    assert top_id in ["PLI_SURAKSHA", "PLI_SANTOSH", "PLI_SUVIDHA"]


def test_e2e_flow_7_nri(env):
    service = env["service"]
    profile = CitizenProfile(age_years=35, is_resident_indian=False)
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH)
    view = service.evaluate_customer_session(citizen=profile, goal=goal, as_of_date=date(2025, 1, 1))
    assert view.status == CustomerRecommendationStatus.NO_ELIGIBLE_SCHEMES
    assert view.primary_recommendation is None


def test_e2e_flow_8_emergency_liquidity_priority(env):
    service = env["service"]
    profile = CitizenProfile(age_years=45, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.EMERGENCY_SAVINGS,
        target_horizon=TimeHorizon.SHORT_TERM,
        required_liquidity=LiquidityRequirement.HIGH,
    )
    view = service.evaluate_customer_session(
        citizen=profile,
        goal=goal,
        preferences=CitizenPreferences(liquidity_priority=100.0),
        as_of_date=date(2025, 1, 1),
    )
    assert view.status == CustomerRecommendationStatus.RECOMMEND
    assert view.primary_recommendation is not None
    assert view.primary_recommendation.scheme_id == "PO_SB"


def test_e2e_flow_9_tax_saving_priority(env):
    service = env["service"]
    profile = CitizenProfile(age_years=27, is_resident_indian=True, is_income_tax_payer=True)
    goal = CitizenGoal(primary_goal=GoalCategory.TAX_SAVING, approximate_investment_amount=150000)
    view = service.evaluate_customer_session(citizen=profile, goal=goal, as_of_date=date(2025, 1, 1))
    assert view.status == CustomerRecommendationStatus.RECOMMEND
    assert view.primary_recommendation is not None
    assert view.primary_recommendation.scheme_id in ["PO_PPF", "PO_NSC", "PO_TD_5YR"]


def test_e2e_flow_10_age_plus_goal_only(env):
    """Citizen providing ONLY age (30) and goal (WEALTH_GROWTH) receives clean recommendations."""
    service = env["service"]
    profile = CitizenProfile(age_years=30)
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH)
    view = service.evaluate_customer_session(citizen=profile, goal=goal, as_of_date=date(2025, 1, 1))
    assert view.status == CustomerRecommendationStatus.RECOMMEND
    assert view.primary_recommendation is not None
    assert len(view.secondary_alternatives) >= 1
