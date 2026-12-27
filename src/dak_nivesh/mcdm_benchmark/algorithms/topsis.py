"""
Algorithm A2: Direct-Weight TOPSIS (Baseline Engine).
Implements Vector Normalization, Euclidean Ideal-Solution Distances, and Relative Closeness.
Strictly conforms to the production TOPSIS mathematical specification.
"""
import math
from typing import Dict, List
from src.dak_nivesh.mcdm_benchmark.common import (
    MCDMInputMatrix,
    MCDMRankingResult,
    RankedAlternative,
    CriterionDirection,
)
from src.dak_nivesh.mcdm_benchmark.algorithms.base import AbstractMCDMSolver


class TOPSISSolver(AbstractMCDMSolver):
    """
    Direct-Weight TOPSIS Solver.
    Formula:
      Vector Normalization: r_ij = x_ij / sqrt(sum_k x_kj^2)
      Weighted Matrix:      v_ij = w_j * r_ij
      Ideal Solutions:      A+ = max(v_j), A- = min(v_j) (for benefit)
      Separation:           D_i+ = sqrt(sum (v_ij - v_j+)^2), D_i- = sqrt(sum (v_ij - v_j-)^2)
      Relative Closeness:   C_i = D_i- / (D_i+ + D_i-)
    """

    def __init__(self, algorithm_key: str = "A2_DIRECT_TOPSIS", algorithm_name: str = "Direct-Weight TOPSIS"):
        super().__init__(
            algorithm_key=algorithm_key,
            algorithm_name=algorithm_name,
            description="Compromise ranking by geometric proximity to positive-ideal and distance from negative-ideal solution.",
        )

    def _solve(self, matrix: MCDMInputMatrix) -> MCDMRankingResult:
        m = len(matrix.candidate_ids)
        n = len(matrix.criteria_keys)

        # Single candidate edge case
        if m == 1:
            cid = matrix.candidate_ids[0]
            cname = matrix.candidate_names.get(cid, cid)
            alt = RankedAlternative(
                scheme_id=cid,
                scheme_name=cname,
                rank=1,
                score=50.0,
                raw_metric=0.5,
                criterion_contributions={},
                extra_details={"D_plus": 0.0, "D_minus": 0.0, "closeness": 0.5},
            )
            return MCDMRankingResult(
                algorithm_key=self.algorithm_key,
                algorithm_name=self.algorithm_name,
                ranked_alternatives=[alt],
                execution_time_ms=0.0,
                metadata={"candidate_count": 1, "criteria_count": n, "fallback_applied": False},
            )

        # 1. Vector Normalization: norm_factors[j] = sqrt(sum_k x_kj^2)
        norm_factors: Dict[str, float] = {}
        for k in matrix.criteria_keys:
            sum_sq = sum(matrix.scores[cid][k] ** 2 for cid in matrix.candidate_ids)
            norm_factors[k] = math.sqrt(sum_sq)

        # 2. Weighted Normalized Matrix: v_ij = w_j * (x_ij / norm_factors[j])
        weighted_matrix: Dict[str, Dict[str, float]] = {}
        for cid in matrix.candidate_ids:
            weighted_matrix[cid] = {}
            for k in matrix.criteria_keys:
                factor = norm_factors[k]
                r_ij = (matrix.scores[cid][k] / factor) if factor > 1e-9 else 0.0
                v_ij = matrix.weights[k] * r_ij
                weighted_matrix[cid][k] = v_ij

        # 3. Positive-Ideal (A+) and Negative-Ideal (A-) Solutions
        pos_ideal: Dict[str, float] = {}
        neg_ideal: Dict[str, float] = {}
        for k in matrix.criteria_keys:
            column_v = [weighted_matrix[cid][k] for cid in matrix.candidate_ids]
            cfg = matrix.criteria_configs.get(k)
            direction = cfg.direction if cfg else CriterionDirection.BENEFIT

            if direction == CriterionDirection.COST:
                pos_ideal[k] = min(column_v)
                neg_ideal[k] = max(column_v)
            else:
                pos_ideal[k] = max(column_v)
                neg_ideal[k] = min(column_v)

        # 4. Euclidean Separation Distances and Closeness
        scored_alts: List[RankedAlternative] = []
        for cid in matrix.candidate_ids:
            cname = matrix.candidate_names.get(cid, cid)
            d_plus_sq = sum((weighted_matrix[cid][k] - pos_ideal[k]) ** 2 for k in matrix.criteria_keys)
            d_minus_sq = sum((weighted_matrix[cid][k] - neg_ideal[k]) ** 2 for k in matrix.criteria_keys)

            d_plus = math.sqrt(d_plus_sq)
            d_minus = math.sqrt(d_minus_sq)

            denom = d_plus + d_minus
            c_i = (d_minus / denom) if denom > 1e-9 else 0.5
            c_i = max(0.0, min(1.0, c_i))
            final_score = round(c_i * 100.0, 4)

            # Breakdown: distance contributions to D-
            contributions: Dict[str, float] = {}
            for k in matrix.criteria_keys:
                diff_minus = abs(weighted_matrix[cid][k] - neg_ideal[k])
                contributions[k] = round(diff_minus, 6)

            scored_alts.append(
                RankedAlternative(
                    scheme_id=cid,
                    scheme_name=cname,
                    rank=1,
                    score=final_score,
                    raw_metric=round(c_i, 6),
                    criterion_contributions=contributions,
                    extra_details={
                        "D_plus": round(d_plus, 6),
                        "D_minus": round(d_minus, 6),
                        "closeness": round(c_i, 6),
                    },
                )
            )

        # 5. Sort descending by closeness C_i, deterministic tie-break by scheme_id
        scored_alts.sort(key=lambda a: (-a.raw_metric, -a.score, a.scheme_id))
        for idx, alt in enumerate(scored_alts, start=1):
            alt.rank = idx

        return MCDMRankingResult(
            algorithm_key=self.algorithm_key,
            algorithm_name=self.algorithm_name,
            ranked_alternatives=scored_alts,
            execution_time_ms=0.0,
            metadata={
                "candidate_count": m,
                "criteria_count": n,
                "positive_ideal": {k: round(v, 6) for k, v in pos_ideal.items()},
                "negative_ideal": {k: round(v, 6) for k, v in neg_ideal.items()},
            },
        )
