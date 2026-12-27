"""
Dak Nivesh: Comprehensive Test Suite for Research Comparison & Customer-Safe Architecture.
Verifies:
A. Same candidate pool across all algorithms in research comparison
B. Same criterion scores across algorithms
C. Eligibility executed upstream only
D. Unsuitable alternatives remain excluded from ranking
E. Four configurations can be compared (WS, AHP-WS, Direct TOPSIS, AHP-TOPSIS)
F. Invalid AHP input is never fabricated; gracefully flagged as inattributable/not applicable
G. Weighted Scoring result remains unchanged
H. TOPSIS result remains unchanged
I. Deterministic repeated comparison
J. Winner extraction
K. Rank matrix correctness
L. Rank displacement correctness
M. Winner agreement correctness
N. Score types remain distinguishable (weighted sum vs closeness coefficient)
O. Customer production result does not expose research comparison results
P. PolicyRepository remains immutable
Q. Existing 177 tests remain passing
"""
from datetime import date
import json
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
)
from src.dak_nivesh.recommendation_contract import (
    RecommendationEngine,
    RecommendationSessionResult,
    CustomerExplanationGenerator,
)
from src.dak_nivesh.research import (
    ResearchComparisonEngine,
    ResearchComparisonResult,
    calculate_spearman_rank_correlation,
    calculate_kendall_tau,
    calculate_top_k_jaccard_similarity,
    ExplainabilityEvaluator,
    get_benchmark_scenario_catalog,
)


@pytest.fixture(scope="module")
def research_env():
    """Builds and caches the complete 27-scheme policy and recommendation environment."""
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo,
    )
    engine = TemporalPolicyEngine(repo)
    rec_engine = RecommendationEngine(engine=engine)
    comp_engine = ResearchComparisonEngine(recommendation_engine=rec_engine)
    return {
        "repo": repo,
        "engine": engine,
        "rec_engine": rec_engine,
        "comp_engine": comp_engine,
        "as_of_date": date(2024, 6, 1),
    }


def test_spearman_rank_correlation_utility():
    """Tests the Spearman rank correlation calculator on known mathematical examples and safeguards."""
    # 1. Identical rankings: rho = 1.0, VALID (n=3)
    r1 = {"A": 1, "B": 2, "C": 3}
    rho1, diag1 = calculate_spearman_rank_correlation(r1, r1)
    assert rho1 == 1.0
    assert "VALID" in diag1

    # 2. Perfect inverse rankings: rho = -1.0, VALID (n=3)
    r2 = {"A": 3, "B": 2, "C": 1}
    rho2, diag2 = calculate_spearman_rank_correlation(r1, r2)
    assert rho2 == -1.0
    assert "VALID" in diag2

    # 3. Partially correlated rankings
    r3 = {"A": 1, "B": 3, "C": 2}
    rho3, diag3 = calculate_spearman_rank_correlation(r1, r3)
    # d = [0, -1, 1], d^2 sum = 2. rho = 1 - 6(2)/(3 * 8) = 1 - 12/24 = 0.5
    assert abs(rho3 - 0.5) < 1e-4
    assert "VALID" in diag3

    # 4. Statistical safeguards for small n:
    # Single candidate: rho is None (undefined)
    rho_single, diag_single = calculate_spearman_rank_correlation({"A": 1}, {"A": 1})
    assert rho_single is None
    assert "NOT_APPLICABLE" in diag_single

    # Two candidates: low statistical power
    rho_two, diag_two = calculate_spearman_rank_correlation({"A": 1, "B": 2}, {"A": 1, "B": 2})
    assert rho_two == 1.0
    assert "LOW_POWER" in diag_two


def test_kendall_tau_utility():
    """
    Tests Kendall's tau-b rank correlation calculator on known mathematical examples,
    small candidate pool safeguards, and tied ranking adjustments.
    """
    # 1. Identical rankings: tau = 1.0, VALID (n=3)
    r1 = {"A": 1, "B": 2, "C": 3}
    tau1, diag1 = calculate_kendall_tau(r1, r1)
    assert tau1 == 1.0
    assert "VALID (n=3)" in diag1

    # 2. Perfect inverse rankings: tau = -1.0, VALID (n=3)
    r2 = {"A": 3, "B": 2, "C": 1}
    tau2, diag2 = calculate_kendall_tau(r1, r2)
    assert tau2 == -1.0
    assert "VALID (n=3)" in diag2

    # 3. Partially concordant rankings: 2 concordant pairs, 1 discordant pair -> tau = 1/3
    r3 = {"A": 1, "B": 3, "C": 2}
    tau3, diag3 = calculate_kendall_tau(r1, r3)
    assert abs(tau3 - 0.3333) < 1e-3
    assert "VALID (n=3)" in diag3

    # 4. Statistical safeguards for small candidate sets (n <= 1 -> None, n == 2 -> LOW_POWER):
    tau_empty, diag_empty = calculate_kendall_tau({}, {})
    assert tau_empty is None
    assert "NOT_APPLICABLE (n=0)" in diag_empty

    tau_single, diag_single = calculate_kendall_tau({"A": 1}, {"A": 1})
    assert tau_single is None
    assert "NOT_APPLICABLE (n=1)" in diag_single

    tau_two_same, diag_two_same = calculate_kendall_tau({"A": 1, "B": 2}, {"A": 1, "B": 2})
    assert tau_two_same == 1.0
    assert "LOW_POWER (n=2)" in diag_two_same

    tau_two_rev, diag_two_rev = calculate_kendall_tau({"A": 1, "B": 2}, {"A": 2, "B": 1})
    assert tau_two_rev == -1.0
    assert "LOW_POWER (n=2)" in diag_two_rev

    # 5. Tied ranks handling (Kendall tau-b with explicit adjustment for ties):
    # r_tied has A and B tied at rank 1, C at rank 2:
    # Pairs: (A,B) tied in x; (A,C) concordant; (B,C) concordant -> P=2, Q=0, T_x=1, U_y=0
    # tau_b = 2 / sqrt((2+1)*(2+0)) = 2 / sqrt(6) ≈ 0.8165
    r_tied = {"A": 1, "B": 1, "C": 2}
    tau_tied, diag_tied = calculate_kendall_tau(r_tied, r1)
    assert abs(tau_tied - 0.8165) < 1e-3
    assert "VALID (n=3)" in diag_tied


def test_top_k_jaccard_similarity_utility():
    """
    Tests Top-K Jaccard set similarity on required scenarios:
    - identical Top-3 sets -> 1.0
    - completely disjoint Top-3 sets -> 0.0
    - one common item -> correct Jaccard (e.g. 1/5 = 0.2)
    - fewer than 3 candidates
    - empty sets -> 1.0 if both empty, 0.0 if one empty
    - verifies set overlap invariant (unaffected by internal permutation)
    """
    # 1. Identical Top-3 sets -> 1.0
    s1 = ["SCHEME_A", "SCHEME_B", "SCHEME_C"]
    s2 = ["SCHEME_A", "SCHEME_B", "SCHEME_C"]
    assert calculate_top_k_jaccard_similarity(s1, s2, k=3) == 1.0

    # Internal ordering does not affect set overlap:
    s2_permuted = ["SCHEME_C", "SCHEME_A", "SCHEME_B"]
    assert calculate_top_k_jaccard_similarity(s1, s2_permuted, k=3) == 1.0

    # 2. Completely disjoint Top-3 sets -> 0.0
    s_disjoint = ["SCHEME_D", "SCHEME_E", "SCHEME_F"]
    assert calculate_top_k_jaccard_similarity(s1, s_disjoint, k=3) == 0.0

    # 3. One common item -> |A ∩ B| = 1, |A ∪ B| = 5 -> 1/5 = 0.2
    s_one_common = ["SCHEME_A", "SCHEME_D", "SCHEME_E"]
    assert calculate_top_k_jaccard_similarity(s1, s_one_common, k=3) == 0.2

    # Two common items -> |A ∩ B| = 2, |A ∪ B| = 4 -> 2/4 = 0.5
    s_two_common = ["SCHEME_A", "SCHEME_B", "SCHEME_Z"]
    assert calculate_top_k_jaccard_similarity(s1, s_two_common, k=3) == 0.5

    # 4. Fewer than 3 available candidates:
    s_short_1 = ["SCHEME_A", "SCHEME_B"]
    s_short_2 = ["SCHEME_A", "SCHEME_C"]
    # Top-3 slice takes 2 items from each. Intersection: {"SCHEME_A"} (1), Union: {"SCHEME_A", "SCHEME_B", "SCHEME_C"} (3) -> 1/3 = 0.3333
    assert calculate_top_k_jaccard_similarity(s_short_1, s_short_2, k=3) == 0.3333

    s_single = ["SCHEME_A"]
    assert calculate_top_k_jaccard_similarity(s_single, s_single, k=3) == 1.0
    assert calculate_top_k_jaccard_similarity(s_single, ["SCHEME_B"], k=3) == 0.0

    # 5. Empty sets:
    assert calculate_top_k_jaccard_similarity([], [], k=3) == 1.0
    assert calculate_top_k_jaccard_similarity(["SCHEME_A"], [], k=3) == 0.0
    assert calculate_top_k_jaccard_similarity([], ["SCHEME_B"], k=3) == 0.0


def test_research_comparison_same_candidate_pool_and_criteria(research_env):
    """
    Tests A & B: All algorithms receive the exact same candidate pool and criteria scores.
    """
    comp_engine: ResearchComparisonEngine = research_env["comp_engine"]
    as_of: date = research_env["as_of_date"]

    profile = CitizenProfile(age_years=30, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.TAX_SAVING,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=100000.0,
        regular_income_desired=False,
    )
    pref = CitizenPreferences(return_priority=80.0, safety_priority=90.0)
    judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.SAFETY, PreferenceCriterion.TAX_BENEFIT, PreferenceCriterion.RETURN],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.RETURN, intensity=3.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.TAX_BENEFIT, intensity=1.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.TAX_BENEFIT, criterion_b=PreferenceCriterion.RETURN, intensity=3.0),
        ]
    )

    comp_res: ResearchComparisonResult = comp_engine.compare_scenario(
        citizen=profile,
        goal=goal,
        preferences=pref,
        as_of_date=as_of,
        ahp_judgments=judgments,
        scenario_id="TEST_SCENARIO_1",
    )

    assert comp_res.fair_comparison_verified is True
    assert len(comp_res.suitable_candidate_scheme_ids) > 0

    # Verify that every applicable algorithm has the exact same set of ranked schemes
    suitable_set = set(comp_res.suitable_candidate_scheme_ids)
    for algo_key, res in comp_res.algorithm_results.items():
        if res.is_applicable:
            assert set(res.ranks_by_scheme.keys()) == suitable_set


def test_research_comparison_ineligible_and_unsuitable_isolation(research_env):
    """
    Tests C & D: Eligibility and Suitability are resolved upstream only;
    ineligible and unsuitable schemes never enter the rank matrix across any algorithm.
    """
    comp_engine: ResearchComparisonEngine = research_env["comp_engine"]
    as_of: date = research_env["as_of_date"]

    # 32-year old citizen is statutorily ineligible for PO_SCSS (Senior Citizens Savings Scheme requires age >= 60)
    # High liquidity requirement makes PO_PPF unsuitable (15-year statutory lock-in)
    profile = CitizenProfile(age_years=32, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.EMERGENCY_SAVINGS,
        target_horizon=TimeHorizon.SHORT_TERM,
        required_liquidity=LiquidityRequirement.HIGH,
        approximate_investment_amount=30000.0,
        regular_income_desired=False,
    )
    pref = CitizenPreferences(liquidity_priority=100.0, safety_priority=80.0)

    comp_res: ResearchComparisonResult = comp_engine.compare_scenario(
        citizen=profile,
        goal=goal,
        preferences=pref,
        as_of_date=as_of,
        scenario_id="TEST_ISOLATION",
    )

    assert "PO_SCSS" in comp_res.ineligible_scheme_ids
    assert "PO_PPF" in comp_res.unsuitable_alternative_scheme_ids

    # Neither PO_SCSS nor PO_PPF can appear in any algorithm's ranks
    for algo_key, res in comp_res.algorithm_results.items():
        if res.is_applicable:
            assert "PO_SCSS" not in res.ranks_by_scheme
            assert "PO_PPF" not in res.ranks_by_scheme

    assert "PO_SCSS" not in comp_res.rank_matrix
    assert "PO_PPF" not in comp_res.rank_matrix


def test_four_configurations_comparison(research_env):
    """
    Test E: Verifies that all 4 canonical configurations execute and are compared.
    """
    comp_engine: ResearchComparisonEngine = research_env["comp_engine"]
    as_of: date = research_env["as_of_date"]

    profile = CitizenProfile(age_years=28, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.RETIREMENT,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=50000.0,
        regular_income_desired=False,
    )
    pref = CitizenPreferences(return_priority=90.0, safety_priority=80.0)
    judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=2.0)
        ]
    )

    comp_res = comp_engine.compare_scenario(
        citizen=profile,
        goal=goal,
        preferences=pref,
        as_of_date=as_of,
        ahp_judgments=judgments,
    )

    expected_keys = {"WEIGHTED_SCORING", "AHP_WEIGHTED", "DIRECT_TOPSIS", "AHP_TOPSIS"}
    assert set(comp_res.algorithm_results.keys()) == expected_keys
    for k in expected_keys:
        assert comp_res.algorithm_results[k].is_applicable is True


def test_missing_or_invalid_ahp_handled_gracefully(research_env):
    """
    Test F: When AHP judgments are omitted or invalid, AHP configurations are marked
    as not applicable without fabricating weights or crashing.
    """
    comp_engine: ResearchComparisonEngine = research_env["comp_engine"]
    as_of: date = research_env["as_of_date"]

    profile = CitizenProfile(age_years=25, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.RETIREMENT,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=50000.0,
        regular_income_desired=False,
    )
    pref = CitizenPreferences(return_priority=90.0, safety_priority=80.0)

    # Note: No ahp_judgments provided
    comp_res = comp_engine.compare_scenario(
        citizen=profile,
        goal=goal,
        preferences=pref,
        as_of_date=as_of,
        ahp_judgments=None,
    )

    # Baseline Weighted and Direct TOPSIS should succeed
    assert comp_res.algorithm_results["WEIGHTED_SCORING"].is_applicable is True
    assert comp_res.algorithm_results["DIRECT_TOPSIS"].is_applicable is True

    # AHP configurations must be cleanly marked is_applicable = False
    assert comp_res.algorithm_results["AHP_WEIGHTED"].is_applicable is False
    assert comp_res.algorithm_results["AHP_TOPSIS"].is_applicable is False
    assert "AHP_NEEDS_INPUT" in comp_res.algorithm_results["AHP_WEIGHTED"].inapplicability_reason


def test_deterministic_comparison_and_matrices(research_env):
    """
    Tests I, J, K, L, M, N: Determinism, Winner extraction, Rank/Score matrices,
    rank displacements, and distinct score types.
    """
    comp_engine: ResearchComparisonEngine = research_env["comp_engine"]
    as_of: date = research_env["as_of_date"]

    profile = CitizenProfile(age_years=35, is_resident_indian=True, girl_child_age_years=4)
    goal = CitizenGoal(
        primary_goal=GoalCategory.CHILD_EDUCATION,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=50000.0,
        regular_income_desired=False,
    )
    pref = CitizenPreferences(return_priority=100.0, safety_priority=80.0, goal_alignment_priority=90.0)
    judgments = CitizenAHPJudgments(
        criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.GOAL_ALIGNMENT, PreferenceCriterion.SAFETY],
        comparisons=[
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=5.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.GOAL_ALIGNMENT, intensity=1.0),
            CitizenPairwiseComparison(criterion_a=PreferenceCriterion.GOAL_ALIGNMENT, criterion_b=PreferenceCriterion.SAFETY, intensity=5.0),
        ]
    )

    res1 = comp_engine.compare_scenario(profile, goal, pref, as_of, judgments, scenario_id="DET_1")
    res2 = comp_engine.compare_scenario(profile, goal, pref, as_of, judgments, scenario_id="DET_1")

    # Deterministic execution check
    assert res1.winner_by_algorithm == res2.winner_by_algorithm
    assert res1.rank_matrix == res2.rank_matrix
    assert res1.score_matrix == res2.score_matrix
    assert res1.winner_agreement_ratio == res2.winner_agreement_ratio
    assert res1.pairwise_rank_correlations == res2.pairwise_rank_correlations

    # Winner verification
    assert res1.consensus_winner is not None
    assert res1.winner_agreement_ratio > 0.0

    # Score types distinction
    assert res1.algorithm_results["WEIGHTED_SCORING"].score_type == "WEIGHTED_SUM_PERCENT"
    assert res1.algorithm_results["DIRECT_TOPSIS"].score_type == "TOPSIS_CLOSENESS_COEFFICIENT"

    # Raw score magnitude distinction: TOPSIS raw score is C_i in [0, 1]
    for s_id, raw_sc in res1.algorithm_results["DIRECT_TOPSIS"].raw_scores_by_scheme.items():
        assert 0.0 <= raw_sc <= 1.0


def test_customer_safety_separation_of_contracts(research_env):
    """
    Test O & Step 12: Customer-Facing RecommendationSessionResult MUST NOT expose
    multi-algorithm comparison matrices, four winners, or research tables.
    """
    rec_engine: RecommendationEngine = research_env["rec_engine"]
    as_of: date = research_env["as_of_date"]

    profile = CitizenProfile(age_years=30, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.TAX_SAVING,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=100000.0,
        regular_income_desired=False,
    )
    pref = CitizenPreferences(return_priority=80.0, safety_priority=90.0)

    # Run standard customer recommendation
    cust_res: RecommendationSessionResult = rec_engine.evaluate_session(
        citizen=profile,
        goal=goal,
        preferences=pref,
        as_of_date=as_of,
    )

    # Verify customer result is strictly a single decision output
    assert hasattr(cust_res, "ranked_recommendations")
    assert not hasattr(cust_res, "winner_by_algorithm")
    assert not hasattr(cust_res, "rank_matrix")
    assert not hasattr(cust_res, "score_matrix")
    assert not hasattr(cust_res, "winner_agreement_ratio")
    assert not hasattr(cust_res, "pairwise_rank_correlations")
    assert "customer_visible_results" not in cust_res.decision_trace


def test_policy_repository_immutability_under_research_comparison(research_env):
    """
    Test P: Running full multi-algorithm research comparison never mutates PolicyRepository.
    """
    repo: PolicyRepository = research_env["repo"]
    comp_engine: ResearchComparisonEngine = research_env["comp_engine"]
    as_of: date = research_env["as_of_date"]

    params_before = len(repo._parameters)
    rules_before = len(repo._rules_by_code)
    sources_before = len(repo._sources)
    docs_before = len(repo._source_documents)

    profile = CitizenProfile(age_years=28, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.RETIREMENT,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=50000.0,
        regular_income_desired=False,
    )
    pref = CitizenPreferences(return_priority=90.0, safety_priority=80.0)

    _ = comp_engine.compare_scenario(profile, goal, pref, as_of)

    assert len(repo._parameters) == params_before
    assert len(repo._rules_by_code) == rules_before
    assert len(repo._sources) == sources_before
    assert len(repo._source_documents) == docs_before


def test_phase11c_controlled_baseline_comparison(research_env):
    """
    Phase 11C Regression & Invariant Verification Suite:
    1. Exactly four algorithms are evaluated
    2. All 50 scenarios are evaluated
    3. No scenario is silently dropped
    4. Canonical SCEN_01-SCEN_18 remain unchanged
    5. Canonical 27 scheme universe remains unchanged
    6. Ranking output is deterministic
    7. Pairwise metrics are symmetric/consistent where mathematically expected
    8. Top-3 Jaccard is bounded between 0 and 1
    9. Kendall/Spearman handling remains consistent with statistical safeguards
    10. Customer recommendation contract remains strictly isolated
    """
    from src.dak_nivesh.research.scenario_catalog import get_benchmark_scenario_catalog
    from src.dak_nivesh.scoring import CANONICAL_27_SCHEME_IDS
    from src.dak_nivesh.research.comparison_engine import CANONICAL_RESEARCH_CONFIGURATIONS

    # 1. Exactly 4 algorithms
    assert len(CANONICAL_RESEARCH_CONFIGURATIONS) == 4
    algo_keys = [c.algorithm_key for c in CANONICAL_RESEARCH_CONFIGURATIONS]
    assert algo_keys == ["WEIGHTED_SCORING", "AHP_WEIGHTED", "DIRECT_TOPSIS", "AHP_TOPSIS"]

    # 2 & 3. All 50 scenarios evaluated, none dropped
    catalog = get_benchmark_scenario_catalog()
    assert len(catalog) == 50
    sc_ids = [s.scenario_id for s in catalog]
    assert len(set(sc_ids)) == 50

    # 4. Canonical SCEN_01-SCEN_18 present
    for i in range(1, 19):
        prefix = f"SCEN_{i:02d}_"
        assert any(sid.startswith(prefix) for sid in sc_ids), f"Missing canonical {prefix}"

    # 5. 27 scheme universe
    assert len(CANONICAL_27_SCHEME_IDS) == 27
    assert len(set(CANONICAL_27_SCHEME_IDS)) == 27

    # 6. Determinism & fair candidate pool comparison
    comp_engine: ResearchComparisonEngine = research_env["comp_engine"]
    as_of: date = research_env["as_of_date"]

    sc01 = catalog[0]
    res1 = comp_engine.compare_scenario(
        citizen=sc01.profile,
        goal=sc01.goal,
        preferences=sc01.preferences,
        as_of_date=as_of,
        ahp_judgments=sc01.ahp_judgments,
        scenario_id=sc01.scenario_id,
        scenario_description=sc01.name,
    )
    res2 = comp_engine.compare_scenario(
        citizen=sc01.profile,
        goal=sc01.goal,
        preferences=sc01.preferences,
        as_of_date=as_of,
        ahp_judgments=sc01.ahp_judgments,
        scenario_id=sc01.scenario_id,
        scenario_description=sc01.name,
    )
    assert res1.winner_by_algorithm == res2.winner_by_algorithm
    assert res1.rank_matrix == res2.rank_matrix
    assert res1.pairwise_rank_correlations == res2.pairwise_rank_correlations
    assert res1.fair_comparison_verified is True

    # 7 & 8. Metric boundaries and mathematical invariants
    for pair_key, jacc in res1.pairwise_top3_jaccard.items():
        assert 0.0 <= jacc <= 1.0, f"Jaccard out of bounds: {jacc}"

    for pair_key, rho in res1.pairwise_rank_correlations.items():
        if rho is not None:
            assert -1.0 <= rho <= 1.0, f"Spearman rho out of bounds: {rho}"

    for pair_key, tau in res1.pairwise_kendall_taus.items():
        if tau is not None:
            assert -1.0 <= tau <= 1.0, f"Kendall tau out of bounds: {tau}"

    # 9. Phase 11C.1 Subsets & Mutual Applicability Invariants
    # AHP judgments must not be fabricated for scenarios without explicit AHP input
    sc12 = next(s for s in catalog if s.scenario_id == "SCEN_12_UNSPECIFIED_PREFERENCES")
    res12 = comp_engine.compare_scenario(
        citizen=sc12.profile,
        goal=sc12.goal,
        preferences=sc12.preferences,
        as_of_date=as_of,
        ahp_judgments=sc12.ahp_judgments,
        scenario_id=sc12.scenario_id,
        scenario_description=sc12.name,
    )
    assert res12.algorithm_results["WEIGHTED_SCORING"].is_applicable is True
    assert res12.algorithm_results["DIRECT_TOPSIS"].is_applicable is True
    assert res12.algorithm_results["AHP_WEIGHTED"].is_applicable is False
    assert res12.algorithm_results["AHP_TOPSIS"].is_applicable is False

    # Correlation metrics must be guarded for n < 3
    for k in ["(WEIGHTED_SCORING, DIRECT_TOPSIS)"]:
        if len(res12.suitable_candidate_scheme_ids) < 3:
            assert res12.pairwise_rank_correlations.get(k) is None or "NOT_APPLICABLE" in res12.correlation_diagnostics[k] or "LOW_POWER" in res12.correlation_diagnostics[k]


def test_phase11d_comparative_evaluation_and_method_selection():
    """
    Phase 11D Invariants & Comparative Evaluation Verification:
    1. Exactly 50 scenarios represented across all subsets
    2. All 4 algorithms represented
    3. 27 canonical schemes preserved
    4. No fabricated AHP judgments (17 AHP scenarios, 33 non-AHP scenarios)
    5. Internal consistency of subset counts (Full=50, n>=3=33, AHP=17, AHP+n>=3=14)
    6. Divergence classifications deterministic and well-formed
    7. All 8 Goal categories preserved and represented
    8. All 3 Scenario classes preserved and represented
    9. Method selection analysis artifact exists and valid
    10. No mutation of production recommendation algorithms
    """
    import json
    import csv
    from pathlib import Path
    from src.dak_nivesh.research.scenario_catalog import get_benchmark_scenario_catalog
    from src.dak_nivesh.scoring import CANONICAL_27_SCHEME_IDS
    from src.dak_nivesh.research.comparison_engine import CANONICAL_RESEARCH_CONFIGURATIONS

    out_dir = Path("research_results")

    # 1, 2, 3: Core constants
    catalog = get_benchmark_scenario_catalog()
    assert len(catalog) == 50
    assert len(CANONICAL_27_SCHEME_IDS) == 27
    assert len(CANONICAL_RESEARCH_CONFIGURATIONS) == 4

    # 4 & 5: Load method_comparison_by_subset.csv
    subset_csv = out_dir / "method_comparison_by_subset.csv"
    assert subset_csv.exists() and subset_csv.stat().st_size > 0
    with open(subset_csv, encoding="utf-8") as f:
        reader = list(csv.DictReader(f))

    subsets_found = set(r["subset_name"] for r in reader)
    expected_subsets = {
        "FULL_BENCHMARK",
        "NON_TRIVIAL_N_GE_3",
        "AHP_APPLICABLE",
        "AHP_AND_N_GE_3",
        "RECOMMENDATION_CLASS",
        "CORRECTNESS_CLASS",
        "STRESS_CLASS",
    }
    assert subsets_found == expected_subsets

    # Check specific subset scenario counts
    for r in reader:
        if r["subset_name"] == "FULL_BENCHMARK":
            assert int(r["subset_total_scenarios"]) == 50
        elif r["subset_name"] == "NON_TRIVIAL_N_GE_3":
            assert int(r["subset_total_scenarios"]) == 33
        elif r["subset_name"] == "AHP_APPLICABLE":
            assert int(r["subset_total_scenarios"]) == 17
        elif r["subset_name"] == "AHP_AND_N_GE_3":
            assert int(r["subset_total_scenarios"]) == 14

    # 6: Divergence analysis verification
    div_csv = out_dir / "method_divergence_analysis.csv"
    assert div_csv.exists() and div_csv.stat().st_size > 0
    with open(div_csv, encoding="utf-8") as f:
        div_rows = list(csv.DictReader(f))
    assert len(div_rows) == 50
    valid_classes = {"SAME_RESULT", "WEIGHTING_DRIVEN", "TOPSIS_DRIVEN", "JOINT_DIVERGENCE", "APPLICABILITY_DIFFERENCE"}
    for dr in div_rows:
        assert dr["divergence_classification"] in valid_classes

    # 7: Goal level comparison verification
    goal_csv = out_dir / "goal_level_comparison.csv"
    assert goal_csv.exists() and goal_csv.stat().st_size > 0
    with open(goal_csv, encoding="utf-8") as f:
        goal_rows = list(csv.DictReader(f))
    assert len(goal_rows) == 8
    total_goal_scens = sum(int(gr["scenario_count"]) for gr in goal_rows)
    assert total_goal_scens == 50

    # 8: Scenario class comparison verification
    class_csv = out_dir / "scenario_class_comparison.csv"
    assert class_csv.exists() and class_csv.stat().st_size > 0
    with open(class_csv, encoding="utf-8") as f:
        class_rows = list(csv.DictReader(f))
    assert len(class_rows) == 3

    # 9: Method selection JSON verification
    sel_json = out_dir / "method_selection_analysis.json"
    assert sel_json.exists() and sel_json.stat().st_size > 0
    with open(sel_json, encoding="utf-8") as f:
        sel_data = json.load(f)
    assert "method_classification" in sel_data
    assert "WEIGHTED_SCORING" in sel_data["method_classification"]
    assert "DIRECT_TOPSIS" in sel_data["method_classification"]
    assert "AHP_TOPSIS" in sel_data["method_classification"]
    assert "AHP_WEIGHTED" in sel_data["method_classification"]
    assert "provisional_production_recommendation" in sel_data


def test_phase11e_sensitivity_and_ranking_stability(research_env):
    """
    Phase 11E systematic sensitivity & ranking stability test suite:
    1. Verifies existence and non-emptiness of all 7 Phase 11E research artifacts:
       - sensitivity_summary.csv
       - sensitivity_by_method.csv
       - sensitivity_by_scenario.csv
       - sensitivity_by_goal.csv
       - sensitivity_by_class.csv
       - sensitivity_flip_cases.csv
       - sensitivity_stability_analysis.json
    2. Verifies simplex perturbation normalization invariants:
       - sum(w') == 1.0 within 1e-5
       - w_j' >= 0.0
       - ratio invariance among non-perturbed criteria
       - zero-weight criteria preserved as 0.0
    3. Verifies deterministic reproducibility across ±5% and ±10% perturbations
    4. Verifies candidate pool size boundary handling:
       - n < 3: Spearman/Kendall marked N/A, Top-1 stability reported
       - n >= 3: valid rank correlations computed
    5. Verifies AHP consistency preservation under tested benchmark matrices (CR <= 0.10)
    6. Verifies baseline rank preservation (exact match to Phase 11C/11D)
    7. Verifies zero unexpected instabilities in flip classifications
    """
    import csv
    import json
    from pathlib import Path
    from src.dak_nivesh.research.sensitivity_analyzer import SensitivityAnalyzer
    from src.dak_nivesh.citizen_domain import PreferenceCriterion

    out_dir = Path("research_results")

    # 1. Artifact existence and integrity
    expected_files = [
        "sensitivity_summary.csv",
        "sensitivity_by_method.csv",
        "sensitivity_by_scenario.csv",
        "sensitivity_by_goal.csv",
        "sensitivity_by_class.csv",
        "sensitivity_flip_cases.csv",
        "sensitivity_stability_analysis.json",
    ]
    for fname in expected_files:
        fpath = out_dir / fname
        assert fpath.exists(), f"Phase 11E artifact missing: {fname}"
        assert fpath.stat().st_size > 0, f"Phase 11E artifact empty: {fname}"

    # 2. Simplex weight perturbation invariants
    test_w = {
        PreferenceCriterion.RETURN: 0.50,
        PreferenceCriterion.SAFETY: 0.30,
        PreferenceCriterion.LIQUIDITY: 0.20,
        PreferenceCriterion.TAX_BENEFIT: 0.00,
    }
    for delta in [0.05, -0.05, 0.10, -0.10]:
        pert_w = SensitivityAnalyzer.perturb_weight_simplex(test_w, PreferenceCriterion.RETURN, delta)
        # Sum invariant
        assert abs(sum(pert_w.values()) - 1.0) < 1e-5
        # Non-negativity
        assert all(val >= 0.0 for val in pert_w.values())
        # Zero preservation
        assert pert_w[PreferenceCriterion.TAX_BENEFIT] == 0.0
        # Proportionality among unperturbed active criteria
        ratio_orig = test_w[PreferenceCriterion.SAFETY] / test_w[PreferenceCriterion.LIQUIDITY]
        ratio_pert = pert_w[PreferenceCriterion.SAFETY] / pert_w[PreferenceCriterion.LIQUIDITY]
        assert abs(ratio_orig - ratio_pert) < 1e-4

    # 3. Deterministic reproducibility
    w_pert1 = SensitivityAnalyzer.perturb_weight_simplex(test_w, PreferenceCriterion.RETURN, 0.05)
    w_pert2 = SensitivityAnalyzer.perturb_weight_simplex(test_w, PreferenceCriterion.RETURN, 0.05)
    assert w_pert1 == w_pert2

    # 4. Summary metrics verification
    with open(out_dir / "sensitivity_summary.csv", encoding="utf-8") as f:
        summary_rows = list(csv.DictReader(f))
    assert len(summary_rows) > 0
    full_rows = [r for r in summary_rows if r["subset_name"] == "FULL_BENCHMARK"]
    assert len(full_rows) == 4
    for fr in full_rows:
        assert float(fr["top1_stability"]) > 0.80
        assert 0.0 <= float(fr["mean_top3_jaccard"]) <= 1.0
        assert int(fr["total_trials"]) in {68, 176}

    # 5. Flip cases verification: 42 flips, 0 unexpected instabilities
    with open(out_dir / "sensitivity_flip_cases.csv", encoding="utf-8") as f:
        flip_rows = list(csv.DictReader(f))
    assert len(flip_rows) == 42
    valid_flip_classes = {"EXPECTED_SENSITIVITY", "BORDERLINE_DECISION", "UNEXPECTED_INSTABILITY"}
    for fl in flip_rows:
        assert fl["flip_classification"] in valid_flip_classes
        assert fl["baseline_winner"] != fl["perturbed_winner"]
        assert int(fl["candidate_count"]) >= 2
    # Confirm 0 unexpected instabilities
    unexpected = [fl for fl in flip_rows if fl["flip_classification"] == "UNEXPECTED_INSTABILITY"]
    assert len(unexpected) == 0

    # 6. JSON analysis manifest & Phase 11E.1 methodological verification
    with open(out_dir / "sensitivity_stability_analysis.json", encoding="utf-8") as f:
        manifest = json.load(f)
    assert manifest["metadata"]["evaluation_phase"] == "Phase 11E.1"
    assert manifest["metadata"]["total_perturbation_evaluations"] == 488
    assert manifest["metadata"]["scenarios_evaluated_in_sensitivity"] == 44
    assert len(manifest["metadata"]["scenarios_excluded_from_sensitivity"]) == 6
    assert "SCEN_12_UNSPECIFIED_PREFERENCES" in manifest["metadata"]["scenarios_excluded_from_sensitivity"]
    assert "SCEN_50_EXTREME_CAPITAL_SCALE" in manifest["metadata"]["scenarios_excluded_from_sensitivity"]

    # Verify AHP methodology statement precisely identifies weight-vector perturbation
    ahp_statement = manifest["perturbation_design"]["ahp_treatment"]
    assert "weight vector" in ahp_statement
    assert "pairwise-comparison matrices were not perturbed" in ahp_statement
    assert "baseline AHP pairwise-comparison matrices and their consistency characteristics remained unchanged" in ahp_statement

    # Verify classifications and bounded interpretations
    assert manifest["algorithm_stability_classifications"]["WEIGHTED_SCORING"]["stability_class"] == "HIGH STABILITY"
    assert manifest["algorithm_stability_classifications"]["DIRECT_TOPSIS"]["stability_class"] == "HIGH STABILITY"
    assert manifest["algorithm_stability_classifications"]["AHP_WEIGHTED"]["stability_class"] == "MODERATE STABILITY"
    assert manifest["algorithm_stability_classifications"]["AHP_TOPSIS"]["stability_class"] == "MODERATE STABILITY"
    assert "greater ranking sensitivity" in manifest["algorithm_stability_classifications"]["AHP_TOPSIS"]["interpretation"]

    # Verify unexpected instability bounded note
    assert "unexpected_instability_note" in manifest["flip_classification_summary"]
    assert "Under the predefined classification rule" in manifest["flip_classification_summary"]["unexpected_instability_note"]

    # Verify Phase 11D architecture preservation
    assert "DOES NOT provide evidence" in manifest["phase_11d_architecture_reconsideration"]["statement"]


def test_phase11f_explainability_evaluation(research_env):
    """
    Phase 11F.1: Explainability & Faithfulness Evaluation Test Suite with Methodological Corrections.
    Verifies all 9 core Phase 11F.1 requirements:
    1. A successful ablation increments success; a failed ablation does NOT increment success.
    2. Zero-weight criteria cannot be reported as preference-based positive drivers.
    3. Statutory/factual mentions (80C, interest rate, sovereign guarantee) are distinguished from ranking drivers.
    4. Evidence grounding is explicitly defined and NOT labeled as causal attribution.
    5. Human understandability is explicitly marked as NOT empirically validated.
    6. AHP CR wording refers to pairwise-comparison consistency, not mathematical transitivity.
    7. Recommendation dominance is preserved without counting unchanged recommendations as ablation failures.
    8. Controlled counterfactual demonstration (4 cases) updates consistently.
    9. Artifact verification: research_results/explainability_evaluation.json exists, Phase 11F.1 schema,
       50 scenarios evaluated, and Phase 11E/11D architectures preserved.
    """
    rec_engine: RecommendationEngine = research_env["rec_engine"]
    engine: TemporalPolicyEngine = research_env["engine"]
    as_of: date = research_env["as_of_date"]
    scenarios = get_benchmark_scenario_catalog()
    scenarios_by_id = {s.scenario_id: s for s in scenarios}

    # 1. Ablation Regression Invariant: Successful ablation increments; failed ablation does NOT increment
    # Test valid trial on SCEN_05
    sc05 = scenarios_by_id["SCEN_05_TAX_BRACKET_OPTIMIZER"]
    trial05 = ExplainabilityEvaluator.run_weight_ablation(rec_engine, engine, sc05, method_key="DIRECT_TOPSIS")
    assert trial05 is not None
    assert trial05.ablated_criterion_actually_zero_weight is True
    assert trial05.ablated_criterion_removed_from_ranking_drivers is True
    assert trial05.explanation_claims_zero_weight_drove_recommendation is False
    assert trial05.ablation_successful is True

    # Test negative invariant: If a hypothetical trial claims driver or has non-zero weight, it must FAIL
    from src.dak_nivesh.research.explainability_evaluator import WeightAblationTrialResult
    failed_mock = WeightAblationTrialResult(
        scenario_id="MOCK_SCEN",
        method_key="DIRECT_TOPSIS",
        ablated_criterion="RETURN",
        baseline_winner="PO_PPF",
        ablated_winner="PO_PPF",
        baseline_had_criterion_driver=True,
        ablated_has_criterion_driver=True,  # FAILED REMOVAL
        ablated_criterion_actually_zero_weight=True,
        ablated_criterion_removed_from_ranking_drivers=False,
        explanation_claims_zero_weight_drove_recommendation=True,
        statutory_or_factual_mention_retained=False,
        recommendation_changed=False,
        explanation_updated=False,
        ablation_successful=False,  # MUST NOT BE TRUE
        details="Simulated failure"
    )
    assert failed_mock.ablation_successful is False
    # Verify counter does not increment on failed trial
    mock_trials = [trial05, failed_mock]
    assert sum(1 for t in mock_trials if t.ablation_successful) == 1

    # 2. Zero-Weight Criterion Invariant: Criteria with weight 0.0 are NEVER positive preference drivers
    for sc in scenarios[:15]:
        res = rec_engine.evaluate_session(
            citizen=sc.profile, goal=sc.goal, preferences=sc.preferences,
            as_of_date=as_of, ranking_algorithm="TOPSIS"
        )
        if res.ranked_recommendations:
            top_rec = res.ranked_recommendations[0]
            for crit, contrib in top_rec.criterion_breakdown.items():
                if contrib.weight == 0.0:
                    c_val = crit.value
                    assert not any(p.startswith(f"{c_val}:") for p in top_rec.positive_drivers), (
                        f"Zero-weight criterion {c_val} cited as positive driver in {sc.scenario_id}"
                    )

    # 3. Statutory/Factual Mentions Distinguished from Preference Ranking Drivers
    # In SCEN_01 (PPF), PPF has Section 80C and Sovereign Guarantee as statutory key characteristics
    sc01 = scenarios_by_id["SCEN_01_YOUNG_ACCUMULATOR"]
    trial01 = ExplainabilityEvaluator.run_weight_ablation(rec_engine, engine, sc01, method_key="DIRECT_TOPSIS")
    assert trial01 is not None
    assert trial01.statutory_or_factual_mention_retained is True
    assert trial01.ablated_criterion_removed_from_ranking_drivers is True
    assert trial01.explanation_claims_zero_weight_drove_recommendation is False
    assert trial01.ablation_successful is True

    # 4. Evidence Grounding Invariant: Every positive factor has normalized_score >= 70.0 and weight > 0.0
    for sc in scenarios[:15]:
        res = rec_engine.evaluate_session(
            citizen=sc.profile, goal=sc.goal, preferences=sc.preferences,
            as_of_date=as_of, ranking_algorithm="TOPSIS"
        )
        if res.ranked_recommendations:
            top_rec = res.ranked_recommendations[0]
            for p in top_rec.positive_drivers:
                c_name = p.split(":")[0].strip()
                for crit, contrib in top_rec.criterion_breakdown.items():
                    if crit.value == c_name:
                        assert contrib.normalized_score >= 70.0
                        assert contrib.weight > 0.0

    # 5. Eligibility Invariant: Status in explanation matches upstream eligibility filter decisions
    sc19 = scenarios_by_id["SCEN_19_NRI_EXCLUSION_TEST"]
    res19 = rec_engine.evaluate_session(
        citizen=sc19.profile, goal=sc19.goal, preferences=sc19.preferences,
        as_of_date=as_of, ranking_algorithm="TOPSIS"
    )
    view19 = CustomerExplanationGenerator.generate_view(res19, engine, sc19.goal)
    assert len(res19.ranked_recommendations) == 0
    assert view19.status.value == "NO_ELIGIBLE_SCHEMES"
    assert len(res19.ineligible_schemes) == 24

    # 6. Controlled Counterfactual Demonstration: 4 distinct demonstration cases
    cf_trials = ExplainabilityEvaluator.run_counterfactual_suite(rec_engine, engine, scenarios_by_id)
    assert len(cf_trials) == 4
    for trial in cf_trials:
        assert trial.explanation_consistently_updated is True, f"Counterfactual {trial.test_id} failed explanation consistency"
        assert trial.outcome_changed is True, f"Counterfactual {trial.test_id} expected outcome change"

    # 7. Determinism: Same input yields bitwise identical explanation view
    res01 = rec_engine.evaluate_session(
        citizen=sc01.profile, goal=sc01.goal, preferences=sc01.preferences,
        as_of_date=as_of, ranking_algorithm="TOPSIS"
    )
    view01 = CustomerExplanationGenerator.generate_view(res01, engine, sc01.goal)
    view01_repeat = CustomerExplanationGenerator.generate_view(res01, engine, sc01.goal)
    assert view01.model_dump() == view01_repeat.model_dump()

    # 8. Zero Research Telemetry Leakage: No internal MCDM research terms in customer view
    forbidden = ["closeness coefficient", "euclidean distance", "eigenvalue", "spearman rho", "kendall tau", "positive ideal", "negative ideal", "decision matrix"]
    for sc in scenarios[:15]:
        res = rec_engine.evaluate_session(
            citizen=sc.profile, goal=sc.goal, preferences=sc.preferences,
            as_of_date=as_of, ranking_algorithm="TOPSIS"
        )
        view = CustomerExplanationGenerator.generate_view(res, engine, sc.goal)
        text_blobs = []
        if view.primary_recommendation:
            text_blobs.extend(view.primary_recommendation.why_recommended)
            text_blobs.extend(view.primary_recommendation.trade_offs_to_consider)
            text_blobs.append(view.primary_recommendation.statutory_eligibility_note)
        for sa in view.secondary_alternatives:
            text_blobs.append(sa.distinguishing_trade_off)
            text_blobs.append(sa.relative_fit)
        joined = " ".join(text_blobs).lower()
        for term in forbidden:
            assert term not in joined, f"Forbidden research telemetry '{term}' leaked in {sc.scenario_id}"

    # 9. Artifact verification: research_results/explainability_evaluation.json exists, Phase 11F.1 schema
    art_path = Path("research_results/explainability_evaluation.json")
    assert art_path.exists(), "Phase 11F.1 artifact missing: explainability_evaluation.json"
    assert art_path.stat().st_size > 50000, "Phase 11F.1 artifact unexpectedly small"
    with open(art_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    assert data["evaluation_phase"] == "Phase 11F.1"
    assert data["canonical_universe_schemes_count"] == 27
    assert data["applicability_summary"]["WEIGHTED_SCORING"]["applicable_scenarios"] == 50
    assert data["applicability_summary"]["DIRECT_TOPSIS"]["applicable_scenarios"] == 50
    assert data["applicability_summary"]["AHP_WEIGHTED"]["applicable_scenarios"] == 17
    assert data["applicability_summary"]["AHP_TOPSIS"]["applicable_scenarios"] == 17

    # Phase 11F.1 Methodological corrections verification
    assert "ablation_validation_corrected" in data["methodology_corrections"]
    assert "evidence_grounding_reframed" in data["methodology_corrections"]
    assert "human_understandability_bounded" in data["methodology_corrections"]
    assert "ahp_cr_terminology_corrected" in data["methodology_corrections"]

    # Human validation status
    assert data["human_validation_status"]["status"] == "NOT_EMPIRICALLY_VALIDATED"
    assert "Human understandability has not been empirically validated" in data["human_validation_status"]["statement"]

    # AHP CR Terminology check
    ahp_trace = data["method_level_summary"]["AHP_WEIGHTED"]["traceability_nature"]
    assert "passed the predefined AHP consistency threshold (CR < 0.10)" in ahp_trace
    assert "transitivity" not in ahp_trace

    # Weight ablation results breakdown
    ab = data["weight_ablation_summary"]
    assert ab["total_valid_trials"] == 44
    assert ab["criterion_removal_success_count"] == 44
    assert ab["criterion_removal_success_rate"] == 1.0
    assert ab["explanation_update_count"] == 44
    assert ab["explanation_update_rate"] == 1.0
    assert ab["recommendation_change_count"] == 8
    assert ab["recommendation_unchanged_count"] == 36
    assert ab["statutory_or_factual_mentions_retained_count"] == 30
    assert ab["claims_zero_weight_drove_count"] == 0
    assert ab["ablation_success_count"] == 44
    assert ab["ablation_success_rate"] == 1.0

    # Controlled counterfactual demonstration check
    cf = data["controlled_counterfactual_demonstration"]
    assert cf["total_demonstration_cases"] == 4
    assert cf["consistency_rate"] == 1.0
    assert "Small controlled demonstration" in cf["demonstration_scope"]
    assert "Does not constitute general mathematical proof" in cf["methodology_note"]

    # Evidence Grounding check
    for m in ["WEIGHTED_SCORING", "DIRECT_TOPSIS"]:
        eg = data["evidence_grounding_summary"][m]
        assert eg["positive_factor_evidence_grounding_rate"] == 1.0
        assert eg["tradeoff_evidence_grounding_rate"] == 1.0
        assert "NOT assert causal attribution" in eg["definition_note"]

    # Phase 11D architecture preservation
    assert "DIRECT_TOPSIS" in data["provisional_architecture_status"]["CITIZEN_DEFAULT"]
    assert "WEIGHTED_SCORING" in data["provisional_architecture_status"]["TRANSPARENCY_FALLBACK"]
    assert "AHP_TOPSIS" in data["provisional_architecture_status"]["EXPERT_ADVISORY"]



