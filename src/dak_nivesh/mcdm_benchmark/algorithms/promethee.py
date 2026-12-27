"""
Algorithm A4: PROMETHEE II (Preference Ranking Organization METHod for Enrichment Evaluations).
Implements generalized criteria preference modeling, multi-criteria preference indices,
leaving/entering flows, and complete net outranking flow ranking.
"""
from typing import Dict, List, Tuple
from src.dak_nivesh.mcdm_benchmark.common import (
    MCDMInputMatrix,
    MCDMRankingResult,
    RankedAlternative,
    CriterionDirection,
)
from src.dak_nivesh.mcdm_benchmark.algorithms.base import AbstractMCDMSolver


class PROMETHEEIISolver(AbstractMCDMSolver):
    """
    PROMETHEE II Solver.
    Preference Modeling:
      Linear preference function with indifference q and preference p:
        P_j(a, b) = 0                        if d_j <= q_j
        P_j(a, b) = (d_j - q_j) / (p_j - q_j) if q_j < d_j <= p_j
        P_j(a, b) = 1                        if d_j > p_j
      Aggregated preference: pi(a, b) = sum_j w_j * P_j(a, b)
      Leaving flow:   Phi+(a) = 1/(m-1) * sum_{b != a} pi(a, b)
      Entering flow:  Phi-(a) = 1/(m-1) * sum_{b != a} pi(b, a)
      Net outranking flow: Phi(a) = Phi+(a) - Phi-(a) in [-1.0, +1.0]
    """

    def __init__(self):
        super().__init__(
            algorithm_key="A4_PROMETHEE_II",
            algorithm_name="PROMETHEE II (Net Outranking Flow)",
            description="Pairwise outranking model with indifference and preference thresholds, producing net flows.",
        )

    @staticmethod
    def _preference_function(diff: float, q: float, p: float) -> float:
        """Type V Linear preference function with indifference threshold q and preference threshold p."""
        if diff <= q:
            return 0.0
        if diff >= p:
            return 1.0
        return (diff - q) / (p - q) if p > q else 1.0

    def _solve(self, matrix: MCDMInputMatrix) -> MCDMRankingResult:
        m = len(matrix.candidate_ids)
        n = len(matrix.criteria_keys)
        c_ids = matrix.candidate_ids
        criteria = matrix.criteria_keys

        # Single candidate edge case
        if m == 1:
            cid = c_ids[0]
            cname = matrix.candidate_names.get(cid, cid)
            alt = RankedAlternative(
                scheme_id=cid,
                scheme_name=cname,
                rank=1,
                score=100.0,
                raw_metric=0.0,
                criterion_contributions={},
                extra_details={"phi_plus": 0.0, "phi_minus": 0.0, "net_phi": 0.0},
            )
            return MCDMRankingResult(
                algorithm_key=self.algorithm_key,
                algorithm_name=self.algorithm_name,
                ranked_alternatives=[alt],
                execution_time_ms=0.0,
                metadata={"candidate_count": 1, "criteria_count": n},
            )

        # 1. Compute pairwise criterion preference P_j(a, b) and multi-criteria preference pi(a, b)
        pi: Dict[Tuple[str, str], float] = {}
        # Also track per-criterion pairwise preference for exact net flow decomposition
        p_crit: Dict[Tuple[str, str, str], float] = {}

        for a in c_ids:
            for b in c_ids:
                if a == b:
                    pi[(a, b)] = 0.0
                    continue

                agg_pref = 0.0
                for k in criteria:
                    cfg = matrix.criteria_configs.get(k)
                    q = cfg.indifference_threshold_q if cfg else 5.0
                    p = cfg.preference_threshold_p if cfg else 20.0
                    direction = cfg.direction if cfg else CriterionDirection.BENEFIT

                    xa = matrix.scores[a][k]
                    xb = matrix.scores[b][k]
                    diff = (xa - xb) if direction == CriterionDirection.BENEFIT else (xb - xa)

                    pref = self._preference_function(diff, q, p)
                    p_crit[(a, b, k)] = pref
                    agg_pref += matrix.weights[k] * pref

                pi[(a, b)] = agg_pref

        # 2. Compute outranking flows: Phi+, Phi-, and net Phi
        phi_plus: Dict[str, float] = {}
        phi_minus: Dict[str, float] = {}
        net_phi: Dict[str, float] = {}

        for a in c_ids:
            leaving = sum(pi[(a, b)] for b in c_ids if b != a) / (m - 1)
            entering = sum(pi[(b, a)] for b in c_ids if b != a) / (m - 1)
            phi_plus[a] = round(leaving, 6)
            phi_minus[a] = round(entering, 6)
            net_phi[a] = round(leaving - entering, 6)

        # 3. Exact per-criterion net flow decomposition: Phi_j(a) = 1/(m-1) * sum_{b!=a} [P_j(a,b) - P_j(b,a)]
        scored_alts: List[RankedAlternative] = []
        for a in c_ids:
            cname = matrix.candidate_names.get(a, a)
            contributions: Dict[str, float] = {}
            for k in criteria:
                crit_net = sum((p_crit.get((a, b, k), 0.0) - p_crit.get((b, a, k), 0.0)) for b in c_ids if b != a) / (m - 1)
                # Weighted contribution
                w_crit_net = matrix.weights[k] * crit_net
                contributions[k] = round(w_crit_net, 6)

            # Score scaled to [0.0, 100.0]
            # Net Phi is in [-1.0, 1.0], normalized to [0, 100] via: (Phi + 1.0) / 2.0 * 100.0
            norm_score = round(((net_phi[a] + 1.0) / 2.0) * 100.0, 4)

            scored_alts.append(
                RankedAlternative(
                    scheme_id=a,
                    scheme_name=cname,
                    rank=1,
                    score=norm_score,
                    raw_metric=net_phi[a],
                    criterion_contributions=contributions,
                    extra_details={
                        "phi_plus": phi_plus[a],
                        "phi_minus": phi_minus[a],
                        "net_phi": net_phi[a],
                    },
                )
            )

        # 4. Sort descending by net outranking flow Phi(a), tie-breaking by scheme_id
        scored_alts.sort(key=lambda x: (-x.raw_metric, -x.extra_details["phi_plus"], x.extra_details["phi_minus"], x.scheme_id))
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
                "preference_model": "Type V Linear (q=5, p=20)",
            },
        )
