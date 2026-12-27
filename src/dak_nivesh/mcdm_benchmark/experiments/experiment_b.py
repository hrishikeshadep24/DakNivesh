"""
Experiment B: Weighting Strategy Comparison.
Compares four weighting methodologies across identical citizen scenarios using the baseline TOPSIS engine:
  B1: Direct User-Derived Weights
  B2: AHP-Derived Weights (Row Geometric Mean / LLSM)
  B3: Equal Weights (Uniform 1/n)
  B4: Objective Entropy Weights (Experimental extension - data-driven)
"""
from dataclasses import dataclass, field
import math
from typing import Dict, List, Tuple, Any

from src.dak_nivesh.mcdm_benchmark.common import MCDMInputMatrix
from src.dak_nivesh.mcdm_benchmark.algorithms.topsis import TOPSISSolver
from src.dak_nivesh.mcdm_benchmark.dataset.generator import BenchmarkScenario
from src.dak_nivesh.mcdm_benchmark.experiments.matrix_builder import BenchmarkMatrixBuilder
from src.dak_nivesh.mcdm_benchmark.metrics import (
    evaluate_top1_agreement,
    evaluate_top3_relevance,
    evaluate_ndcg_at_3,
    evaluate_pairwise_agreement,
    evaluate_weight_perturbation_stability,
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
class WeightingStrategySummary:
    """Aggregate summary for a weighting strategy in Experiment B."""
    strategy_key: str
    strategy_name: str
    sample_size: int
    mean_top1_agreement: float
    mean_top3_relevance: float
    mean_ndcg_at_3: float
    mean_pairwise_agreement: float
    mean_perturbation_tau: float
    profile_differentiation_entropy: float
    cohort_parity: float
    mean_execution_time_ms: float
    operational_reliability_rate: float
    composite_score_out_of_100: float
    ci_95_lower: float
    ci_95_upper: float
    rank: int = 1


def compute_shannon_entropy_weights(scores: Dict[str, Dict[str, float]], criteria_keys: List[str]) -> Dict[str, float]:
    """Computes Shannon entropy objective weights from the decision matrix."""
    m = len(scores)
    n = len(criteria_keys)
    if m <= 1 or n == 0:
        return {k: 1.0 / n for k in criteria_keys}

    cands = list(scores.keys())
    k_const = 1.0 / math.log(m)

    # 1. Normalized matrix p_ij = x_ij / sum_i x_ij
    entropies: Dict[str, float] = {}
    for crit in criteria_keys:
        tot_col = sum(scores[cid][crit] for cid in cands)
        if tot_col <= 1e-9:
            entropies[crit] = 1.0
            continue
        e_j = 0.0
        for cid in cands:
            p_ij = scores[cid][crit] / tot_col
            if p_ij > 1e-9:
                e_j += p_ij * math.log(p_ij)
        entropies[crit] = -k_const * e_j

    # 2. Degrees of divergence d_j = 1 - e_j
    divergences = {crit: max(1e-4, 1.0 - entropies[crit]) for crit in criteria_keys}
    tot_div = sum(divergences.values())
    return {crit: round(divergences[crit] / tot_div, 6) for crit in criteria_keys}


class ExperimentBRunner:
    """Executes Experiment B comparing weighting approaches."""

    def __init__(self, builder: BenchmarkMatrixBuilder):
        self.builder = builder
        self.solver = TOPSISSolver(algorithm_key="TOPSIS_EVALUATOR", algorithm_name="TOPSIS Evaluator")

    def run(self, scenarios: List[BenchmarkScenario]) -> Dict[str, Any]:
        strategies = ["DIRECT_USER_WEIGHTS", "AHP_DERIVED_WEIGHTS", "EQUAL_WEIGHTS", "OBJECTIVE_ENTROPY_WEIGHTS"]
        strategy_names = {
            "DIRECT_USER_WEIGHTS": "Direct User-Derived Weights",
            "AHP_DERIVED_WEIGHTS": "AHP-Derived Weights (LLSM)",
            "EQUAL_WEIGHTS": "Equal Weights (Uniform 1/n)",
            "OBJECTIVE_ENTROPY_WEIGHTS": "Objective Entropy Weights (Extension)",
        }

        scenario_scores: Dict[str, List[float]] = {s: [] for s in strategies}
        top1_agrs: Dict[str, List[float]] = {s: [] for s in strategies}
        top3_rels: Dict[str, List[float]] = {s: [] for s in strategies}
        ndcgs: Dict[str, List[float]] = {s: [] for s in strategies}
        pair_agrs: Dict[str, List[float]] = {s: [] for s in strategies}
        pert_taus: Dict[str, List[float]] = {s: [] for s in strategies}
        runtimes: Dict[str, List[float]] = {s: [] for s in strategies}
        mems: Dict[str, List[int]] = {s: [] for s in strategies}
        all_top1s: Dict[str, List[str]] = {s: [] for s in strategies}
        cohort_top1: Dict[str, Dict[str, List[float]]] = {s: {} for s in strategies}

        for sc in scenarios:
            base_matrix = self.builder.build_matrix(sc)
            gt = sc.reference_ground_truth
            criteria = base_matrix.criteria_keys
            n = len(criteria)

            # Define the four weight vectors
            # 1. Direct weights
            w_direct = base_matrix.weights
            # 2. AHP weights
            ahp_mat = base_matrix.ahp_pairwise_matrix
            geom_means = [math.prod(ahp_mat[i]) ** (1.0 / n) for i in range(n)]
            sum_gm = sum(geom_means)
            w_ahp = {criteria[i]: geom_means[i] / sum_gm for i in range(n)}
            # 3. Equal weights
            w_equal = {criteria[i]: 1.0 / n for i in range(n)}
            # 4. Objective entropy weights
            w_entropy = compute_shannon_entropy_weights(base_matrix.scores, criteria)

            weight_map = {
                "DIRECT_USER_WEIGHTS": w_direct,
                "AHP_DERIVED_WEIGHTS": w_ahp,
                "EQUAL_WEIGHTS": w_equal,
                "OBJECTIVE_ENTROPY_WEIGHTS": w_entropy,
            }

            for strat, w_vec in weight_map.items():
                strat_matrix = MCDMInputMatrix(
                    candidate_ids=base_matrix.candidate_ids,
                    candidate_names=base_matrix.candidate_names,
                    criteria_keys=criteria,
                    scores=base_matrix.scores,
                    weights=w_vec,
                    criteria_configs=base_matrix.criteria_configs,
                    scenario_id=sc.scenario_id,
                )

                res = self.solver.execute(strat_matrix)

                t1 = evaluate_top1_agreement(res, gt)
                t3 = evaluate_top3_relevance(res, gt)
                nd = evaluate_ndcg_at_3(res, gt)
                pa = evaluate_pairwise_agreement(res, gt)

                pert_res = evaluate_weight_perturbation_stability(self.solver, strat_matrix, trials=2)

                top1_agrs[strat].append(t1)
                top3_rels[strat].append(t3)
                ndcgs[strat].append(nd)
                pair_agrs[strat].append(pa)
                pert_taus[strat].append(pert_res["mean_kendall_tau"])
                runtimes[strat].append(res.execution_time_ms)
                mems[strat].append(res.memory_peak_bytes)

                top1_sid = res.top_1 or ""
                all_top1s[strat].append(top1_sid)

                if sc.cohort not in cohort_top1[strat]:
                    cohort_top1[strat][sc.cohort] = []
                cohort_top1[strat][sc.cohort].append(t1)

                scen_s = (0.35 * t1 + 0.25 * t3 + 0.25 * nd + 0.15 * pa) * 100.0
                scenario_scores[strat].append(scen_s)

        # Aggregate Summaries
        summaries: List[WeightingStrategySummary] = []
        n_scen = len(scenarios)

        for strat in strategies:
            m_t1 = sum(top1_agrs[strat]) / n_scen
            m_t3 = sum(top3_rels[strat]) / n_scen
            m_nd = sum(ndcgs[strat]) / n_scen
            m_pa = sum(pair_agrs[strat]) / n_scen
            m_tau = sum(pert_taus[strat]) / n_scen

            diff_ent = calculate_profile_differentiation_entropy(all_top1s[strat])
            cohort_accs = {c: sum(v) / len(v) for c, v in cohort_top1[strat].items()}
            parity = calculate_cohort_parity(cohort_accs)

            eff = calculate_efficiency_metrics(runtimes[strat], mems[strat])

            # Dimensions
            q_dim = (m_t1 + m_t3 + m_nd + m_pa) / 4.0
            r_dim = m_tau
            e_dim = 0.85  # Direct transparency of weights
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
            ci_low, ci_high = compute_bootstrap_confidence_interval(scenario_scores[strat])

            summaries.append(
                WeightingStrategySummary(
                    strategy_key=strat,
                    strategy_name=strategy_names[strat],
                    sample_size=n_scen,
                    mean_top1_agreement=round(m_t1, 4),
                    mean_top3_relevance=round(m_t3, 4),
                    mean_ndcg_at_3=round(m_nd, 4),
                    mean_pairwise_agreement=round(m_pa, 4),
                    mean_perturbation_tau=round(m_tau, 4),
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

        # Paired tests vs direct user weights
        paired_tests = {}
        for strat in strategies:
            paired_tests[strat] = paired_difference_test(
                scenario_scores[strat], scenario_scores["DIRECT_USER_WEIGHTS"]
            )

        return {
            "summaries": summaries,
            "paired_tests_vs_direct": paired_tests,
            "scenario_scores": scenario_scores,
        }
