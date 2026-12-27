"""
Dak Nivesh — Comprehensive Research Evaluation Runner.
Executes the empirical benchmark suite across 18 diverse citizen scenarios
evaluating all 4 canonical MCDM configurations:
  1. WEIGHTED_SCORING (Baseline Normalized Weights + Additive Weighted Scoring)
  2. AHP_WEIGHTED     (AHP Preference Weights + Additive Weighted Scoring)
  3. DIRECT_TOPSIS    (Baseline Normalized Weights + TOPSIS Vector Ideal Closeness)
  4. AHP_TOPSIS       (AHP Preference Weights + TOPSIS Vector Ideal Closeness)

Evaluates:
  - Fair comparison across identical upstream candidate pools
  - Cross-algorithm winner consensus and Spearman rank correlations (safeguarded for n >= 3)
  - Simplex sensitivity analysis under ±5% and ±10% weight perturbations
  - Methodological divergence case detection and structured explanations
  - Automatic export of machine-readable research artifacts to research_results/

FOR RESEARCH AND EVALUATION USE ONLY.
Completely decoupled from the single-output customer recommendation contract.
"""
from datetime import date
from pathlib import Path
import sys
import time

# Ensure repository root is on sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.recommendation_contract import RecommendationEngine
from src.dak_nivesh.research import (
    ResearchComparisonEngine,
    ResearchEvaluationEngine,
    SCENARIO_CATALOG,
    ResearchEvaluationBatchResult,
)


def main():
    print("=" * 105)
    print("DAK NIVESH — MCDM RESEARCH EVALUATION & PUBLICATION-GRADE BENCHMARK REPORT")
    print("Empirical comparison across 18 realistic citizen scenarios and 4 canonical MCDM configurations")
    print("Strictly decoupled from customer-facing single recommendation contract")
    print("=" * 105)

    t0 = time.perf_counter()
    print("\n[1/4] Initializing Policy Repository and ingesting all 27 government schemes...")
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo,
    )
    engine = TemporalPolicyEngine(repo)
    rec_engine = RecommendationEngine(engine=engine)
    comp_engine = ResearchComparisonEngine(recommendation_engine=rec_engine)
    eval_engine = ResearchEvaluationEngine(comparison_engine=comp_engine)

    print(f"[2/4] Executing batch evaluation across {len(SCENARIO_CATALOG)} benchmark scenarios...")
    output_dir = Path("research_results")
    batch_res: ResearchEvaluationBatchResult = eval_engine.evaluate_catalog(
        scenarios=SCENARIO_CATALOG,
        run_sensitivity=True,
        export_artifacts=True,
        output_dir=output_dir,
    )
    total_elapsed = time.perf_counter() - t0

    print(f"[3/4] Batch evaluation complete in {total_elapsed:.2f}s. Artifacts exported to {output_dir.resolve()}.")

    # =========================================================================
    # TABLE 1: Algorithm Characteristics
    # =========================================================================
    print("\n" + "=" * 105)
    print("TABLE 1: ALGORITHM METHODOLOGICAL CHARACTERISTICS")
    print("=" * 105)
    t1_header = f"{'Algorithm Key':<18} {'Weight Method':<20} {'Ranking Method':<22} {'Input Burden':<14} {'Complexity':<14} {'Interpretability'}"
    print(t1_header)
    print("-" * 105)
    for k, m in batch_res.aggregate_metrics.items():
        wm = "Direct Normalized" if "AHP" not in k else "Pairwise Reciprocal"
        rm = "Simple Additive" if "TOPSIS" not in k else "Compromise Vector"
        print(f"{k:<18} {wm:<20} {rm:<22} {m.input_burden:<14} {m.computational_complexity:<14} {m.interpretability}")
    print("-" * 105)

    # =========================================================================
    # TABLE 2: Scenario-Level Winners & Pool Sizes
    # =========================================================================
    print("\n" + "=" * 105)
    print("TABLE 2: SCENARIO-LEVEL ALGORITHM WINNERS & CANDIDATE POOL SIZES")
    print("=" * 105)
    t2_header = f"{'Scenario ID':<33} {'Pool (n)':<10} {'WS Winner':<14} {'AHP_WS':<14} {'DIR_TOP':<14} {'AHP_TOP':<14} {'Consensus'}"
    print(t2_header)
    print("-" * 105)
    for sc_id, sc_comp in batch_res.scenario_comparisons.items():
        ws_w = sc_comp.algorithm_results.get("WEIGHTED_SCORING")
        ahp_ws_w = sc_comp.algorithm_results.get("AHP_WEIGHTED")
        dir_top_w = sc_comp.algorithm_results.get("DIRECT_TOPSIS")
        ahp_top_w = sc_comp.algorithm_results.get("AHP_TOPSIS")

        ws_str = ws_w.winner_scheme_id if (ws_w and ws_w.is_applicable and ws_w.winner_scheme_id) else "N/A"
        ahp_ws_str = ahp_ws_w.winner_scheme_id if (ahp_ws_w and ahp_ws_w.is_applicable and ahp_ws_w.winner_scheme_id) else "N/A"
        dir_top_str = dir_top_w.winner_scheme_id if (dir_top_w and dir_top_w.is_applicable and dir_top_w.winner_scheme_id) else "N/A"
        ahp_top_str = ahp_top_w.winner_scheme_id if (ahp_top_w and ahp_top_w.is_applicable and ahp_top_w.winner_scheme_id) else "N/A"

        pool_sz = len(sc_comp.suitable_candidate_scheme_ids)
        c_win = sc_comp.consensus_winner or "NONE"
        print(f"{sc_id:<33} {pool_sz:<10} {ws_str:<14} {ahp_ws_str:<14} {dir_top_str:<14} {ahp_top_str:<14} {c_win}")

    print("-" * 105)
    print(f"Upstream Fair Comparison Verification: {'ALL IDENTICAL (PASS)' if batch_res.fair_comparison_all_passed else 'MISMATCH (FAIL)'}")
    print(f"Candidate Pool Distribution: {batch_res.candidate_pool_distribution}")

    # =========================================================================
    # TABLE 3: Aggregate Performance and Consensus
    # =========================================================================
    print("\n" + "=" * 105)
    print("TABLE 3: AGGREGATE PERFORMANCE, APPLICABILITY, AND CONSENSUS")
    print("=" * 105)
    t3_header = f"{'Algorithm Key':<18} {'Applicable':<12} {'Applicability %':<16} {'Consensus Rate':<16} {'Disagreement %':<16} {'Mean Rank (All)'}"
    print(t3_header)
    print("-" * 105)
    for k, m in batch_res.aggregate_metrics.items():
        print(f"{k:<18} {m.applicable_scenarios_count:<12} {m.applicability_rate:<16.1%} {m.consensus_agreement_rate:<16.1%} {m.disagreement_rate:<16.1%} {m.average_rank_all_candidates:.2f}")
    print("-" * 105)

    # =========================================================================
    # TABLE 4: Sensitivity & Robustness Analysis (Simplex Perturbation)
    # =========================================================================
    print("\n" + "=" * 105)
    print("TABLE 4: SENSITIVITY & ROBUSTNESS (Simplex Perturbation at ±5% and ±10%)")
    print("=" * 105)
    t4_header = f"{'Algorithm Key':<18} {'Winner Stability %':<20} {'Full-Rank Stability %':<23} {'Rank Shift Only %':<20} {'Mean Displacement'}"
    print(t4_header)
    print("-" * 105)
    for k, m in batch_res.aggregate_metrics.items():
        print(f"{k:<18} {m.winner_stability_rate:<20.1%} {m.full_ranking_stability_rate:<23.1%} {m.rank_changed_winner_unchanged_rate:<20.1%} {m.mean_rank_displacement_under_perturbation:.4f}")
    print("-" * 105)

    # =========================================================================
    # TABLE 5: Methodological Divergence Cases
    # =========================================================================
    print("\n" + "=" * 105)
    print("TABLE 5: METHODOLOGICAL DIVERGENCE CASES & SYSTEM EXPLANATIONS")
    print("=" * 105)
    t5_header = f"{'Scenario ID':<33} {'Divergence Type':<24} {'Agreement':<12} {'Primary Driver & Explanation'}"
    print(t5_header)
    print("-" * 105)
    for d in batch_res.divergence_cases:
        if d["divergence_type"] != "UNIVERSAL_AGREEMENT":
            agr_str = f"{d['agreement_ratio']:.1%}"
            print(f"{d['scenario_id']:<33} {d['divergence_type']:<24} {agr_str:<12} {d['explanation']}")
    print("-" * 105)

    # =========================================================================
    # Production Strategy Recommendation
    # =========================================================================
    ev = batch_res.selection_evidence
    print("\n" + "=" * 105)
    print("FORMAL PRODUCTION RECOMMENDATION STRATEGY DECISION")
    print("=" * 105)
    print(f"Recommendation: {ev.production_strategy_recommendation}")
    print(f"\nGround Truth Limitation Notice:")
    print(f"  {ev.ground_truth_limitation_notice}")
    print("=" * 105)


if __name__ == "__main__":
    main()
