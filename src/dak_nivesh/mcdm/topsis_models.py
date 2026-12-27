"""
Dak Nivesh MCDM: TOPSIS Data Models.
Provides strongly typed data models for decision matrices, vector normalization,
positive/negative ideal solutions, separation distances, and relative closeness coefficients.
"""
from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from src.dak_nivesh.citizen_domain.preferences import PreferenceCriterion


class CriterionDirection(str, Enum):
    """Direction of optimization for a decision criterion."""
    BENEFIT = "BENEFIT"  # Higher value is better (Ideal best = max, Ideal worst = min)
    COST = "COST"        # Lower value is better  (Ideal best = min, Ideal worst = max)


class TOPSISSchemeEvaluation(BaseModel):
    """
    Evaluation metrics for a single scheme candidate derived by the TOPSIS engine.
    """
    scheme_id: str
    scheme_name: str
    closeness_coefficient: float = Field(..., ge=0.0, le=1.0, description="Relative closeness to ideal solution C_i in [0.0, 1.0]")
    final_score: float = Field(..., ge=0.0, le=100.0, description="Scaled final score C_i * 100.0")
    distance_positive_ideal: float = Field(..., ge=0.0, description="Euclidean separation distance D_i+ from positive ideal solution A+")
    distance_negative_ideal: float = Field(..., ge=0.0, description="Euclidean separation distance D_i- from negative ideal solution A-")
    rank: int = Field(default=1, ge=1, description="Rank within candidate set (1 = closest to ideal)")


class TOPSISMatrixResult(BaseModel):
    """
    Full audit trail of TOPSIS mathematical resolution for an eligible candidate pool.
    """
    evaluations: List[TOPSISSchemeEvaluation] = Field(default_factory=list)
    positive_ideal: Dict[PreferenceCriterion, float] = Field(default_factory=dict, description="Positive ideal solution vector A+")
    negative_ideal: Dict[PreferenceCriterion, float] = Field(default_factory=dict, description="Negative ideal solution vector A-")
    normalized_matrix: Dict[str, Dict[PreferenceCriterion, float]] = Field(
        default_factory=dict, description="Vector normalized matrix r_ij"
    )
    weighted_normalized_matrix: Dict[str, Dict[PreferenceCriterion, float]] = Field(
        default_factory=dict, description="Weighted normalized matrix v_ij = w_j * r_ij"
    )
    active_weights: Dict[PreferenceCriterion, float] = Field(
        default_factory=dict, description="Normalized criteria weights w_j used in weighting"
    )
    active_criteria: List[PreferenceCriterion] = Field(default_factory=list)
    directions: Dict[PreferenceCriterion, CriterionDirection] = Field(default_factory=dict)
    candidate_count: int = Field(default=0, ge=0)
