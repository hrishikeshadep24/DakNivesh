"""
Master MCDM Benchmark Runner.
Coordinates execution of Experiments A, B, and C across 177+ citizen scenarios,
exports raw/aggregated JSON and CSV artifacts, and generates comprehensive research telemetry.
"""
from dataclasses import asdict
import json
import csv
from pathlib import Path
import time
from typing import Dict, Any

from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.mcdm_benchmark.dataset import (
    generate_benchmark_scenarios,
    export_benchmark_scenarios,
)
from src.dak_nivesh.mcdm_benchmark.experiments.matrix_builder import BenchmarkMatrixBuilder
from src.dak_nivesh.mcdm_benchmark.experiments.experiment_a import ExperimentARunner
from src.dak_nivesh.mcdm_benchmark.experiments.experiment_b import ExperimentBRunner
from src.dak_nivesh.mcdm_benchmark.experiments.experiment_c import ExperimentCRunner


class MasterBenchmarkRunner:
    """Master benchmark orchestrator."""

    def __init__(self, output_dir: Path = Path("research_results/mcdm_benchmark")):
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        repo = PolicyRepository()
        self.engine = TemporalPolicyEngine(repository=repo)
        self.builder = BenchmarkMatrixBuilder(engine=self.engine)

    def execute_all(self, seed: int = 42) -> Dict[str, Any]:
        """Runs the complete benchmarking suite."""
        print("=" * 80)
        print("DAKNIVESH COMPREHENSIVE MCDM ALGORITHM BENCHMARKING EXPERIMENT")
        print("=" * 80)

        # 1. Dataset Generation
        print("\n[Step 1/4] Generating 175+ reproducible citizen benchmark scenarios...")
        t0 = time.time()
        scenarios = generate_benchmark_scenarios(seed=seed)
        json_path, csv_path = export_benchmark_scenarios(scenarios, self.output_dir)
        print(f"-> Generated {len(scenarios)} scenarios across 11 cohorts in {time.time() - t0:.2f}s.")
        print(f"-> Exported to {json_path} and {csv_path}")

        # 2. Experiment A: Ranking Comparison
        print("\n[Step 2/4] Executing Experiment A: Ranking comparison across A1-A5 with identical direct weights...")
        t0 = time.time()
        exp_a_runner = ExperimentARunner(self.builder)
        res_a = exp_a_runner.run(scenarios)
        self._export_experiment_a(res_a)
        print(f"-> Experiment A finished in {time.time() - t0:.2f}s.")
        print("Experiment A Aggregate Leaderboard:")
        for s in res_a["summaries"]:
            print(f"   Rank #{s.rank}: {s.algorithm_name:<38} | Score: {s.composite_score_out_of_100:.2f}/100 (95% CI: [{s.ci_95_lower:.2f}, {s.ci_95_upper:.2f}]) | Top-1 Agr: {s.mean_top1_agreement:.2%} | NDCG@3: {s.mean_ndcg_at_3:.4f} | Rev Rate: {s.rank_reversal_rate:.2%}")

        # 3. Experiment B: Weighting Comparison
        print("\n[Step 3/4] Executing Experiment B: Weighting comparison (Direct vs AHP vs Equal vs Entropy)...")
        t0 = time.time()
        exp_b_runner = ExperimentBRunner(self.builder)
        res_b = exp_b_runner.run(scenarios)
        self._export_experiment_b(res_b)
        print(f"-> Experiment B finished in {time.time() - t0:.2f}s.")
        print("Experiment B Aggregate Leaderboard:")
        for s in res_b["summaries"]:
            print(f"   Rank #{s.rank}: {s.strategy_name:<42} | Score: {s.composite_score_out_of_100:.2f}/100 (95% CI: [{s.ci_95_lower:.2f}, {s.ci_95_upper:.2f}]) | Top-1 Agr: {s.mean_top1_agreement:.2%} | NDCG@3: {s.mean_ndcg_at_3:.4f}")

        # 4. Experiment C: Combined Pipeline Matrix
        print("\n[Step 4/4] Executing Experiment C: Cross-product pipeline benchmark (15 configurations)...")
        t0 = time.time()
        exp_c_runner = ExperimentCRunner(self.builder)
        res_c = exp_c_runner.run(scenarios)
        self._export_experiment_c(res_c)
        print(f"-> Experiment C finished in {time.time() - t0:.2f}s.")
        print("Experiment C Top-5 Combined Pipelines:")
        for s in res_c["summaries"][:5]:
            print(f"   Rank #{s.rank}: {s.pipeline_key:<35} | Score: {s.composite_score_out_of_100:.2f}/100 (95% CI: [{s.ci_95_lower:.2f}, {s.ci_95_upper:.2f}]) | Top-1 Agr: {s.mean_top1_agreement:.2%}")

        print("\n" + "=" * 80)
        print("ALL EXPERIMENTS COMPLETED SUCCESSFULLY! ARTIFACTS SAVED TO research_results/mcdm_benchmark/")
        print("=" * 80)

        return {
            "experiment_a": res_a,
            "experiment_b": res_b,
            "experiment_c": res_c,
            "scenario_count": len(scenarios),
        }

    def _export_experiment_a(self, res_a: Dict[str, Any]) -> None:
        summaries = [asdict(s) for s in res_a["summaries"]]
        with open(self.output_dir / "aggregated_metrics_experiment_a.json", "w", encoding="utf-8") as f:
            json.dump({"summaries": summaries, "paired_tests": res_a["paired_tests_vs_topsis"]}, f, indent=2)

        with open(self.output_dir / "aggregated_metrics_experiment_a.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "rank", "algorithm_key", "algorithm_name", "composite_score_out_of_100",
                "ci_95_lower", "ci_95_upper", "mean_top1_agreement", "mean_top3_relevance",
                "mean_ndcg_at_3", "mean_pairwise_agreement", "rank_reversal_rate",
                "mean_perturbation_tau", "top1_perturbation_change_rate", "explainability_score",
                "profile_differentiation_entropy", "cohort_parity", "mean_execution_time_ms",
                "p95_execution_time_ms", "peak_memory_kb", "operational_reliability_rate"
            ])
            for s in res_a["summaries"]:
                writer.writerow([
                    s.rank, s.algorithm_key, s.algorithm_name, s.composite_score_out_of_100,
                    s.ci_95_lower, s.ci_95_upper, s.mean_top1_agreement, s.mean_top3_relevance,
                    s.mean_ndcg_at_3, s.mean_pairwise_agreement, s.rank_reversal_rate,
                    s.mean_perturbation_tau, s.top1_perturbation_change_rate, s.explainability_score,
                    s.profile_differentiation_entropy, s.cohort_parity, s.mean_execution_time_ms,
                    s.p95_execution_time_ms, s.peak_memory_kb, s.operational_reliability_rate,
                ])

    def _export_experiment_b(self, res_b: Dict[str, Any]) -> None:
        summaries = [asdict(s) for s in res_b["summaries"]]
        with open(self.output_dir / "aggregated_metrics_experiment_b.json", "w", encoding="utf-8") as f:
            json.dump({"summaries": summaries, "paired_tests": res_b["paired_tests_vs_direct"]}, f, indent=2)

        with open(self.output_dir / "aggregated_metrics_experiment_b.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "rank", "strategy_key", "strategy_name", "composite_score_out_of_100",
                "ci_95_lower", "ci_95_upper", "mean_top1_agreement", "mean_top3_relevance",
                "mean_ndcg_at_3", "mean_pairwise_agreement", "mean_perturbation_tau",
                "profile_differentiation_entropy", "cohort_parity", "mean_execution_time_ms",
                "operational_reliability_rate"
            ])
            for s in res_b["summaries"]:
                writer.writerow([
                    s.rank, s.strategy_key, s.strategy_name, s.composite_score_out_of_100,
                    s.ci_95_lower, s.ci_95_upper, s.mean_top1_agreement, s.mean_top3_relevance,
                    s.mean_ndcg_at_3, s.mean_pairwise_agreement, s.mean_perturbation_tau,
                    s.profile_differentiation_entropy, s.cohort_parity, s.mean_execution_time_ms,
                    s.operational_reliability_rate,
                ])

    def _export_experiment_c(self, res_c: Dict[str, Any]) -> None:
        summaries = [asdict(s) for s in res_c["summaries"]]
        with open(self.output_dir / "aggregated_metrics_experiment_c.json", "w", encoding="utf-8") as f:
            json.dump({"summaries": summaries, "paired_tests": res_c["paired_tests_vs_baseline"]}, f, indent=2)

        with open(self.output_dir / "aggregated_metrics_experiment_c.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "rank", "pipeline_key", "weighting_method", "ranking_algorithm",
                "composite_score_out_of_100", "ci_95_lower", "ci_95_upper",
                "mean_top1_agreement", "mean_top3_relevance", "mean_ndcg_at_3",
                "mean_pairwise_agreement", "rank_reversal_rate", "mean_perturbation_tau",
                "explainability_score", "profile_differentiation_entropy", "cohort_parity",
                "mean_execution_time_ms", "operational_reliability_rate"
            ])
            for s in res_c["summaries"]:
                writer.writerow([
                    s.rank, s.pipeline_key, s.weighting_method, s.ranking_algorithm,
                    s.composite_score_out_of_100, s.ci_95_lower, s.ci_95_upper,
                    s.mean_top1_agreement, s.mean_top3_relevance, s.mean_ndcg_at_3,
                    s.mean_pairwise_agreement, s.rank_reversal_rate, s.mean_perturbation_tau,
                    s.explainability_score, s.profile_differentiation_entropy, s.cohort_parity,
                    s.mean_execution_time_ms, s.operational_reliability_rate,
                ])


if __name__ == "__main__":
    runner = MasterBenchmarkRunner()
    runner.execute_all()
