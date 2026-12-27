"""
Dak Nivesh MCDM: AHP Preference Elicitation Engine.
Provides citizen pairwise comparison models, Saaty scale validation,
missing pair detection, consistency evaluation, and integration with AHPWeightDeriver.
Guarantees:
1. Zero LLM involvement in numerical decisions.
2. Strict Saaty scale enforcement (1-9 and reciprocals 1/2 to 1/9).
3. Explicit missing pair detection without inferring or guessing preferences.
4. Consistency enforcement (CR <= 0.10); contradictory matrices return AHP_INCONSISTENT.
"""
from enum import Enum
import math
from typing import Dict, List, Optional, Set, Tuple
from pydantic import BaseModel, Field, field_validator

from src.dak_nivesh.citizen_domain.preferences import PreferenceCriterion
from src.dak_nivesh.mcdm.ahp import AHPPairwiseMatrix, AHPWeightDeriver
from src.dak_nivesh.mcdm.ahp_models import (
    AHPScale,
    AHPWeightResult,
    AHP_CONSISTENCY_THRESHOLD,
)

# Valid Saaty fundamental scale values and their exact reciprocal values
VALID_SAATY_VALUES: List[float] = [
    1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    1.0 / 2.0, 1.0 / 3.0, 1.0 / 4.0, 1.0 / 5.0,
    1.0 / 6.0, 1.0 / 7.0, 1.0 / 8.0, 1.0 / 9.0,
]

SAATY_VERBAL_ANCHORS: Dict[int, str] = {
    1: "equally important",
    2: "slightly more important",
    3: "moderately more important",
    4: "moderately-to-strongly more important",
    5: "strongly more important",
    6: "strongly-to-very-strongly more important",
    7: "very strongly more important",
    8: "very-strongly-to-extremely more important",
    9: "extremely more important",
}


def validate_saaty_intensity(intensity: float, tolerance: float = 1e-4) -> float:
    """
    Validates that intensity strictly belongs to the standard Saaty 1-9 scale or its reciprocals.
    Rejects 0, negative numbers, NaN, Inf, and arbitrary continuous floats.
    """
    if intensity is None or math.isnan(intensity) or math.isinf(intensity):
        raise ValueError(f"Saaty comparison intensity must be a finite number, got {intensity}")
    if intensity <= 0.0:
        raise ValueError(f"Saaty comparison intensity must be strictly positive, got {intensity}")

    for valid_val in VALID_SAATY_VALUES:
        if abs(intensity - valid_val) < tolerance:
            return valid_val

    valid_display = "1, 2, 3, 4, 5, 6, 7, 8, 9 and reciprocals 1/2, 1/3, 1/4, 1/5, 1/6, 1/7, 1/8, 1/9"
    raise ValueError(
        f"Invalid Saaty comparison intensity: {intensity}. Allowed values are {valid_display}."
    )


class CitizenPairwiseComparison(BaseModel):
    """
    A single pairwise preference judgment between two financial criteria.
    intensity: How much more important criterion_a is compared to criterion_b.
    Example: criterion_a=RETURN, criterion_b=LIQUIDITY, intensity=3.0
    meaning 'Return is moderately more important than Liquidity'.
    """
    criterion_a: PreferenceCriterion
    criterion_b: PreferenceCriterion
    intensity: float
    explanation: Optional[str] = None

    @field_validator("intensity")
    @classmethod
    def check_saaty_intensity(cls, v: float) -> float:
        return validate_saaty_intensity(v)

    def model_post_init(self, __context) -> None:
        if self.criterion_a == self.criterion_b:
            raise ValueError(
                f"Cannot compare a criterion with itself ({self.criterion_a.value} vs {self.criterion_b.value}). "
                "Self-comparison is by definition identically 1.0 on the matrix diagonal."
            )


class CitizenAHPJudgments(BaseModel):
    """
    Collection of citizen pairwise preference judgments for a specified criteria set.
    """
    criteria: List[PreferenceCriterion] = Field(default_factory=list)
    comparisons: List[CitizenPairwiseComparison] = Field(default_factory=list)

    @field_validator("criteria")
    @classmethod
    def check_unique_criteria(cls, v: List[PreferenceCriterion]) -> List[PreferenceCriterion]:
        if len(set(v)) != len(v):
            raise ValueError(f"Criteria list contains duplicate entries: {v}")
        return v


class AHPPreferenceElicitationStatus(str, Enum):
    """Lifecycle status of citizen AHP preference elicitation."""
    AHP_CONSISTENT = "AHP_CONSISTENT"
    AHP_INCONSISTENT = "AHP_INCONSISTENT"
    AHP_NEEDS_INPUT = "AHP_NEEDS_INPUT"


class AHPPreferenceAssessment(BaseModel):
    """
    Outcome of citizen AHP preference assessment.
    Contains priority vector if consistent, or diagnostic clarification prompts if needs input / inconsistent.
    """
    status: AHPPreferenceElicitationStatus
    weight_result: Optional[AHPWeightResult] = None
    missing_comparisons: List[Tuple[PreferenceCriterion, PreferenceCriterion]] = Field(default_factory=list)
    clarification_questions: List[str] = Field(default_factory=list)
    diagnostic_explanation: str


class AHPPreferenceEngine:
    """
    Elicitation and validation engine for citizen AHP pairwise preferences.
    Coordinates missing pair detection, Saaty reciprocity enforcement,
    and AHP consistency evaluation via AHPWeightDeriver.
    """

    @classmethod
    def assess_preferences(
        cls,
        judgments: CitizenAHPJudgments,
        required_criteria: Optional[List[PreferenceCriterion]] = None,
    ) -> AHPPreferenceAssessment:
        """
        Assesses citizen pairwise comparisons across required_criteria.
        If required_criteria is not specified, uses judgments.criteria.
        
        Validates:
        1. Non-empty criteria list.
        2. All n(n-1)/2 unique pairs are supplied (no duplicate or conflicting entries).
        3. Reciprocal matrix construction.
        4. Consistency Ratio CR <= 0.10.
        """
        criteria = list(required_criteria or judgments.criteria)
        if not criteria and judgments.comparisons:
            criteria_order = []
            for comp in judgments.comparisons:
                if comp.criterion_a not in criteria_order:
                    criteria_order.append(comp.criterion_a)
                if comp.criterion_b not in criteria_order:
                    criteria_order.append(comp.criterion_b)
            criteria = criteria_order

        if not criteria:
            return AHPPreferenceAssessment(
                status=AHPPreferenceElicitationStatus.AHP_NEEDS_INPUT,
                weight_result=None,
                missing_comparisons=[],
                clarification_questions=[
                    "No criteria or comparisons provided for AHP preference assessment. Please provide pairwise comparisons across key criteria."
                ],
                diagnostic_explanation="No criteria or pairwise comparisons supplied."
            )

        n = len(criteria)

        # 1. Single criterion edge case
        if n == 1:
            crit = criteria[0]
            weight_res = AHPWeightResult(
                criteria=criteria,
                weights={crit: 1.0},
                principal_eigenvalue=1.0,
                consistency_index=0.0,
                random_index=0.0,
                consistency_ratio=0.0,
                is_consistent=True,
                matrix_size=1,
                derivation_method="ROW_GEOMETRIC_MEAN",
                warnings=[],
            )
            return AHPPreferenceAssessment(
                status=AHPPreferenceElicitationStatus.AHP_CONSISTENT,
                weight_result=weight_res,
                missing_comparisons=[],
                clarification_questions=[],
                diagnostic_explanation="Single criterion specified; receives 100% priority trivially."
            )

        # 2. Build map of supplied comparisons and check for duplicates/conflicts
        comparison_map: Dict[Tuple[PreferenceCriterion, PreferenceCriterion], float] = {}
        seen_pairs: Set[Tuple[PreferenceCriterion, PreferenceCriterion]] = set()

        for comp in judgments.comparisons:
            c1, c2 = comp.criterion_a, comp.criterion_b
            if c1 not in criteria or c2 not in criteria:
                # Comparison relates to a criterion outside the active evaluation set; skip
                continue

            pair_key = (c1, c2)
            reversed_key = (c2, c1)

            if pair_key in seen_pairs:
                # Exact duplicate comparison supplied
                existing_val = comparison_map[pair_key]
                if abs(existing_val - comp.intensity) > 1e-4:
                    raise ValueError(
                        f"Conflicting duplicate comparison for pair ({c1.value}, {c2.value}): "
                        f"previously {existing_val}, now {comp.intensity}."
                    )
                continue

            if reversed_key in seen_pairs:
                # Reversed duplicate comparison supplied
                existing_val = comparison_map[reversed_key]
                expected_inverse = 1.0 / comp.intensity
                if abs(existing_val - expected_inverse) > 1e-4:
                    raise ValueError(
                        f"Conflicting reverse comparison for pair ({c1.value}, {c2.value}): "
                        f"({c2.value}, {c1.value}) was {existing_val}, but reverse is {comp.intensity} "
                        f"(expected {expected_inverse:.4f})."
                    )
                continue

            seen_pairs.add(pair_key)
            comparison_map[pair_key] = comp.intensity

        # 3. Check for missing pairs among the n*(n-1)/2 required comparisons
        missing_pairs: List[Tuple[PreferenceCriterion, PreferenceCriterion]] = []
        clarification_questions: List[str] = []

        for i in range(n):
            for j in range(i + 1, n):
                c_i = criteria[i]
                c_j = criteria[j]

                has_forward = (c_i, c_j) in comparison_map
                has_reverse = (c_j, c_i) in comparison_map

                if not has_forward and not has_reverse:
                    missing_pairs.append((c_i, c_j))
                    q = (
                        f"How important is {c_i.value.replace('_', ' ').title()} compared with "
                        f"{c_j.value.replace('_', ' ').title()}? "
                        "Please use the Saaty 1–9 scale, where 1 means equally important and "
                        "9 means extremely more important (or fractions 1/2 to 1/9 if less important)."
                    )
                    clarification_questions.append(q)

        if missing_pairs:
            return AHPPreferenceAssessment(
                status=AHPPreferenceElicitationStatus.AHP_NEEDS_INPUT,
                weight_result=None,
                missing_comparisons=missing_pairs,
                clarification_questions=clarification_questions,
                diagnostic_explanation=(
                    f"Incomplete pairwise judgments: {len(missing_pairs)} required comparisons missing out of "
                    f"{n * (n - 1) // 2} total required. Cannot construct AHP priority vector."
                )
            )

        # 4. Construct reciprocal pairwise matrix
        matrix = AHPPairwiseMatrix.from_comparisons(criteria, comparison_map)

        # 5. Derive weights and compute consistency ratio
        weight_result = AHPWeightDeriver.derive_weights(matrix)

        # 6. Evaluate consistency threshold (CR <= 0.10)
        if weight_result.is_consistent:
            return AHPPreferenceAssessment(
                status=AHPPreferenceElicitationStatus.AHP_CONSISTENT,
                weight_result=weight_result,
                missing_comparisons=[],
                clarification_questions=[],
                diagnostic_explanation=(
                    f"AHP pairwise judgments are consistent (CR={weight_result.consistency_ratio:.4f} <= "
                    f"{AHP_CONSISTENCY_THRESHOLD:.2f}). Priority weights successfully derived."
                )
            )
        else:
            return AHPPreferenceAssessment(
                status=AHPPreferenceElicitationStatus.AHP_INCONSISTENT,
                weight_result=weight_result,
                missing_comparisons=[],
                clarification_questions=[
                    f"Your pairwise preferences contain contradictory judgments (Consistency Ratio CR = "
                    f"{weight_result.consistency_ratio:.4f}, which exceeds the 0.10 limit). "
                    "For example, if you prefer Return over Safety, and Safety over Liquidity, Return should "
                    "also be preferred over Liquidity. Please review and reconcile your comparisons."
                ],
                diagnostic_explanation=(
                    f"AHP Consistency Ratio CR={weight_result.consistency_ratio:.4f} exceeds threshold "
                    f"{AHP_CONSISTENCY_THRESHOLD:.2f}. Judgments contain logical contradictions."
                )
            )
