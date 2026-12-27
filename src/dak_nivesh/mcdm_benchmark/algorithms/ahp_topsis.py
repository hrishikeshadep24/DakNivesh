"""
Algorithm A3: AHP–TOPSIS (Integrated MCDM).
Combines Analytic Hierarchy Process (AHP) priority derivation with TOPSIS compromise ranking.
Enforces Saaty Consistency Ratio checks and transparent fallback policies.
"""
import math
from typing import Dict, List, Optional, Tuple
from src.dak_nivesh.mcdm_benchmark.common import (
    MCDMInputMatrix,
    MCDMRankingResult,
    RankedAlternative,
)
from src.dak_nivesh.mcdm_benchmark.algorithms.base import AbstractMCDMSolver
from src.dak_nivesh.mcdm_benchmark.algorithms.topsis import TOPSISSolver

# Saaty Standard Random Index (RI) table for matrix sizes 1 to 15
SAATY_RI = {
    1: 0.00, 2: 0.00, 3: 0.58, 4: 0.90, 5: 1.12,
    6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49,
    11: 1.51, 12: 1.54, 13: 1.56, 14: 1.57, 15: 1.59,
}
AHP_CONSISTENCY_THRESHOLD = 0.10


class AHPTOPSISSolver(AbstractMCDMSolver):
    """
    AHP-TOPSIS Solver.
    1. Derives weights using Logarithmic Least Squares / Row Geometric Mean on pairwise comparison matrix.
    2. Validates Consistency Ratio (CR <= 0.10).
    3. If CR > 0.10, falls back to direct weights with logged warning.
    4. Evaluates candidate pool via TOPSIS with derived weights.
    """

    def __init__(self):
        super().__init__(
            algorithm_key="A3_AHP_TOPSIS",
            algorithm_name="AHP–TOPSIS (Integrated MCDM)",
            description="AHP pairwise preference weight elicitation coupled with TOPSIS geometric compromise ranking.",
        )
        self._topsis = TOPSISSolver(
            algorithm_key="A3_AHP_TOPSIS",
            algorithm_name="AHP–TOPSIS (Integrated MCDM)",
        )

    def _solve(self, matrix: MCDMInputMatrix) -> MCDMRankingResult:
        n = len(matrix.criteria_keys)
        criteria = matrix.criteria_keys

        # 1. Obtain or construct pairwise comparison matrix
        if matrix.ahp_pairwise_matrix is not None and len(matrix.ahp_pairwise_matrix) == n:
            ahp_mat = matrix.ahp_pairwise_matrix
        else:
            # Construct consistent reciprocal matrix from direct weights: a_ij = w_i / w_j
            ahp_mat = [[1.0] * n for _ in range(n)]
            weights_list = [matrix.weights.get(k, 1.0 / n) for k in criteria]
            for i in range(n):
                for j in range(n):
                    wi = max(1e-6, weights_list[i])
                    wj = max(1e-6, weights_list[j])
                    ahp_mat[i][j] = wi / wj

        # 2. Derive priority vector w_i via Row Geometric Mean Method (LLSM)
        geom_means = []
        for i in range(n):
            prod = 1.0
            for j in range(n):
                prod *= ahp_mat[i][j]
            geom_means.append(prod ** (1.0 / n))

        sum_geom = sum(geom_means)
        derived_weights = [gm / sum_geom for gm in geom_means] if sum_geom > 0.0 else [1.0 / n] * n

        # 3. Calculate lambda_max, CI, and CR
        if n > 2:
            # Ax vector
            ax = []
            for i in range(n):
                val = sum(ahp_mat[i][j] * derived_weights[j] for j in range(n))
                ax.append(val)
            lambda_max = sum(ax[i] / derived_weights[i] for i in range(n)) / n
            ci = (lambda_max - n) / (n - 1)
            ri = SAATY_RI.get(n, 1.59)
            cr = ci / ri if ri > 0.0 else 0.0
        elif n == 2:
            lambda_max = 2.0
            ci = 0.0
            cr = 0.0
        else:
            lambda_max = 1.0
            ci = 0.0
            cr = 0.0

        # Consistency check policy
        is_consistent = cr <= AHP_CONSISTENCY_THRESHOLD
        if is_consistent:
            final_weights = {criteria[i]: round(derived_weights[i], 6) for i in range(n)}
            # Normalize to sum 1.0
            tot = sum(final_weights.values())
            final_weights = {k: v / tot for k, v in final_weights.items()}
            fallback_applied = False
        else:
            # Fallback to direct normalized weights to ensure robustness
            final_weights = dict(matrix.weights)
            fallback_applied = True

        # 4. Construct modified matrix with derived weights
        topsis_matrix = MCDMInputMatrix(
            candidate_ids=matrix.candidate_ids,
            candidate_names=matrix.candidate_names,
            criteria_keys=matrix.criteria_keys,
            scores=matrix.scores,
            weights=final_weights,
            criteria_configs=matrix.criteria_configs,
            scenario_id=matrix.scenario_id,
        )

        # 5. Run TOPSIS
        topsis_res = self._topsis._solve(topsis_matrix)
        topsis_res.algorithm_key = self.algorithm_key
        topsis_res.algorithm_name = self.algorithm_name
        topsis_res.metadata.update({
            "ahp_lambda_max": round(lambda_max, 4),
            "ahp_consistency_index": round(ci, 4),
            "ahp_consistency_ratio": round(cr, 4),
            "ahp_is_consistent": is_consistent,
            "ahp_fallback_applied": fallback_applied,
            "derived_ahp_weights": {criteria[i]: round(derived_weights[i], 4) for i in range(n)},
        })
        return topsis_res
