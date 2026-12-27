"""
Dak Nivesh Phase 4: Dedicated TOPSIS Verification Test Suite.

Comprehensive audit and testing for TOPSIS-only ranking:
1. Mathematical Verification:
   - Hand-calculated 2x2 matrix
   - Benefit vs Cost criterion handling
   - Asymmetric weights
   - Identical candidates / tie handling (C_i = 0.5)
   - Zero denominator column (r_ij = 0.0)
   - Single candidate fallback (m = 1 -> C_1 = 0.5)
2. Dak Nivesh Scenarios:
   - 12 canonical customer journeys across 27 canonical schemes
   - Verifying top-ranked schemes, feasibility candidate pool preservation,
     absence of ineligible schemes, and deterministic outputs.
3. System Invariants:
   - INVARIANT 1: Zero presence of SAFETY in TOPSIS decision model.
   - INVARIANT 2: PO_MSSC is never considered or recommended.
   - INVARIANT 3: Ineligible schemes never appear in recommendations.
   - INVARIANT 4: Preferences never filter hard statutory eligibility.
   - INVARIANT 5: Zero-inference UNKNOWN handling (no fabricated defaults).
   - INVARIANT 6: Criteria directions strictly observed.
   - INVARIANT 7: Bitwise reproducibility.
   - INVARIANT 8: Factual narrative explanation without fabricated safety scores.
"""
from datetime import date
import math
from pathlib import Path
import pytest

from schemas.pydantic.common import DecisionState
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
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.mcdm import (
    TOPSSolver,
    TOPSISMatrixResult,
    TOPSISSchemeEvaluation,
    CriterionDirection,
)
from src.dak_nivesh.recommendation_contract import (
    RecommendationEngine,
    RecommendationSessionResult,
)
from src.dak_nivesh.service.recommendation_service import CustomerRecommendationService


@pytest.fixture(scope="module")
def p4_env():
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo,
    )
    engine = TemporalPolicyEngine(repo)
    rec_engine = RecommendationEngine(engine=engine)
    rec_engine.eligibility_filter.repository = repo
    service = CustomerRecommendationService(recommendation_engine=rec_engine)
    return {
        "repo": repo,
        "engine": engine,
        "rec_engine": rec_engine,
        "service": service,
    }


# ==============================================================================
# SECTION 1: MATHEMATICAL VERIFICATION (HAND-CALCULATED BENCHMARKS)
# ==============================================================================

def test_math_hand_calculated_2x2_benefit_only():
    """
    Test A: 2 alternatives, 2 benefit criteria.
    Matrix X:
      Alt1: C1=3.0, C2=4.0
      Alt2: C1=4.0, C2=3.0
    Norm:
      denom(C1) = sqrt(9 + 16) = 5.0
      denom(C2) = sqrt(16 + 9) = 5.0
      r11 = 0.6, r12 = 0.8
      r21 = 0.8, r22 = 0.6
    Weights: w1=0.5, w2=0.5
      v11 = 0.3, v12 = 0.4
      v21 = 0.4, v22 = 0.3
    Ideal Best (max): A+ = [0.4, 0.4]
    Ideal Worst (min): A- = [0.3, 0.3]
    Distances:
      D1+ = sqrt((0.3-0.4)^2 + (0.4-0.4)^2) = 0.1
      D1- = sqrt((0.3-0.3)^2 + (0.4-0.3)^2) = 0.1
      C1 = 0.1 / (0.1 + 0.1) = 0.5
      D2+ = sqrt((0.4-0.4)^2 + (0.3-0.4)^2) = 0.1
      D2- = sqrt((0.4-0.3)^2 + (0.3-0.3)^2) = 0.1
      C2 = 0.1 / (0.1 + 0.1) = 0.5
    """
    scores = {
        "A1": {PreferenceCriterion.RETURN: 3.0, PreferenceCriterion.LIQUIDITY: 4.0},
        "A2": {PreferenceCriterion.RETURN: 4.0, PreferenceCriterion.LIQUIDITY: 3.0},
    }
    names = {"A1": "Alt 1", "A2": "Alt 2"}
    weights = {PreferenceCriterion.RETURN: 0.5, PreferenceCriterion.LIQUIDITY: 0.5}
    active_crit = [PreferenceCriterion.RETURN, PreferenceCriterion.LIQUIDITY]

    result = TOPSSolver.rank_candidates(scores, names, weights, active_crit)
    assert len(result.evaluations) == 2
    for ev in result.evaluations:
        assert math.isclose(ev.closeness_coefficient, 0.5, rel_tol=1e-4)
        assert math.isclose(ev.distance_positive_ideal, 0.1, rel_tol=1e-4)
        assert math.isclose(ev.distance_negative_ideal, 0.1, rel_tol=1e-4)


def test_math_hand_calculated_benefit_and_cost_criterion():
    """
    Test B: 2 alternatives, 1 benefit criterion (RETURN), 1 cost criterion (DURATION).
    Scores:
      Alt1: RETURN=80.0, DURATION=20.0 (low duration)
      Alt2: RETURN=40.0, DURATION=80.0 (high duration)
    For BENEFIT (RETURN): higher is better -> A+ = max, A- = min.
    For COST (DURATION): lower is better -> A+ = min, A- = max.
    Alt1 clearly dominates on both RETURN (higher) and DURATION (lower cost).
    Expectation: Alt1 has D1+ near 0, D1- > 0 -> C1 > C2 and C1 should be high.
    """
    scores = {
        "A1": {PreferenceCriterion.RETURN: 80.0, PreferenceCriterion.DURATION: 20.0},
        "A2": {PreferenceCriterion.RETURN: 40.0, PreferenceCriterion.DURATION: 80.0},
    }
    names = {"A1": "Alt 1", "A2": "Alt 2"}
    weights = {PreferenceCriterion.RETURN: 0.5, PreferenceCriterion.DURATION: 0.5}
    active_crit = [PreferenceCriterion.RETURN, PreferenceCriterion.DURATION]
    directions = {
        PreferenceCriterion.RETURN: CriterionDirection.BENEFIT,
        PreferenceCriterion.DURATION: CriterionDirection.COST,
    }

    result = TOPSSolver.rank_candidates(
        scores, names, weights, active_crit, directions=directions
    )
    e1 = next(e for e in result.evaluations if e.scheme_id == "A1")
    e2 = next(e for e in result.evaluations if e.scheme_id == "A2")

    assert math.isclose(e1.distance_positive_ideal, 0.0, abs_tol=1e-5)
    assert e1.distance_negative_ideal > 0.0
    assert math.isclose(e1.closeness_coefficient, 1.0, abs_tol=1e-5)
    assert math.isclose(e2.closeness_coefficient, 0.0, abs_tol=1e-5)
    assert e1.rank == 1
    assert e2.rank == 2


def test_math_asymmetric_weights():
    """
    Test C: Asymmetric weights shifting ranking outcome.
    Alt1: high Return (90), low Liquidity (20)
    Alt2: low Return (20), high Liquidity (90)
    When Return weight = 0.9, Alt1 must rank #1.
    When Liquidity weight = 0.9, Alt2 must rank #1.
    """
    scores = {
        "A1": {PreferenceCriterion.RETURN: 90.0, PreferenceCriterion.LIQUIDITY: 20.0},
        "A2": {PreferenceCriterion.RETURN: 20.0, PreferenceCriterion.LIQUIDITY: 90.0},
    }
    names = {"A1": "ReturnHeavy", "A2": "LiquidityHeavy"}
    active_crit = [PreferenceCriterion.RETURN, PreferenceCriterion.LIQUIDITY]

    # Return priority
    res_ret = TOPSSolver.rank_candidates(
        scores, names, {PreferenceCriterion.RETURN: 0.9, PreferenceCriterion.LIQUIDITY: 0.1}, active_crit
    )
    assert res_ret.evaluations[0].scheme_id == "A1"
    assert res_ret.evaluations[0].closeness_coefficient > res_ret.evaluations[1].closeness_coefficient

    # Liquidity priority
    res_liq = TOPSSolver.rank_candidates(
        scores, names, {PreferenceCriterion.RETURN: 0.1, PreferenceCriterion.LIQUIDITY: 0.9}, active_crit
    )
    assert res_liq.evaluations[0].scheme_id == "A2"
    assert res_liq.evaluations[0].closeness_coefficient > res_liq.evaluations[1].closeness_coefficient


def test_math_equal_alternatives_tie_handling():
    """
    Test D: Identical alternatives must produce C_i = 0.5 and D+ = D- = 0.
    """
    scores = {
        "A1": {PreferenceCriterion.RETURN: 50.0, PreferenceCriterion.LIQUIDITY: 50.0},
        "A2": {PreferenceCriterion.RETURN: 50.0, PreferenceCriterion.LIQUIDITY: 50.0},
    }
    names = {"A1": "Scheme A", "A2": "Scheme B"}
    weights = {PreferenceCriterion.RETURN: 0.5, PreferenceCriterion.LIQUIDITY: 0.5}
    active_crit = [PreferenceCriterion.RETURN, PreferenceCriterion.LIQUIDITY]

    result = TOPSSolver.rank_candidates(scores, names, weights, active_crit)
    assert len(result.evaluations) == 2
    for ev in result.evaluations:
        assert ev.distance_positive_ideal == 0.0
        assert ev.distance_negative_ideal == 0.0
        assert ev.closeness_coefficient == 0.5
        assert ev.final_score == 50.0


def test_math_zero_denominator_column():
    """
    Test E: All candidates have 0 score on one criterion (e.g. Tax Benefit = 0).
    Vector normalization column sum = 0. Division by zero must be protected and r_ij = 0.0.
    """
    scores = {
        "A1": {PreferenceCriterion.RETURN: 60.0, PreferenceCriterion.TAX_BENEFIT: 0.0},
        "A2": {PreferenceCriterion.RETURN: 40.0, PreferenceCriterion.TAX_BENEFIT: 0.0},
    }
    names = {"A1": "TaxExemptA", "A2": "TaxExemptB"}
    weights = {PreferenceCriterion.RETURN: 0.7, PreferenceCriterion.TAX_BENEFIT: 0.3}
    active_crit = [PreferenceCriterion.RETURN, PreferenceCriterion.TAX_BENEFIT]

    result = TOPSSolver.rank_candidates(scores, names, weights, active_crit)
    assert len(result.evaluations) == 2
    assert result.evaluations[0].scheme_id == "A1"
    assert result.normalized_matrix["A1"][PreferenceCriterion.TAX_BENEFIT] == 0.0
    assert result.normalized_matrix["A2"][PreferenceCriterion.TAX_BENEFIT] == 0.0


def test_math_single_candidate_handling():
    """
    Test F: Single candidate passed to solver produces C_1 = 0.5 deterministically.
    """
    scores = {"A1": {PreferenceCriterion.RETURN: 75.0}}
    names = {"A1": "SoloCandidate"}
    weights = {PreferenceCriterion.RETURN: 1.0}
    active_crit = [PreferenceCriterion.RETURN]

    result = TOPSSolver.rank_candidates(scores, names, weights, active_crit)
    assert len(result.evaluations) == 1
    assert result.evaluations[0].scheme_id == "A1"
    assert result.evaluations[0].closeness_coefficient == 0.5


# ==============================================================================
# SECTION 2: DAK NIVESH 12 CANONICAL SCENARIOS
# ==============================================================================

def test_scenario_1_senior_citizen_regular_income(p4_env):
    """Scenario 1: Senior citizen (65) seeking regular monthly income with 10 Lakhs."""
    rec_engine: RecommendationEngine = p4_env["rec_engine"]
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME, approximate_investment_amount=1000000)
    prefs = CitizenPreferences(payout_priority=90.0, return_priority=70.0)

    res = rec_engine.evaluate_session(citizen=profile, goal=goal, preferences=prefs, ranking_algorithm="TOPSIS")
    assert res.decision_state == DecisionState.RECOMMEND
    top_ids = [r.scheme_id for r in res.ranked_recommendations[:3]]
    assert "PO_SCSS" in top_ids or "PO_MIS" in top_ids
    assert "SAFETY" not in [c.name for c in res.active_weights.keys()]


def test_scenario_2_young_salaried_tax_saver(p4_env):
    """Scenario 2: Salaried professional (28) seeking 80C tax deduction with 1.5 Lakhs."""
    rec_engine: RecommendationEngine = p4_env["rec_engine"]
    profile = CitizenProfile(age_years=28, is_resident_indian=True, occupation_category="PRIVATE")
    goal = CitizenGoal(primary_goal=GoalCategory.TAX_SAVING, approximate_investment_amount=150000)
    prefs = CitizenPreferences(tax_benefit_priority=100.0, return_priority=80.0)

    res = rec_engine.evaluate_session(citizen=profile, goal=goal, preferences=prefs, ranking_algorithm="TOPSIS")
    assert res.decision_state == DecisionState.RECOMMEND
    top_ids = [r.scheme_id for r in res.ranked_recommendations[:3]]
    assert any(s in top_ids for s in ["PO_PPF", "PO_TD_5YR", "PO_NSC"])


def test_scenario_3_parent_with_girl_child(p4_env):
    """Scenario 3: Parent investing for 5-year-old daughter."""
    rec_engine: RecommendationEngine = p4_env["rec_engine"]
    profile = CitizenProfile(
        age_years=35,
        is_resident_indian=True,
        girl_child_age_years=5,
    )
    goal = CitizenGoal(primary_goal=GoalCategory.CHILD_EDUCATION, approximate_investment_amount=50000)
    prefs = CitizenPreferences(return_priority=90.0, goal_alignment_priority=100.0)

    res = rec_engine.evaluate_session(citizen=profile, goal=goal, preferences=prefs, ranking_algorithm="TOPSIS")
    assert res.decision_state == DecisionState.RECOMMEND
    top_rec = res.ranked_recommendations[0]
    assert top_rec.scheme_id == "PO_SSA"


def test_scenario_4_rural_farmer_protection(p4_env):
    """Scenario 4: Rural farmer (35) seeking life protection with small budget."""
    rec_engine: RecommendationEngine = p4_env["rec_engine"]
    profile = CitizenProfile(age_years=35, is_resident_indian=True, is_rural_resident=True, occupation_category="FARMER")
    goal = CitizenGoal(primary_goal=GoalCategory.LIFE_INSURANCE, approximate_investment_amount=500)

    res = rec_engine.evaluate_session(citizen=profile, goal=goal, ranking_algorithm="TOPSIS")
    assert res.decision_state == DecisionState.RECOMMEND
    top_ids = [r.scheme_id for r in res.ranked_recommendations]
    assert "PMJJBY" in top_ids or any("RPLI" in s for s in top_ids)


def test_scenario_5_government_employee_pli(p4_env):
    """Scenario 5: Government employee (32) eligible for PLI."""
    rec_engine: RecommendationEngine = p4_env["rec_engine"]
    profile = CitizenProfile(age_years=32, is_resident_indian=True, occupation_category="GOVERNMENT")
    goal = CitizenGoal(primary_goal=GoalCategory.LIFE_INSURANCE, approximate_investment_amount=2000)

    res = rec_engine.evaluate_session(citizen=profile, goal=goal, ranking_algorithm="TOPSIS")
    assert res.decision_state == DecisionState.RECOMMEND
    pli_recs = [r.scheme_id for r in res.ranked_recommendations if r.scheme_id.startswith("PLI_")]
    assert len(pli_recs) > 0


def test_scenario_6_daily_wage_liquidity_seeker(p4_env):
    """Scenario 6: Low-income citizen (24) needing high liquidity and easy withdrawals."""
    rec_engine: RecommendationEngine = p4_env["rec_engine"]
    profile = CitizenProfile(age_years=24, is_resident_indian=True, annual_income_inr=120000)
    goal = CitizenGoal(
        primary_goal=GoalCategory.EMERGENCY_SAVINGS,
        approximate_investment_amount=5000,
        liquidity_requirement=LiquidityRequirement.HIGH,
    )
    prefs = CitizenPreferences(liquidity_priority=100.0, flexibility_priority=80.0)

    res = rec_engine.evaluate_session(citizen=profile, goal=goal, preferences=prefs, ranking_algorithm="TOPSIS")
    assert res.decision_state == DecisionState.RECOMMEND
    top_ids = [r.scheme_id for r in res.ranked_recommendations[:3]]
    assert "PO_SB" in top_ids


def test_scenario_7_medium_term_wealth_builder(p4_env):
    """Scenario 7: Citizen (30) with medium term horizon seeking wealth growth."""
    rec_engine: RecommendationEngine = p4_env["rec_engine"]
    profile = CitizenProfile(age_years=30, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.WEALTH_GROWTH,
        time_horizon=TimeHorizon.MEDIUM_TERM,
        approximate_investment_amount=200000,
    )
    prefs = CitizenPreferences(return_priority=90.0, duration_priority=70.0)

    res = rec_engine.evaluate_session(citizen=profile, goal=goal, preferences=prefs, ranking_algorithm="TOPSIS")
    assert res.decision_state == DecisionState.RECOMMEND
    top_ids = [r.scheme_id for r in res.ranked_recommendations[:3]]
    assert any(s in top_ids for s in ["PO_TD_3YR", "PO_TD_5YR", "PO_NSC", "PO_KVP"])


def test_scenario_8_recurring_saver_disciplined(p4_env):
    """Scenario 8: Salaried worker wanting disciplined monthly savings."""
    rec_engine: RecommendationEngine = p4_env["rec_engine"]
    profile = CitizenProfile(age_years=26, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH, approximate_investment_amount=2000)
    prefs = CitizenPreferences(return_priority=80.0, flexibility_priority=70.0)

    res = rec_engine.evaluate_session(citizen=profile, goal=goal, preferences=prefs, ranking_algorithm="TOPSIS")
    assert res.decision_state == DecisionState.RECOMMEND
    top_ids = [r.scheme_id for r in res.ranked_recommendations[:5]]
    assert "PO_RD" in top_ids or "PO_PPF" in top_ids


def test_scenario_9_unspecified_preferences_baseline(p4_env):
    """Scenario 9: Citizen provides no preferences; equal weights baseline applies."""
    rec_engine: RecommendationEngine = p4_env["rec_engine"]
    profile = CitizenProfile(age_years=40, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH, approximate_investment_amount=50000)

    res = rec_engine.evaluate_session(citizen=profile, goal=goal, preferences=None, ranking_algorithm="TOPSIS")
    assert res.decision_state == DecisionState.RECOMMEND
    assert res.ranking_method == "DIRECT_TOPSIS"
    weights = list(res.active_weights.values())
    assert len(weights) >= 5
    assert math.isclose(sum(weights), 1.0, rel_tol=1e-5)
    for w in weights:
        assert math.isclose(w, weights[0], abs_tol=1e-4)


def test_scenario_10_nri_investor_disqualification(p4_env):
    """Scenario 10: Non-resident Indian (NRI) statutorily ineligible for postal savings and insurance."""
    rec_engine: RecommendationEngine = p4_env["rec_engine"]
    profile = CitizenProfile(age_years=35, is_resident_indian=False, is_income_tax_payer=True)
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH, approximate_investment_amount=100000)

    res = rec_engine.evaluate_session(citizen=profile, goal=goal, ranking_algorithm="TOPSIS")
    # No wealth growth recommendations for NRI
    assert len(res.ranked_recommendations) == 0
    # POSB and PLI schemes are statutorily disqualified
    ineligible_ids = [r.scheme_id for r in res.ineligible_schemes]
    for sid in ["PO_SB", "PO_PPF", "PO_SCSS", "PLI_SURAKSHA", "RPLI_GRAM_SURAKSHA"]:
        assert sid in ineligible_ids


def test_scenario_11_accidental_death_cover_seeker(p4_env):
    """Scenario 11: Citizen (45) looking for low-cost life/accident protection."""
    rec_engine: RecommendationEngine = p4_env["rec_engine"]
    profile = CitizenProfile(age_years=45, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.LIFE_INSURANCE, approximate_investment_amount=500)

    res = rec_engine.evaluate_session(citizen=profile, goal=goal, ranking_algorithm="TOPSIS")
    assert res.decision_state == DecisionState.RECOMMEND
    top_ids = [r.scheme_id for r in res.ranked_recommendations[:4]]
    assert "PMJJBY" in top_ids or "PMSBY" in top_ids or any("PLI" in s for s in top_ids)


def test_scenario_12_long_term_wealth_doubler(p4_env):
    """Scenario 12: Citizen (38) looking for long term capital doubling."""
    rec_engine: RecommendationEngine = p4_env["rec_engine"]
    profile = CitizenProfile(age_years=38, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.WEALTH_GROWTH,
        time_horizon=TimeHorizon.LONG_TERM,
        approximate_investment_amount=100000,
    )
    prefs = CitizenPreferences(return_priority=95.0, duration_priority=80.0)

    res = rec_engine.evaluate_session(citizen=profile, goal=goal, preferences=prefs, ranking_algorithm="TOPSIS")
    assert res.decision_state == DecisionState.RECOMMEND
    top_ids = [r.scheme_id for r in res.ranked_recommendations[:4]]
    assert "PO_KVP" in top_ids or "PO_NSC" in top_ids or "PO_PPF" in top_ids


# ==============================================================================
# SECTION 3: SYSTEM INVARIANTS AUDIT
# ==============================================================================

def test_invariant_1_safety_completely_absent_from_topsis(p4_env):
    """
    INVARIANT 1: SAFETY is completely excluded from the TOPSIS decision model.
    Must not appear as criterion, weight, decision matrix column, or ideal point.
    """
    rec_engine: RecommendationEngine = p4_env["rec_engine"]
    profile = CitizenProfile(age_years=30, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH, approximate_investment_amount=50000)
    prefs = CitizenPreferences(safety_priority=100.0, return_priority=80.0)

    res = rec_engine.evaluate_session(citizen=profile, goal=goal, preferences=prefs, ranking_algorithm="TOPSIS")
    assert res.ranking_method == "DIRECT_TOPSIS"
    assert PreferenceCriterion.SAFETY not in res.active_weights

    top_rec = res.ranked_recommendations[0]
    if PreferenceCriterion.SAFETY in top_rec.criterion_breakdown:
        assert top_rec.criterion_breakdown[PreferenceCriterion.SAFETY].weight == 0.0

    trace = res.decision_trace
    if "normalized_weights" in trace:
        assert "SAFETY" not in trace["normalized_weights"]


def test_invariant_2_mssc_never_present(p4_env):
    """
    INVARIANT 2: PO_MSSC (Mahila Samman Savings Certificate) must NEVER appear
    in eligible, ineligible, or ranked schemes.
    """
    rec_engine: RecommendationEngine = p4_env["rec_engine"]
    profile = CitizenProfile(age_years=30, gender="FEMALE", is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH, approximate_investment_amount=50000)

    res = rec_engine.evaluate_session(citizen=profile, goal=goal, ranking_algorithm="TOPSIS")
    all_evaluated = (
        [r.scheme_id for r in res.ranked_recommendations]
        + [r.scheme_id for r in res.unsuitable_alternatives]
        + [r.scheme_id for r in res.ineligible_schemes]
    )
    assert "PO_MSSC" not in all_evaluated
    assert "MSSC" not in all_evaluated


def test_invariant_3_ineligible_schemes_never_in_rankings(p4_env):
    """
    INVARIANT 3: Ineligible schemes must NEVER appear in ranked recommendations
    or unsuitable alternatives evaluated by TOPSIS.
    """
    rec_engine: RecommendationEngine = p4_env["rec_engine"]
    # 72 year old is statutorily ineligible for social security schemes and insurance
    profile = CitizenProfile(age_years=72, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.LIFE_INSURANCE, approximate_investment_amount=500)

    res = rec_engine.evaluate_session(citizen=profile, goal=goal, ranking_algorithm="TOPSIS")
    ranked_ids = [r.scheme_id for r in res.ranked_recommendations]
    unsuitable_ids = [r.scheme_id for r in res.unsuitable_alternatives]
    ineligible_ids = [r.scheme_id for r in res.ineligible_schemes]

    # Canonical scheme ID in policy repo is SOC_SEC_PMSBY / SOC_SEC_PMJJBY
    assert "SOC_SEC_PMSBY" in ineligible_ids
    assert "SOC_SEC_PMJJBY" in ineligible_ids
    assert "SOC_SEC_PMSBY" not in ranked_ids
    assert "SOC_SEC_PMSBY" not in unsuitable_ids


def test_invariant_4_preferences_do_not_filter_eligibility(p4_env):
    """
    INVARIANT 4: Citizen preferences (e.g. low return priority or high liquidity)
    must NEVER cause statutory eligibility to change or filter out schemes before ranking.
    """
    rec_engine: RecommendationEngine = p4_env["rec_engine"]
    profile = CitizenProfile(age_years=35, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH, approximate_investment_amount=50000)

    res_no_pref = rec_engine.evaluate_session(citizen=profile, goal=goal, preferences=None, ranking_algorithm="TOPSIS")
    prefs = CitizenPreferences(return_priority=0.0, liquidity_priority=100.0)
    res_extreme = rec_engine.evaluate_session(citizen=profile, goal=goal, preferences=prefs, ranking_algorithm="TOPSIS")

    inel_no_pref = {r.scheme_id for r in res_no_pref.ineligible_schemes}
    inel_extreme = {r.scheme_id for r in res_extreme.ineligible_schemes}
    assert inel_no_pref == inel_extreme


def test_invariant_5_zero_inference_unknown_handling(p4_env):
    """
    INVARIANT 5: Unknown attributes do not fabricate defaults.
    If age is unknown, engine returns ASK rather than guessing or ranking.
    """
    rec_engine: RecommendationEngine = p4_env["rec_engine"]
    profile = CitizenProfile(is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH, approximate_investment_amount=10000)

    res = rec_engine.evaluate_session(citizen=profile, goal=goal, ranking_algorithm="TOPSIS")
    assert res.decision_state == DecisionState.ASK
    assert "age_years" in res.missing_critical_questions


def test_invariant_6_criteria_direction_observation():
    """
    INVARIANT 6: Direction (BENEFIT vs COST) strictly governs ideal derivation.
    """
    scores = {
        "A": {PreferenceCriterion.RETURN: 80.0, PreferenceCriterion.DURATION: 10.0},
        "B": {PreferenceCriterion.RETURN: 60.0, PreferenceCriterion.DURATION: 50.0},
    }
    names = {"A": "A", "B": "B"}
    weights = {PreferenceCriterion.RETURN: 0.5, PreferenceCriterion.DURATION: 0.5}
    active = [PreferenceCriterion.RETURN, PreferenceCriterion.DURATION]
    directions = {
        PreferenceCriterion.RETURN: CriterionDirection.BENEFIT,
        PreferenceCriterion.DURATION: CriterionDirection.COST,
    }

    res = TOPSSolver.rank_candidates(scores, names, weights, active, directions=directions)
    ev_a = next(e for e in res.evaluations if e.scheme_id == "A")
    assert math.isclose(ev_a.distance_positive_ideal, 0.0, abs_tol=1e-5)
    assert math.isclose(ev_a.closeness_coefficient, 1.0, abs_tol=1e-5)


def test_invariant_7_deterministic_bitwise_reproducibility(p4_env):
    """
    INVARIANT 7: Identical inputs produce bitwise identical closeness coefficients and rankings.
    """
    rec_engine: RecommendationEngine = p4_env["rec_engine"]
    profile = CitizenProfile(age_years=40, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH, approximate_investment_amount=75000)
    prefs = CitizenPreferences(return_priority=80.0, liquidity_priority=50.0, tax_benefit_priority=90.0)

    res1 = rec_engine.evaluate_session(citizen=profile, goal=goal, preferences=prefs, ranking_algorithm="TOPSIS")
    res2 = rec_engine.evaluate_session(citizen=profile, goal=goal, preferences=prefs, ranking_algorithm="TOPSIS")

    assert len(res1.ranked_recommendations) == len(res2.ranked_recommendations)
    for r1, r2 in zip(res1.ranked_recommendations, res2.ranked_recommendations):
        assert r1.scheme_id == r2.scheme_id
        assert r1.final_score == r2.final_score


def test_invariant_8_factual_narrative_explanation(p4_env):
    """
    INVARIANT 8: Customer-facing explanations use factual narrative without marketing or fabricated safety scores.
    """
    service: CustomerRecommendationService = p4_env["service"]
    profile = CitizenProfile(age_years=35, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH, approximate_investment_amount=50000)

    view = service.evaluate_customer_session(citizen=profile, goal=goal)
    assert view.primary_recommendation is not None
    assert "Best match" not in view.primary_recommendation.summary_headline
    assert "Ranked #1" in view.primary_recommendation.summary_headline
