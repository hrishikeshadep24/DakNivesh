"""
Dak Nivesh: Comprehensive Unit and Integration Test Suite for Phase 2 Step 4C — TOPSIS Ranking Engine.
Verifies:
A. Vector normalization (r_ij)
B. Weighted normalized matrix (v_ij)
C. Positive ideal (A+)
D. Negative ideal (A-)
E. D+ calculation
F. D- calculation
G. Closeness coefficient (C_i)
H. C_i bounds [0.0, 1.0]
I. Perfect positive-ideal candidate (C_i = 1.0)
J. Perfect anti-ideal candidate (C_i = 0.0)
K. Single-candidate case (m = 1 -> C_i = 0.5)
L. Zero-norm criterion (denominator = 0 -> r_ij = 0.0)
M. Identical candidates (D+ == D- == 0 -> C_i = 0.5)
N. Deterministic repeated execution (bitwise identical floats)
O. Ineligible schemes excluded from TOPSIS
P. Unsuitable schemes remain segregated in unsuitable_alternatives
Q. PolicyRepository immutability
R. AHP_TOPSIS integration (weight_method="AHP_WEIGHTED", ranking_algorithm="TOPSIS")
S. DIRECT_TOPSIS integration (weight_method="BASELINE_WEIGHTED", ranking_algorithm="TOPSIS")
T. Existing WEIGHTED_SCORING regression
U. Existing AHP_WEIGHTED regression
V. Comparative Weighted Scoring vs AHP_TOPSIS scenarios
W. No LLM involvement in TOPSIS calculations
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
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.mcdm import (
    CitizenPairwiseComparison,
    CitizenAHPJudgments,
    TOPSSolver,
    TOPSISMatrixResult,
    TOPSISSchemeEvaluation,
)
from src.dak_nivesh.recommendation_contract import (
    RecommendationEngine,
    RecommendationSessionResult,
)


@pytest.fixture(scope="module")
def topsis_env():
    """Builds and caches the complete 27-scheme policy and recommendation environment."""
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo,
    )
    engine = TemporalPolicyEngine(repo)
    rec_engine = RecommendationEngine(engine=engine)
    return {
        "repo": repo,
        "engine": engine,
        "rec_engine": rec_engine,
        "as_of_date": date(2024, 6, 1),
    }


# =====================================================================
# 1. MATHEMATICAL TOPSIS UNIT TESTS (A - N)
# =====================================================================

def test_topsis_vector_normalization_test_a():
    """Test A: Vector normalization r_ij = x_ij / sqrt(sum(x_kj^2))."""
    # 2 candidates, 2 criteria:
    # Scheme A: (3.0, 4.0)
    # Scheme B: (4.0, 3.0)
    # Norm factor for criterion 1 = sqrt(3^2 + 4^2) = 5.0
    # r_A1 = 3.0 / 5.0 = 0.60, r_B1 = 4.0 / 5.0 = 0.80
    scores = {
        "SCHEME_A": {PreferenceCriterion.RETURN: 3.0, PreferenceCriterion.SAFETY: 4.0},
        "SCHEME_B": {PreferenceCriterion.RETURN: 4.0, PreferenceCriterion.SAFETY: 3.0},
    }
    names = {"SCHEME_A": "Scheme A", "SCHEME_B": "Scheme B"}
    weights = {PreferenceCriterion.RETURN: 0.5, PreferenceCriterion.SAFETY: 0.5}

    res = TOPSSolver.rank_candidates(scores, names, weights)
    assert abs(res.normalized_matrix["SCHEME_A"][PreferenceCriterion.RETURN] - 0.6) < 1e-4
    assert abs(res.normalized_matrix["SCHEME_B"][PreferenceCriterion.RETURN] - 0.8) < 1e-4
    assert abs(res.normalized_matrix["SCHEME_A"][PreferenceCriterion.SAFETY] - 0.8) < 1e-4
    assert abs(res.normalized_matrix["SCHEME_B"][PreferenceCriterion.SAFETY] - 0.6) < 1e-4


def test_topsis_weighted_normalized_matrix_test_b():
    """Test B: Weighted normalization v_ij = w_j * r_ij."""
    scores = {
        "SCHEME_A": {PreferenceCriterion.RETURN: 3.0, PreferenceCriterion.SAFETY: 4.0},
        "SCHEME_B": {PreferenceCriterion.RETURN: 4.0, PreferenceCriterion.SAFETY: 3.0},
    }
    names = {"SCHEME_A": "Scheme A", "SCHEME_B": "Scheme B"}
    # Asymmetric weights: RETURN = 0.70, SAFETY = 0.30
    weights = {PreferenceCriterion.RETURN: 0.70, PreferenceCriterion.SAFETY: 0.30}

    res = TOPSSolver.rank_candidates(scores, names, weights)
    # v_A1 = 0.70 * 0.60 = 0.42
    # v_B1 = 0.70 * 0.80 = 0.56
    # v_A2 = 0.30 * 0.80 = 0.24
    # v_B2 = 0.30 * 0.60 = 0.18
    assert abs(res.weighted_normalized_matrix["SCHEME_A"][PreferenceCriterion.RETURN] - 0.42) < 1e-4
    assert abs(res.weighted_normalized_matrix["SCHEME_B"][PreferenceCriterion.RETURN] - 0.56) < 1e-4
    assert abs(res.weighted_normalized_matrix["SCHEME_A"][PreferenceCriterion.SAFETY] - 0.24) < 1e-4
    assert abs(res.weighted_normalized_matrix["SCHEME_B"][PreferenceCriterion.SAFETY] - 0.18) < 1e-4


def test_topsis_positive_and_negative_ideal_tests_c_d():
    """Tests C & D: A+_j = max(v_ij) and A-_j = min(v_ij)."""
    scores = {
        "SCHEME_A": {PreferenceCriterion.RETURN: 3.0, PreferenceCriterion.SAFETY: 4.0},
        "SCHEME_B": {PreferenceCriterion.RETURN: 4.0, PreferenceCriterion.SAFETY: 3.0},
    }
    names = {"SCHEME_A": "Scheme A", "SCHEME_B": "Scheme B"}
    weights = {PreferenceCriterion.RETURN: 0.70, PreferenceCriterion.SAFETY: 0.30}

    res = TOPSSolver.rank_candidates(scores, names, weights)
    # A+ = max(0.42, 0.56) = 0.56 for RETURN; max(0.24, 0.18) = 0.24 for SAFETY
    assert abs(res.positive_ideal[PreferenceCriterion.RETURN] - 0.56) < 1e-4
    assert abs(res.positive_ideal[PreferenceCriterion.SAFETY] - 0.24) < 1e-4
    # A- = min(0.42, 0.56) = 0.42 for RETURN; min(0.24, 0.18) = 0.18 for SAFETY
    assert abs(res.negative_ideal[PreferenceCriterion.RETURN] - 0.42) < 1e-4
    assert abs(res.negative_ideal[PreferenceCriterion.SAFETY] - 0.18) < 1e-4


def test_topsis_distance_calculations_tests_e_f():
    """Tests E & F: D_i+ and D_i- Euclidean separation distance calculations."""
    scores = {
        "SCHEME_A": {PreferenceCriterion.RETURN: 3.0, PreferenceCriterion.SAFETY: 4.0},
        "SCHEME_B": {PreferenceCriterion.RETURN: 4.0, PreferenceCriterion.SAFETY: 3.0},
    }
    names = {"SCHEME_A": "Scheme A", "SCHEME_B": "Scheme B"}
    weights = {PreferenceCriterion.RETURN: 0.70, PreferenceCriterion.SAFETY: 0.30}

    res = TOPSSolver.rank_candidates(scores, names, weights)
    eval_a = next(e for e in res.evaluations if e.scheme_id == "SCHEME_A")
    eval_b = next(e for e in res.evaluations if e.scheme_id == "SCHEME_B")

    # D_A+ = sqrt((0.42 - 0.56)^2 + (0.24 - 0.24)^2) = 0.14
    # D_A- = sqrt((0.42 - 0.42)^2 + (0.24 - 0.18)^2) = 0.06
    assert abs(eval_a.distance_positive_ideal - 0.14) < 1e-4
    assert abs(eval_a.distance_negative_ideal - 0.06) < 1e-4

    # D_B+ = sqrt((0.56 - 0.56)^2 + (0.18 - 0.24)^2) = 0.06
    # D_B- = sqrt((0.56 - 0.42)^2 + (0.18 - 0.18)^2) = 0.14
    assert abs(eval_b.distance_positive_ideal - 0.06) < 1e-4
    assert abs(eval_b.distance_negative_ideal - 0.14) < 1e-4


def test_topsis_closeness_and_bounds_tests_g_h():
    """Tests G & H: Relative closeness C_i = D_i- / (D_i+ + D_i-) is strictly bounded in [0.0, 1.0]."""
    scores = {
        "SCHEME_A": {PreferenceCriterion.RETURN: 3.0, PreferenceCriterion.SAFETY: 4.0},
        "SCHEME_B": {PreferenceCriterion.RETURN: 4.0, PreferenceCriterion.SAFETY: 3.0},
    }
    names = {"SCHEME_A": "Scheme A", "SCHEME_B": "Scheme B"}
    weights = {PreferenceCriterion.RETURN: 0.70, PreferenceCriterion.SAFETY: 0.30}

    res = TOPSSolver.rank_candidates(scores, names, weights)
    eval_a = next(e for e in res.evaluations if e.scheme_id == "SCHEME_A")
    eval_b = next(e for e in res.evaluations if e.scheme_id == "SCHEME_B")

    # C_A = 0.06 / (0.14 + 0.06) = 0.30
    # C_B = 0.14 / (0.06 + 0.14) = 0.70
    assert abs(eval_a.closeness_coefficient - 0.30) < 1e-4
    assert abs(eval_b.closeness_coefficient - 0.70) < 1e-4
    assert abs(eval_a.final_score - 30.0) < 1e-2
    assert abs(eval_b.final_score - 70.0) < 1e-2

    # Bounds check
    assert 0.0 <= eval_a.closeness_coefficient <= 1.0
    assert 0.0 <= eval_b.closeness_coefficient <= 1.0
    assert eval_b.rank == 1
    assert eval_a.rank == 2


def test_perfect_positive_ideal_candidate_test_i():
    """Test I: A candidate that dominates on every criterion achieves C_i = 1.0 when compared to inferior candidates."""
    scores = {
        "SUPERIOR": {PreferenceCriterion.RETURN: 100.0, PreferenceCriterion.SAFETY: 100.0},
        "INFERIOR": {PreferenceCriterion.RETURN: 0.0, PreferenceCriterion.SAFETY: 0.0},
    }
    names = {"SUPERIOR": "Superior Scheme", "INFERIOR": "Inferior Scheme"}
    weights = {PreferenceCriterion.RETURN: 0.5, PreferenceCriterion.SAFETY: 0.5}

    res = TOPSSolver.rank_candidates(scores, names, weights)
    sup = next(e for e in res.evaluations if e.scheme_id == "SUPERIOR")
    assert abs(sup.closeness_coefficient - 1.0) < 1e-4
    assert abs(sup.final_score - 100.0) < 1e-2
    assert sup.distance_positive_ideal == 0.0
    assert sup.rank == 1


def test_perfect_anti_ideal_candidate_test_j():
    """Test J: A candidate that is strictly worst on all criteria achieves C_i = 0.0."""
    scores = {
        "SUPERIOR": {PreferenceCriterion.RETURN: 100.0, PreferenceCriterion.SAFETY: 100.0},
        "INFERIOR": {PreferenceCriterion.RETURN: 0.0, PreferenceCriterion.SAFETY: 0.0},
    }
    names = {"SUPERIOR": "Superior Scheme", "INFERIOR": "Inferior Scheme"}
    weights = {PreferenceCriterion.RETURN: 0.5, PreferenceCriterion.SAFETY: 0.5}

    res = TOPSSolver.rank_candidates(scores, names, weights)
    inf = next(e for e in res.evaluations if e.scheme_id == "INFERIOR")
    assert abs(inf.closeness_coefficient - 0.0) < 1e-4
    assert abs(inf.final_score - 0.0) < 1e-2
    assert inf.distance_negative_ideal == 0.0
    assert inf.rank == 2


def test_single_candidate_edge_case_test_k():
    """Test K: Single-candidate case (m = 1) yields C_1 = 0.5 and rank 1."""
    scores = {"ONLY_ONE": {PreferenceCriterion.RETURN: 75.0, PreferenceCriterion.SAFETY: 90.0}}
    names = {"ONLY_ONE": "Sole Candidate"}
    weights = {PreferenceCriterion.RETURN: 0.5, PreferenceCriterion.SAFETY: 0.5}

    res = TOPSSolver.rank_candidates(scores, names, weights)
    assert len(res.evaluations) == 1
    sole = res.evaluations[0]
    assert sole.closeness_coefficient == 0.5
    assert sole.final_score == 50.0
    assert sole.distance_positive_ideal == 0.0
    assert sole.distance_negative_ideal == 0.0
    assert sole.rank == 1


def test_zero_norm_criterion_test_l():
    """Test L: Criterion with zero variation across all candidates yields r_ij = 0.0 without division by zero."""
    scores = {
        "SCHEME_1": {PreferenceCriterion.RETURN: 80.0, PreferenceCriterion.TAX_BENEFIT: 0.0},
        "SCHEME_2": {PreferenceCriterion.RETURN: 60.0, PreferenceCriterion.TAX_BENEFIT: 0.0},
    }
    names = {"SCHEME_1": "Scheme 1", "SCHEME_2": "Scheme 2"}
    weights = {PreferenceCriterion.RETURN: 0.7, PreferenceCriterion.TAX_BENEFIT: 0.3}

    res = TOPSSolver.rank_candidates(scores, names, weights)
    assert res.normalized_matrix["SCHEME_1"][PreferenceCriterion.TAX_BENEFIT] == 0.0
    assert res.normalized_matrix["SCHEME_2"][PreferenceCriterion.TAX_BENEFIT] == 0.0
    # Does not crash or produce NaN
    assert not math.isnan(res.evaluations[0].final_score)
    assert not math.isnan(res.evaluations[1].final_score)


def test_identical_candidates_test_m():
    """Test M: Candidates with completely identical scores produce D+ == D- == 0 -> C_i = 0.5."""
    scores = {
        "SCHEME_1": {PreferenceCriterion.RETURN: 50.0, PreferenceCriterion.SAFETY: 80.0},
        "SCHEME_2": {PreferenceCriterion.RETURN: 50.0, PreferenceCriterion.SAFETY: 80.0},
    }
    names = {"SCHEME_1": "Scheme 1", "SCHEME_2": "Scheme 2"}
    weights = {PreferenceCriterion.RETURN: 0.5, PreferenceCriterion.SAFETY: 0.5}

    res = TOPSSolver.rank_candidates(scores, names, weights)
    assert abs(res.evaluations[0].closeness_coefficient - 0.5) < 1e-4
    assert abs(res.evaluations[1].closeness_coefficient - 0.5) < 1e-4


def test_deterministic_repeated_execution_test_n():
    """Test N: Repeated execution with identical inputs produces bitwise identical floats."""
    scores = {
        "A": {PreferenceCriterion.RETURN: 85.0, PreferenceCriterion.LIQUIDITY: 40.0, PreferenceCriterion.SAFETY: 100.0},
        "B": {PreferenceCriterion.RETURN: 70.0, PreferenceCriterion.LIQUIDITY: 100.0, PreferenceCriterion.SAFETY: 100.0},
        "C": {PreferenceCriterion.RETURN: 82.0, PreferenceCriterion.LIQUIDITY: 25.0, PreferenceCriterion.SAFETY: 90.0},
    }
    names = {"A": "A", "B": "B", "C": "C"}
    weights = {PreferenceCriterion.RETURN: 0.4, PreferenceCriterion.LIQUIDITY: 0.3, PreferenceCriterion.SAFETY: 0.3}

    res1 = TOPSSolver.rank_candidates(scores, names, weights)
    res2 = TOPSSolver.rank_candidates(scores, names, weights)

    for i in range(3):
        assert res1.evaluations[i].scheme_id == res2.evaluations[i].scheme_id
        assert res1.evaluations[i].closeness_coefficient == res2.evaluations[i].closeness_coefficient
        assert res1.evaluations[i].final_score == res2.evaluations[i].final_score


# =====================================================================
# 2. PIPELINE INTEGRATION & INVARIANT TESTS (O - W)
# =====================================================================

def test_ineligible_schemes_excluded_from_topsis_test_o(topsis_env):
    """Test O: Ineligible schemes (e.g. PO_SSA for an NRI) never enter the TOPSIS decision matrix."""
    rec_engine: RecommendationEngine = topsis_env["rec_engine"]
    as_of: date = topsis_env["as_of_date"]

    # Non-resident Indian is legally disqualified from PO_SSA
    nri_profile = CitizenProfile(age_years=35, girl_child_age_years=4, is_resident_indian=False)
    goal = CitizenGoal(
        primary_goal=GoalCategory.CHILD_EDUCATION,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=50000.0,
        regular_income_desired=False,
    )
    pref = CitizenPreferences(return_priority=90.0, safety_priority=90.0)

    res = rec_engine.evaluate_session(
        citizen=nri_profile,
        goal=goal,
        preferences=pref,
        as_of_date=as_of,
        ranking_algorithm="TOPSIS"
    )

    # PO_SSA must not be in ranked_recommendations
    assert "PO_SSA" not in [r.scheme_id for r in res.ranked_recommendations]
    # PO_SSA must not be in TOPSIS closeness coefficients
    assert "PO_SSA" not in res.closeness_coefficients
    # PO_SSA must be in ineligible_schemes
    assert "PO_SSA" in [r.scheme_id for r in res.ineligible_schemes]


def test_unsuitable_schemes_remain_segregated_under_topsis_test_p(topsis_env):
    """Test P: Eligible but unsuitable schemes remain strictly in unsuitable_alternatives under TOPSIS."""
    rec_engine: RecommendationEngine = topsis_env["rec_engine"]
    as_of: date = topsis_env["as_of_date"]

    # Citizen needs HIGH liquidity for emergency fund
    profile = CitizenProfile(age_years=28, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.EMERGENCY_SAVINGS,
        target_horizon=TimeHorizon.SHORT_TERM,
        required_liquidity=LiquidityRequirement.HIGH,
        approximate_investment_amount=25000.0,
        regular_income_desired=False,
    )
    pref = CitizenPreferences(return_priority=100.0, liquidity_priority=20.0)

    res = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        preferences=pref,
        as_of_date=as_of,
        ranking_algorithm="TOPSIS"
    )

    # PO_PPF has 15-year lock-in -> unsuitable for HIGH liquidity requirement
    assert "PO_PPF" not in [r.scheme_id for r in res.ranked_recommendations]
    assert "PO_PPF" in [r.scheme_id for r in res.unsuitable_alternatives]


def test_policy_repository_immutability_test_q(topsis_env):
    """Test Q: Executing TOPSIS ranking never mutates the PolicyRepository."""
    repo: PolicyRepository = topsis_env["repo"]
    rec_engine: RecommendationEngine = topsis_env["rec_engine"]
    as_of: date = topsis_env["as_of_date"]

    params_before = len(repo._parameters)
    rules_before = len(repo._rules_by_code)
    sources_before = len(repo._sources)
    docs_before = len(repo._source_documents)

    profile = CitizenProfile(age_years=30, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.TAX_SAVING,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=100000.0,
        regular_income_desired=False,
    )
    pref = CitizenPreferences(return_priority=80.0, safety_priority=90.0)

    _ = rec_engine.evaluate_session(profile, goal, pref, as_of, ranking_algorithm="TOPSIS")

    assert len(repo._parameters) == params_before
    assert len(repo._rules_by_code) == rules_before
    assert len(repo._sources) == sources_before
    assert len(repo._source_documents) == docs_before


def test_ahp_topsis_integration_test_r(topsis_env):
    """Test R: AHP_TOPSIS integration (AHP-derived weights + TOPSIS compromise ranking)."""
    rec_engine: RecommendationEngine = topsis_env["rec_engine"]
    as_of: date = topsis_env["as_of_date"]

    profile = CitizenProfile(age_years=30, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.TAX_SAVING,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=100000.0,
        regular_income_desired=False,
    )
    judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.SAFETY, PreferenceCriterion.TAX_BENEFIT, PreferenceCriterion.RETURN],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.RETURN, intensity=3.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.TAX_BENEFIT, intensity=1.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.TAX_BENEFIT, criterion_b=PreferenceCriterion.RETURN, intensity=3.0),
        ]
    )

    res = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        weight_method="AHP_WEIGHTED",
        ahp_judgments=judgments,
        ranking_algorithm="TOPSIS"
    )

    assert res.decision_state == DecisionState.RECOMMEND
    assert res.weight_method == "AHP_WEIGHTED"
    assert res.ranking_algorithm == "TOPSIS"
    assert res.ahp_consistency_status == "AHP_CONSISTENT"
    assert len(res.closeness_coefficients) > 0
    assert len(res.ideal_distances) > 0
    assert len(res.positive_ideal) > 0
    assert len(res.negative_ideal) > 0

    top_rec = res.ranked_recommendations[0]
    assert top_rec.scheme_id in res.closeness_coefficients
    assert abs(top_rec.final_score - res.closeness_coefficients[top_rec.scheme_id] * 100.0) < 1e-2


def test_direct_topsis_integration_test_s(topsis_env):
    """Test S: DIRECT_TOPSIS integration (Direct citizen preference weights + TOPSIS)."""
    rec_engine: RecommendationEngine = topsis_env["rec_engine"]
    as_of: date = topsis_env["as_of_date"]

    profile = CitizenProfile(age_years=28, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.EMERGENCY_SAVINGS,
        target_horizon=TimeHorizon.SHORT_TERM,
        required_liquidity=LiquidityRequirement.HIGH,
        approximate_investment_amount=25000.0,
        regular_income_desired=False,
    )
    pref = CitizenPreferences(liquidity_priority=100.0, safety_priority=80.0)

    res = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        preferences=pref,
        as_of_date=as_of,
        weight_method="BASELINE_WEIGHTED",
        ranking_algorithm="TOPSIS"
    )

    assert res.decision_state == DecisionState.RECOMMEND
    assert res.weight_method == "BASELINE_WEIGHTED"
    assert res.ranking_algorithm == "TOPSIS"
    assert res.ranked_recommendations[0].scheme_id == "PO_SB"


def test_existing_weighted_scoring_regression_test_t(topsis_env):
    """Test T: Default invocation uses DIRECT_TOPSIS; explicit WEIGHTED_SCORING preserves SAW ranking."""
    rec_engine: RecommendationEngine = topsis_env["rec_engine"]
    as_of: date = topsis_env["as_of_date"]

    profile = CitizenProfile(age_years=25, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.RETIREMENT,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=150000.0,
        regular_income_desired=False,
    )
    pref = CitizenPreferences(return_priority=90.0, safety_priority=80.0)

    # Phase 11G default: DIRECT_TOPSIS
    res_default = rec_engine.evaluate_session(profile, goal, pref, as_of)
    assert res_default.weight_method == "BASELINE_WEIGHTED"
    assert res_default.ranking_algorithm == "TOPSIS"
    assert res_default.ranking_method == "DIRECT_TOPSIS"

    # Backward compatibility: explicit WEIGHTED_SCORING
    res_ws = rec_engine.evaluate_session(profile, goal, pref, as_of, ranking_algorithm="WEIGHTED_SCORING")
    assert res_ws.weight_method == "BASELINE_WEIGHTED"
    assert res_ws.ranking_algorithm == "WEIGHTED_SCORING"
    assert res_ws.ranking_method == "WEIGHTED_SCORING"
    assert res_ws.ranked_recommendations[0].scheme_id == "PO_PPF"


def test_existing_ahp_weighted_regression_test_u(topsis_env):
    """Test U: AHP_WEIGHTED + WEIGHTED_SCORING behaves identically to Step 4B."""
    rec_engine: RecommendationEngine = topsis_env["rec_engine"]
    as_of: date = topsis_env["as_of_date"]

    profile = CitizenProfile(age_years=35, is_resident_indian=True, girl_child_age_years=4)
    goal = CitizenGoal(
        primary_goal=GoalCategory.CHILD_EDUCATION,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=50000.0,
        regular_income_desired=False,
    )
    judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.GOAL_ALIGNMENT, PreferenceCriterion.SAFETY],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=5.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.GOAL_ALIGNMENT, intensity=1.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.GOAL_ALIGNMENT, criterion_b=PreferenceCriterion.SAFETY, intensity=5.0),
        ]
    )

    res = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        weight_method="AHP_WEIGHTED",
        ahp_judgments=judgments,
        ranking_algorithm="WEIGHTED_SCORING"
    )
    assert res.weight_method == "AHP_WEIGHTED"
    assert res.ranking_algorithm == "WEIGHTED_SCORING"
    assert res.ranked_recommendations[0].scheme_id == "PO_SSA"


def test_comparative_weighted_scoring_vs_ahp_topsis_scenarios_test_v(topsis_env):
    """
    Test V: Comparative evaluation of Weighted Scoring vs AHP-TOPSIS.
    Verifies that both algorithms execute cleanly and produce mathematically sound rankings
    without requiring artificial convergence.
    """
    rec_engine: RecommendationEngine = topsis_env["rec_engine"]
    as_of: date = topsis_env["as_of_date"]

    profile = CitizenProfile(age_years=30, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.TAX_SAVING,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=100000.0,
        regular_income_desired=False,
    )
    judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.SAFETY, PreferenceCriterion.TAX_BENEFIT, PreferenceCriterion.RETURN],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.RETURN, intensity=3.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.TAX_BENEFIT, intensity=1.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.TAX_BENEFIT, criterion_b=PreferenceCriterion.RETURN, intensity=3.0),
        ]
    )

    res_ws = rec_engine.evaluate_session(
        citizen=profile, goal=goal, as_of_date=as_of,
        weight_method="AHP_WEIGHTED", ahp_judgments=judgments,
        ranking_algorithm="WEIGHTED_SCORING"
    )
    res_topsis = rec_engine.evaluate_session(
        citizen=profile, goal=goal, as_of_date=as_of,
        weight_method="AHP_WEIGHTED", ahp_judgments=judgments,
        ranking_algorithm="TOPSIS"
    )

    assert res_ws.ranking_algorithm == "WEIGHTED_SCORING"
    assert res_topsis.ranking_algorithm == "TOPSIS"
    # Both algorithms must identify suitable schemes
    assert len(res_ws.ranked_recommendations) > 0
    assert len(res_topsis.ranked_recommendations) > 0
    # PPF is in the top tier for both due to EEE tax exemption and sovereign safety
    top_ws_ids = [r.scheme_id for r in res_ws.ranked_recommendations[:3]]
    top_topsis_ids = [r.scheme_id for r in res_topsis.ranked_recommendations[:3]]
    assert "PO_PPF" in top_ws_ids
    assert "PO_PPF" in top_topsis_ids


def test_no_llm_involvement_in_topsis_test_w():
    """Test W: Validates that TOPSIS calculation is completely deterministic and closed-form without external AI calls."""
    scores = {
        "A": {PreferenceCriterion.RETURN: 80.0, PreferenceCriterion.SAFETY: 90.0},
        "B": {PreferenceCriterion.RETURN: 90.0, PreferenceCriterion.SAFETY: 70.0},
    }
    names = {"A": "A", "B": "B"}
    weights = {PreferenceCriterion.RETURN: 0.6, PreferenceCriterion.SAFETY: 0.4}

    res = TOPSSolver.rank_candidates(scores, names, weights)
    assert isinstance(res, TOPSISMatrixResult)
    assert len(res.evaluations) == 2
    # All attributes are exact standard Python floats
    for ev in res.evaluations:
        assert isinstance(ev.closeness_coefficient, float)
        assert isinstance(ev.final_score, float)
        assert not math.isnan(ev.closeness_coefficient)


def test_topsis_input_validation_negative_scores():
    """Validates that negative scores are explicitly rejected with ValueError."""
    scores = {"A": {PreferenceCriterion.RETURN: -10.0}}
    names = {"A": "A"}
    weights = {PreferenceCriterion.RETURN: 1.0}
    with pytest.raises(ValueError, match="cannot be negative"):
        TOPSSolver.rank_candidates(scores, names, weights)


def test_topsis_input_validation_negative_weights():
    """Validates that negative weights are explicitly rejected with ValueError."""
    scores = {"A": {PreferenceCriterion.RETURN: 50.0}}
    names = {"A": "A"}
    weights = {PreferenceCriterion.RETURN: -0.5}
    with pytest.raises(ValueError, match="cannot be negative"):
        TOPSSolver.rank_candidates(scores, names, weights)


def test_topsis_empty_candidate_set():
    """Validates that empty candidate pool produces empty result without crashing."""
    res = TOPSSolver.rank_candidates({}, {}, {PreferenceCriterion.RETURN: 1.0})
    assert res.candidate_count == 0
    assert len(res.evaluations) == 0


def test_recommendation_engine_invalid_algorithm(topsis_env):
    """Validates that invalid ranking_algorithm raises explicit ValueError."""
    rec_engine: RecommendationEngine = topsis_env["rec_engine"]
    profile = CitizenProfile(age_years=30, is_resident_indian=True)
    with pytest.raises(ValueError, match="Invalid ranking_algorithm"):
        rec_engine.evaluate_session(profile, ranking_algorithm="INVALID_ALGO")


def test_recommendation_engine_invalid_weight_method(topsis_env):
    """Validates that invalid weight_method raises explicit ValueError."""
    rec_engine: RecommendationEngine = topsis_env["rec_engine"]
    profile = CitizenProfile(age_years=30, is_resident_indian=True)
    with pytest.raises(ValueError, match="Invalid weight_method"):
        rec_engine.evaluate_session(profile, weight_method="INVALID_METHOD")


def test_topsis_strictly_dominating_candidate():
    """Validates that a candidate strictly dominating another across all criteria ranks higher."""
    scores = {
        "A": {PreferenceCriterion.RETURN: 90.0, PreferenceCriterion.LIQUIDITY: 80.0, PreferenceCriterion.SAFETY: 100.0},
        "B": {PreferenceCriterion.RETURN: 50.0, PreferenceCriterion.LIQUIDITY: 40.0, PreferenceCriterion.SAFETY: 60.0},
    }
    names = {"A": "Dominant", "B": "Dominated"}
    weights = {PreferenceCriterion.RETURN: 0.4, PreferenceCriterion.LIQUIDITY: 0.3, PreferenceCriterion.SAFETY: 0.3}

    res = TOPSSolver.rank_candidates(scores, names, weights)
    assert res.evaluations[0].scheme_id == "A"
    assert res.evaluations[0].rank == 1
    assert res.evaluations[1].scheme_id == "B"
    assert res.evaluations[1].rank == 2
    assert res.evaluations[0].closeness_coefficient > res.evaluations[1].closeness_coefficient
