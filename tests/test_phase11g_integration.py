"""
Dak Nivesh Phase 11G Integration & Validation Test Suite.
Verifies:
1. Production Default is DIRECT_TOPSIS.
2. Weighted Scoring fallback is deterministic and machine-readable.
3. Fallback is NOT triggered merely by recommendation preference.
4. AHP-TOPSIS remains isolated from citizen flow.
5. Customer response contains exactly one primary recommendation.
6. Customer response contains zero research telemetry.
7. Statutory boundary gates (SSA 10/11, SCSS 59/60, PMJJBY 50/51, PMSBY 70/71, NRI, Bal Jeevan Bima, SCSS VRS).
8. Research-Production consistency across representative benchmark scenarios.
9. Zero-weight criteria never appear as preference-based ranking drivers.
"""
from datetime import date
from pathlib import Path
import json
import pytest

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
from src.dak_nivesh.citizen_domain.eligibility_filter import EligibilityStatus
from src.dak_nivesh.citizen_domain.suitability import SuitabilityStatus
from src.dak_nivesh.recommendation_contract.recommendation_engine import RecommendationEngine
from src.dak_nivesh.service.recommendation_service import CustomerRecommendationService
from src.dak_nivesh.api.api_router import DakNiveshAPI, FORBIDDEN_RESEARCH_TERMS
from src.dak_nivesh.recommendation_contract.customer_models import CustomerRecommendationStatus


@pytest.fixture(scope="module")
def env_11g():
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo
    )
    engine = TemporalPolicyEngine(repo)
    rec_engine = RecommendationEngine(engine=engine)
    service = CustomerRecommendationService(recommendation_engine=rec_engine)
    api = DakNiveshAPI(service=service)
    return {
        "repo": repo,
        "engine": engine,
        "rec_engine": rec_engine,
        "service": service,
        "api": api,
    }


# ==============================================================================
# 1. Architectural Default and Invariant Tests
# ==============================================================================

def test_production_default_is_direct_topsis(env_11g):
    rec_engine: RecommendationEngine = env_11g["rec_engine"]
    profile = CitizenProfile(age_years=35, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH)
    
    # When no ranking_algorithm is specified, it must default to TOPSIS / DIRECT_TOPSIS
    res = rec_engine.evaluate_session(citizen=profile, goal=goal)
    assert res.ranking_algorithm == "TOPSIS"
    assert res.ranking_method == "DIRECT_TOPSIS"
    assert res.fallback_used is False
    assert res.fallback_reason is None


def test_deterministic_weighted_scoring_fallback_on_m_less_than_2(env_11g):
    rec_engine: RecommendationEngine = env_11g["rec_engine"]
    # Single candidate scenario: 65 yo senior citizen wanting regular income with 15L
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME, approximate_investment_amount=1500000)
    
    res = rec_engine.evaluate_session(citizen=profile, goal=goal, ranking_algorithm="TOPSIS")
    assert res.ranking_algorithm == "TOPSIS"
    assert res.ranking_method == "WEIGHTED_SCORING"
    assert res.fallback_used is True
    assert "insufficient for relative multi-attribute distance calculation (m < 2)" in res.fallback_reason
    assert len(res.ranked_recommendations) == 1
    assert res.ranked_recommendations[0].scheme_id == "PO_SCSS"
    assert res.ranked_recommendations[0].final_score >= 80.0  # Preserves weighted score, not degenerate 50.0


def test_customer_response_single_primary_recommendation(env_11g):
    service: CustomerRecommendationService = env_11g["service"]
    profile = CitizenProfile(age_years=28, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH, approximate_investment_amount=50000)
    view = service.evaluate_customer_session(citizen=profile, goal=goal)

    assert view.status == CustomerRecommendationStatus.RECOMMEND
    assert view.primary_recommendation is not None
    assert isinstance(view.primary_recommendation.scheme_id, str)
    assert len(view.secondary_alternatives) <= 3
    for alt in view.secondary_alternatives:
        assert alt.scheme_id != view.primary_recommendation.scheme_id


def test_customer_response_zero_research_telemetry(env_11g):
    api: DakNiveshAPI = env_11g["api"]
    payload = {
        "profile": {"age_years": 40, "is_resident_indian": True},
        "goal": {"primary_goal": "RETIREMENT"},
        "as_of_date": "2025-01-01"
    }
    status, headers, body = api.handle_request(
        method="POST",
        path="/api/recommend",
        body_bytes=json.dumps(payload).encode("utf-8")
    )
    assert status == 200
    for term in FORBIDDEN_RESEARCH_TERMS:
        assert term not in body, f"Forbidden research telemetry '{term}' leaked in customer API response!"


def test_zero_weight_criteria_not_cited_as_preference_drivers(env_11g):
    service: CustomerRecommendationService = env_11g["service"]
    profile = CitizenProfile(age_years=30, is_resident_indian=True, is_income_tax_payer=True)
    goal = CitizenGoal(primary_goal=GoalCategory.TAX_SAVING)
    # Zero out liquidity priority explicitly
    prefs = CitizenPreferences(return_priority=90.0, tax_benefit_priority=100.0, liquidity_priority=0.0)
    view = service.evaluate_customer_session(citizen=profile, goal=goal, preferences=prefs)

    assert view.primary_recommendation is not None
    why = view.primary_recommendation.why_recommended
    # Liquidity should not be claimed as a positive preference driver
    for line in why:
        assert "liquidity priority" not in line.lower()


# ==============================================================================
# 2. Statutory Safety Boundary Audit Cases
# ==============================================================================

def test_statutory_boundary_ssa_girl_child_age_10_vs_11(env_11g):
    rec_engine: RecommendationEngine = env_11g["rec_engine"]
    f = rec_engine.eligibility_filter
    as_of = date(2025, 1, 1)

    p10 = CitizenProfile(age_years=35, is_resident_indian=True, girl_child_age_years=10, girl_children_ages=[10])
    res10 = f.evaluate_scheme(p10, "PO_SSA", as_of)
    assert res10.status == EligibilityStatus.ELIGIBLE

    p11 = CitizenProfile(age_years=35, is_resident_indian=True, girl_child_age_years=11, girl_children_ages=[11])
    res11 = f.evaluate_scheme(p11, "PO_SSA", as_of)
    assert res11.status == EligibilityStatus.INELIGIBLE
    assert any("RULE_SSA_GIRL_AGE_LIMIT" in r for r in res11.reasons)


def test_statutory_boundary_scss_age_59_vs_60(env_11g):
    rec_engine: RecommendationEngine = env_11g["rec_engine"]
    f = rec_engine.eligibility_filter
    as_of = date(2025, 1, 1)

    # Under SCSS rules, age 59 is ineligible unless retired on VRS (55+) or defense (50+)
    p59 = CitizenProfile(age_years=59, is_resident_indian=True, is_retired_vrs_superannuation_55_plus=False, is_retired_defense_50_plus=False)
    res59 = f.evaluate_scheme(p59, "PO_SCSS", as_of)
    assert res59.status == EligibilityStatus.INELIGIBLE
    assert any("RULE_SCSS_AGE_ELIGIBILITY" in r for r in res59.reasons)

    p60 = CitizenProfile(age_years=60, is_resident_indian=True)
    res60 = f.evaluate_scheme(p60, "PO_SCSS", as_of)
    assert res60.status == EligibilityStatus.ELIGIBLE


def test_statutory_boundary_pmjjby_age_50_vs_51(env_11g):
    rec_engine: RecommendationEngine = env_11g["rec_engine"]
    f = rec_engine.eligibility_filter
    as_of = date(2025, 1, 1)

    p50 = CitizenProfile(age_years=50, is_resident_indian=True, has_bank_account=True)
    res50 = f.evaluate_scheme(p50, "SOC_SEC_PMJJBY", as_of)
    assert res50.status == EligibilityStatus.ELIGIBLE

    p51 = CitizenProfile(age_years=51, is_resident_indian=True, has_bank_account=True)
    res51 = f.evaluate_scheme(p51, "SOC_SEC_PMJJBY", as_of)
    assert res51.status == EligibilityStatus.INELIGIBLE


def test_statutory_boundary_pmsby_age_70_vs_71(env_11g):
    rec_engine: RecommendationEngine = env_11g["rec_engine"]
    f = rec_engine.eligibility_filter
    as_of = date(2025, 1, 1)

    p70 = CitizenProfile(age_years=70, is_resident_indian=True, has_bank_account=True)
    res70 = f.evaluate_scheme(p70, "SOC_SEC_PMSBY", as_of)
    assert res70.status == EligibilityStatus.ELIGIBLE

    p71 = CitizenProfile(age_years=71, is_resident_indian=True, has_bank_account=True)
    res71 = f.evaluate_scheme(p71, "SOC_SEC_PMSBY", as_of)
    assert res71.status == EligibilityStatus.INELIGIBLE


def test_statutory_boundary_nri_exclusion(env_11g):
    service: CustomerRecommendationService = env_11g["service"]
    profile = CitizenProfile(age_years=35, is_resident_indian=False)
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH)
    view = service.evaluate_customer_session(citizen=profile, goal=goal)

    assert view.status == CustomerRecommendationStatus.NO_ELIGIBLE_SCHEMES
    assert view.primary_recommendation is None


def test_statutory_boundary_bal_jeevan_bima(env_11g):
    rec_engine: RecommendationEngine = env_11g["rec_engine"]
    f = rec_engine.eligibility_filter
    as_of = date(2025, 1, 1)

    # 1. Childless adult -> Ineligible
    p_childless = CitizenProfile(age_years=35, is_resident_indian=True, occupation_category="GOVERNMENT", has_children=False)
    res_cl = f.evaluate_scheme(p_childless, "PLI_BAL_JEEVAN_BIMA", as_of)
    assert res_cl.status == EligibilityStatus.INELIGIBLE

    # 2. Child age 8 -> Eligible
    p_age8 = CitizenProfile(age_years=35, is_resident_indian=True, occupation_category="GOVERNMENT", has_children=True, child_age_years=8)
    res_a8 = f.evaluate_scheme(p_age8, "PLI_BAL_JEEVAN_BIMA", as_of)
    assert res_a8.status == EligibilityStatus.ELIGIBLE

    # 3. Child age 21 -> Ineligible
    p_age21 = CitizenProfile(age_years=45, is_resident_indian=True, occupation_category="GOVERNMENT", has_children=True, child_age_years=21)
    res_a21 = f.evaluate_scheme(p_age21, "PLI_BAL_JEEVAN_BIMA", as_of)
    assert res_a21.status == EligibilityStatus.INELIGIBLE

    # 4. Missing child info -> Non-blocking exclusion from recommendation pool
    service: CustomerRecommendationService = env_11g["service"]
    p_missing = CitizenProfile(age_years=32, is_resident_indian=True, occupation_category="GOVERNMENT")
    goal = CitizenGoal(primary_goal=GoalCategory.LIFE_INSURANCE)
    view = service.evaluate_customer_session(citizen=p_missing, goal=goal)
    assert view.primary_recommendation is not None
    rec_ids = [view.primary_recommendation.scheme_id] + [s.scheme_id for s in view.secondary_alternatives]
    assert "PLI_BAL_JEEVAN_BIMA" not in rec_ids
    assert "RPLI_BAL_JEEVAN_BIMA" not in rec_ids


def test_statutory_boundary_scss_vrs(env_11g):
    rec_engine: RecommendationEngine = env_11g["rec_engine"]
    f = rec_engine.eligibility_filter
    as_of = date(2025, 1, 1)

    # Valid VRS: age 56 (>= 55), retired on VRS, is_retired_vrs_superannuation_55_plus=True
    p_valid_vrs = CitizenProfile(
        age_years=56,
        is_resident_indian=True,
        is_retired_vrs_superannuation_55_plus=True,
    )
    res_valid = f.evaluate_scheme(p_valid_vrs, "PO_SCSS", as_of)
    assert res_valid.status == EligibilityStatus.ELIGIBLE

    # Invalid VRS: age 53 (< 55) - explicitly non-defense
    p_invalid_vrs = CitizenProfile(
        age_years=53,
        is_resident_indian=True,
        is_retired_defense_50_plus=False,
    )
    res_invalid = f.evaluate_scheme(p_invalid_vrs, "PO_SCSS", as_of)
    assert res_invalid.status == EligibilityStatus.INELIGIBLE


# ==============================================================================
# 3. Research-Production Consistency Check
# ==============================================================================

def test_research_production_consistency_across_key_profiles(env_11g):
    service: CustomerRecommendationService = env_11g["service"]
    rec_engine: RecommendationEngine = env_11g["rec_engine"]
    as_of = date(2025, 1, 1)

    profiles_to_test = [
        # SCEN 1: Young professional wealth growth
        (
            CitizenProfile(age_years=25, is_resident_indian=True, occupation_category="PRIVATE"),
            CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH, approximate_investment_amount=10000),
            CitizenPreferences(return_priority=90.0, safety_priority=80.0)
        ),
        # SCEN 2: Senior citizen regular income
        (
            CitizenProfile(age_years=62, is_resident_indian=True),
            CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME, approximate_investment_amount=500000),
            CitizenPreferences(payout_priority=100.0, safety_priority=100.0)
        ),
        # SCEN 3: Rural agricultural safety
        (
            CitizenProfile(age_years=35, is_resident_indian=True, is_rural_resident=True, occupation_category="FARMER"),
            CitizenGoal(primary_goal=GoalCategory.LIFE_INSURANCE, approximate_investment_amount=500),
            CitizenPreferences(safety_priority=90.0)
        ),
    ]

    for p, g, pr in profiles_to_test:
        view = service.evaluate_customer_session(citizen=p, goal=g, preferences=pr, as_of_date=as_of)
        res_tp = rec_engine.evaluate_session(citizen=p, goal=g, preferences=pr, as_of_date=as_of, ranking_algorithm="TOPSIS")

        assert view.status == CustomerRecommendationStatus.RECOMMEND
        assert view.primary_recommendation is not None
        assert res_tp.ranked_recommendations is not None

        prod_top1 = view.primary_recommendation.scheme_id
        res_top1 = res_tp.ranked_recommendations[0].scheme_id
        assert prod_top1 == res_top1, f"Divergence detected: prod {prod_top1} != research {res_top1}"
