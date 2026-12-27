"""
Dak Nivesh MCDM: TOPSIS (Technique for Order Preference by Similarity to Ideal Solution) Engine.
Provides deterministic multi-attribute compromise ranking for eligible postal scheme candidates.
Strictly implements:
1. Decision matrix assembly X = (x_ij).
2. Euclidean vector normalization: r_ij = x_ij / sqrt(sum(x_kj^2)).
3. Weighting: v_ij = w_j * r_ij.
4. Positive-ideal (A+) and negative-ideal (A-) derivation across utility criteria.
5. Euclidean separation distances D_i+ and D_i-.
6. Relative closeness coefficient C_i = D_i- / (D_i+ + D_i-) in [0.0, 1.0].
7. Deterministic ranking without generative AI or arbitrary heuristic constants.
"""
import math
from typing import Dict, List, Optional, Tuple

from src.dak_nivesh.citizen_domain.preferences import PreferenceCriterion
from src.dak_nivesh.mcdm.topsis_models import (
    CriterionDirection,
    TOPSISSchemeEvaluation,
    TOPSISMatrixResult,
)


class TOPSSolver:
    """
    Deterministic solver for TOPSIS multi-criteria decision ranking.
    Operates strictly on candidate schemes that have passed statutory eligibility.
    """

    @classmethod
    def rank_candidates(
        cls,
        candidate_scores: Dict[str, Dict[PreferenceCriterion, float]],
        candidate_names: Dict[str, str],
        weights: Dict[PreferenceCriterion, float],
        active_criteria: Optional[List[PreferenceCriterion]] = None,
        directions: Optional[Dict[PreferenceCriterion, CriterionDirection]] = None,
    ) -> TOPSISMatrixResult:
        """
        Executes complete TOPSIS vector normalization, distance calculation, and ranking.

        Args:
            candidate_scores: Mapping from scheme_id to dict of criterion scores (in 0.0 to 100.0).
            candidate_names: Mapping from scheme_id to human-readable scheme_name.
            weights: Normalized criterion weights w_j where sum(w_j) == 1.0.
            active_criteria: Optional ordered subset of criteria to evaluate. If omitted,
                             evaluates criteria present in weights with w_j > 0.

        Returns:
            TOPSISMatrixResult containing individual evaluations, ideal points, normalized matrices,
            and closeness coefficients.
        """
        scheme_ids = list(candidate_scores.keys())
        m = len(scheme_ids)

        # Validate weights: non-negative, finite numbers across all supplied criteria
        for c, w in weights.items():
            if w is None or math.isnan(w) or math.isinf(w):
                raise ValueError(f"Weight for criterion '{c.value}' must be finite, got {w}")
            if w < 0.0:
                raise ValueError(f"Weight for criterion '{c.value}' cannot be negative, got {w}")

        if active_criteria is None:
            criteria = [c for c, w in weights.items() if (w or 0.0) > 0.0]
        else:
            criteria = list(active_criteria)

        n = len(criteria)

        # Edge case: No candidates or no active criteria
        if m == 0 or n == 0:
            return TOPSISMatrixResult(
                evaluations=[],
                positive_ideal={},
                negative_ideal={},
                normalized_matrix={},
                weighted_normalized_matrix={},
                active_weights=weights,
                active_criteria=criteria,
                candidate_count=0,
            )

        # Validate candidate scores: non-negative, finite numbers
        for s_id in scheme_ids:
            for c in criteria:
                val = candidate_scores[s_id].get(c, 0.0)
                if val is None or math.isnan(val) or math.isinf(val):
                    raise ValueError(f"Score for scheme '{s_id}' and criterion '{c.value}' must be finite, got {val}")
                if val < 0.0:
                    raise ValueError(f"Score for scheme '{s_id}' and criterion '{c.value}' cannot be negative, got {val}")

        # 1. Normalize criteria weights across active criteria so sum strictly equals 1.0
        active_weight_sum = sum(float(weights.get(c, 0.0)) for c in criteria)
        norm_weights: Dict[PreferenceCriterion, float] = {}
        raw_norm_weights: Dict[PreferenceCriterion, float] = {}
        if active_weight_sum > 0.0:
            accum = 0.0
            for idx, c in enumerate(criteria):
                raw_w = float(weights.get(c, 0.0)) / active_weight_sum
                raw_norm_weights[c] = raw_w
                if idx == len(criteria) - 1:
                    w = round(1.0 - accum, 6)
                else:
                    w = round(raw_w, 6)
                    accum += w
                norm_weights[c] = w
        else:
            # Fallback to uniform split
            equal_w = round(1.0 / n, 6)
            norm_weights = {c: equal_w for c in criteria}
            raw_norm_weights = {c: 1.0 / n for c in criteria}

        # 2. Decision Matrix X = (x_ij)
        # 3. Vector Normalization: r_ij = x_ij / sqrt(sum_k x_kj^2)
        norm_factors: Dict[PreferenceCriterion, float] = {}
        for c in criteria:
            sum_sq = sum(float(candidate_scores[s_id].get(c, 0.0)) ** 2 for s_id in scheme_ids)
            norm_factors[c] = math.sqrt(sum_sq)

        normalized_matrix: Dict[str, Dict[PreferenceCriterion, float]] = {}
        weighted_normalized_matrix: Dict[str, Dict[PreferenceCriterion, float]] = {}
        raw_weighted_matrix: Dict[str, Dict[PreferenceCriterion, float]] = {}

        for s_id in scheme_ids:
            normalized_matrix[s_id] = {}
            weighted_normalized_matrix[s_id] = {}
            raw_weighted_matrix[s_id] = {}
            for c in criteria:
                raw_x = float(candidate_scores[s_id].get(c, 0.0))
                factor = norm_factors[c]
                # Guard against zero denominator
                if factor > 0.0:
                    r_ij = raw_x / factor
                else:
                    r_ij = 0.0
                normalized_matrix[s_id][c] = round(r_ij, 6)

                raw_v = raw_norm_weights[c] * r_ij
                raw_weighted_matrix[s_id][c] = raw_v
                weighted_normalized_matrix[s_id][c] = round(raw_v, 6)

        # 4. Determine Positive-Ideal (A+) and Negative-Ideal (A-) Solutions
        # Supports explicit BENEFIT (higher is better) and COST (lower is better) directions.
        # Defaults to BENEFIT for all criteria if directions is omitted.
        effective_directions: Dict[PreferenceCriterion, CriterionDirection] = {}
        for c in criteria:
            if directions and c in directions:
                effective_directions[c] = directions[c]
            else:
                effective_directions[c] = CriterionDirection.BENEFIT

        positive_ideal: Dict[PreferenceCriterion, float] = {}
        negative_ideal: Dict[PreferenceCriterion, float] = {}
        raw_pos_ideal: Dict[PreferenceCriterion, float] = {}
        raw_neg_ideal: Dict[PreferenceCriterion, float] = {}

        for c in criteria:
            column_v = [raw_weighted_matrix[s_id][c] for s_id in scheme_ids]
            c_dir = effective_directions[c]
            if c_dir == CriterionDirection.COST:
                # For cost criterion: Ideal Best = minimum, Ideal Worst = maximum
                raw_pos_ideal[c] = min(column_v)
                raw_neg_ideal[c] = max(column_v)
            else:
                # For benefit criterion: Ideal Best = maximum, Ideal Worst = minimum
                raw_pos_ideal[c] = max(column_v)
                raw_neg_ideal[c] = min(column_v)

            positive_ideal[c] = round(raw_pos_ideal[c], 6)
            negative_ideal[c] = round(raw_neg_ideal[c], 6)

        # 5. Compute Euclidean Separation Distances (D_i+ and D_i-)
        # 6. Compute Relative Closeness Coefficient (C_i)
        evaluations: List[TOPSISSchemeEvaluation] = []

        # Single candidate edge case (m = 1)
        if m == 1:
            s_id = scheme_ids[0]
            name = candidate_names.get(s_id, s_id)
            evaluations.append(
                TOPSISSchemeEvaluation(
                    scheme_id=s_id,
                    scheme_name=name,
                    closeness_coefficient=0.5,
                    final_score=50.0,
                    distance_positive_ideal=0.0,
                    distance_negative_ideal=0.0,
                    rank=1,
                )
            )
            return TOPSISMatrixResult(
                evaluations=evaluations,
                positive_ideal=positive_ideal,
                negative_ideal=negative_ideal,
                normalized_matrix=normalized_matrix,
                weighted_normalized_matrix=weighted_normalized_matrix,
                active_weights=norm_weights,
                active_criteria=criteria,
                directions=effective_directions,
                candidate_count=1,
            )

        for s_id in scheme_ids:
            name = candidate_names.get(s_id, s_id)

            d_plus_sq = sum(
                (raw_weighted_matrix[s_id][c] - raw_pos_ideal[c]) ** 2
                for c in criteria
            )
            d_minus_sq = sum(
                (raw_weighted_matrix[s_id][c] - raw_neg_ideal[c]) ** 2
                for c in criteria
            )

            d_plus = math.sqrt(d_plus_sq)
            d_minus = math.sqrt(d_minus_sq)

            # Denominator guard
            total_dist = d_plus + d_minus
            if total_dist > 0.0:
                c_i = d_minus / total_dist
            else:
                # When candidates are completely identical, D+ == D- == 0 -> C_i = 0.5
                c_i = 0.5

            # Clamp within [0.0, 1.0] to guard floating point rounding
            c_i = max(0.0, min(1.0, c_i))
            final_score = round(c_i * 100.0, 4)

            evaluations.append(
                TOPSISSchemeEvaluation(
                    scheme_id=s_id,
                    scheme_name=name,
                    closeness_coefficient=round(c_i, 6),
                    final_score=final_score,
                    distance_positive_ideal=round(d_plus, 6),
                    distance_negative_ideal=round(d_minus, 6),
                    rank=1,  # updated below
                )
            )

        # 7. Sort descending by closeness_coefficient C_i with deterministic tie-breaking by scheme_id
        evaluations.sort(key=lambda x: (-x.closeness_coefficient, -x.final_score, x.scheme_id))
        for rank_idx, ev in enumerate(evaluations, start=1):
            ev.rank = rank_idx

        return TOPSISMatrixResult(
            evaluations=evaluations,
            positive_ideal=positive_ideal,
            negative_ideal=negative_ideal,
            normalized_matrix=normalized_matrix,
            weighted_normalized_matrix=weighted_normalized_matrix,
            active_weights=norm_weights,
            active_criteria=criteria,
            directions=effective_directions,
            candidate_count=m,
        )
