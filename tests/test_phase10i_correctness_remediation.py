from datetime import date
from pathlib import Path
import pytest

from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile
from src.dak_nivesh.citizen_domain.goals import CitizenGoal, GoalCategory, TimeHorizon, LiquidityRequirement
from src.dak_nivesh.citizen_domain.preferences import CitizenPreferences
from src.dak_nivesh.citizen_domain.scheme_factors import SchemeSuitabilityRegistry
from src.dak_nivesh.citizen_domain.suitability import SuitabilityEngine, SuitabilityStatus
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


def test_bal_jeevan_bima_explicitly_no_child(env):
    f = env["filter"]
    profile = CitizenProfile(
        age_years=35,
        is_resident_indian=True,
        has_children=False,
        occupation_category="GOVERNMENT",
    )
    res_pli = f.evaluate_scheme(profile, "PLI_BAL_JEEVAN_BIMA", date(2025, 1, 1))
    assert res_pli.status == EligibilityStatus.INELIGIBLE
    assert any("explicitly declared having no children" in r for r in res_pli.reasons)

    res_rpli = f.evaluate_scheme(profile, "RPLI_BAL_JEEVAN_BIMA", date(2025, 1, 1))
    assert res_rpli.status == EligibilityStatus.INELIGIBLE
    assert any("explicitly declared having no children" in r for r in res_rpli.reasons)


def test_bal_jeevan_bima_child_out_of_statutory_range(env):
    f = env["filter"]
    profile_under = CitizenProfile(
        age_years=30,
        is_resident_indian=True,
        has_children=True,
        child_age_years=3,
        occupation_category="GOVERNMENT",
    )
    res_pli = f.evaluate_scheme(profile_under, "PLI_BAL_JEEVAN_BIMA", date(2025, 1, 1))
    assert res_pli.status == EligibilityStatus.INELIGIBLE
    assert any("fall outside this statutory range" in r for r in res_pli.reasons)

    profile_over = CitizenProfile(
        age_years=44,
        is_resident_indian=True,
        has_children=True,
        child_age_years=22,
        occupation_category="GOVERNMENT",
    )
    res_rpli = f.evaluate_scheme(profile_over, "RPLI_BAL_JEEVAN_BIMA", date(2025, 1, 1))
    assert res_rpli.status == EligibilityStatus.INELIGIBLE
    assert any("fall outside this statutory range" in r for r in res_rpli.reasons)


def test_bal_jeevan_bima_child_in_statutory_range(env):
    f = env["filter"]
    profile = CitizenProfile(
        age_years=35,
        is_resident_indian=True,
        has_children=True,
        child_age_years=10,
        occupation_category="GOVERNMENT",
    )
    res_pli = f.evaluate_scheme(profile, "PLI_BAL_JEEVAN_BIMA", date(2025, 1, 1))
    assert res_pli.status == EligibilityStatus.ELIGIBLE


def test_bal_jeevan_bima_missing_child_info_non_blocking_exclusion(env):
    service = env["service"]
    profile = CitizenProfile(
        age_years=30,
        is_resident_indian=True,
        occupation_category="GOVERNMENT",
    )
    goal = CitizenGoal(primary_goal=GoalCategory.LIFE_INSURANCE)
    view = service.evaluate_customer_session(
        citizen=profile,
        goal=goal,
        as_of_date=date(2025, 1, 1),
    )
    assert view.status == CustomerRecommendationStatus.RECOMMEND
    rec_ids = []
    if view.primary_recommendation:
        rec_ids.append(view.primary_recommendation.scheme_id)
    rec_ids.extend([s.scheme_id for s in view.secondary_alternatives])

    assert "PLI_BAL_JEEVAN_BIMA" not in rec_ids
    assert "RPLI_BAL_JEEVAN_BIMA" not in rec_ids
    assert any(s in rec_ids for s in ["PLI_SURAKSHA", "PLI_SANTOSH", "SOC_SEC_PMJJBY"])


def test_pli_bal_jeevan_bima_private_sector_ineligible(env):
    f = env["filter"]
    profile = CitizenProfile(
        age_years=35,
        is_resident_indian=True,
        has_children=True,
        child_age_years=10,
        occupation_category="PRIVATE",
        is_rural_resident=True,
    )
    res_pli = f.evaluate_scheme(profile, "PLI_BAL_JEEVAN_BIMA", date(2025, 1, 1))
    assert res_pli.status == EligibilityStatus.INELIGIBLE
    assert any("Postal Life Insurance (PLI) is restricted to government" in r for r in res_pli.reasons)

    res_rpli = f.evaluate_scheme(profile, "RPLI_BAL_JEEVAN_BIMA", date(2025, 1, 1))
    assert res_rpli.status == EligibilityStatus.ELIGIBLE


def test_topsis_candidate_pool_restricted_to_suitable(env):
    rec_engine = env["rec_engine"]
    profile = CitizenProfile(
        age_years=35,
        is_resident_indian=True,
        occupation_category="GOVERNMENT",
    )
    goal = CitizenGoal(primary_goal=GoalCategory.RETIREMENT)
    result = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        ranking_algorithm="TOPSIS",
        as_of_date=date(2025, 1, 1),
    )
    assert result.decision_state.value == "RECOMMEND"
    for rec in result.ranked_recommendations:
        assert rec.suitability_status == SuitabilityStatus.SUITABLE


def test_explanation_tags_sanitized(env):
    service = env["service"]
    profile = CitizenProfile(
        age_years=32,
        is_resident_indian=True,
    )
    goal = CitizenGoal(primary_goal=GoalCategory.TAX_SAVING)
    view = service.evaluate_customer_session(
        citizen=profile,
        goal=goal,
        as_of_date=date(2025, 1, 1),
    )
    forbidden_tokens = [
        "FLEXIBILITY:",
        "GOAL_ALIGNMENT:",
        "SAFETY:",
        "RETURN:",
        "LIQUIDITY:",
        "TAX_BENEFIT:",
        "PAYOUT:",
        "DURATION:",
        "Multi-Purpose:",
        "Dedicated:",
    ]
    if view.primary_recommendation:
        for reason in view.primary_recommendation.why_recommended:
            for token in forbidden_tokens:
                assert token not in reason, f"Found unsanitized token '{token}' in reason: {reason}"
        for trade in view.primary_recommendation.trade_offs_to_consider:
            for token in forbidden_tokens:
                assert token not in trade, f"Found unsanitized token '{token}' in tradeoff: {trade}"
    for sec in view.secondary_alternatives:
        for token in forbidden_tokens:
            assert token not in sec.relative_fit, f"Found unsanitized token '{token}' in relative_fit: {sec.relative_fit}"
            assert token not in sec.distinguishing_trade_off, f"Found unsanitized token '{token}' in distinguishing_trade_off: {sec.distinguishing_trade_off}"


def test_unspecified_amount_and_liquidity_score_none(env):
    assessor = env["assessor"]
    factors = SchemeSuitabilityRegistry.get_factors("PO_PPF", "Public Provident Fund", env["engine"], date(2025, 1, 1))
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH)
    
    dim_amt = assessor.assess_amount_alignment(goal, factors, allow_neutral_defaults=True)
    assert dim_amt.status.value == "SUITABLE"
    assert dim_amt.score is None

    dim_liq = assessor.assess_liquidity_alignment(goal, factors, allow_neutral_defaults=True)
    assert dim_liq.status.value == "SUITABLE"
    assert dim_liq.score is None


def test_golden_scenario_1_young_private_growth(env):
    service = env["service"]
    profile = CitizenProfile(
        age_years=23,
        is_resident_indian=True,
        occupation_category="PRIVATE",
        is_rural_resident=False,
    )
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH, approximate_investment_amount=5000)
    view = service.evaluate_customer_session(
        citizen=profile,
        goal=goal,
        as_of_date=date(2025, 1, 1),
    )
    rec_ids = []
    if view.primary_recommendation:
        rec_ids.append(view.primary_recommendation.scheme_id)
    rec_ids.extend([s.scheme_id for s in view.secondary_alternatives])

    assert not any(s.startswith("PLI_") for s in rec_ids)
    assert any(s in rec_ids for s in ["PO_PPF", "PO_RD", "PO_NSC", "PO_KVP"])


def test_golden_scenario_2_rural_farmer_protection(env):
    service = env["service"]
    profile = CitizenProfile(
        age_years=29,
        is_resident_indian=True,
        is_rural_resident=True,
        occupation_category="FARMER",
    )
    goal = CitizenGoal(primary_goal=GoalCategory.LIFE_INSURANCE, approximate_investment_amount=1000)
    view = service.evaluate_customer_session(
        citizen=profile,
        goal=goal,
        as_of_date=date(2025, 1, 1),
    )
    rec_ids = []
    if view.primary_recommendation:
        rec_ids.append(view.primary_recommendation.scheme_id)
    rec_ids.extend([s.scheme_id for s in view.secondary_alternatives])

    assert not any(s.startswith("PLI_") for s in rec_ids)
    assert any(s.startswith("RPLI_") or s == "SOC_SEC_PMJJBY" for s in rec_ids)


def test_golden_scenario_3_parent_daughter_age_6(env):
    service = env["service"]
    profile = CitizenProfile(
        age_years=34,
        is_resident_indian=True,
        girl_child_age_years=6,
        girl_children_ages=[6],
    )
    goal = CitizenGoal(primary_goal=GoalCategory.CHILD_EDUCATION)
    view = service.evaluate_customer_session(
        citizen=profile,
        goal=goal,
        as_of_date=date(2025, 1, 1),
        ranking_algorithm="WEIGHTED_SCORING",
    )
    assert view.primary_recommendation is not None
    assert view.primary_recommendation.scheme_id == "PO_SSA"


def test_golden_scenario_4_parent_son_age_12(env):
    service = env["service"]
    profile = CitizenProfile(
        age_years=41,
        is_resident_indian=True,
        has_children=True,
        child_age_years=12,
        is_rural_resident=True,
    )
    goal = CitizenGoal(primary_goal=GoalCategory.CHILD_EDUCATION)
    view = service.evaluate_customer_session(
        citizen=profile,
        goal=goal,
        as_of_date=date(2025, 1, 1),
    )
    rec_ids = []
    if view.primary_recommendation:
        rec_ids.append(view.primary_recommendation.scheme_id)
    rec_ids.extend([s.scheme_id for s in view.secondary_alternatives])

    assert "PO_SSA" not in rec_ids
    assert any(s in rec_ids for s in ["PO_PPF", "PO_NSC", "PO_RD", "RPLI_BAL_JEEVAN_BIMA"])


def test_golden_scenario_5_senior_citizen_quarterly_income(env):
    service = env["service"]
    profile = CitizenProfile(
        age_years=63,
        is_resident_indian=True,
    )
    goal = CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME, approximate_investment_amount=1500000)
    view = service.evaluate_customer_session(
        citizen=profile,
        goal=goal,
        as_of_date=date(2025, 1, 1),
    )
    assert view.primary_recommendation is not None
    assert view.primary_recommendation.scheme_id == "PO_SCSS"


def test_golden_scenario_6_young_taxpayer_80c(env):
    service = env["service"]
    profile = CitizenProfile(
        age_years=27,
        is_resident_indian=True,
        is_income_tax_payer=True,
    )
    goal = CitizenGoal(primary_goal=GoalCategory.TAX_SAVING, approximate_investment_amount=150000)
    view = service.evaluate_customer_session(
        citizen=profile,
        goal=goal,
        as_of_date=date(2025, 1, 1),
    )
    rec_ids = []
    if view.primary_recommendation:
        rec_ids.append(view.primary_recommendation.scheme_id)
    rec_ids.extend([s.scheme_id for s in view.secondary_alternatives])

    assert any(s in rec_ids for s in ["PO_PPF", "PO_NSC", "PO_TD_5YR"])


def test_golden_scenario_7_emergency_fund(env):
    service = env["service"]
    profile = CitizenProfile(
        age_years=45,
        is_resident_indian=True,
    )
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
    assert view.primary_recommendation is not None
    assert view.primary_recommendation.scheme_id == "PO_SB"


def test_golden_scenario_8_govt_employee_life_insurance(env):
    service = env["service"]
    profile = CitizenProfile(
        age_years=32,
        is_resident_indian=True,
        occupation_category="GOVERNMENT",
    )
    goal = CitizenGoal(primary_goal=GoalCategory.LIFE_INSURANCE)
    view = service.evaluate_customer_session(
        citizen=profile,
        goal=goal,
        as_of_date=date(2025, 1, 1),
    )
    rec_ids = []
    if view.primary_recommendation:
        rec_ids.append(view.primary_recommendation.scheme_id)
    rec_ids.extend([s.scheme_id for s in view.secondary_alternatives])

    assert any(s in rec_ids for s in ["PLI_SURAKSHA", "PLI_SANTOSH", "PLI_SUVIDHA"])


def test_golden_scenario_9_unaccompanied_minor(env):
    profile = CitizenProfile(
        age_years=12,
        is_resident_indian=True,
    )
    f = env["filter"]
    res_scss = f.evaluate_scheme(profile, "PO_SCSS", date(2025, 1, 1))
    assert res_scss.status == EligibilityStatus.INELIGIBLE

    res_posb = f.evaluate_scheme(profile, "PO_SB", date(2025, 1, 1))
    assert res_posb.status == EligibilityStatus.ELIGIBLE
    res_rd = f.evaluate_scheme(profile, "PO_RD", date(2025, 1, 1))
    assert res_rd.status == EligibilityStatus.ELIGIBLE
    res_nsc = f.evaluate_scheme(profile, "PO_NSC", date(2025, 1, 1))
    assert res_nsc.status == EligibilityStatus.ELIGIBLE


def test_golden_scenario_10_nri_visitor(env):
    service = env["service"]
    profile = CitizenProfile(
        age_years=35,
        is_resident_indian=False,
    )
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH)
    view = service.evaluate_customer_session(
        citizen=profile,
        goal=goal,
        as_of_date=date(2025, 1, 1),
    )
    assert view.status == CustomerRecommendationStatus.NO_ELIGIBLE_SCHEMES
    assert view.primary_recommendation is None
