"""
Explainability and Interpretability Metrics for MCDM Benchmarking.
Evaluates:
  1. Criterion Contribution Availability (decomposability)
  2. Decision Trace Completeness
  3. Explanation Correctness / Driver Alignment
"""
from typing import Dict, List, Any
from src.dak_nivesh.mcdm_benchmark.common import MCDMRankingResult, MCDMInputMatrix


def evaluate_criterion_contribution_availability(result: MCDMRankingResult) -> float:
    """
    Evaluates whether the algorithm natively provides transparent, decomposable
    criterion contributions for citizen explanation.
    """
    alg = result.algorithm_key
    if "WSM" in alg:
        return 1.00  # Exact linear additive utility decomposition
    elif "PROMETHEE" in alg:
        return 0.90  # Exact per-criterion net flow decomposition Phi_j
    elif "TOPSIS" in alg:
        return 0.85  # Euclidean distance separation breakdown
    elif "ELECTRE" in alg:
        return 0.60  # Qualitative distillation; non-additive
    return 0.70


def evaluate_decision_trace_completeness(result: MCDMRankingResult) -> float:
    """
    Evaluates whether the algorithm outputs a full mathematical trace for auditability.
    """
    meta = result.metadata
    if not meta:
        return 0.50

    has_cands = "candidate_count" in meta
    has_crit = "criteria_count" in meta
    has_specifics = (
        "positive_ideal" in meta or
        "preference_model" in meta or
        "ahp_is_consistent" in meta or
        "normalization" in meta or
        "incomparability_count" in meta
    )
    score = 0.5
    if has_cands and has_crit:
        score += 0.25
    if has_specifics:
        score += 0.25
    return round(score, 2)


def evaluate_explanation_driver_alignment(
    result: MCDMRankingResult,
    matrix: MCDMInputMatrix,
) -> float:
    """
    Tests whether the top-ranked scheme has a strong performance on the citizen's
    highest-weighted criterion.
    """
    if not result.ranked_alternatives:
        return 0.0

    top_alt = result.ranked_alternatives[0].scheme_id
    # Find highest weighted criterion
    top_crit = max(matrix.weights.items(), key=lambda kv: kv[1])[0]

    # Check score of top alternative on top criterion
    score_val = matrix.scores[top_alt].get(top_crit, 0.0)
    # Check max score on that criterion across all candidates
    all_scores = [matrix.scores[cid].get(top_crit, 0.0) for cid in matrix.candidate_ids]
    max_score = max(all_scores) if all_scores else 100.0

    if max_score <= 0.0:
        return 1.0
    return round(min(1.0, max(0.0, score_val / max_score)), 4)
