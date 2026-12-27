"""
Dak Nivesh Phase 10 Audit Remedies Test Suite.
Verifies all Phase 10 statutory policy corrections, AST rules,
boundary edge cases, explainability traceability, and risk mitigations.
"""
import pytest
from datetime import date
from pathlib import Path

from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile
from src.dak_nivesh.citizen_domain.goals import CitizenGoal, GoalCategory
from src.dak_nivesh.citizen_domain.scheme_factors import CANONICAL_SCHEME_FACTORS, SchemeSuitabilityRegistry
from src.dak_nivesh.citizen_domain.eligibility_filter import EligibilityFilter, EligibilityStatus
from src.dak_nivesh.recommendation_contract import RecommendationEngine
from src.dak_nivesh.service.recommendation_service import CustomerRecommendationService
from src.dak_nivesh.recommendation_contract.customer_models import CustomerRecommendationStatus


@pytest.fixture(scope="module")
def phase10_env():
    raw_dir = Path("data/raw_sources")
    config_yaml = Path("config/sources_registry.yaml")
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(raw_sources_dir=raw_dir, config_sources_yaml=config_yaml, policy_repository=repo)
    engine = TemporalPolicyEngine(repository=repo)
    filter_engine = EligibilityFilter(engine=engine)
    rec_engine = RecommendationEngine(engine=engine)
    service = CustomerRecommendationService(recommendation_engine=rec_engine)
    return {
        "repo": repo,
        "engine": engine,
        "filter": filter_engine,
        "rec_engine": rec_engine,
        "service": service
    }


def test_all_27_schemes_have_active_ast_rules(phase10_env):
    """Verify all 27 canonical schemes have at least one active declarative rule in repo."""
    repo = phase10_env["repo"]
    for s_id in CANONICAL_SCHEME_FACTORS.keys():
        rules = [r_code for (sid, r_code) in repo._rules_by_code.keys() if sid == s_id]
        assert len(rules) >= 1, f"Scheme {s_id} has 0 AST rules registered in repository!"


def test_under_age_minor_cannot_open_independent_nsc_or_rd(phase10_env):
    """Verify an unaccompanied 9yo child is ineligible for independent account opening."""
    filter_engine = phase10_env["filter"]
    child_profile = CitizenProfile(age_years=9, is_resident_indian=True)
    
    for s_id in ["PO_RD", "PO_NSC", "PO_MIS", "PO_KVP", "PO_SB"]:
        res = filter_engine.evaluate_scheme(child_profile, s_id, date(2025, 1, 1))
        assert res.status == EligibilityStatus.INELIGIBLE, f"{s_id} should be INELIGIBLE for unaccompanied 9yo minor"


def test_minor_age_10_can_open_posb_rd_nsc(phase10_env):
    """Verify a minor aged 10 can open POSB, RD, NSC in their own name under General Rules 2018."""
    filter_engine = phase10_env["filter"]
    minor_profile = CitizenProfile(age_years=10, is_resident_indian=True)
    
    for s_id in ["PO_SB", "PO_RD", "PO_NSC", "PO_MIS", "PO_KVP"]:
        res = filter_engine.evaluate_scheme(minor_profile, s_id, date(2025, 1, 1))
        assert res.status == EligibilityStatus.ELIGIBLE, f"{s_id} should be ELIGIBLE for minor aged 10"


def test_nri_excluded_from_pli_and_small_savings(phase10_env):
    """Verify NRIs cannot open Small Savings, PLI, or RPLI accounts."""
    filter_engine = phase10_env["filter"]
    nri_profile = CitizenProfile(age_years=35, is_resident_indian=False)
    
    for s_id in ["PO_PPF", "PO_SCSS", "PO_NSC", "PLI_SANTOSH", "RPLI_GRAM_SANTOSH"]:
        res = filter_engine.evaluate_scheme(nri_profile, s_id, date(2025, 1, 1))
        assert res.status == EligibilityStatus.INELIGIBLE, f"{s_id} should be INELIGIBLE for NRI"


def test_bal_jeevan_bima_parent_age_21_to_45(phase10_env):
    """Verify an adult parent aged 35 with a qualifying child aged 10 is eligible to propose Bal Jeevan Bima."""
    filter_engine = phase10_env["filter"]
    parent_profile = CitizenProfile(
        age_years=35,
        is_resident_indian=True,
        is_rural_resident=True,
        has_children=True,
        child_age_years=10,
    )
    
    pli_res = filter_engine.evaluate_scheme(parent_profile, "PLI_BAL_JEEVAN_BIMA", date(2025, 1, 1))
    assert pli_res.status == EligibilityStatus.ELIGIBLE, f"PLI Bal Jeevan should be ELIGIBLE for parent age 35 with child, got {pli_res.reasons}"
    
    rpli_res = filter_engine.evaluate_scheme(parent_profile, "RPLI_BAL_JEEVAN_BIMA", date(2025, 1, 1))
    assert rpli_res.status == EligibilityStatus.ELIGIBLE, f"RPLI Bal Jeevan should be ELIGIBLE for rural parent age 35 with child, got {rpli_res.reasons}"


def test_bal_jeevan_bima_child_unaccompanied_ineligible(phase10_env):
    """Verify a 10yo child cannot buy Bal Jeevan Bima for themselves (requires parent age 21-45)."""
    filter_engine = phase10_env["filter"]
    child_profile = CitizenProfile(age_years=10, is_resident_indian=True)
    
    res = filter_engine.evaluate_scheme(child_profile, "PLI_BAL_JEEVAN_BIMA", date(2025, 1, 1))
    assert res.status == EligibilityStatus.INELIGIBLE, "Child aged 10 unaccompanied must be INELIGIBLE for Bal Jeevan Bima"


def test_child_education_daughter_age_11_falls_back_to_ppf_nsc(phase10_env):
    """Verify a parent with daughter age 11 receives PPF/NSC/TD recommendations (no NEED_MORE_INFO)."""
    service = phase10_env["service"]
    view = service.evaluate_customer_session(
        citizen=CitizenProfile(
            age_years=38,
            is_resident_indian=True,
            girl_child_age_years=11
        ),
        goal=CitizenGoal(primary_goal=GoalCategory.CHILD_EDUCATION)
    )
    assert view.status == CustomerRecommendationStatus.RECOMMEND, f"Expected RECOMMEND, got {view.status}"
    assert view.primary_recommendation is not None
    assert view.primary_recommendation.scheme_id in ["PO_PPF", "PO_NSC", "PO_TD_5YR"]


def test_pli_occupation_restriction(phase10_env):
    """Verify private sector workers cannot buy PLI, while government employees can."""
    filter_engine = phase10_env["filter"]
    
    private_worker = CitizenProfile(age_years=30, is_resident_indian=True, occupation_category="PRIVATE")
    res_private = filter_engine.evaluate_scheme(private_worker, "PLI_SANTOSH", date(2025, 1, 1))
    assert res_private.status == EligibilityStatus.INELIGIBLE, "Private worker must be INELIGIBLE for PLI Santosh"
    
    govt_worker = CitizenProfile(age_years=30, is_resident_indian=True, occupation_category="GOVERNMENT")
    res_govt = filter_engine.evaluate_scheme(govt_worker, "PLI_SANTOSH", date(2025, 1, 1))
    assert res_govt.status == EligibilityStatus.ELIGIBLE, "Govt worker must be ELIGIBLE for PLI Santosh"


def test_rural_resident_prioritizes_rpli_over_pli(phase10_env):
    """Verify rural resident receives RPLI prioritized over PLI on tied scores."""
    service = phase10_env["service"]
    view = service.evaluate_customer_session(
        citizen=CitizenProfile(
            age_years=30,
            is_resident_indian=True,
            is_rural_resident=True,
            occupation_category="GOVERNMENT"
        ),
        goal=CitizenGoal(primary_goal=GoalCategory.LIFE_INSURANCE)
    )
    assert view.status == CustomerRecommendationStatus.RECOMMEND
    assert view.primary_recommendation is not None
    assert view.primary_recommendation.scheme_id.startswith("RPLI_"), f"Expected RPLI for rural citizen, got {view.primary_recommendation.scheme_id}"


def test_pli_bonus_rate_rendered_in_explanation(phase10_env):
    """Verify customer card renders Declared Annual Bonus for PLI schemes."""
    service = phase10_env["service"]
    view = service.evaluate_customer_session(
        citizen=CitizenProfile(
            age_years=30,
            is_resident_indian=True,
            occupation_category="GOVERNMENT"
        ),
        goal=CitizenGoal(primary_goal=GoalCategory.LIFE_INSURANCE)
    )
    assert view.primary_recommendation is not None
    bonus_chars = [c for c in view.primary_recommendation.key_characteristics if c.label == "Declared Annual Bonus"]
    assert len(bonus_chars) >= 1, "Expected 'Declared Annual Bonus' in key characteristics"
    assert "₹" in bonus_chars[0].value
    assert "per ₹1,000 SA" in bonus_chars[0].value


def test_accurate_sovereign_backing_headlines(phase10_env):
    """Verify Small Savings states Sovereign GoI backing, while PLI states PLI Fund backing."""
    service = phase10_env["service"]
    
    # Small savings
    sb_view = service.evaluate_customer_session(
        citizen=CitizenProfile(age_years=25, is_resident_indian=True),
        goal=CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH)
    )
    assert "Sovereign Government of India backing" in sb_view.primary_recommendation.summary_headline
    
    # Life insurance (PLI)
    pli_view = service.evaluate_customer_session(
        citizen=CitizenProfile(age_years=30, is_resident_indian=True, occupation_category="GOVERNMENT"),
        goal=CitizenGoal(primary_goal=GoalCategory.LIFE_INSURANCE)
    )
    assert "Department of Posts Life Insurance Fund backing" in pli_view.primary_recommendation.summary_headline
