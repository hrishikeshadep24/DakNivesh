"""
Dak Nivesh Preference Weight Normalizer.
Normalizes citizen preference weights to sum to 1.0.
Implements dynamic criteria masking when citizen inputs are missing.
Handles unspecified preferences (uniform baseline) and zero-weight edge cases deterministically.
"""
from typing import Optional, Dict, List, Set, Any
from pydantic import BaseModel, Field

from src.dak_nivesh.citizen_domain.preferences import (
    CitizenPreferences,
    PreferenceCriterion,
    CRITERION_FIELD_MAP,
)


class NormalizedWeightProfile(BaseModel):
    """
    Result of preference weight normalization.
    Fully explainable with transparent trace of masking and redistribution.
    """
    preference_mode: str  # "EXPLICIT_NORMALIZED", "UNIFORM_BASELINE_UNSPECIFIED", "ALL_ZERO_WEIGHTS"
    normalized_weights: Dict[PreferenceCriterion, float] = Field(default_factory=dict)
    original_raw_weights: Dict[PreferenceCriterion, Optional[float]] = Field(default_factory=dict)
    masked_criteria: Dict[PreferenceCriterion, str] = Field(default_factory=dict)
    total_raw_weight: float = 0.0
    is_valid: bool = True
    error_message: Optional[str] = None


class WeightNormalizer:
    """
    Deterministic normalizer for citizen preference weights.
    Guarantees:
    1. sum(normalized_weights) == 1.0 when valid.
    2. Zero-inference: Unspecified preferences explicitly flagged.
    3. Uncomputable criteria dynamically masked with weight redistribution.
    4. Division-by-zero protection.
    """

    @classmethod
    def normalize_weights(
        cls,
        preferences: Optional[CitizenPreferences],
        computable_criteria: Set[PreferenceCriterion],
        uncomputable_reasons: Optional[Dict[PreferenceCriterion, str]] = None,
        criteria_subset: Optional[List[PreferenceCriterion]] = None,
    ) -> NormalizedWeightProfile:
        uncomputable_reasons = uncomputable_reasons or {}
        masked_criteria: Dict[PreferenceCriterion, str] = {}
        original_raw_weights: Dict[PreferenceCriterion, Optional[float]] = {}

        # 1. Record raw weights for all evaluated criteria
        all_criteria = list(criteria_subset) if criteria_subset is not None else list(PreferenceCriterion)
        for crit in all_criteria:
            raw_val = preferences.get_weight(crit) if preferences else None
            original_raw_weights[crit] = raw_val

        # 2. Identify masked criteria
        active_criteria: List[PreferenceCriterion] = []
        for crit in all_criteria:
            if crit in uncomputable_reasons:
                masked_criteria[crit] = uncomputable_reasons[crit]
            elif crit not in computable_criteria:
                masked_criteria[crit] = "Missing citizen context required to evaluate criterion"
            else:
                active_criteria.append(crit)

        if not active_criteria:
            return NormalizedWeightProfile(
                preference_mode="NO_COMPUTABLE_CRITERIA",
                normalized_weights={},
                original_raw_weights=original_raw_weights,
                masked_criteria=masked_criteria,
                total_raw_weight=0.0,
                is_valid=False,
                error_message="No criteria can be evaluated with current citizen information."
            )

        # 3. Case A: No preferences supplied at all (Unspecified baseline)
        if preferences is None or not preferences.has_any_preferences:
            equal_weight = round(1.0 / len(active_criteria), 6)
            norm_weights: Dict[PreferenceCriterion, float] = {}
            # Ensure exact sum of 1.0
            accum = 0.0
            for i, crit in enumerate(active_criteria):
                if i == len(active_criteria) - 1:
                    w = max(0.0, round(1.0 - accum, 6))
                else:
                    w = equal_weight
                    accum += w
                norm_weights[crit] = w

            return NormalizedWeightProfile(
                preference_mode="UNIFORM_BASELINE_UNSPECIFIED",
                normalized_weights=norm_weights,
                original_raw_weights=original_raw_weights,
                masked_criteria=masked_criteria,
                total_raw_weight=0.0,
                is_valid=True
            )

        # 4. Case B: Explicit preferences supplied
        raw_active_weights: Dict[PreferenceCriterion, float] = {}
        explicitly_provided = False
        for crit in active_criteria:
            raw_w = preferences.get_weight(crit)
            if raw_w is not None:
                explicitly_provided = True
                raw_active_weights[crit] = float(raw_w)
            else:
                raw_active_weights[crit] = 0.0

        total_active_raw = sum(raw_active_weights.values())

        # If citizen provided preferences, but none for the criteria in active_criteria (e.g. only provided safety_priority
        # which is excluded from TOPSIS), fall back to uniform baseline across active criteria rather than failing to ALL_ZERO_WEIGHTS.
        if not explicitly_provided:
            equal_weight = round(1.0 / len(active_criteria), 6)
            norm_weights: Dict[PreferenceCriterion, float] = {}
            accum = 0.0
            for i, crit in enumerate(active_criteria):
                if i == len(active_criteria) - 1:
                    w = max(0.0, round(1.0 - accum, 6))
                else:
                    w = equal_weight
                    accum += w
                norm_weights[crit] = w

            return NormalizedWeightProfile(
                preference_mode="UNIFORM_BASELINE_UNSPECIFIED",
                normalized_weights=norm_weights,
                original_raw_weights=original_raw_weights,
                masked_criteria=masked_criteria,
                total_raw_weight=0.0,
                is_valid=True
            )

        # 5. Case C: All supplied weights are explicitly zero
        if total_active_raw <= 0.0:
            return NormalizedWeightProfile(
                preference_mode="ALL_ZERO_WEIGHTS",
                normalized_weights={c: 0.0 for c in active_criteria},
                original_raw_weights=original_raw_weights,
                masked_criteria=masked_criteria,
                total_raw_weight=0.0,
                is_valid=False,
                error_message="All supplied preference weights are zero (0.0). Cannot establish decision priorities."
            )

        # 6. Normalize active weights
        normalized_weights: Dict[PreferenceCriterion, float] = {}
        accum = 0.0
        for i, crit in enumerate(active_criteria):
            if i == len(active_criteria) - 1:
                w = max(0.0, round(1.0 - accum, 6))
            else:
                w = round(raw_active_weights[crit] / total_active_raw, 6)
                accum += w
            normalized_weights[crit] = w

        return NormalizedWeightProfile(
            preference_mode="EXPLICIT_NORMALIZED",
            normalized_weights=normalized_weights,
            original_raw_weights=original_raw_weights,
            masked_criteria=masked_criteria,
            total_raw_weight=round(total_active_raw, 2),
            is_valid=True
        )
