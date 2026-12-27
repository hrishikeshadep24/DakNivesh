"""
Algorithm A5: ELECTRE III (Elimination and Choice Expressing Reality III).
Outranking method using pseudo-criteria with Indifference (q), Preference (p), and Veto (v) thresholds,
Concordance and Discordance indices, Credibility Matrix, and Dual Distillation (descending & ascending)
with explicit detection of Incomparability.
"""
from typing import Dict, List, Set, Tuple, Optional, Any
from src.dak_nivesh.mcdm_benchmark.common import (
    MCDMInputMatrix,
    MCDMRankingResult,
    RankedAlternative,
    CriterionDirection,
)
from src.dak_nivesh.mcdm_benchmark.algorithms.base import AbstractMCDMSolver


class ELECTREIIISolver(AbstractMCDMSolver):
    """
    ELECTRE III Solver.
    1. Comprehensive Concordance Matrix C(a, b).
    2. Discordance Indices d_j(a, b) with veto effects.
    3. Outranking Credibility Matrix sigma(a, b).
    4. Dual Distillation Algorithm (Descending and Ascending).
    5. Detection and reporting of Incomparability (a R b).
    """

    def __init__(
        self,
        alpha: float = 0.30,
        beta: float = -0.15,
    ):
        super().__init__(
            algorithm_key="A5_ELECTRE_III",
            algorithm_name="ELECTRE III (Outranking & Distillation)",
            description="Outranking method with concordance, discordance, veto thresholds, and dual distillation handling incomparability.",
        )
        self.alpha = alpha
        self.beta = beta

    def _threshold_s(self, lmbda: float) -> float:
        """Roy discrimination threshold s(lambda) = alpha + beta * lambda."""
        val = self.alpha + self.beta * lmbda
        return max(0.01, round(val, 4))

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
                raw_metric=1.0,
                criterion_contributions={},
                extra_details={"incomparable_count": 0, "distillation": "single_candidate"},
            )
            return MCDMRankingResult(
                algorithm_key=self.algorithm_key,
                algorithm_name=self.algorithm_name,
                ranked_alternatives=[alt],
                execution_time_ms=0.0,
                metadata={"candidate_count": 1, "criteria_count": n, "incomparability_count": 0},
            )

        # 1. Compute Concordance and Discordance
        concordance: Dict[Tuple[str, str], float] = {}
        discordance: Dict[Tuple[str, str, str], float] = {}

        for a in c_ids:
            for b in c_ids:
                if a == b:
                    concordance[(a, b)] = 1.0
                    for k in criteria:
                        discordance[(a, b, k)] = 0.0
                    continue

                c_ab = 0.0
                for k in criteria:
                    cfg = matrix.criteria_configs.get(k)
                    q = cfg.indifference_threshold_q if cfg else 5.0
                    p = cfg.preference_threshold_p if cfg else 20.0
                    v = cfg.veto_threshold_v if cfg else 50.0
                    direction = cfg.direction if cfg else CriterionDirection.BENEFIT

                    xa = matrix.scores[a][k]
                    xb = matrix.scores[b][k]

                    # Advantage of b over a: diff = xb - xa for benefit
                    diff = (xb - xa) if direction == CriterionDirection.BENEFIT else (xa - xb)

                    # Partial concordance c_j(a, b)
                    if diff <= q:
                        c_j = 1.0
                    elif diff >= p:
                        c_j = 0.0
                    else:
                        c_j = (p - diff) / (p - q) if p > q else 0.0

                    c_ab += matrix.weights[k] * c_j

                    # Discordance d_j(a, b)
                    if diff <= p:
                        d_j = 0.0
                    elif diff >= v:
                        d_j = 1.0
                    else:
                        d_j = (diff - p) / (v - p) if v > p else 1.0

                    discordance[(a, b, k)] = round(d_j, 6)

                concordance[(a, b)] = round(c_ab, 6)

        # 2. Outranking Credibility Matrix sigma(a, b)
        sigma: Dict[Tuple[str, str], float] = {}
        for a in c_ids:
            for b in c_ids:
                if a == b:
                    sigma[(a, b)] = 1.0
                    continue

                cab = concordance[(a, b)]
                # Check for criteria with discordance > concordance
                opposing = [k for k in criteria if discordance[(a, b, k)] > cab]
                if not opposing:
                    sig = cab
                else:
                    sig = cab
                    for k in opposing:
                        dj = discordance[(a, b, k)]
                        if cab >= 1.0:
                            sig = 0.0
                            break
                        factor = (1.0 - dj) / (1.0 - cab)
                        sig *= factor
                        if sig <= 0.0:
                            sig = 0.0
                            break

                sigma[(a, b)] = round(max(0.0, min(1.0, sig)), 6)

        # 3. Dual Distillation Algorithms
        # (a) Descending Distillation
        desc_ranks = self._distill_descending(c_ids, sigma)
        # (b) Ascending Distillation
        asc_ranks = self._distill_ascending(c_ids, sigma)

        # 4. Incomparability Detection & Complete Pre-Order Synthesis
        # Incomparability occurs when a is ranked better than b in descending, but b is ranked better in ascending.
        incomparable_pairs: List[Tuple[str, str]] = []
        for i in range(m):
            for j in range(i + 1, m):
                a = c_ids[i]
                b = c_ids[j]
                d_rel = desc_ranks[a] - desc_ranks[b]
                a_rel = asc_ranks[a] - asc_ranks[b]
                if (d_rel < 0 and a_rel > 0) or (d_rel > 0 and a_rel < 0):
                    incomparable_pairs.append((a, b))

        # 5. Net Credibility Flow for continuous scoring:
        # Phi_sigma(a) = sum_{b!=a} [sigma(a, b) - sigma(b, a)] / (m - 1)
        net_cred: Dict[str, float] = {}
        for a in c_ids:
            net_val = sum(sigma[(a, b)] - sigma[(b, a)] for b in c_ids if b != a) / (m - 1)
            net_cred[a] = round(net_val, 6)

        scored_alts: List[RankedAlternative] = []
        for a in c_ids:
            cname = matrix.candidate_names.get(a, a)
            # Combined rank: average of descending and ascending rank
            avg_rank = (desc_ranks[a] + asc_ranks[a]) / 2.0
            norm_score = round(((net_cred[a] + 1.0) / 2.0) * 100.0, 4)

            scored_alts.append(
                RankedAlternative(
                    scheme_id=a,
                    scheme_name=cname,
                    rank=1,
                    score=norm_score,
                    raw_metric=net_cred[a],
                    criterion_contributions={},
                    extra_details={
                        "descending_rank": desc_ranks[a],
                        "ascending_rank": asc_ranks[a],
                        "average_distillation_rank": round(avg_rank, 2),
                        "net_credibility_flow": net_cred[a],
                    },
                )
            )

        # Sort by average distillation rank (lower rank is better), then net credibility, then scheme_id
        scored_alts.sort(key=lambda x: (x.extra_details["average_distillation_rank"], -x.raw_metric, x.scheme_id))
        for idx, alt in enumerate(scored_alts, start=1):
            alt.rank = idx

        return MCDMRankingResult(
            algorithm_key=self.algorithm_key,
            algorithm_name=self.algorithm_name,
            ranked_alternatives=scored_alts,
            execution_time_ms=0.0,
            incomparable_pairs=incomparable_pairs,
            metadata={
                "candidate_count": m,
                "criteria_count": n,
                "incomparability_count": len(incomparable_pairs),
                "incomparability_rate": round(len(incomparable_pairs) / (m * (m - 1) / 2.0), 4) if m > 1 else 0.0,
                "incomparable_pairs": [f"({p[0]}, {p[1]})" for p in incomparable_pairs],
            },
        )

    def _distill_descending(self, c_ids: List[str], sigma: Dict[Tuple[str, str], float]) -> Dict[str, int]:
        """Performs Roy descending distillation."""
        ranks: Dict[str, int] = {}
        remaining = list(c_ids)
        current_rank = 1

        while remaining:
            if len(remaining) == 1:
                ranks[remaining[0]] = current_rank
                break

            # Find max credibility among remaining
            max_sig = max(sigma[(a, b)] for a in remaining for b in remaining if a != b)
            s_val = self._threshold_s(max_sig)
            cutoff = max_sig - s_val

            # Qualification Q(a) = Power(a) - Weakness(a)
            qualifications: Dict[str, int] = {}
            for a in remaining:
                power = sum(1 for b in remaining if b != a and sigma[(a, b)] > cutoff and (sigma[(a, b)] - sigma[(b, a)]) > self._threshold_s(sigma[(a, b)]))
                weakness = sum(1 for b in remaining if b != a and sigma[(b, a)] > cutoff and (sigma[(b, a)] - sigma[(a, b)]) > self._threshold_s(sigma[(b, a)]))
                qualifications[a] = power - weakness

            max_q = max(qualifications.values())
            selected = [a for a in remaining if qualifications[a] == max_q]

            for a in selected:
                ranks[a] = current_rank
                remaining.remove(a)
            current_rank += len(selected)

        return ranks

    def _distill_ascending(self, c_ids: List[str], sigma: Dict[Tuple[str, str], float]) -> Dict[str, int]:
        """Performs Roy ascending distillation (identifies poorest alternatives first, then inverts ranks)."""
        remaining = list(c_ids)
        classes_from_bottom: List[List[str]] = []

        while remaining:
            if len(remaining) == 1:
                classes_from_bottom.append([remaining[0]])
                break

            max_sig = max(sigma[(a, b)] for a in remaining for b in remaining if a != b)
            s_val = self._threshold_s(max_sig)
            cutoff = max_sig - s_val

            qualifications: Dict[str, int] = {}
            for a in remaining:
                power = sum(1 for b in remaining if b != a and sigma[(a, b)] > cutoff and (sigma[(a, b)] - sigma[(b, a)]) > self._threshold_s(sigma[(a, b)]))
                weakness = sum(1 for b in remaining if b != a and sigma[(b, a)] > cutoff and (sigma[(b, a)] - sigma[(a, b)]) > self._threshold_s(sigma[(b, a)]))
                qualifications[a] = power - weakness

            min_q = min(qualifications.values())
            selected = [a for a in remaining if qualifications[a] == min_q]
            classes_from_bottom.append(selected)
            for a in selected:
                remaining.remove(a)

        # Invert order: the first class extracted at the bottom gets the lowest rank
        ranks: Dict[str, int] = {}
        current_rank = 1
        for cls in reversed(classes_from_bottom):
            for a in cls:
                ranks[a] = current_rank
            current_rank += len(cls)

        return ranks
