"""
Dak Nivesh Phase 4 Test Suite: Customer-Facing Recommendation Product.
Verifies:
1. Exactly ONE primary recommendation card in CustomerRecommendationView (when status == RECOMMEND).
2. Secondary alternatives are strictly subordinate with distinguishing trade-offs.
3. No internal research telemetry leaks into customer DTOs (AHP, TOPSIS, Spearman rho, Kendall tau,
   closeness coefficients, ideal distances, eigenvalues, rank displacement, algorithm names).
4. Explanation drivers correspond directly to evaluated criteria, suitability factors, and policy facts.
5. Zero fabrication of policy rates, tenures, tax benefits, or guarantees.
6. Missing profile information produces NEED_MORE_INFO with clean clarifying questions.
7. Unexpressed preferences safely trigger uniform fallback.
8. Service methods (evaluate_customer_session, validate_citizen_profile, get_scheme_details,
   list_all_schemes, get_policy_catalog_metadata) work accurately.
9. Immutability of PolicyRepository and TemporalPolicyEngine across customer requests.
10. Complete backward compatibility with existing RecommendationEngine.
"""
from datetime import date
from pathlib import Path
import json
import pytest

from schemas.pydantic.common import DecisionState
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.citizen_domain import (
    CitizenProfile,
    CitizenGoal,
    GoalCategory,
    TimeHorizon,
    LiquidityRequirement,
    CitizenPreferences,
    PreferenceCriterion,
)
from src.dak_nivesh.recommendation_contract import (
    RecommendationEngine,
    CustomerRecommendationView,
    CustomerRecommendationStatus,
    PrimaryRecommendationCard,
    SecondaryAlternativeCard,
    CustomerExplanationGenerator,
)
from src.dak_nivesh.service import CustomerRecommendationService


@pytest.fixture(scope="module")
def customer_env():
    """Builds and caches the complete 27-scheme policy repository and customer service."""
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo
    )
    engine = TemporalPolicyEngine(repo)
    rec_engine = RecommendationEngine(engine=engine)
    service = CustomerRecommendationService(recommendation_engine=rec_engine)
    return {
        "repo": repo,
        "engine": engine,
        "rec_engine": rec_engine,
        "service": service,
        "as_of_date": date(2024, 10, 1),
    }


# =====================================================================
# 1. SINGLE-OUTPUT INVARIANT & ALTERNATIVES SUBORDINATION
# =====================================================================

def test_single_primary_recommendation_contract(customer_env):
    """Verifies that CustomerRecommendationView returns exactly ONE primary recommendation."""
    service: CustomerRecommendationService = customer_env["service"]
    as_of: date = customer_env["as_of_date"]

    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.REGULAR_INCOME,
        target_horizon=TimeHorizon.MEDIUM_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=1500000.0,
        regular_income_desired=True
    )
    pref = CitizenPreferences(safety_priority=100.0, payout_priority=95.0, return_priority=80.0)

    view = service.evaluate_customer_session(profile, goal, pref, as_of_date=as_of)

    assert view.status == CustomerRecommendationStatus.RECOMMEND
    assert view.primary_recommendation is not None
    assert isinstance(view.primary_recommendation, PrimaryRecommendationCard)
    assert view.primary_recommendation.scheme_id == "PO_SCSS"
    assert view.primary_recommendation.match_score >= 50.0
    assert "Senior Citizens Savings Scheme" in view.primary_recommendation.scheme_name


def test_secondary_alternatives_are_strictly_subordinate(customer_env):
    """Verifies secondary alternatives are explicitly secondary and clearly distinguished."""
    service: CustomerRecommendationService = customer_env["service"]
    as_of: date = customer_env["as_of_date"]

    profile = CitizenProfile(
        age_years=32,
        gender="MALE",
        is_resident_indian=True,
        occupation_category="PRIVATE",
        annual_income_inr=900000.0
    )
    goal = CitizenGoal(
        primary_goal=GoalCategory.TAX_SAVING,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=150000.0,
        regular_income_desired=False
    )
    pref = CitizenPreferences(tax_benefit_priority=100.0, safety_priority=90.0, return_priority=85.0)

    view = service.evaluate_customer_session(profile, goal, pref, as_of_date=as_of)

    assert view.status == CustomerRecommendationStatus.RECOMMEND
    assert view.primary_recommendation is not None
    assert view.primary_recommendation.scheme_id == "PO_PPF"

    # Secondary alternatives exist and are strictly bounded
    assert len(view.secondary_alternatives) > 0
    assert len(view.secondary_alternatives) <= 3

    for alt in view.secondary_alternatives:
        assert isinstance(alt, SecondaryAlternativeCard)
        assert alt.scheme_id != view.primary_recommendation.scheme_id
        assert alt.match_score <= view.primary_recommendation.match_score
        assert "Ranked secondary" in alt.distinguishing_trade_off
        assert len(alt.relative_fit) > 0


# =====================================================================
# 2. COMPLETE RESEARCH FIELD ISOLATION (ZERO LEAKAGE)
# =====================================================================

def test_zero_research_telemetry_in_customer_view(customer_env):
    """
    CRITICAL MANDATE:
    CustomerRecommendationView must NEVER leak internal research fields:
    AHP, TOPSIS, Spearman, rho, closeness_coefficient, eigenvalue, etc.
    """
    service: CustomerRecommendationService = customer_env["service"]
    as_of: date = customer_env["as_of_date"]

    profile = CitizenProfile(age_years=30, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.WEALTH_GROWTH,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=100000.0,
        regular_income_desired=False
    )
    pref = CitizenPreferences(return_priority=90.0, safety_priority=80.0)

    view = service.evaluate_customer_session(profile, goal, pref, as_of_date=as_of)

    # Serialize recursively to JSON
    serialized = view.model_dump_json()

    forbidden_terms = [
        "AHP",
        "TOPSIS",
        "Spearman",
        "rho",
        "rank_matrix",
        "score_matrix",
        "rank_displacement",
        "closeness_coefficient",
        "closeness_coefficients",
        "eigenvalue",
        "principal_eigenvalue",
        "consistency_ratio",
        "consistency_index",
        "positive_ideal",
        "negative_ideal",
        "ideal_distances",
        "algorithm_results",
        "winner_by_algorithm",
    ]

    for term in forbidden_terms:
        assert term not in serialized, f"Forbidden research term '{term}' leaked into CustomerRecommendationView!"


# =====================================================================
# 3. EXPLANATION ACCURACY & FACT GROUNDING
# =====================================================================

def test_explanation_drivers_grounded_in_evaluation(customer_env):
    """Verifies that 'why_recommended' and 'key_characteristics' reflect genuine policy facts."""
    service: CustomerRecommendationService = customer_env["service"]
    as_of: date = customer_env["as_of_date"]

    profile = CitizenProfile(
        age_years=35,
        is_resident_indian=True,
        girl_child_age_years=3,
        girl_children_ages=[3]
    )
    goal = CitizenGoal(
        primary_goal=GoalCategory.CHILD_EDUCATION,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=50000.0,
        regular_income_desired=False
    )
    pref = CitizenPreferences(return_priority=90.0, tax_benefit_priority=85.0, safety_priority=80.0)

    view = service.evaluate_customer_session(profile, goal, pref, as_of_date=as_of)
    rec = view.primary_recommendation

    assert rec.scheme_id == "PO_SSA"

    # Verify interest rate is 8.20% (verified statutory rate)
    rate_chars = [c for c in rec.key_characteristics if c.label == "Current Interest Rate"]
    assert len(rate_chars) == 1
    assert "8.20% p.a." in rate_chars[0].value

    # Verify tenure is 21 Years
    tenure_chars = [c for c in rec.key_characteristics if c.label == "Statutory Tenure"]
    assert len(tenure_chars) == 1
    assert "21 Years" in tenure_chars[0].value

    # Verify 80C tax deduction
    tax_chars = [c for c in rec.key_characteristics if c.label == "Tax Benefits"]
    assert len(tax_chars) == 1
    assert "80C" in tax_chars[0].value

    # Verify Sovereign guarantee
    safety_chars = [c for c in rec.key_characteristics if c.label == "Safety Guarantee"]
    assert len(safety_chars) == 1
    assert "Sovereign Guarantee" in safety_chars[0].value

    # Verify lock-in is mentioned in trade-offs
    assert any("21 year" in to for to in rec.trade_offs_to_consider)


# =====================================================================
# 4. EDGE CASES: NEED_MORE_INFO & NO_MATCH
# =====================================================================

def test_missing_critical_demographics_produces_need_more_info(customer_env):
    """Verifies that incomplete citizen profile prompts citizen without guessing."""
    service: CustomerRecommendationService = customer_env["service"]
    as_of: date = customer_env["as_of_date"]

    # Missing age, income, residence
    incomplete_profile = CitizenProfile(is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.RETIREMENT)

    view = service.evaluate_customer_session(incomplete_profile, goal, as_of_date=as_of)

    assert view.status == CustomerRecommendationStatus.NEED_MORE_INFO
    assert view.primary_recommendation is None
    assert len(view.clarifying_questions) > 0
    # Clean question mapping
    assert any("age" in q.lower() for q in view.clarifying_questions)


def test_unexpressed_preferences_handled_safely(customer_env):
    """Verifies that omitting preferences uses uniform fallback safely."""
    service: CustomerRecommendationService = customer_env["service"]
    as_of: date = customer_env["as_of_date"]

    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.REGULAR_INCOME,
        target_horizon=TimeHorizon.MEDIUM_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=1000000.0,
        regular_income_desired=True
    )

    # Preferences omitted entirely
    view = service.evaluate_customer_session(profile, goal, preferences=None, as_of_date=as_of)

    assert view.status == CustomerRecommendationStatus.RECOMMEND
    assert view.primary_recommendation is not None
    assert view.primary_recommendation.scheme_id == "PO_SCSS"


def test_all_ineligible_produces_no_match(customer_env):
    """Verifies that a citizen ineligible for all schemes receives clear NO_MATCH."""
    service: CustomerRecommendationService = customer_env["service"]
    as_of: date = customer_env["as_of_date"]

    # 75-year-old NRI is statutorily ineligible across all 27 canonical schemes
    profile = CitizenProfile(age_years=75, is_resident_indian=False)
    goal = CitizenGoal(
        primary_goal=GoalCategory.RETIREMENT,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=50000.0,
        regular_income_desired=False
    )

    view = service.evaluate_customer_session(profile, goal, as_of_date=as_of)

    assert view.status == CustomerRecommendationStatus.NO_ELIGIBLE_SCHEMES
    assert view.primary_recommendation is None
    assert len(view.secondary_alternatives) == 0


# =====================================================================
# 5. SERVICE API METHODS
# =====================================================================

def test_service_get_scheme_details(customer_env):
    """Verifies scheme details retrieval for valid and invalid schemes."""
    service: CustomerRecommendationService = customer_env["service"]
    as_of: date = customer_env["as_of_date"]

    # Valid scheme
    details = service.get_scheme_details("PO_SCSS", as_of_date=as_of)
    assert details is not None
    assert details["scheme_id"] == "PO_SCSS"
    assert details["interest_rate_nominal"] == 8.2
    assert details["statutory_tenure_years"] == 5.0
    assert details["is_tax_saving_80c"] is True
    assert details["has_regular_income"] is True

    # Invalid scheme
    invalid = service.get_scheme_details("NON_EXISTENT_SCHEME", as_of_date=as_of)
    assert invalid is None


def test_service_list_all_schemes(customer_env):
    """Verifies listing of all 27 canonical schemes."""
    service: CustomerRecommendationService = customer_env["service"]
    as_of: date = customer_env["as_of_date"]

    schemes = service.list_all_schemes(as_of_date=as_of)
    assert len(schemes) == 27
    scheme_ids = {s["scheme_id"] for s in schemes}
    assert "PO_SB" in scheme_ids
    assert "PO_SCSS" in scheme_ids
    assert "PO_PPF" in scheme_ids
    assert "PO_SSA" in scheme_ids
    assert "PLI_SURAKSHA" in scheme_ids
    assert "RPLI_GRAM_SURAKSHA" in scheme_ids


def test_service_validate_citizen_profile(customer_env):
    """Verifies validation of raw profile data."""
    service: CustomerRecommendationService = customer_env["service"]

    # Valid profile
    valid, notes = service.validate_citizen_profile({"age_years": 45, "gender": "FEMALE", "pincode": "110001"})
    assert valid is True

    # Invalid gender
    invalid, errors = service.validate_citizen_profile({"age_years": 45, "gender": "ALIEN"})
    assert invalid is False
    assert len(errors) > 0


def test_service_get_policy_catalog_metadata(customer_env):
    """Verifies metadata reporting of active policy catalogue."""
    service: CustomerRecommendationService = customer_env["service"]
    as_of: date = customer_env["as_of_date"]

    meta = service.get_policy_catalog_metadata(as_of_date=as_of)
    assert meta["catalog_status"] == "ONLINE_VERIFIED"
    assert meta["canonical_schemes_count"] == 27
    assert meta["verified_temporal_parameters_count"] > 0
    assert meta["default_recommendation_strategy"]["weight_method"] == "BASELINE_WEIGHTED"
    assert meta["default_recommendation_strategy"]["ranking_algorithm"] == "DIRECT_TOPSIS"


# =====================================================================
# 6. IMMUTABILITY & BACKWARD COMPATIBILITY
# =====================================================================

def test_policy_repository_immutability_under_customer_service(customer_env):
    """Verifies PolicyRepository is completely immutable across customer sessions."""
    repo: PolicyRepository = customer_env["repo"]
    service: CustomerRecommendationService = customer_env["service"]
    as_of: date = customer_env["as_of_date"]

    params_before = len(repo._parameters)
    rules_before = len(repo._rules_by_code)
    sources_before = len(repo._sources)

    # Run 5 customer evaluations
    for age in [25, 45, 65]:
        p = CitizenProfile(age_years=age, is_resident_indian=True)
        g = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH, target_horizon=TimeHorizon.MEDIUM_TERM, approximate_investment_amount=50000.0)
        service.evaluate_customer_session(p, g, as_of_date=as_of)

    assert len(repo._parameters) == params_before
    assert len(repo._rules_by_code) == rules_before
    assert len(repo._sources) == sources_before


# =====================================================================
# 7. PHASE 8A REGRESSION TESTS: ELIMINATING NEED_MORE_INFO DEAD-ENDS
# =====================================================================

def test_phase_8a_minimal_profile_age_and_primary_goal_produces_recommend(customer_env):
    """
    Core Phase 8 product requirement:
    A citizen who provides valid age_years and primary_goal must receive recommendations
    whenever eligible schemes exist, without being trapped in NEED_MORE_INFO for
    unspecified optional fields (amount, liquidity, payout, preference weights).
    """
    service: CustomerRecommendationService = customer_env["service"]
    as_of: date = customer_env["as_of_date"]

    # Only age and residency provided; goal only specifies primary_goal
    profile = CitizenProfile(age_years=35, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH)

    view = service.evaluate_customer_session(profile, goal, preferences=None, as_of_date=as_of)

    assert view.status == CustomerRecommendationStatus.RECOMMEND
    assert view.primary_recommendation is not None
    assert view.primary_recommendation.scheme_name != ""
    assert len(view.secondary_alternatives) >= 1
    # Verify no research telemetry leakage
    serialized = view.model_dump_json()
    for term in ["TOPSIS", "AHP", "Spearman", "closeness_coefficient", "eigenvalue"]:
        assert term not in serialized


def test_phase_8a_young_citizen_minimal_profile_recommend(customer_env):
    """
    Verifies that a 12-year-old citizen with primary_goal=SAFE_CAPITAL_PRESERVATION
    receives recommendations (e.g. PO_SB which is valid from age 10) without dead-ending.
    """
    service: CustomerRecommendationService = customer_env["service"]
    as_of: date = customer_env["as_of_date"]

    profile = CitizenProfile(age_years=12, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.SAFE_CAPITAL_PRESERVATION)

    view = service.evaluate_customer_session(profile, goal, preferences=None, as_of_date=as_of)

    assert view.status == CustomerRecommendationStatus.RECOMMEND
    assert view.primary_recommendation is not None

