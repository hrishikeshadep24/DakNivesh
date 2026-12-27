"""
Experiment A: Ranking-Only Algorithm Benchmarking.
Evaluates the 5 MCDM algorithms (A1: WSM, A2: Direct TOPSIS, A3: AHP-TOPSIS, A4: PROMETHEE II, A5: ELECTRE III)
under strictly identical citizen inputs, eligible alternatives, and direct criteria weights.
"""
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Tuple, Any
import copy

from src.dak_nivesh.mcdm_benchmark.common import MCDMInputMatrix, MCDMRankingResult
from src.dak_nivesh.mcdm_benchmark.algorithms import (
    WSMSolver,
    TOPSISSolver,
    AHPTOPSISSolver,
    PROMETHEEIISolver,
    ELECTREIIISolver,
)
from src.dak_nivesh.mcdm_benchmark.dataset.generator import BenchmarkScenario
from src.dak_nivesh.mcdm_benchmark.experiments.matrix_builder import BenchmarkMatrixBuilder
from src.dak_nivesh.mcdm_benchmark.metrics import (
    evaluate_top1_agreement,
    evaluate_top3_relevance,
    evaluate_ndcg_at_3,
    evaluate_pairwise_agreement,
    calculate_kendall_tau,
    evaluate_rank_reversal_on_removal,
    evaluate_weight_perturbation_stability,
    evaluate_criterion_contribution_availability,
    evaluate_decision_trace_completeness,
    evaluate_explanation_driver_alignment,
    calculate_profile_differentiation_entropy,
    calculate_cohort_parity,
    calculate_efficiency_metrics,
    evaluate_ranking_result_reliability,
    AlgorithmDimensionScores,
    calculate_composite_score,
    compute_bootstrap_confidence_interval,
    paired_difference_test,
)


@dataclass
class ScenarioAlgorithmResult:
    """Detailed evaluation result of an algorithm on a single scenario."""
    scenario_id: str
    cohort: str
    algorithm_key: str
    top_1_scheme: str
    top_3_schemes: List[str]
    top1_agreement: float
    top3_relevance: float
    ndcg_at_3: float
    pairwise_agreement: float
    execution_time_ms: float
    memory_peak_bytes: int
    rank_reversal_detected: bool
    reversals_count: int
    perturbation_tau: float
    perturbation_top1_change: float
    is_reliable: bool
    score_out_of_100: float


@dataclass
class ExperimentAAggregateSummary:
    """Cross-scenario aggregate summary for an algorithm in Experiment A."""
    algorithm_key: str
    algorithm_name: str
    sample_size: int
    mean_top1_agreement: float
    mean_top3_relevance: float
    mean_ndcg_at_3: float
    mean_pairwise_agreement: float
    rank_reversal_rate: float
    mean_perturbation_tau: float
    top1_perturbation_change_rate: float
    explainability_score: float
    profile_differentiation_entropy: float
    cohort_parity: float
    mean_execution_time_ms: float
    median_execution_time_ms: float
    p95_execution_time_ms: float
    peak_memory_kb: float
    operational_reliability_rate: float
    composite_score_out_of_100: float
    ci_95_lower: float
    ci_95_upper: float
    rank: int = 1


class ExperimentARunner:
    """Executes Experiment A across the complete scenario dataset."""

    def __init__(self, builder: BenchmarkMatrixBuilder):
        self.builder = builder
        self.solvers = [
            WSMSolver(),
            TOPSISSolver(),
            AHPTOPSISSolver(),
            PROMETHEEIISolver(),
            ELECTREIIISolver(),
        ]

    def run(self, scenarios: List[BenchmarkScenario]) -> Dict[str, Any]:
        """Runs Experiment A across all provided scenarios."""
        scenario_results: Dict[str, List[ScenarioAlgorithmResult]] = {
            s.algorithm_key: [] for s in self.solvers
        }

        # Track cohort accuracies for parity calculation
        cohort_top1: Dict[str, Dict[str, List[float]]] = {
            s.algorithm_key: {} for s in self.solvers
        }
        all_top1s: Dict[str, List[str]] = {
            s.algorithm_key: [] for s in self.solvers
        }

        for sc in scenarios:
            matrix = self.builder.build_matrix(sc)
            gt = sc.reference_ground_truth

            for solver in self.solvers:
                key = solver.algorithm_key
                # 1. Execute solver
                res = solver.execute(matrix)

                # 2. Quality metrics
                t1_agr = evaluate_top1_agreement(res, gt)
                t3_rel = evaluate_top3_relevance(res, gt)
                ndcg = evaluate_ndcg_at_3(res, gt)
                pair_agr = evaluate_pairwise_agreement(res, gt)

                # 3. Robustness: Rank Reversal & Weight Perturbation
                rev_det, rev_cnt, _ = evaluate_rank_reversal_on_removal(solver, matrix)
                pert_res = evaluate_weight_perturbation_stability(solver, matrix, perturbation_pct=0.10, trials=3)

                # 4. Reliability
                rel_info = evaluate_ranking_result_reliability(res, matrix.candidate_ids)

                # Track cohort accuracy
                if sc.cohort not in cohort_top1[key]:
                    cohort_top1[key][sc.cohort] = []
                cohort_top1[key][sc.cohort].append(t1_agr)

                top1_sid = res.top_1 or ""
                all_top1s[key].append(top1_sid)

                # Per-scenario composite proxy score
                scen_score = (
                    0.30 * ((t1_agr + t3_rel + ndcg + pair_agr) / 4.0) +
                    0.20 * (pert_res["mean_kendall_tau"] * (1.0 - (0.5 if rev_det else 0.0))) +
                    0.15 * evaluate_criterion_contribution_availability(res) +
                    0.15 * evaluate_explanation_driver_alignment(res, matrix) +
                    0.10 * (1.0 - min(1.0, res.execution_time_ms / 50.0)) +
                    0.10 * rel_info["reliability_score"]
                ) * 100.0

                item = ScenarioAlgorithmResult(
                    scenario_id=sc.scenario_id,
                    cohort=sc.cohort,
                    algorithm_key=key,
                    top_1_scheme=top1_sid,
                    top_3_schemes=res.top_3,
                    top1_agreement=t1_agr,
                    top3_relevance=t3_rel,
                    ndcg_at_3=ndcg,
                    pairwise_agreement=pair_agr,
                    execution_time_ms=res.execution_time_ms,
                    memory_peak_bytes=res.memory_peak_bytes,
                    rank_reversal_detected=rev_det,
                    reversals_count=rev_cnt,
                    perturbation_tau=pert_res["mean_kendall_tau"],
                    perturbation_top1_change=pert_res["top1_change_rate"],
                    is_reliable=(rel_info["reliability_score"] == 1.0),
                    score_out_of_100=round(scen_score, 2),
                )
                scenario_results[key].append(item)

        # Compute Aggregates per Algorithm
        summaries: List[ExperimentAAggregateSummary] = []
        n_scen = len(scenarios)

        for solver in self.solvers:
            key = solver.algorithm_key
            items = scenario_results[key]

            mean_t1 = sum(it.top1_agreement for it in items) / n_scen
            mean_t3 = sum(it.top3_relevance for it in items) / n_scen
            mean_ndcg = sum(it.ndcg_at_3 for it in items) / n_scen
            mean_pair = sum(it.pairwise_agreement for it in items) / n_scen

            reversal_rate = sum(1 for it in items if it.rank_reversal_detected) / n_scen
            mean_tau = sum(it.perturbation_tau for it in items) / n_scen
            top1_change_rate = sum(it.perturbation_top1_change for it in items) / n_scen

            # Quality dimension: 30%
            quality_dim = (mean_t1 + mean_t3 + mean_ndcg + mean_pair) / 4.0

            # Robustness dimension: 20%
            # Robustness rewards high tau, low top1 change rate, low reversal rate
            robustness_dim = max(0.0, min(1.0, 0.4 * mean_tau + 0.3 * (1.0 - top1_change_rate) + 0.3 * (1.0 - reversal_rate)))

            # Explainability dimension: 15%
            dummy_res = solver.execute(self.builder.build_matrix(scenarios[0]))
            contrib_avail = evaluate_criterion_contribution_availability(dummy_res)
            trace_comp = evaluate_decision_trace_completeness(dummy_res)
            driver_align = sum(evaluate_explanation_driver_alignment(dummy_res, self.builder.build_matrix(sc)) for sc in scenarios[:10]) / 10.0
            explainability_dim = 0.4 * contrib_avail + 0.3 * trace_comp + 0.3 * driver_align

            # Personalization & Fairness dimension: 15%
            diff_entropy = calculate_profile_differentiation_entropy(all_top1s[key])
            cohort_accs = {c: (sum(vals) / len(vals)) for c, vals in cohort_top1[key].items()}
            parity = calculate_cohort_parity(cohort_accs)
            fairness_dim = 0.5 * diff_entropy + 0.5 * parity

            # Computational Efficiency dimension: 10%
            runtimes = [it.execution_time_ms for it in items]
            mems = [it.memory_peak_bytes for it in items]
            eff_metrics = calculate_efficiency_metrics(runtimes, mems)
            efficiency_dim = eff_metrics["efficiency_score"]

            # Operational Reliability dimension: 10%
            rel_rate = sum(1 for it in items if it.is_reliable) / n_scen
            reliability_dim = rel_rate

            dim_scores = AlgorithmDimensionScores(
                recommendation_quality=round(quality_dim, 4),
                robustness=round(robustness_dim, 4),
                explainability=round(explainability_dim, 4),
                personalization_fairness=round(fairness_dim, 4),
                computational_efficiency=round(efficiency_dim, 4),
                operational_reliability=round(reliability_dim, 4),
                constraint_compliance_gate=True,
            )

            comp_score = calculate_composite_score(dim_scores)
            scen_scores_list = [it.score_out_of_100 for it in items]
            ci_low, ci_high = compute_bootstrap_confidence_interval(scen_scores_list)

            summary = ExperimentAAggregateSummary(
                algorithm_key=key,
                algorithm_name=solver.algorithm_name,
                sample_size=n_scen,
                mean_top1_agreement=round(mean_t1, 4),
                mean_top3_relevance=round(mean_t3, 4),
                mean_ndcg_at_3=round(mean_ndcg, 4),
                mean_pairwise_agreement=round(mean_pair, 4),
                rank_reversal_rate=round(reversal_rate, 4),
                mean_perturbation_tau=round(mean_tau, 4),
                top1_perturbation_change_rate=round(top1_change_rate, 4),
                explainability_score=round(explainability_dim, 4),
                profile_differentiation_entropy=round(diff_entropy, 4),
                cohort_parity=round(parity, 4),
                mean_execution_time_ms=eff_metrics["mean_ms"],
                median_execution_time_ms=eff_metrics["median_ms"],
                p95_execution_time_ms=eff_metrics["p95_ms"],
                peak_memory_kb=eff_metrics["peak_mem_kb"],
                operational_reliability_rate=round(rel_rate, 4),
                composite_score_out_of_100=comp_score,
                ci_95_lower=ci_low,
                ci_95_upper=ci_high,
            )
            summaries.append(summary)

        # Sort summaries by composite score descending
        summaries.sort(key=lambda s: -s.composite_score_out_of_100)
        for idx, s in enumerate(summaries, start=1):
            s.rank = idx

        # Paired statistical significance tests against baseline A2 (Direct TOPSIS)
        baseline_scores = [it.score_out_of_100 for it in scenario_results["A2_DIRECT_TOPSIS"]]
        paired_tests = {}
        for solver in self.solvers:
            k = solver.algorithm_key
            cand_scores = [it.score_out_of_100 for it in scenario_results[k]]
            paired_tests[k] = paired_difference_test(cand_scores, baseline_scores)

        return {
            "summaries": summaries,
            "paired_tests_vs_topsis": paired_tests,
            "scenario_results": scenario_results,
        }
