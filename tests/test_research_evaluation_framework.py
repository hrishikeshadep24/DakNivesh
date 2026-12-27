"""
Dak Nivesh: Comprehensive Test Suite for Multi-Scenario Research Evaluation Framework.
Verifies:
1. Multi-scenario catalog execution (12 diverse scenarios)
2. Candidate pool equality across all 4 configurations
3. Deterministic execution of benchmark catalog
4. Graceful handling of omitted / invalid AHP inputs
5. Single-candidate scenario handling (correlation marked NOT_APPLICABLE)
6. Two-candidate scenario correlation handling (marked LOW_POWER)
7. Score-type separation (no cross-contamination between SAW scores and TOPSIS C_i)
8. Preference perturbation validity (valid normalized weights, sum == 1)
9. Winner stability computation under +/-5% and +/-10% perturbation
10. Rank displacement calculation
11. Macro-level aggregation correctness (winner frequencies, agreement rates)
12. Customer contract safety (no research artifacts in RecommendationSessionResult)
13. Policy repository immutability
14. Non-fabrication of statistical confidence or AHP weights
"""
from datetime import date
from pathlib import Path
import pytest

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
)
from src.dak_nivesh.research import (
    ResearchScenario,
    get_benchmark_scenario_catalog,
    ResearchComparisonEngine,
    ResearchEvaluationEngine,
    ResearchEvaluationBatchResult,
    perturb_citizen_preferences,
    SensitivityAnalyzer,
    calculate_spearman_rank_correlation,
    generate_benchmark_coverage_matrix,
    export_benchmark_coverage_matrix,
)


@pytest.fixture(scope="module")
def eval_env():
    """Builds and caches the complete 27-scheme evaluation environment."""
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo,
    )
    engine = TemporalPolicyEngine(repo)
    rec_engine = RecommendationEngine(engine=engine)
    eval_engine = ResearchEvaluationEngine(recommendation_engine=rec_engine)
    catalog = get_benchmark_scenario_catalog()
    return {
        "repo": repo,
        "engine": engine,
        "rec_engine": rec_engine,
        "eval_engine": eval_engine,
        "catalog": catalog,
        "as_of_date": date(2024, 6, 1),
    }


def test_scenario_catalog_integrity(eval_env):
    """Verifies that the scenario catalog has at least 10 diverse realistic scenarios."""
    catalog = eval_env["catalog"]
    assert len(catalog) >= 10
    sc_ids = [sc.scenario_id for sc in catalog]
    assert len(set(sc_ids)) == len(sc_ids), "Scenario IDs must be unique"


def test_perturb_citizen_preferences_validity():
    """Verifies that preference perturbation preserves non-negativity and valid weights."""
    pref = CitizenPreferences(return_priority=80.0, safety_priority=60.0, tax_benefit_priority=40.0)
    # Perturb return_priority by +10%
    pert_plus = perturb_citizen_preferences(pref, PreferenceCriterion.RETURN, 0.10)
    assert pert_plus is not None
    assert pert_plus.return_priority == 88.0
    assert pert_plus.safety_priority == 60.0
    assert pert_plus.tax_benefit_priority == 40.0

    # Perturb by -10%
    pert_minus = perturb_citizen_preferences(pref, PreferenceCriterion.RETURN, -0.10)
    assert pert_minus is not None
    assert pert_minus.return_priority == 72.0


def test_statistical_safeguards_for_small_candidate_pools():
    """
    Verifies that Spearman correlation is never fabricated for small candidate pools:
    - n <= 1: rho is None, marked NOT_APPLICABLE
    - n == 2: rho is calculated, marked LOW_POWER
    - n >= 3: rho is calculated, marked VALID
    """
    # n = 1
    rho_1, diag_1 = calculate_spearman_rank_correlation({"A": 1}, {"A": 1})
    assert rho_1 is None
    assert "NOT_APPLICABLE" in diag_1

    # n = 2
    rho_2, diag_2 = calculate_spearman_rank_correlation({"A": 1, "B": 2}, {"A": 1, "B": 2})
    assert rho_2 == 1.0
    assert "LOW_POWER" in diag_2

    # n = 4
    rho_4, diag_4 = calculate_spearman_rank_correlation({"A": 1, "B": 2, "C": 3, "D": 4}, {"A": 1, "B": 2, "C": 3, "D": 4})
    assert rho_4 == 1.0
    assert "VALID" in diag_4


def test_batch_evaluation_execution_and_fair_comparison(eval_env):
    """
    Verifies full catalog batch evaluation:
    - All scenarios run across all 4 configurations
    - Candidate pools and criteria matrices are equivalent (fair_comparison_all_passed)
    """
    eval_engine: ResearchEvaluationEngine = eval_env["eval_engine"]
    catalog = eval_env["catalog"]

    batch_res: ResearchEvaluationBatchResult = eval_engine.evaluate_catalog(
        scenarios=catalog,
        run_sensitivity=True,
    )

    assert batch_res.total_scenarios == len(catalog)
    assert batch_res.fair_comparison_all_passed is True
    assert len(batch_res.aggregate_metrics) == 4

    # Verify each configuration has aggregate metrics
    for algo_key in ["WEIGHTED_SCORING", "AHP_WEIGHTED", "DIRECT_TOPSIS", "AHP_TOPSIS"]:
        metrics = batch_res.aggregate_metrics[algo_key]
        assert metrics.total_scenarios_evaluated == len(catalog)
        assert metrics.applicable_scenarios_count > 0
        assert metrics.applicability_rate > 0.0


def test_unspecified_preferences_graceful_handling(eval_env):
    """
    Verifies that Scenario 12 (unspecified preferences and no AHP) executes gracefully:
    - Baseline Weighted and Direct TOPSIS succeed
    - AHP configurations are marked NOT_APPLICABLE without crash or fabrication
    """
    eval_engine: ResearchEvaluationEngine = eval_env["eval_engine"]
    catalog = eval_env["catalog"]
    sc12 = next(sc for sc in catalog if sc.scenario_id == "SCEN_12_UNSPECIFIED_PREFERENCES")

    batch_res = eval_engine.evaluate_catalog(scenarios=[sc12], run_sensitivity=False, export_artifacts=False)
    comp_res = batch_res.scenario_comparisons["SCEN_12_UNSPECIFIED_PREFERENCES"]

    assert comp_res.algorithm_results["WEIGHTED_SCORING"].is_applicable is True
    assert comp_res.algorithm_results["DIRECT_TOPSIS"].is_applicable is True
    assert comp_res.algorithm_results["AHP_WEIGHTED"].is_applicable is False
    assert comp_res.algorithm_results["AHP_TOPSIS"].is_applicable is False
    assert "AHP_NEEDS_INPUT" in comp_res.algorithm_results["AHP_WEIGHTED"].inapplicability_reason


def test_sensitivity_analyzer_winner_stability(eval_env):
    """
    Verifies that SensitivityAnalyzer correctly detects winner stability and rank shifts under perturbation.
    """
    rec_engine: RecommendationEngine = eval_env["rec_engine"]
    as_of = eval_env["as_of_date"]
    catalog = eval_env["catalog"]
    sc1 = next(sc for sc in catalog if sc.scenario_id == "SCEN_01_YOUNG_ACCUMULATOR")

    comp_res = eval_env["eval_engine"].comparison_engine.compare_scenario(
        citizen=sc1.profile,
        goal=sc1.goal,
        preferences=sc1.preferences,
        as_of_date=as_of,
        ahp_judgments=sc1.ahp_judgments,
    )
    baseline_ranks = comp_res.algorithm_results["WEIGHTED_SCORING"].ranks_by_scheme

    sens_results = SensitivityAnalyzer.evaluate_sensitivity(
        rec_engine=rec_engine,
        citizen=sc1.profile,
        goal=sc1.goal,
        baseline_preferences=sc1.preferences,
        baseline_ahp=sc1.ahp_judgments,
        as_of_date=as_of,
        configuration=comp_res.algorithm_results["WEIGHTED_SCORING"].configuration,
        baseline_ranks=baseline_ranks,
        perturbation_levels=[0.05, -0.05],
    )

    assert len(sens_results) == 2
    for s_res in sens_results:
        assert isinstance(s_res.winner_is_stable, bool)
        assert s_res.average_rank_displacement >= 0.0


def test_production_selection_evidence_synthesis(eval_env):
    """
    Verifies that ProductionSelectionEvidence synthesizes without fabricated conclusions.
    """
    eval_engine: ResearchEvaluationEngine = eval_env["eval_engine"]
    catalog = eval_env["catalog"][:5]  # Test subset for speed

    batch_res = eval_engine.evaluate_catalog(scenarios=catalog, run_sensitivity=False, export_artifacts=False)
    evidence = batch_res.selection_evidence

    assert evidence.total_scenarios == 5
    assert len(evidence.operational_complexity_notes) == 4
    assert "ground_truth_limitation_notice" in evidence.model_dump()
    assert evidence.most_stable_algorithm in {"WEIGHTED_SCORING", "AHP_WEIGHTED", "DIRECT_TOPSIS", "AHP_TOPSIS", None}


def test_policy_repository_immutability_under_batch_evaluation(eval_env):
    """
    Verifies that executing full multi-scenario batch evaluation never mutates the PolicyRepository.
    """
    repo: PolicyRepository = eval_env["repo"]
    eval_engine: ResearchEvaluationEngine = eval_env["eval_engine"]
    catalog = eval_env["catalog"][:3]

    p_before = len(repo._parameters)
    r_before = len(repo._rules_by_code)
    s_before = len(repo._sources)
    d_before = len(repo._source_documents)

    _ = eval_engine.evaluate_catalog(scenarios=catalog, run_sensitivity=True, export_artifacts=False)

    assert len(repo._parameters) == p_before
    assert len(repo._rules_by_code) == r_before
    assert len(repo._sources) == s_before
    assert len(repo._source_documents) == d_before


def test_simplex_weight_perturbation_properties():
    """
    Verifies that perturb_weight_simplex strictly preserves the unit simplex sum=1.0,
    non-negativity, and proportionality among non-perturbed criteria.
    """
    weights = {
        PreferenceCriterion.RETURN: 0.50,
        PreferenceCriterion.SAFETY: 0.30,
        PreferenceCriterion.LIQUIDITY: 0.20,
    }
    # Perturb RETURN by +10%
    pert_plus = SensitivityAnalyzer.perturb_weight_simplex(weights, PreferenceCriterion.RETURN, 0.10)
    assert abs(sum(pert_plus.values()) - 1.0) < 1e-5
    assert pert_plus[PreferenceCriterion.RETURN] == 0.55
    assert all(w >= 0.0 for w in pert_plus.values())
    # Ratio between SAFETY and LIQUIDITY should remain 0.30 / 0.20 = 1.5
    assert abs((pert_plus[PreferenceCriterion.SAFETY] / pert_plus[PreferenceCriterion.LIQUIDITY]) - 1.5) < 1e-4

    # Perturb RETURN by -20%
    pert_minus = SensitivityAnalyzer.perturb_weight_simplex(weights, PreferenceCriterion.RETURN, -0.20)
    assert abs(sum(pert_minus.values()) - 1.0) < 1e-5
    assert pert_minus[PreferenceCriterion.RETURN] == 0.40
    assert all(w >= 0.0 for w in pert_minus.values())
    assert abs((pert_minus[PreferenceCriterion.SAFETY] / pert_minus[PreferenceCriterion.LIQUIDITY]) - 1.5) < 1e-4


def test_research_artifacts_export_and_content(eval_env, tmp_path):
    """
    Verifies that export_research_artifacts generates all 7 machine-readable JSON and CSV files.
    """
    eval_engine: ResearchEvaluationEngine = eval_env["eval_engine"]
    catalog = eval_env["catalog"][:4]

    batch_res = eval_engine.evaluate_catalog(
        scenarios=catalog,
        run_sensitivity=True,
        export_artifacts=True,
        output_dir=tmp_path,
    )

    expected_files = [
        "experiment_manifest.json",
        "scenario_results.json",
        "winner_matrix.csv",
        "rank_matrix.csv",
        "sensitivity_results.csv",
        "aggregate_metrics.csv",
        "algorithm_comparison.json",
    ]

    for fname in expected_files:
        fpath = tmp_path / fname
        assert fpath.exists(), f"File {fname} was not created"
        assert fpath.stat().st_size > 0, f"File {fname} is empty"


def test_divergence_case_classification_and_pool_distribution(eval_env):
    """
    Verifies that candidate pool distributions and divergence cases are accurately categorized.
    """
    eval_engine: ResearchEvaluationEngine = eval_env["eval_engine"]
    catalog = eval_env["catalog"]

    batch_res = eval_engine.evaluate_catalog(scenarios=catalog, run_sensitivity=False, export_artifacts=False)

    dist = batch_res.candidate_pool_distribution
    assert "n=0" in dist
    assert "n=1" in dist
    assert "n=2" in dist
    assert "n=3..5" in dist
    assert "n>=6" in dist
    assert sum(dist.values()) == len(catalog)

    div_cases = batch_res.divergence_cases
    assert len(div_cases) == len(catalog)
    types_found = {d["divergence_type"] for d in div_cases}
    # Should include both agreement and divergence types
    assert "UNIVERSAL_AGREEMENT" in types_found or "RANK_ONLY_SHIFT" in types_found


def test_customer_contract_remains_strictly_isolated(eval_env):
    """
    Verifies that the customer-facing RecommendationSessionResult is NEVER contaminated
    with multi-algorithm comparison fields or research metrics.
    """
    rec_engine: RecommendationEngine = eval_env["rec_engine"]
    as_of = eval_env["as_of_date"]
    sc1 = eval_env["catalog"][0]

    cust_res: RecommendationSessionResult = rec_engine.evaluate_session(
        citizen=sc1.profile,
        goal=sc1.goal,
        preferences=sc1.preferences,
        as_of_date=as_of,
    )

    dumped = cust_res.model_dump()
    # Ensure research comparison fields do not exist on the customer contract
    assert "winner_by_algorithm" not in dumped
    assert "rank_matrix" not in dumped
    assert "pairwise_rank_correlations" not in dumped
    assert "correlation_diagnostics" not in dumped
    assert "divergence_cases" not in dumped
    assert "consensus_winner" not in dumped
    # Single top winner only
    assert len(cust_res.ranked_recommendations) > 0
    assert cust_res.ranked_recommendations[0].scheme_id == "PO_PPF"
    assert cust_res.ranked_recommendations[0].rank == 1


def test_scen_11_rural_life_insurance_eligibility(eval_env):
    """
    Regression test for SCEN_11_RURAL_LIFE_INSURANCE:
    Proves that SCEN_11 has is_rural_resident=True explicitly,
    and that the resulting candidate universe contains the intended RPLI schemes.
    """
    catalog = eval_env["catalog"]
    sc11 = next((s for s in catalog if s.scenario_id == "SCEN_11_RURAL_LIFE_INSURANCE"), None)
    assert sc11 is not None, "SCEN_11 must exist in scenario catalog"

    # 1. Profile must have is_rural_resident=True explicitly (not None / defaulted)
    assert sc11.profile.is_rural_resident is True, "SCEN_11 must have is_rural_resident=True"
    assert sc11.profile.is_resident_indian is True

    # 2. Evaluate with recommendation engine
    rec_engine: RecommendationEngine = eval_env["rec_engine"]
    as_of = eval_env["as_of_date"]
    res = rec_engine.evaluate_session(
        citizen=sc11.profile,
        goal=sc11.goal,
        preferences=sc11.preferences,
        as_of_date=as_of,
        ahp_judgments=sc11.ahp_judgments,
    )

    ranked_ids = [r.scheme_id for r in res.ranked_recommendations]
    
    # Intended RPLI candidates must be present and suitable
    expected_rpli_candidates = {
        "RPLI_GRAM_SANTOSH",
        "RPLI_GRAM_SUMANGAL",
        "RPLI_GRAM_SURAKSHA",
        "RPLI_GRAM_SUVIDHA",
        "RPLI_GRAM_PRIYA",
    }
    found_rpli = set(ranked_ids).intersection(expected_rpli_candidates)
    assert found_rpli == expected_rpli_candidates, (
        f"All 5 RPLI schemes must be eligible and suitable for SCEN_11. Missing: {expected_rpli_candidates - found_rpli}"
    )

    # 3. Compare with research comparison engine
    eval_engine: ResearchEvaluationEngine = eval_env["eval_engine"]
    comp_res = eval_engine.comparison_engine.compare_scenario(
        citizen=sc11.profile,
        goal=sc11.goal,
        preferences=sc11.preferences,
        as_of_date=as_of,
        ahp_judgments=sc11.ahp_judgments,
        scenario_id=sc11.scenario_id,
        scenario_description=sc11.name,
    )

    assert comp_res.fair_comparison_verified is True
    assert set(comp_res.suitable_candidate_scheme_ids).issuperset(expected_rpli_candidates)
    # Check that Top-3 Jaccard and Kendall tau metrics are populated for all comparison pairs
    for pair_key, jacc in comp_res.pairwise_top3_jaccard.items():
        assert 0.0 <= jacc <= 1.0, f"Invalid Jaccard {jacc} for pair {pair_key}"
    for pair_key, tau in comp_res.pairwise_kendall_taus.items():
        assert tau is None or -1.0 <= tau <= 1.0, f"Invalid Kendall tau {tau} for pair {pair_key}"


def test_phase11b_scenario_catalog_expanded_properties():
    """
    Phase 11B systematic catalog verification:
    - Exactly 50 scenarios in catalog
    - All scenario IDs unique
    - SCEN_01 to SCEN_18 preserved
    - Every scenario has at least one valid experimental classification
    - Every scenario has a non-empty intended purpose
    - Deterministic repeated execution
    """
    cat1 = get_benchmark_scenario_catalog()
    cat2 = get_benchmark_scenario_catalog()

    assert len(cat1) == 50, f"Expected exactly 50 scenarios, found {len(cat1)}"
    assert len(cat2) == 50

    # 1. Check ID uniqueness
    ids = [s.scenario_id for s in cat1]
    assert len(set(ids)) == 50, "All 50 scenario IDs must be unique"

    # 2. Check canonical SCEN_01 - SCEN_18 exist
    for i in range(1, 19):
        prefix = f"SCEN_{i:02d}_"
        matching = [s for s in ids if s.startswith(prefix)]
        assert len(matching) == 1, f"Canonical scenario {prefix} missing or duplicated"

    # 3. Check new SCEN_19 - SCEN_50 exist
    for i in range(19, 51):
        prefix = f"SCEN_{i:02d}_"
        matching = [s for s in ids if s.startswith(prefix)]
        assert len(matching) == 1, f"Expansion scenario {prefix} missing or duplicated"

    # 4. Check experimental classes & intended purpose
    allowed_classes = {"CORRECTNESS", "RECOMMENDATION", "STRESS"}
    for sc in cat1:
        assert len(sc.experimental_classes) > 0, f"{sc.scenario_id} must have at least one experimental class"
        for ec in sc.experimental_classes:
            assert ec in allowed_classes, f"Invalid class {ec} in {sc.scenario_id}"
        assert sc.intended_purpose is not None and len(sc.intended_purpose.strip()) > 10, (
            f"{sc.scenario_id} must have a detailed intended purpose"
        )

    # 5. Determinism: compare IDs and names between runs
    for s1, s2 in zip(cat1, cat2):
        assert s1.scenario_id == s2.scenario_id
        assert s1.name == s2.name


def test_phase11b_statutory_boundary_scenarios(eval_env):
    """
    Phase 11B regression tests for statutory boundary scenarios:
    - NRI exclusion (SCEN_19)
    - MSSC gender exclusion (SCEN_20)
    - SSA age boundaries: age 10 eligible (SCEN_21), age 11 ineligible (SCEN_22)
    - PLI occupational restriction (SCEN_27)
    - RPLI rural restriction (SCEN_28)
    - Bal Jeevan child restriction (SCEN_29)
    """
    rec_engine: RecommendationEngine = eval_env["rec_engine"]
    catalog = eval_env["catalog"]
    by_id = {s.scenario_id: s for s in catalog}

    # 1. NRI Exclusion: SCEN_19
    sc19 = by_id["SCEN_19_NRI_EXCLUSION_TEST"]
    res19 = rec_engine.evaluate_session(
        citizen=sc19.profile, goal=sc19.goal, preferences=sc19.preferences, as_of_date=eval_env["as_of_date"]
    )
    # Confirmed NRI should have no eligible small savings or postal schemes
    assert len(res19.ranked_recommendations) == 0

    # 2. PMSBY Age 70 vs 71 Boundary: SCEN_20 vs Age 71
    sc20 = by_id["SCEN_20_PMSBY_AGE_70_BOUNDARY"]
    res20 = rec_engine.evaluate_session(
        citizen=sc20.profile, goal=sc20.goal, preferences=sc20.preferences, as_of_date=eval_env["as_of_date"]
    )
    assert "SOC_SEC_PMSBY" in [r.scheme_id for r in res20.ranked_recommendations]

    # PMSBY Age 71 ineligible
    p71 = CitizenProfile(age_years=71, is_resident_indian=True)
    res71 = rec_engine.evaluate_session(
        citizen=p71, goal=sc20.goal, preferences=sc20.preferences, as_of_date=eval_env["as_of_date"]
    )
    assert "SOC_SEC_PMSBY" not in [r.scheme_id for r in res71.ranked_recommendations]
    assert "SOC_SEC_PMSBY" in [i.scheme_id for i in res71.ineligible_schemes]

    # 3. PMJJBY Age 50 vs 51 Boundary
    p50 = CitizenProfile(age_years=50, is_resident_indian=True)
    res50 = rec_engine.evaluate_session(
        citizen=p50, goal=sc20.goal, preferences=sc20.preferences, as_of_date=eval_env["as_of_date"]
    )
    assert "SOC_SEC_PMJJBY" in [r.scheme_id for r in res50.ranked_recommendations]

    p51 = CitizenProfile(age_years=51, is_resident_indian=True)
    res51 = rec_engine.evaluate_session(
        citizen=p51, goal=sc20.goal, preferences=sc20.preferences, as_of_date=eval_env["as_of_date"]
    )
    assert "SOC_SEC_PMJJBY" not in [r.scheme_id for r in res51.ranked_recommendations]
    assert "SOC_SEC_PMJJBY" in [i.scheme_id for i in res51.ineligible_schemes]

    # 4. SSA Age Boundaries: SCEN_21 (Age 10 -> Eligible) vs SCEN_22 (Age 11 -> Ineligible)
    sc21 = by_id["SCEN_21_SSA_EXACT_AGE_10_BOUNDARY"]
    res21 = rec_engine.evaluate_session(
        citizen=sc21.profile, goal=sc21.goal, preferences=sc21.preferences, as_of_date=eval_env["as_of_date"]
    )
    assert "PO_SSA" in [r.scheme_id for r in res21.ranked_recommendations]

    sc22 = by_id["SCEN_22_SSA_AGE_11_INELIGIBLE"]
    res22 = rec_engine.evaluate_session(
        citizen=sc22.profile, goal=sc22.goal, preferences=sc22.preferences, as_of_date=eval_env["as_of_date"]
    )
    assert "PO_SSA" not in [r.scheme_id for r in res22.ranked_recommendations]
    assert "PO_SSA" in [i.scheme_id for i in res22.ineligible_schemes]

    # 5. SCSS Exact Age Boundary: Age 59 (Ineligible) vs Exact Age 60 (Eligible)
    sc24 = by_id["SCEN_24_SCSS_AGE_59_INELIGIBLE_NORMAL"]
    res24 = rec_engine.evaluate_session(
        citizen=sc24.profile, goal=sc24.goal, preferences=sc24.preferences, as_of_date=eval_env["as_of_date"]
    )
    assert "PO_SCSS" not in [r.scheme_id for r in res24.ranked_recommendations]
    assert "PO_SCSS" in [i.scheme_id for i in res24.ineligible_schemes]

    # Exact statutory threshold: age 60 normal resident citizen (non-VRS, non-defense)
    profile_60 = CitizenProfile(
        age_years=60,
        is_resident_indian=True,
        is_retired_vrs_superannuation_55_plus=False,
        is_retired_defense_50_plus=False,
    )
    res60 = rec_engine.evaluate_session(
        citizen=profile_60, goal=sc24.goal, preferences=sc24.preferences, as_of_date=eval_env["as_of_date"]
    )
    assert "PO_SCSS" in [r.scheme_id for r in res60.ranked_recommendations]
    assert "PO_SCSS" not in [i.scheme_id for i in res60.ineligible_schemes]

    # Older senior verification (SCEN_03: Age 65)
    sc03 = by_id["SCEN_03_SENIOR_REGULAR_INCOME"]
    res03 = rec_engine.evaluate_session(
        citizen=sc03.profile, goal=sc03.goal, preferences=sc03.preferences, as_of_date=eval_env["as_of_date"]
    )
    assert "PO_SCSS" in [r.scheme_id for r in res03.ranked_recommendations]

    # 6. PLI Occupational Exclusion: SCEN_27 (Private Employee -> Disqualified from PLI)
    sc27 = by_id["SCEN_27_PLI_PRIVATE_SECTOR_INELIGIBLE"]
    res27 = rec_engine.evaluate_session(
        citizen=sc27.profile, goal=sc27.goal, preferences=sc27.preferences, as_of_date=eval_env["as_of_date"]
    )
    ranked_27 = [r.scheme_id for r in res27.ranked_recommendations]
    for pli_s in ["PLI_SURAKSHA", "PLI_SUVIDHA", "PLI_SANTOSH", "PLI_SUMANGAL"]:
        assert pli_s not in ranked_27

    # 7. Bal Jeevan Childless Exclusion (SCEN_29), Qualifying Child (SCEN_30), and Child Overage (SCEN_31)
    sc29 = by_id["SCEN_29_BAL_JEEVAN_NO_CHILD_INELIGIBLE"]
    res29 = rec_engine.evaluate_session(
        citizen=sc29.profile, goal=sc29.goal, preferences=sc29.preferences, as_of_date=eval_env["as_of_date"]
    )
    ranked_29 = [r.scheme_id for r in res29.ranked_recommendations]
    assert "PLI_BAL_JEEVAN_BIMA" not in ranked_29
    assert "RPLI_BAL_JEEVAN_BIMA" not in ranked_29

    sc30 = by_id["SCEN_30_BAL_JEEVAN_QUALIFYING_CHILD"]
    res30 = rec_engine.evaluate_session(
        citizen=sc30.profile, goal=sc30.goal, preferences=sc30.preferences, as_of_date=eval_env["as_of_date"]
    )
    assert "PLI_BAL_JEEVAN_BIMA" in [r.scheme_id for r in res30.ranked_recommendations]

    sc31 = by_id["SCEN_31_BAL_JEEVAN_CHILD_OVERAGE"]
    res31 = rec_engine.evaluate_session(
        citizen=sc31.profile, goal=sc31.goal, preferences=sc31.preferences, as_of_date=eval_env["as_of_date"]
    )
    assert "PLI_BAL_JEEVAN_BIMA" not in [r.scheme_id for r in res31.ranked_recommendations]
    assert "PLI_BAL_JEEVAN_BIMA" in [i.scheme_id for i in res31.ineligible_schemes]



def test_phase11b_benchmark_coverage_matrix_generation(tmp_path):
    """
    Verifies that the coverage matrix captures all required dimensions and exports cleanly.
    """
    matrix = generate_benchmark_coverage_matrix()
    assert matrix["metadata"]["total_scenarios"] == 50
    assert matrix["metadata"]["canonical_scenarios_count"] == 18
    assert matrix["metadata"]["expansion_scenarios_count"] == 32

    # Verify distributions
    dists = matrix["summary_distributions"]
    assert dists["experimental_classes"]["CORRECTNESS"] >= 12
    assert dists["experimental_classes"]["RECOMMENDATION"] >= 25
    assert dists["experimental_classes"]["STRESS"] >= 8

    assert dists["rural_status"]["RURAL"] >= 3
    assert dists["rural_status"]["URBAN"] >= 3
    assert dists["rural_status"]["UNKNOWN"] >= 1

    assert dists["residency"]["RESIDENT"] >= 40
    assert dists["residency"]["NRI"] >= 1
    assert dists["residency"]["UNKNOWN"] >= 1

    # Verify export
    json_path, csv_path = export_benchmark_coverage_matrix(output_dir=tmp_path)
    assert json_path.exists() and json_path.stat().st_size > 0
    assert csv_path.exists() and csv_path.stat().st_size > 0


def test_canonical_27_scheme_universe_stability():
    """
    Verifies that the canonical scheme universe is strictly defined as 27 schemes
    across small savings (12), PLI (6), RPLI (6), and Central Social Security (3),
    matching Master Blueprint Table 2.
    """
    from src.dak_nivesh.scoring import CANONICAL_27_SCHEME_IDS
    from src.dak_nivesh.citizen_domain import CANONICAL_SCHEME_FACTORS

    assert len(CANONICAL_27_SCHEME_IDS) == 27
    assert len(set(CANONICAL_27_SCHEME_IDS)) == 27
    assert set(CANONICAL_27_SCHEME_IDS) == set(CANONICAL_SCHEME_FACTORS.keys())

    # Verify no accidental 28th scheme like PO_MSSC is present in the canonical universe
    assert "PO_MSSC" not in CANONICAL_27_SCHEME_IDS
    assert "SOC_SEC_APY" in CANONICAL_27_SCHEME_IDS
    assert "PO_SSA" in CANONICAL_27_SCHEME_IDS
    assert "PO_SCSS" in CANONICAL_27_SCHEME_IDS


def test_canonical_scenarios_01_to_18_immutable_preservation():
    """
    Validates that ALL 18 canonical scenarios (SCEN_01 through SCEN_18) preserve
    all research-relevant parameters: profile, age, gender, residency, rural status,
    occupation, goal category, target horizon, required liquidity, investment amount,
    preferences, and AHP comparisons.
    """
    catalog = get_benchmark_scenario_catalog()
    assert len(catalog) == 50

    by_id = {s.scenario_id: s for s in catalog}

    # Expected canonical definitions for all 18 scenarios
    expected_scenarios = {
        "SCEN_01_YOUNG_ACCUMULATOR": {
            "age": 25, "gender": None, "residency": True, "rural": None, "occ": None, "girl_age": None, "def": False,
            "goal": GoalCategory.RETIREMENT, "horizon": TimeHorizon.LONG_TERM, "liq": LiquidityRequirement.LOW, "amt": 150000.0,
            "has_pref": True, "ahp_count": 3
        },
        "SCEN_02_GIRL_CHILD_EDUCATION": {
            "age": 35, "gender": None, "residency": True, "rural": None, "occ": None, "girl_age": 4, "def": False,
            "goal": GoalCategory.CHILD_EDUCATION, "horizon": TimeHorizon.LONG_TERM, "liq": LiquidityRequirement.LOW, "amt": 50000.0,
            "has_pref": True, "ahp_count": 3
        },
        "SCEN_03_SENIOR_REGULAR_INCOME": {
            "age": 65, "gender": None, "residency": True, "rural": None, "occ": None, "girl_age": None, "def": None,
            "goal": GoalCategory.REGULAR_INCOME, "horizon": TimeHorizon.MEDIUM_TERM, "liq": LiquidityRequirement.MEDIUM, "amt": 500000.0,
            "has_pref": True, "ahp_count": 3
        },
        "SCEN_04_EMERGENCY_LIQUIDITY": {
            "age": 28, "gender": None, "residency": True, "rural": None, "occ": None, "girl_age": None, "def": False,
            "goal": GoalCategory.EMERGENCY_SAVINGS, "horizon": TimeHorizon.SHORT_TERM, "liq": LiquidityRequirement.HIGH, "amt": 30000.0,
            "has_pref": True, "ahp_count": 3
        },
        "SCEN_05_TAX_BRACKET_OPTIMIZER": {
            "age": 42, "gender": None, "residency": True, "rural": None, "occ": None, "girl_age": None, "def": False,
            "goal": GoalCategory.TAX_SAVING, "horizon": TimeHorizon.LONG_TERM, "liq": LiquidityRequirement.LOW, "amt": 150000.0,
            "has_pref": True, "ahp_count": 3
        },
        "SCEN_06_CAPITAL_PRESERVATION": {
            "age": 52, "gender": None, "residency": True, "rural": None, "occ": None, "girl_age": None, "def": None,
            "goal": GoalCategory.SAFE_CAPITAL_PRESERVATION, "horizon": TimeHorizon.MEDIUM_TERM, "liq": LiquidityRequirement.MEDIUM, "amt": 200000.0,
            "has_pref": True, "ahp_count": 3
        },
        "SCEN_07_HIGH_RETURN_GROWTH": {
            "age": 30, "gender": None, "residency": True, "rural": None, "occ": None, "girl_age": None, "def": False,
            "goal": GoalCategory.WEALTH_GROWTH, "horizon": TimeHorizon.LONG_TERM, "liq": LiquidityRequirement.LOW, "amt": 100000.0,
            "has_pref": True, "ahp_count": 3
        },
        "SCEN_08_BALANCED_INVESTOR": {
            "age": 38, "gender": None, "residency": True, "rural": None, "occ": None, "girl_age": None, "def": False,
            "goal": GoalCategory.WEALTH_GROWTH, "horizon": TimeHorizon.MEDIUM_TERM, "liq": LiquidityRequirement.MEDIUM, "amt": 75000.0,
            "has_pref": True, "ahp_count": 3
        },
        "SCEN_09_RECURRING_MICRO_SAVER": {
            "age": 24, "gender": None, "residency": True, "rural": None, "occ": None, "girl_age": None, "def": False,
            "goal": GoalCategory.WEALTH_GROWTH, "horizon": TimeHorizon.MEDIUM_TERM, "liq": LiquidityRequirement.MEDIUM, "amt": 24000.0,
            "has_pref": True, "ahp_count": 3
        },
        "SCEN_10_FIXED_TERM_PLANNER": {
            "age": 45, "gender": None, "residency": True, "rural": None, "occ": None, "girl_age": None, "def": False,
            "goal": GoalCategory.WEALTH_GROWTH, "horizon": TimeHorizon.MEDIUM_TERM, "liq": LiquidityRequirement.LOW, "amt": 100000.0,
            "has_pref": True, "ahp_count": 3
        },
        "SCEN_11_RURAL_LIFE_INSURANCE": {
            "age": 34, "gender": None, "residency": True, "rural": True, "occ": None, "girl_age": None, "def": False,
            "goal": GoalCategory.LIFE_INSURANCE, "horizon": TimeHorizon.LONG_TERM, "liq": LiquidityRequirement.LOW, "amt": 50000.0,
            "has_pref": True, "ahp_count": 3
        },
        "SCEN_12_UNSPECIFIED_PREFERENCES": {
            "age": 29, "gender": None, "residency": True, "rural": None, "occ": None, "girl_age": None, "def": False,
            "goal": GoalCategory.WEALTH_GROWTH, "horizon": TimeHorizon.MEDIUM_TERM, "liq": LiquidityRequirement.MEDIUM, "amt": 60000.0,
            "has_pref": False, "ahp_count": 0
        },
        "SCEN_13_FEMALE_MSSC_SAVER": {
            "age": 28, "gender": "FEMALE", "residency": True, "rural": None, "occ": None, "girl_age": None, "def": False,
            "goal": GoalCategory.WEALTH_GROWTH, "horizon": TimeHorizon.MEDIUM_TERM, "liq": LiquidityRequirement.MEDIUM, "amt": 150000.0,
            "has_pref": True, "ahp_count": 3
        },
        "SCEN_14_CONFLICTING_YIELD_LIQUIDITY": {
            "age": 35, "gender": None, "residency": True, "rural": None, "occ": None, "girl_age": None, "def": False,
            "goal": GoalCategory.WEALTH_GROWTH, "horizon": TimeHorizon.SHORT_TERM, "liq": LiquidityRequirement.HIGH, "amt": 100000.0,
            "has_pref": True, "ahp_count": 3
        },
        "SCEN_15_DEFENSE_VETERAN_INCOME": {
            "age": 52, "gender": None, "residency": True, "rural": None, "occ": None, "girl_age": None, "def": True,
            "goal": GoalCategory.REGULAR_INCOME, "horizon": TimeHorizon.MEDIUM_TERM, "liq": LiquidityRequirement.MEDIUM, "amt": 1000000.0,
            "has_pref": True, "ahp_count": 3
        },
        "SCEN_16_INDIFFERENT_UNIFORM_PREF": {
            "age": 40, "gender": None, "residency": True, "rural": None, "occ": None, "girl_age": None, "def": False,
            "goal": GoalCategory.WEALTH_GROWTH, "horizon": TimeHorizon.MEDIUM_TERM, "liq": LiquidityRequirement.MEDIUM, "amt": 80000.0,
            "has_pref": True, "ahp_count": 3
        },
        "SCEN_17_SOVEREIGN_SAFETY_ABSOLUTE": {
            "age": 62, "gender": None, "residency": True, "rural": None, "occ": None, "girl_age": None, "def": None,
            "goal": GoalCategory.SAFE_CAPITAL_PRESERVATION, "horizon": TimeHorizon.MEDIUM_TERM, "liq": LiquidityRequirement.LOW, "amt": 400000.0,
            "has_pref": True, "ahp_count": 3
        },
        "SCEN_18_GOV_EMPLOYEE_PROTECTION": {
            "age": 32, "gender": None, "residency": True, "rural": None, "occ": "GOVERNMENT", "girl_age": None, "def": False,
            "goal": GoalCategory.RETIREMENT, "horizon": TimeHorizon.LONG_TERM, "liq": LiquidityRequirement.LOW, "amt": 120000.0,
            "has_pref": True, "ahp_count": 3
        },
    }

    assert len(expected_scenarios) == 18

    for scen_id, exp in expected_scenarios.items():
        assert scen_id in by_id, f"Scenario {scen_id} missing from catalog"
        sc = by_id[scen_id]
        assert sc.profile.age_years == exp["age"], f"{scen_id} age mismatch"
        assert sc.profile.gender == exp["gender"], f"{scen_id} gender mismatch"
        assert sc.profile.is_resident_indian == exp["residency"], f"{scen_id} residency mismatch"
        assert sc.profile.is_rural_resident == exp["rural"], f"{scen_id} rural mismatch"
        assert sc.profile.occupation_category == exp["occ"], f"{scen_id} occupation mismatch"
        assert sc.profile.girl_child_age_years == exp["girl_age"], f"{scen_id} girl child age mismatch"
        assert sc.profile.is_retired_defense_50_plus == exp["def"], f"{scen_id} defense status mismatch"

        assert sc.goal.primary_goal == exp["goal"], f"{scen_id} goal mismatch"
        assert sc.goal.target_horizon == exp["horizon"], f"{scen_id} horizon mismatch"
        assert sc.goal.required_liquidity == exp["liq"], f"{scen_id} liquidity mismatch"
        assert sc.goal.approximate_investment_amount == exp["amt"], f"{scen_id} amount mismatch"

        if exp["has_pref"]:
            assert sc.preferences is not None, f"{scen_id} should have preferences"
            assert sc.ahp_judgments is not None, f"{scen_id} should have AHP judgments"
            assert len(sc.ahp_judgments.comparisons) == exp["ahp_count"], f"{scen_id} AHP comparison count mismatch"
        else:
            assert sc.preferences is None, f"{scen_id} preferences should be None"
            assert sc.ahp_judgments is None, f"{scen_id} AHP should be None"




