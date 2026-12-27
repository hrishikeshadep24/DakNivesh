"""
Dak Nivesh Research Data Exporter.
Exports deterministic, publication-grade academic artifacts to research_results/:
1. experiment_manifest.json
2. scenario_results.json
3. winner_matrix.csv
4. rank_matrix.csv
5. sensitivity_results.csv
6. aggregate_metrics.csv
7. algorithm_comparison.json

Strictly for academic research and evidence auditing.
Customer-facing recommendation contracts are never exposed to these files.
"""
import csv
import json
from pathlib import Path
from typing import Any, Dict, List

from src.dak_nivesh.research.evaluation_models import (
    ResearchEvaluationBatchResult,
    AlgorithmAggregateMetrics,
    ScenarioSensitivityResult,
)


def export_research_artifacts(
    batch_result: ResearchEvaluationBatchResult,
    output_dir: Path = Path("research_results"),
) -> Dict[str, Path]:
    """
    Exports all batch evaluation artifacts to machine-readable JSON and CSV files.
    Returns a dictionary mapping artifact name to its absolute file path.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    generated_files: Dict[str, Path] = {}

    # 1. experiment_manifest.json
    manifest_path = output_dir / "experiment_manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(batch_result.experiment_manifest, f, indent=2)
    generated_files["experiment_manifest.json"] = manifest_path

    # 2. scenario_results.json
    scenario_json_path = output_dir / "scenario_results.json"
    scenario_data = []
    for sc_id, comp in batch_result.scenario_comparisons.items():
        sc_entry = {
            "scenario_id": sc_id,
            "scenario_description": comp.scenario_description,
            "candidate_count": len(comp.suitable_candidate_scheme_ids),
            "suitable_candidates": comp.suitable_candidate_scheme_ids,
            "winner_by_algorithm": comp.winner_by_algorithm,
            "consensus_winner": comp.consensus_winner,
            "winner_agreement_ratio": comp.winner_agreement_ratio,
            "pairwise_spearman_correlations": comp.pairwise_rank_correlations,
            "correlation_diagnostics": comp.correlation_diagnostics,
            "pairwise_kendall_taus": comp.pairwise_kendall_taus,
            "kendall_diagnostics": comp.kendall_diagnostics,
            "pairwise_top3_jaccard": comp.pairwise_top3_jaccard,
            "fair_comparison_verified": comp.fair_comparison_verified,
        }
        scenario_data.append(sc_entry)

    with open(scenario_json_path, "w", encoding="utf-8") as f:
        json.dump(scenario_data, f, indent=2)
    generated_files["scenario_results.json"] = scenario_json_path

    # 3. winner_matrix.csv
    winner_csv_path = output_dir / "winner_matrix.csv"
    with open(winner_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "scenario_id",
            "candidate_count",
            "weighted_scoring_winner",
            "ahp_weighted_winner",
            "direct_topsis_winner",
            "ahp_topsis_winner",
            "consensus_winner",
            "agreement_ratio",
        ])
        for sc_id, comp in batch_result.scenario_comparisons.items():
            ws_w = comp.algorithm_results.get("WEIGHTED_SCORING")
            ahp_ws_w = comp.algorithm_results.get("AHP_WEIGHTED")
            dir_top_w = comp.algorithm_results.get("DIRECT_TOPSIS")
            ahp_top_w = comp.algorithm_results.get("AHP_TOPSIS")

            writer.writerow([
                sc_id,
                len(comp.suitable_candidate_scheme_ids),
                ws_w.winner_scheme_id if (ws_w and ws_w.is_applicable) else "N/A",
                ahp_ws_w.winner_scheme_id if (ahp_ws_w and ahp_ws_w.is_applicable) else "N/A",
                dir_top_w.winner_scheme_id if (dir_top_w and dir_top_w.is_applicable) else "N/A",
                ahp_top_w.winner_scheme_id if (ahp_top_w and ahp_top_w.is_applicable) else "N/A",
                comp.consensus_winner or "NO_CONSENSUS",
                f"{comp.winner_agreement_ratio:.4f}",
            ])
    generated_files["winner_matrix.csv"] = winner_csv_path

    # 4. rank_matrix.csv
    rank_csv_path = output_dir / "rank_matrix.csv"
    with open(rank_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "scenario_id",
            "scheme_id",
            "rank_weighted_scoring",
            "rank_ahp_weighted",
            "rank_direct_topsis",
            "rank_ahp_topsis",
        ])
        for sc_id, comp in batch_result.scenario_comparisons.items():
            for s_id in comp.suitable_candidate_scheme_ids:
                r_ws = comp.rank_matrix.get(s_id, {}).get("WEIGHTED_SCORING", "N/A")
                r_ahp_ws = comp.rank_matrix.get(s_id, {}).get("AHP_WEIGHTED", "N/A")
                r_top = comp.rank_matrix.get(s_id, {}).get("DIRECT_TOPSIS", "N/A")
                r_ahp_top = comp.rank_matrix.get(s_id, {}).get("AHP_TOPSIS", "N/A")
                writer.writerow([sc_id, s_id, r_ws, r_ahp_ws, r_top, r_ahp_top])
    generated_files["rank_matrix.csv"] = rank_csv_path

    # 5. sensitivity_results.csv
    sens_csv_path = output_dir / "sensitivity_results.csv"
    with open(sens_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "scenario_id",
            "algorithm_key",
            "perturbation_level",
            "baseline_winner",
            "perturbed_winner",
            "winner_is_stable",
            "ranking_is_identical",
            "stability_classification",
            "average_rank_displacement",
            "median_rank_displacement",
            "max_rank_displacement",
        ])
        for sc_id, sens_list in batch_result.scenario_sensitivities.items():
            for s in sens_list:
                writer.writerow([
                    sc_id,
                    s.algorithm_key,
                    f"{s.perturbation_level:+.2f}",
                    s.baseline_winner,
                    s.perturbed_winner,
                    s.winner_is_stable,
                    s.ranking_is_identical,
                    s.stability_classification,
                    f"{s.average_rank_displacement:.4f}",
                    f"{s.median_rank_displacement:.4f}",
                    s.max_rank_displacement,
                ])
    generated_files["sensitivity_results.csv"] = sens_csv_path

    # 6. aggregate_metrics.csv
    agg_csv_path = output_dir / "aggregate_metrics.csv"
    with open(agg_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "algorithm_key",
            "algorithm_name",
            "applicable_count",
            "applicability_rate",
            "consensus_agreement_rate",
            "disagreement_rate",
            "winner_stability_rate",
            "full_ranking_stability_rate",
            "rank_changed_winner_unchanged_rate",
            "winner_changed_rate",
            "mean_rank_displacement",
            "median_rank_displacement",
            "mean_spearman_valid_n",
            "mean_kendall_valid_n",
            "mean_top3_jaccard",
            "input_burden",
            "interpretability",
            "computational_complexity",
        ])
        for k, m in batch_result.aggregate_metrics.items():
            writer.writerow([
                m.algorithm_key,
                m.algorithm_name,
                m.applicable_scenarios_count,
                f"{m.applicability_rate:.4f}",
                f"{m.consensus_agreement_rate:.4f}",
                f"{m.disagreement_rate:.4f}",
                f"{m.winner_stability_rate:.4f}",
                f"{m.full_ranking_stability_rate:.4f}",
                f"{m.rank_changed_winner_unchanged_rate:.4f}",
                f"{m.winner_changed_rate:.4f}",
                f"{m.mean_rank_displacement_under_perturbation:.4f}",
                f"{m.median_rank_displacement_under_perturbation:.4f}",
                f"{m.mean_spearman_valid_n:.4f}" if m.mean_spearman_valid_n is not None else "N/A",
                f"{m.mean_kendall_valid_n:.4f}" if m.mean_kendall_valid_n is not None else "N/A",
                f"{m.mean_top3_jaccard:.4f}" if m.mean_top3_jaccard is not None else "N/A",
                m.input_burden,
                m.interpretability,
                m.computational_complexity,
            ])
    generated_files["aggregate_metrics.csv"] = agg_csv_path

    # 7. algorithm_comparison.json
    comp_json_path = output_dir / "algorithm_comparison.json"
    comp_data = {
        "selection_evidence": batch_result.selection_evidence.model_dump(),
        "candidate_pool_distribution": batch_result.candidate_pool_distribution,
        "divergence_cases": batch_result.divergence_cases,
        "aggregate_metrics": {k: m.model_dump() for k, m in batch_result.aggregate_metrics.items()},
    }
    with open(comp_json_path, "w", encoding="utf-8") as f:
        json.dump(comp_data, f, indent=2)
    generated_files["algorithm_comparison.json"] = comp_json_path

    return generated_files
