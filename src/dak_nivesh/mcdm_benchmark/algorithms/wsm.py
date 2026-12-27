"""
Algorithm A1: Weighted Scoring Method (WSM / Simple Additive Weighting - SAW).
Linear multi-attribute utility model using min-max normalization and direct additive aggregation.
"""
from typing import Dict, List
from src.dak_nivesh.mcdm_benchmark.common import (
    MCDMInputMatrix,
    MCDMRankingResult,
    RankedAlternative,
    CriterionDirection,
)
from src.dak_nivesh.mcdm_benchmark.algorithms.base import AbstractMCDMSolver


class WSMSolver(AbstractMCDMSolver):
    """
    Weighted Scoring Method (WSM / SAW) Solver.
    Formula:
      Benefit: r_ij = (x_ij - x_j_min) / (x_j_max - x_j_min)
      Cost:    r_ij = (x_j_max - x_ij) / (x_j_max - x_j_min)
      S_i = sum_j (w_j * r_ij) * 100.0
    """

    def __init__(self):
        super().__init__(
            algorithm_key="A1_WSM",
            algorithm_name="Weighted Scoring Method (WSM/SAW)",
            description="Linear additive utility model with min-max criteria normalization.",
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
                score=100.0,
                raw_metric=1.0,
                criterion_contributions={k: round(matrix.weights[k] * 100.0, 4) for k in matrix.criteria_keys},
                extra_details={"normalization": "single_candidate_default"},
            )
            return MCDMRankingResult(
                algorithm_key=self.algorithm_key,
                algorithm_name=self.algorithm_name,
                ranked_alternatives=[alt],
                execution_time_ms=0.0,
                metadata={"candidate_count": 1, "criteria_count": n},
            )

        # 1. Compute min and max per criterion
        c_min: Dict[str, float] = {}
        c_max: Dict[str, float] = {}
        for k in matrix.criteria_keys:
            vals = [matrix.scores[cid][k] for cid in matrix.candidate_ids]
            c_min[k] = min(vals)
            c_max[k] = max(vals)

        # 2. Normalize and compute additive scores
        scored_alts: List[RankedAlternative] = []
        for cid in matrix.candidate_ids:
            cname = matrix.candidate_names.get(cid, cid)
            total_score = 0.0
            contributions: Dict[str, float] = {}

            for k in matrix.criteria_keys:
                raw_x = matrix.scores[cid][k]
                w = matrix.weights[k]
                diff = c_max[k] - c_min[k]
                cfg = matrix.criteria_configs.get(k)
                direction = cfg.direction if cfg else CriterionDirection.BENEFIT

                if diff > 1e-9:
                    if direction == CriterionDirection.COST:
                        r_ij = (c_max[k] - raw_x) / diff
                    else:
                        r_ij = (raw_x - c_min[k]) / diff
                else:
                    r_ij = 1.0  # Equal scores receive full relative score

                # Bound [0.0, 1.0]
                r_ij = max(0.0, min(1.0, r_ij))
                contrib = w * r_ij * 100.0
                contributions[k] = round(contrib, 4)
                total_score += contrib

            final_score = round(max(0.0, min(100.0, total_score)), 4)
            scored_alts.append(
                RankedAlternative(
                    scheme_id=cid,
                    scheme_name=cname,
                    rank=1,
                    score=final_score,
                    raw_metric=round(final_score / 100.0, 6),
                    criterion_contributions=contributions,
                    extra_details={"method": "SAW_MIN_MAX"},
                )
            )

        # 3. Sort descending by score, deterministic tie-breaking by scheme_id
        scored_alts.sort(key=lambda a: (-a.score, a.scheme_id))
        for idx, alt in enumerate(scored_alts, start=1):
            alt.rank = idx

        return MCDMRankingResult(
            algorithm_key=self.algorithm_key,
            algorithm_name=self.algorithm_name,
            ranked_alternatives=scored_alts,
            execution_time_ms=0.0,
            metadata={"candidate_count": m, "criteria_count": n, "normalization": "min_max"},
        )
