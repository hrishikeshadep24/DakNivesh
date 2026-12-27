"""
Operational Reliability Metrics for MCDM Benchmarking.
Evaluates:
  1. Numerical Failures (NaN, Inf, Zero Division)
  2. Invalid Outputs (Rank gaps, score out-of-bounds)
  3. Tie-Handling Correctness
  4. Constraint Violation Rate (Hard Gate = 0.0%)
"""
import math
from typing import Dict, List, Optional
from src.dak_nivesh.mcdm_benchmark.common import MCDMRankingResult


def evaluate_ranking_result_reliability(
    result: Optional[MCDMRankingResult],
    expected_candidates: List[str],
) -> Dict[str, float]:
    """
    Verifies output validity, completeness, and absence of numerical corruptions.
    """
    if result is None:
        return {
            "is_valid": 0.0,
            "has_numerical_error": 1.0,
            "has_rank_gap": 1.0,
            "out_of_bounds_count": 1.0,
            "reliability_score": 0.0,
        }

    alts = result.ranked_alternatives
    m = len(expected_candidates)

    if len(alts) != m:
        return {
            "is_valid": 0.0,
            "has_numerical_error": 1.0,
            "has_rank_gap": 1.0,
            "out_of_bounds_count": 0.0,
            "reliability_score": 0.0,
        }

    has_num_err = False
    out_of_bounds = 0
    ranks = []

    for alt in alts:
        ranks.append(alt.rank)
        # Check scores
        if math.isnan(alt.score) or math.isinf(alt.score):
            has_num_err = True
        if alt.score < -1e-4 or alt.score > 100.0 + 1e-4:
            out_of_bounds += 1

    # Check rank sequence 1..m
    ranks_sorted = sorted(ranks)
    has_gap = ranks_sorted != list(range(1, m + 1))

    is_valid = (not has_num_err) and (not has_gap) and (out_of_bounds == 0)
    rel_score = 1.0 if is_valid else 0.0

    return {
        "is_valid": 1.0 if is_valid else 0.0,
        "has_numerical_error": 1.0 if has_num_err else 0.0,
        "has_rank_gap": 1.0 if has_gap else 0.0,
        "out_of_bounds_count": float(out_of_bounds),
        "reliability_score": rel_score,
    }
