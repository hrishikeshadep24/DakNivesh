"""
Robustness and Stability Metrics for MCDM Benchmarking.
Evaluates:
  1. Kendall's Tau (tau) Rank Correlation
  2. Top-1 Change Frequency under Weight Perturbations
  3. Top-3 Overlap (Jaccard Similarity)
  4. Rank Reversal Frequency under Alternative Removal / Addition (IIA violation check)
  5. Weight Perturbation Sensitivity
"""
import copy
import random
from typing import Dict, List, Tuple, Set, Optional
from src.dak_nivesh.mcdm_benchmark.common import MCDMInputMatrix, MCDMRankingResult
from src.dak_nivesh.mcdm_benchmark.algorithms.base import AbstractMCDMSolver


def calculate_kendall_tau(ranks_x: Dict[str, int], ranks_y: Dict[str, int]) -> Tuple[Optional[float], str]:
    """
    Computes Kendall's rank correlation coefficient tau between two ranking dictionaries.
    tau = (C - D) / (0.5 * n * (n - 1))
    """
    common = [s for s in ranks_x if s in ranks_y]
    n = len(common)
    if n <= 1:
        return 1.0, f"TRIVIAL (n={n})"

    concordant = 0
    discordant = 0

    for i in range(n):
        for j in range(i + 1, n):
            a = common[i]
            b = common[j]
            diff_x = ranks_x[a] - ranks_x[b]
            diff_y = ranks_y[a] - ranks_y[b]
            prod = diff_x * diff_y
            if prod > 0:
                concordant += 1
            elif prod < 0:
                discordant += 1

    total_pairs = n * (n - 1) / 2.0
    if total_pairs == 0:
        return 1.0, "TRIVIAL"

    tau = (concordant - discordant) / total_pairs
    return round(max(-1.0, min(1.0, tau)), 4), f"VALID (n={n})"


def perturb_weights(
    weights: Dict[str, float],
    perturbation_pct: float = 0.10,
    seed: int = 42,
) -> Dict[str, float]:
    """
    Applies controlled simplex perturbation to criteria weights.
    w_j' = max(0.01, w_j * (1 + delta_j)), renormalized to sum to 1.0.
    """
    rng = random.Random(seed)
    new_w: Dict[str, float] = {}
    for k, w in weights.items():
        delta = rng.uniform(-perturbation_pct, perturbation_pct)
        new_w[k] = max(0.01, w * (1.0 + delta))

    tot = sum(new_w.values())
    return {k: round(v / tot, 6) for k, v in new_w.items()}


def evaluate_rank_reversal_on_removal(
    solver: AbstractMCDMSolver,
    matrix: MCDMInputMatrix,
) -> Tuple[bool, int, int]:
    """
    Tests for Rank Reversal by removing the lowest-ranked alternative and re-running.
    Returns:
      (reversal_detected, reversals_count, total_pairs_compared)
    """
    if len(matrix.candidate_ids) <= 2:
        return False, 0, 0

    # 1. Base ranking
    base_res = solver.execute(matrix)
    base_ranks = base_res.ranks_by_scheme

    # Identify lowest-ranked alternative
    lowest_cand = base_res.ranked_alternatives[-1].scheme_id

    # 2. Construct perturbed matrix removing the lowest candidate
    reduced_cand_ids = [c for c in matrix.candidate_ids if c != lowest_cand]
    reduced_cand_names = {c: matrix.candidate_names[c] for c in reduced_cand_ids}
    reduced_scores = {c: matrix.scores[c] for c in reduced_cand_ids}

    reduced_matrix = MCDMInputMatrix(
        candidate_ids=reduced_cand_ids,
        candidate_names=reduced_cand_names,
        criteria_keys=matrix.criteria_keys,
        scores=reduced_scores,
        weights=matrix.weights,
        criteria_configs=matrix.criteria_configs,
        scenario_id=matrix.scenario_id,
        ahp_pairwise_matrix=matrix.ahp_pairwise_matrix,
    )

    # 3. Re-run solver
    reduced_res = solver.execute(reduced_matrix)
    reduced_ranks = reduced_res.ranks_by_scheme

    # 4. Check for pairwise order inversions among the remaining candidates
    reversals = 0
    total_pairs = 0
    n = len(reduced_cand_ids)

    for i in range(n):
        for j in range(i + 1, n):
            a = reduced_cand_ids[i]
            b = reduced_cand_ids[j]
            total_pairs += 1

            base_diff = base_ranks[a] - base_ranks[b]
            red_diff = reduced_ranks[a] - reduced_ranks[b]

            # If order flipped
            if (base_diff < 0 and red_diff > 0) or (base_diff > 0 and red_diff < 0):
                reversals += 1

    return reversals > 0, reversals, total_pairs


def evaluate_weight_perturbation_stability(
    solver: AbstractMCDMSolver,
    matrix: MCDMInputMatrix,
    perturbation_pct: float = 0.10,
    trials: int = 5,
    base_seed: int = 42,
) -> Dict[str, float]:
    """
    Runs multiple weight perturbation trials and calculates:
      - mean_kendall_tau
      - top1_change_rate
      - mean_top3_jaccard
    """
    base_res = solver.execute(matrix)
    base_ranks = base_res.ranks_by_scheme
    base_top1 = base_res.top_1
    base_top3 = set(base_res.top_3)

    taus = []
    top1_changes = 0
    jaccards = []

    for t in range(trials):
        pert_weights = perturb_weights(matrix.weights, perturbation_pct=perturbation_pct, seed=base_seed + t * 100)
        pert_matrix = MCDMInputMatrix(
            candidate_ids=matrix.candidate_ids,
            candidate_names=matrix.candidate_names,
            criteria_keys=matrix.criteria_keys,
            scores=matrix.scores,
            weights=pert_weights,
            criteria_configs=matrix.criteria_configs,
            scenario_id=matrix.scenario_id,
            ahp_pairwise_matrix=matrix.ahp_pairwise_matrix,
        )
        pert_res = solver.execute(pert_matrix)
        pert_ranks = pert_res.ranks_by_scheme
        pert_top1 = pert_res.top_1
        pert_top3 = set(pert_res.top_3)

        tau, _ = calculate_kendall_tau(base_ranks, pert_ranks)
        if tau is not None:
            taus.append(tau)

        if pert_top1 != base_top1:
            top1_changes += 1

        inter = base_top3.intersection(pert_top3)
        union = base_top3.union(pert_top3)
        jac = len(inter) / len(union) if union else 1.0
        jaccards.append(jac)

    return {
        "mean_kendall_tau": round(sum(taus) / len(taus), 4) if taus else 1.0,
        "top1_change_rate": round(top1_changes / trials, 4),
        "mean_top3_jaccard": round(sum(jaccards) / len(jaccards), 4) if jaccards else 1.0,
    }
