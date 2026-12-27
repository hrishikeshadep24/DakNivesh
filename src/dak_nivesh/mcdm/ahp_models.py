"""
Dak Nivesh MCDM: AHP Domain Models & Saaty Scale Reference.
Provides structured models for AHP results, Saaty 1-9 scale constants,
and the standard Random Index (RI) reference table.
"""
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from src.dak_nivesh.citizen_domain.preferences import PreferenceCriterion, CitizenPreferences, CRITERION_FIELD_MAP


# Standard Saaty (1980) Random Index (RI) table for sample sizes n = 1 to 10
SAATY_RANDOM_INDEX: Dict[int, float] = {
    1: 0.00,
    2: 0.00,
    3: 0.58,
    4: 0.90,
    5: 1.12,
    6: 1.24,
    7: 1.32,
    8: 1.41,
    9: 1.45,
    10: 1.49,
}

# Standard AHP consistency ratio acceptance threshold (10%)
AHP_CONSISTENCY_THRESHOLD: float = 0.10


class AHPScale:
    """Saaty 1-9 Fundamental Scale constants for pairwise comparisons."""
    EQUAL = 1.0
    SLIGHT = 2.0
    MODERATE = 3.0
    MODERATE_PLUS = 4.0
    STRONG = 5.0
    STRONG_PLUS = 6.0
    VERY_STRONG = 7.0
    VERY_STRONG_PLUS = 8.0
    EXTREME = 9.0


class AHPWeightResult(BaseModel):
    """
    Deterministic result of AHP pairwise-comparison weight derivation.
    Contains priority vector, consistency statistics, and audit trail.
    """
    criteria: List[PreferenceCriterion]
    weights: Dict[PreferenceCriterion, float]
    principal_eigenvalue: float = Field(..., description="Maximum eigenvalue lambda_max")
    consistency_index: float = Field(..., description="Consistency Index CI = (lambda_max - n) / (n - 1)")
    random_index: float = Field(..., description="Saaty Random Index RI for dimension n")
    consistency_ratio: float = Field(..., description="Consistency Ratio CR = CI / RI")
    is_consistent: bool = Field(..., description="True if CR <= 0.10 (or n <= 2)")
    matrix_size: int = Field(..., ge=1, description="Number of criteria n")
    derivation_method: str = Field(default="ROW_GEOMETRIC_MEAN", description="Weight derivation algorithm")
    warnings: List[str] = Field(default_factory=list, description="Diagnostic warnings if inconsistent")

    def to_citizen_preferences(self) -> CitizenPreferences:
        """
        Converts normalized AHP weights (sum=1.0) to CitizenPreferences (scale 0-100).
        Preserves criterion field mappings without guessing unincluded criteria.
        """
        pref = CitizenPreferences()
        for criterion, weight in self.weights.items():
            field_name = CRITERION_FIELD_MAP.get(criterion)
            if field_name:
                setattr(pref, field_name, round(weight * 100.0, 4))
        return pref
