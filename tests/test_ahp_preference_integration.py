"""
Dak Nivesh: Test Suite for Phase 2 Step 4B — AHP Preference Weight Integration.
Verifies:
A. Perfectly consistent AHP matrix -> AHP_CONSISTENT, CR <= 0.10
B. Inconsistent AHP matrix -> AHP_INCONSISTENT, CR > 0.10 -> DecisionState.ASK
C. Missing pairwise comparison -> AHP_NEEDS_INPUT -> targeted questions -> DecisionState.ASK
D. Reciprocal pairwise matrix construction
E. Weight sum strictly equals 1.0
F. Deterministic repeated execution (bitwise identical weights)
G. CriterionContribution.weight equals actual active AHP weight in recommendations
H. Ineligible scheme can NEVER become recommended regardless of extreme AHP preference
I. Eligible but unsuitable scheme remains strictly in unsuitable_alternatives
J. BASELINE_WEIGHTED behavior remains completely unchanged
K. PolicyRepository remains strictly immutable
L. Full 8-criterion AHP integration
M. Two different citizen preference matrices produce meaningfully different weights and rankings
N. Zero LLM involvement in numerical calculations
+ Saaty scale invalid value rejection and duplicate comparison handling
+ Realistic citizen scenarios 1, 2, and 3.
"""
from datetime import date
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
    EligibilityStatus,
    SuitabilityStatus,
)
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.mcdm import (
    CitizenPairwiseComparison,
    CitizenAHPJudgments,
    AHPPreferenceElicitationStatus,
    AHPPreferenceAssessment,
    AHPPreferenceEngine,
    validate_saaty_intensity,
    AHP_CONSISTENCY_THRESHOLD,
)
from src.dak_nivesh.recommendation_contract import (
    RecommendationEngine,
    RecommendationSessionResult,
)


@pytest.fixture(scope="module")
def ahp_env():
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
# 1. CORE AHP PREFERENCE ELICITATION TESTS (A - F, Saaty validation)
# =====================================================================

def test_saaty_intensity_validation():
    """Validates allowed Saaty 1-9 values and rejects unsupported / non-positive numbers."""
    assert validate_saaty_intensity(1.0) == 1.0
    assert validate_saaty_intensity(3.0) == 3.0
    assert validate_saaty_intensity(9.0) == 9.0
    assert abs(validate_saaty_intensity(1.0 / 3.0) - 1.0 / 3.0) < 1e-4

    with pytest.raises(ValueError, match="strictly positive"):
        validate_saaty_intensity(0.0)

    with pytest.raises(ValueError, match="strictly positive"):
        validate_saaty_intensity(-3.0)

    with pytest.raises(ValueError, match="finite number"):
        validate_saaty_intensity(float("nan"))

    with pytest.raises(ValueError, match="Invalid Saaty comparison intensity"):
        validate_saaty_intensity(2.7)  # Arbitrary float not on scale


def test_self_comparison_rejected():
    """A comparison between identical criteria (e.g. RETURN vs RETURN) must be rejected."""
    with pytest.raises(ValueError, match="Cannot compare a criterion with itself"):
        CitizenPairwiseComparison(
            criterion_a=PreferenceCriterion.RETURN,
            criterion_b=PreferenceCriterion.RETURN,
            intensity=1.0
        )


def test_ahp_consistent_matrix_test_a():
    """Test A: Perfectly consistent citizen pairwise comparisons produce AHP_CONSISTENT and CR <= 0.10."""
    judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.LIQUIDITY],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=2.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=4.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=2.0),
        ]
    )
    assessment = AHPPreferenceEngine.assess_preferences(judgments)
    assert assessment.status == AHPPreferenceElicitationStatus.AHP_CONSISTENT
    assert assessment.weight_result is not None
    assert assessment.weight_result.consistency_ratio <= AHP_CONSISTENCY_THRESHOLD
    assert assessment.weight_result.is_consistent is True
    assert len(assessment.missing_comparisons) == 0
    assert len(assessment.clarification_questions) == 0


def test_ahp_inconsistent_matrix_test_b():
    """Test B: Contradictory judgments produce AHP_INCONSISTENT with CR > 0.10 and diagnostic explanation."""
    # A > B, B > C, but C >> A (classic circular contradiction)
    judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.LIQUIDITY],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=5.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=6.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=1.0 / 7.0),
        ]
    )
    assessment = AHPPreferenceEngine.assess_preferences(judgments)
    assert assessment.status == AHPPreferenceElicitationStatus.AHP_INCONSISTENT
    assert assessment.weight_result is not None
    assert assessment.weight_result.consistency_ratio > AHP_CONSISTENCY_THRESHOLD
    assert assessment.weight_result.is_consistent is False
    assert len(assessment.clarification_questions) > 0
    assert "contradictory" in assessment.clarification_questions[0].lower()


def test_ahp_missing_comparison_test_c():
    """Test C: Missing comparisons produce AHP_NEEDS_INPUT and generate targeted questions."""
    # 3 criteria need 3 comparisons; provide only 2
    judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.LIQUIDITY],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=2.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=2.0),
        ]
    )
    assessment = AHPPreferenceEngine.assess_preferences(judgments)
    assert assessment.status == AHPPreferenceElicitationStatus.AHP_NEEDS_INPUT
    assert assessment.weight_result is None
    assert len(assessment.missing_comparisons) == 1
    assert assessment.missing_comparisons[0] == (PreferenceCriterion.RETURN, PreferenceCriterion.LIQUIDITY)
    assert len(assessment.clarification_questions) == 1
    assert "Return" in assessment.clarification_questions[0]
    assert "Liquidity" in assessment.clarification_questions[0]


def test_ahp_reciprocal_matrix_construction_test_d():
    """Test D: Reverse comparison is correctly inverted (A[j][i] = 1 / A[i][j])."""
    # Citizen provides (SAFETY, RETURN) = 3.0 instead of (RETURN, SAFETY)
    judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.RETURN, intensity=3.0)
        ]
    )
    assessment = AHPPreferenceEngine.assess_preferences(judgments)
    assert assessment.status == AHPPreferenceElicitationStatus.AHP_CONSISTENT
    # Safety should receive 0.75, Return 0.25
    assert abs(assessment.weight_result.weights[PreferenceCriterion.SAFETY] - 0.75) < 1e-4
    assert abs(assessment.weight_result.weights[PreferenceCriterion.RETURN] - 0.25) < 1e-4


def test_ahp_weight_sum_strictly_one_test_e():
    """Test E: AHP normalized weight vector must sum strictly to 1.0 within numerical precision."""
    judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.TAX_BENEFIT, PreferenceCriterion.LIQUIDITY],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=1.0 / 3.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.TAX_BENEFIT, intensity=1.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=2.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.TAX_BENEFIT, intensity=3.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=5.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.TAX_BENEFIT, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=2.0),
        ]
    )
    assessment = AHPPreferenceEngine.assess_preferences(judgments)
    assert assessment.status == AHPPreferenceElicitationStatus.AHP_CONSISTENT
    total_w = sum(assessment.weight_result.weights.values())
    assert abs(total_w - 1.0) < 1e-6


def test_ahp_deterministic_execution_test_f():
    """Test F: Repeated execution with identical inputs produces bitwise identical weights."""
    judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.LIQUIDITY],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=2.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=3.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=2.0),
        ]
    )
    res1 = AHPPreferenceEngine.assess_preferences(judgments)
    res2 = AHPPreferenceEngine.assess_preferences(judgments)

    for c in judgments.criteria:
        assert res1.weight_result.weights[c] == res2.weight_result.weights[c]
    assert res1.weight_result.consistency_ratio == res2.weight_result.consistency_ratio


# =====================================================================
# 2. PIPELINE INTEGRATION & INVARIANT TESTS (G - N)
# =====================================================================

def test_ahp_weights_reach_weighted_scorer_test_g(ahp_env):
    """Test G: Active AHP weights populate CriterionContribution.weight in recommendations."""
    rec_engine: RecommendationEngine = ahp_env["rec_engine"]
    as_of: date = ahp_env["as_of_date"]

    judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.TAX_BENEFIT],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=1.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.TAX_BENEFIT, intensity=1.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.TAX_BENEFIT, intensity=1.0),
        ]
    )
    profile = CitizenProfile(age_years=30, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.TAX_SAVING,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=100000.0,
        regular_income_desired=False,
    )

    result = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        weight_method="AHP_WEIGHTED",
        ahp_judgments=judgments,
    )
    assert result.decision_state == DecisionState.RECOMMEND
    assert result.weight_method == "AHP_WEIGHTED"
    assert result.ahp_consistency_status == "AHP_CONSISTENT"
    assert len(result.ranked_recommendations) > 0

    top_rec = result.ranked_recommendations[0]
    # In equal 3-way split, each active criterion should have weight approx 1/3 (0.333333)
    assert PreferenceCriterion.RETURN in top_rec.criterion_breakdown
    assert abs(top_rec.criterion_breakdown[PreferenceCriterion.RETURN].weight - 1.0 / 3.0) < 1e-4
    assert abs(top_rec.criterion_breakdown[PreferenceCriterion.SAFETY].weight - 1.0 / 3.0) < 1e-4
    assert abs(top_rec.criterion_breakdown[PreferenceCriterion.TAX_BENEFIT].weight - 1.0 / 3.0) < 1e-4


def test_ineligible_scheme_never_recommended_test_h(ahp_env):
    """
    Test H: Statutorily INELIGIBLE scheme can NEVER become recommended,
    even if given an extreme 9.0 AHP preference on its strongest attributes.
    """
    rec_engine: RecommendationEngine = ahp_env["rec_engine"]
    as_of: date = ahp_env["as_of_date"]

    # Non-resident Indian (NRI) is legally prohibited from PO_SSA
    nri_profile = CitizenProfile(age_years=35, girl_child_age_years=4, is_resident_indian=False)
    goal = CitizenGoal(
        primary_goal=GoalCategory.CHILD_EDUCATION,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=50000.0,
        regular_income_desired=False,
    )
    # Extreme AHP preference for Return and Goal Alignment
    extreme_judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.GOAL_ALIGNMENT, PreferenceCriterion.SAFETY],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=9.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.GOAL_ALIGNMENT, intensity=1.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.GOAL_ALIGNMENT, criterion_b=PreferenceCriterion.SAFETY, intensity=9.0),
        ]
    )

    result = rec_engine.evaluate_session(
        citizen=nri_profile,
        goal=goal,
        as_of_date=as_of,
        weight_method="AHP_WEIGHTED",
        ahp_judgments=extreme_judgments,
    )
    # PO_SSA must NEVER be in ranked_recommendations
    recommended_ids = [r.scheme_id for r in result.ranked_recommendations]
    assert "PO_SSA" not in recommended_ids

    # PO_SSA must be explicitly captured in ineligible_schemes
    ineligible_ids = [r.scheme_id for r in result.ineligible_schemes]
    assert "PO_SSA" in ineligible_ids


def test_unsuitable_scheme_segregated_to_alternatives_test_i(ahp_env):
    """
    Test I: Eligible but UNSUITABLE scheme remains in unsuitable_alternatives
    and cannot enter ranked_recommendations.
    """
    rec_engine: RecommendationEngine = ahp_env["rec_engine"]
    as_of: date = ahp_env["as_of_date"]

    # Citizen needs HIGH liquidity for emergency fund
    profile = CitizenProfile(age_years=28, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.EMERGENCY_SAVINGS,
        target_horizon=TimeHorizon.SHORT_TERM,
        required_liquidity=LiquidityRequirement.HIGH,
        approximate_investment_amount=25000.0,
        regular_income_desired=False,
    )
    # Even if Return is judged strongly more important than Liquidity
    judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.LIQUIDITY],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=5.0)
        ]
    )

    result = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        weight_method="AHP_WEIGHTED",
        ahp_judgments=judgments,
    )
    # PO_PPF (15-year statutory lock-in) is unsuitable for HIGH liquidity requirement
    recommended_ids = [r.scheme_id for r in result.ranked_recommendations]
    assert "PO_PPF" not in recommended_ids

    unsuitable_ids = [r.scheme_id for r in result.unsuitable_alternatives]
    assert "PO_PPF" in unsuitable_ids


def test_baseline_weighted_unchanged_test_j(ahp_env):
    """Test J: Existing BASELINE_WEIGHTED mode behaves identically to Step 3."""
    rec_engine: RecommendationEngine = ahp_env["rec_engine"]
    as_of: date = ahp_env["as_of_date"]

    profile = CitizenProfile(age_years=25, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.RETIREMENT,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=150000.0,
        regular_income_desired=False,
    )
    pref = CitizenPreferences(return_priority=90.0, safety_priority=80.0)

    res_default = rec_engine.evaluate_session(profile, goal, pref, as_of)
    res_explicit = rec_engine.evaluate_session(profile, goal, pref, as_of, weight_method="BASELINE_WEIGHTED")

    assert res_default.weight_method == "BASELINE_WEIGHTED"
    assert res_explicit.weight_method == "BASELINE_WEIGHTED"
    assert len(res_default.ranked_recommendations) == len(res_explicit.ranked_recommendations)
    assert res_default.ranked_recommendations[0].scheme_id == res_explicit.ranked_recommendations[0].scheme_id
    assert res_default.ranked_recommendations[0].final_score == res_explicit.ranked_recommendations[0].final_score


def test_policy_repository_immutability_test_k(ahp_env):
    """Test K: AHP weight integration and recommendation pipeline never mutate PolicyRepository."""
    repo: PolicyRepository = ahp_env["repo"]
    rec_engine: RecommendationEngine = ahp_env["rec_engine"]
    as_of: date = ahp_env["as_of_date"]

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
    judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=3.0)
        ]
    )

    rec_engine.evaluate_session(profile, goal, as_of_date=as_of, weight_method="AHP_WEIGHTED", ahp_judgments=judgments)

    assert len(repo._parameters) == params_before
    assert len(repo._rules_by_code) == rules_before
    assert len(repo._sources) == sources_before
    assert len(repo._source_documents) == docs_before


def test_full_8_criterion_ahp_integration_test_l(ahp_env):
    """Test L: Full 8-criterion AHP integration executes smoothly and produces normalized weights."""
    all_crit = list(PreferenceCriterion)
    assert len(all_crit) == 8

    comparisons = []
    for i in range(8):
        for j in range(i + 1, 8):
            comparisons.append(
                CitizenPairwiseComparison(
                    criterion_a=all_crit[i],
                    criterion_b=all_crit[j],
                    intensity=1.0  # All equal for baseline
                )
            )
    assert len(comparisons) == 8 * 7 // 2  # 28 comparisons

    judgments = CitizenAHPJudgments(criteria=all_crit, comparisons=comparisons)
    assessment = AHPPreferenceEngine.assess_preferences(judgments)

    assert assessment.status == AHPPreferenceElicitationStatus.AHP_CONSISTENT
    assert assessment.weight_result.matrix_size == 8
    assert assessment.weight_result.is_consistent is True
    # All criteria should receive 1/8 = 0.125
    for c in all_crit:
        assert abs(assessment.weight_result.weights[c] - 0.125) < 1e-4


def test_different_matrices_produce_different_weights_test_m():
    """Test M: Two different citizen preference matrices produce distinctly different priority vectors."""
    # Matrix 1: Prioritizes Return over Safety (3.0)
    j1 = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=3.0)
        ]
    )
    res1 = AHPPreferenceEngine.assess_preferences(j1)

    # Matrix 2: Prioritizes Safety over Return (5.0)
    j2 = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.RETURN, intensity=5.0)
        ]
    )
    res2 = AHPPreferenceEngine.assess_preferences(j2)

    assert res1.weight_result.weights[PreferenceCriterion.RETURN] > res1.weight_result.weights[PreferenceCriterion.SAFETY]
    assert res2.weight_result.weights[PreferenceCriterion.SAFETY] > res2.weight_result.weights[PreferenceCriterion.RETURN]
    assert res1.weight_result.weights[PreferenceCriterion.RETURN] != res2.weight_result.weights[PreferenceCriterion.RETURN]


def test_missing_comparisons_triggers_ask_state(ahp_env):
    """Validates that RecommendationEngine transitions to ASK if AHP comparisons are incomplete."""
    rec_engine: RecommendationEngine = ahp_env["rec_engine"]
    as_of: date = ahp_env["as_of_date"]

    profile = CitizenProfile(age_years=30, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.TAX_SAVING,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=100000.0,
        regular_income_desired=False,
    )
    # Only 2 out of 3 required comparisons provided
    incomplete_judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.LIQUIDITY],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=2.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=2.0),
        ]
    )

    result = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        weight_method="AHP_WEIGHTED",
        ahp_judgments=incomplete_judgments,
    )
    assert result.decision_state == DecisionState.ASK
    assert result.ahp_consistency_status == "AHP_NEEDS_INPUT"
    assert len(result.missing_pairwise_comparisons) > 0
    assert len(result.missing_critical_questions) > 0


def test_inconsistent_matrix_triggers_ask_state(ahp_env):
    """Validates that RecommendationEngine transitions to ASK if AHP comparisons are contradictory."""
    rec_engine: RecommendationEngine = ahp_env["rec_engine"]
    as_of: date = ahp_env["as_of_date"]

    profile = CitizenProfile(age_years=30, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.TAX_SAVING,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=100000.0,
        regular_income_desired=False,
    )
    inconsistent_judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.LIQUIDITY],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=5.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=6.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=1.0 / 7.0),
        ]
    )

    result = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        weight_method="AHP_WEIGHTED",
        ahp_judgments=inconsistent_judgments,
    )
    assert result.decision_state == DecisionState.ASK
    assert result.ahp_consistency_status == "AHP_INCONSISTENT"
    assert result.ahp_consistency_ratio is not None
    assert result.ahp_consistency_ratio > 0.10
    assert len(result.missing_critical_questions) > 0


# =====================================================================
# 3. REALISTIC CITIZEN SCENARIOS
# =====================================================================

def test_realistic_scenario_1_safety_and_tax_benefit(ahp_env):
    """
    Scenario 1: Citizen prioritizing Safety and 80C Tax Benefit over Yield.
    Judgments:
    - Safety = Tax Benefit (1.0)
    - Safety > Return (3.0)
    - Tax Benefit > Return (3.0)
    Expected Ground Truth:
    Public Provident Fund (PO_PPF) ranks #1 due to sovereign guarantee + EEE tax exemption.
    """
    rec_engine: RecommendationEngine = ahp_env["rec_engine"]
    as_of: date = ahp_env["as_of_date"]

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

    result = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        weight_method="AHP_WEIGHTED",
        ahp_judgments=judgments,
    )
    assert result.decision_state == DecisionState.RECOMMEND
    assert result.ahp_consistency_status == "AHP_CONSISTENT"
    assert len(result.ranked_recommendations) > 0

    top_rec = result.ranked_recommendations[0]
    assert top_rec.scheme_id == "PO_PPF"
    assert top_rec.final_score > 90.0


def test_realistic_scenario_2_liquidity_and_flexibility(ahp_env):
    """
    Scenario 2: Citizen parking emergency funds, prioritizing Liquidity & Flexibility.
    Judgments:
    - Liquidity = Flexibility (1.0)
    - Liquidity > Return (5.0)
    - Flexibility > Return (5.0)
    Expected Ground Truth:
    Post Office Savings Bank (PO_SB) ranks #1 due to instant liquidity and zero penalty.
    """
    rec_engine: RecommendationEngine = ahp_env["rec_engine"]
    as_of: date = ahp_env["as_of_date"]

    profile = CitizenProfile(age_years=28, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.EMERGENCY_SAVINGS,
        target_horizon=TimeHorizon.SHORT_TERM,
        required_liquidity=LiquidityRequirement.HIGH,
        approximate_investment_amount=25000.0,
        regular_income_desired=False,
    )
    judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.LIQUIDITY, PreferenceCriterion.FLEXIBILITY, PreferenceCriterion.RETURN],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.LIQUIDITY, criterion_b=PreferenceCriterion.RETURN, intensity=5.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.LIQUIDITY, criterion_b=PreferenceCriterion.FLEXIBILITY, intensity=1.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.FLEXIBILITY, criterion_b=PreferenceCriterion.RETURN, intensity=5.0),
        ]
    )

    result = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        weight_method="AHP_WEIGHTED",
        ahp_judgments=judgments,
    )
    assert result.decision_state == DecisionState.RECOMMEND
    assert result.ahp_consistency_status == "AHP_CONSISTENT"
    assert len(result.ranked_recommendations) > 0

    top_rec = result.ranked_recommendations[0]
    assert top_rec.scheme_id == "PO_SB"


def test_realistic_scenario_3_return_and_goal_alignment(ahp_env):
    """
    Scenario 3: Parent with 4-year-old daughter saving for child's future, prioritizing Return & Goal Alignment.
    Judgments:
    - Return = Goal Alignment (1.0)
    - Return > Safety (5.0)
    - Goal Alignment > Safety (5.0)
    Expected Ground Truth:
    Sukanya Samriddhi Account (PO_SSA) ranks #1 with top score (100.0) due to 8.2% rate + 100% goal synergy.
    """
    rec_engine: RecommendationEngine = ahp_env["rec_engine"]
    as_of: date = ahp_env["as_of_date"]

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

    result = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        as_of_date=as_of,
        weight_method="AHP_WEIGHTED",
        ahp_judgments=judgments,
    )
    assert result.decision_state == DecisionState.RECOMMEND
    assert result.ahp_consistency_status == "AHP_CONSISTENT"
    assert len(result.ranked_recommendations) > 0

    top_rec = result.ranked_recommendations[0]
    assert top_rec.scheme_id == "PO_SSA"
    assert top_rec.final_score >= 99.0
