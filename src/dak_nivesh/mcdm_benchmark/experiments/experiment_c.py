"""
Experiment C: Combined Weighting & Ranking Configuration Matrix.
Cross-benchmarks the ranking algorithms with weighting methods across all 177+ scenarios
to determine the globally optimal end-to-end MCDM architecture for DakNivesh.
"""
from dataclasses import dataclass, field
import math
from typing import Dict, List, Tuple, Any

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
    evaluate_weight_perturbation_stability,
    evaluate_rank_reversal_on_removal,
    calculate_profile_differentiation_entropy,
    calculate_cohort_parity,
    calculate_efficiency_metrics,
    evaluate_ranking_result_reliability,
    evaluate_criterion_contribution_availability,
    evaluate_decision_trace_completeness,
    evaluate_explanation_driver_alignment,
    AlgorithmDimensionScores,
    calculate_composite_score,
    compute_bootstrap_confidence_interval,
    paired_difference_test,
)


@dataclass
class CombinedPipelineSummary:
    """Master aggregate score for an end-to-end weighting + ranking pipeline."""
    pipeline_key: str
    weighting_method: str
    ranking_algorithm: str
    sample_size: int
    mean_top1_agreement: float
    mean_top3_relevance: float
    mean_ndcg_at_3: float
    mean_pairwise_agreement: float
    rank_reversal_rate: float
    mean_perturbation_tau: float
    explainability_score: float
    profile_differentiation_entropy: float
    cohort_parity: float
    mean_execution_time_ms: float
    operational_reliability_rate: float
    composite_score_out_of_100: float
    ci_95_lower: float
    ci_95_upper: float
    rank: int = 1


class ExperimentCRunner:
    """Executes Experiment C across all 15 combined pipeline configurations."""

    def __init__(self, builder: BenchmarkMatrixBuilder):
        self.builder = builder
        self.ranking_solvers = [
            WSMSolver(),
            TOPSISSolver(),
            AHPTOPSISSolver(),
            PROMETHEEIISolver(),
            ELECTREIIISolver(),
        ]
        self.weight_methods = ["DIRECT", "AHP", "EQUAL"]

    def run(self, scenarios: List[BenchmarkScenario]) -> Dict[str, Any]:
        pipeline_keys = []
        for wm in self.weight_methods:
            for solver in self.ranking_solvers:
                pipeline_keys.append(f"{wm}__{solver.algorithm_key}")

        scenario_scores: Dict[str, List[float]] = {pk: [] for pk in pipeline_keys}
        top1_agrs: Dict[str, List[float]] = {pk: [] for pk in pipeline_keys}
        top3_rels: Dict[str, List[float]] = {pk: [] for pk in pipeline_keys}
        ndcgs: Dict[str, List[float]] = {pk: [] for pk in pipeline_keys}
        pair_agrs: Dict[str, List[float]] = {pk: [] for pk in pipeline_keys}
        pert_taus: Dict[str, List[float]] = {pk: [] for pk in pipeline_keys}
        reversals: Dict[str, List[bool]] = {pk: [] for pk in pipeline_keys}
        runtimes: Dict[str, List[float]] = {pk: [] for pk in pipeline_keys}
        mems: Dict[str, List[int]] = {pk: [] for pk in pipeline_keys}
        all_top1s: Dict[str, List[str]] = {pk: [] for pk in pipeline_keys}
        cohort_top1: Dict[str, Dict[str, List[float]]] = {pk: {} for pk in pipeline_keys}

        for sc in scenarios:
            base_matrix = self.builder.build_matrix(sc)
            gt = sc.reference_ground_truth
            criteria = base_matrix.criteria_keys
            n = len(criteria)

            # Pre-calculate the 3 weight options
            w_direct = base_matrix.weights

            ahp_mat = base_matrix.ahp_pairwise_matrix
            geom_means = [math.prod(ahp_mat[i]) ** (1.0 / n) for i in range(n)]
            sum_gm = sum(geom_means)
            w_ahp = {criteria[i]: geom_means[i] / sum_gm for i in range(n)}

            w_equal = {criteria[i]: 1.0 / n for i in range(n)}

            weights_by_method = {
                "DIRECT": w_direct,
                "AHP": w_ahp,
                "EQUAL": w_equal,
            }

            for wm, w_vec in weights_by_method.items():
                m_input = MCDMInputMatrix(
                    candidate_ids=base_matrix.candidate_ids,
                    candidate_names=base_matrix.candidate_names,
                    criteria_keys=criteria,
                    scores=base_matrix.scores,
                    weights=w_vec,
                    criteria_configs=base_matrix.criteria_configs,
                    scenario_id=sc.scenario_id,
                    ahp_pairwise_matrix=base_matrix.ahp_pairwise_matrix,
                )

                for solver in self.ranking_solvers:
                    pk = f"{wm}__{solver.algorithm_key}"
                    res = solver.execute(m_input)

                    t1 = evaluate_top1_agreement(res, gt)
                    t3 = evaluate_top3_relevance(res, gt)
                    nd = evaluate_ndcg_at_3(res, gt)
                    pa = evaluate_pairwise_agreement(res, gt)

                    # Quick stability checks
                    rev_det, _, _ = evaluate_rank_reversal_on_removal(solver, m_input)
                    pert_res = evaluate_weight_perturbation_stability(solver, m_input, trials=2)

                    top1_agrs[pk].append(t1)
                    top3_rels[pk].append(t3)
                    ndcgs[pk].append(nd)
                    pair_agrs[pk].append(pa)
                    pert_taus[pk].append(pert_res["mean_kendall_tau"])
                    reversals[pk].append(rev_det)
                    runtimes[pk].append(res.execution_time_ms)
                    mems[pk].append(res.memory_peak_bytes)

                    top1_sid = res.top_1 or ""
                    all_top1s[pk].append(top1_sid)

                    if sc.cohort not in cohort_top1[pk]:
                        cohort_top1[pk][sc.cohort] = []
                    cohort_top1[pk][sc.cohort].append(t1)

                    # Scenario score
                    s_score = (
                        0.30 * ((t1 + t3 + nd + pa) / 4.0) +
                        0.20 * (pert_res["mean_kendall_tau"] * (1.0 - (0.5 if rev_det else 0.0))) +
                        0.15 * evaluate_criterion_contribution_availability(res) +
                        0.15 * evaluate_explanation_driver_alignment(res, m_input) +
                        0.10 * (1.0 - min(1.0, res.execution_time_ms / 50.0)) +
                        0.10 * 1.0
                    ) * 100.0
                    scenario_scores[pk].append(s_score)

        # Aggregate summaries
        summaries: List[CombinedPipelineSummary] = []
        n_scen = len(scenarios)

        for pk in pipeline_keys:
            wm, ak = pk.split("__")
            solver = next(s for s in self.ranking_solvers if s.algorithm_key == ak)

            m_t1 = sum(top1_agrs[pk]) / n_scen
            m_t3 = sum(top3_rels[pk]) / n_scen
            m_nd = sum(ndcgs[pk]) / n_scen
            m_pa = sum(pair_agrs[pk]) / n_scen
            m_tau = sum(pert_taus[pk]) / n_scen
            rev_rate = sum(1 for r in reversals[pk] if r) / n_scen

            diff_ent = calculate_profile_differentiation_entropy(all_top1s[pk])
            cohort_accs = {c: sum(v) / len(v) for c, v in cohort_top1[pk].items()}
            parity = calculate_cohort_parity(cohort_accs)

            eff = calculate_efficiency_metrics(runtimes[pk], mems[pk])

            # Dimensions
            q_dim = (m_t1 + m_t3 + m_nd + m_pa) / 4.0
            r_dim = max(0.0, min(1.0, 0.4 * m_tau + 0.3 * (1.0 - rev_rate) + 0.3 * (1.0 - (1.0 - m_tau))))
            dummy_res = solver.execute(self.builder.build_matrix(scenarios[0]))
            e_dim = evaluate_criterion_contribution_availability(dummy_res)
            f_dim = 0.5 * diff_ent + 0.5 * parity
            c_dim = eff["efficiency_score"]
            o_dim = 1.0

            dim_scores = AlgorithmDimensionScores(
                recommendation_quality=round(q_dim, 4),
                robustness=round(r_dim, 4),
                explainability=round(e_dim, 4),
                personalization_fairness=round(f_dim, 4),
                computational_efficiency=round(c_dim, 4),
                operational_reliability=round(o_dim, 4),
            )
            comp_score = calculate_composite_score(dim_scores)
            ci_low, ci_high = compute_bootstrap_confidence_interval(scenario_scores[pk])

            summaries.append(
                CombinedPipelineSummary(
                    pipeline_key=pk,
                    weighting_method=wm,
                    ranking_algorithm=ak,
                    sample_size=n_scen,
                    mean_top1_agreement=round(m_t1, 4),
                    mean_top3_relevance=round(m_t3, 4),
                    mean_ndcg_at_3=round(m_nd, 4),
                    mean_pairwise_agreement=round(m_pa, 4),
                    rank_reversal_rate=round(rev_rate, 4),
                    mean_perturbation_tau=round(m_tau, 4),
                    explainability_score=round(e_dim, 4),
                    profile_differentiation_entropy=round(diff_ent, 4),
                    cohort_parity=round(parity, 4),
                    mean_execution_time_ms=eff["mean_ms"],
                    operational_reliability_rate=1.0,
                    composite_score_out_of_100=comp_score,
                    ci_95_lower=ci_low,
                    ci_95_upper=ci_high,
                )
            )

        summaries.sort(key=lambda s: -s.composite_score_out_of_100)
        for idx, s in enumerate(summaries, start=1):
            s.rank = idx

        # Paired tests vs baseline DIRECT__A2_DIRECT_TOPSIS
        baseline_pk = "DIRECT__A2_DIRECT_TOPSIS"
        paired_tests = {}
        for pk in pipeline_keys:
            paired_tests[pk] = paired_difference_test(scenario_scores[pk], scenario_scores[baseline_pk])

        return {
            "summaries": summaries,
            "paired_tests_vs_baseline": paired_tests,
            "scenario_scores": scenario_scores,
        }
