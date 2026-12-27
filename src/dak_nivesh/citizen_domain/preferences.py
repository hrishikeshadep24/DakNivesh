"""
Dak Nivesh Citizen Preference Model.
Represents citizen priorities across financial criteria (return, liquidity, tax, safety, etc.)
with strictly bounded numerical weights (0–100) and zero-inference uncertainty preservation.
"""
from enum import Enum
import math
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, field_validator


class PreferenceCriterion(str, Enum):
    """Statutory and financial decision criteria for postal schemes."""
    RETURN = "RETURN"
    LIQUIDITY = "LIQUIDITY"
    TAX_BENEFIT = "TAX_BENEFIT"
    PAYOUT = "PAYOUT"
    DURATION = "DURATION"
    FLEXIBILITY = "FLEXIBILITY"
    SAFETY = "SAFETY"
    GOAL_ALIGNMENT = "GOAL_ALIGNMENT"


CRITERION_FIELD_MAP = {
    PreferenceCriterion.RETURN: "return_priority",
    PreferenceCriterion.LIQUIDITY: "liquidity_priority",
    PreferenceCriterion.TAX_BENEFIT: "tax_benefit_priority",
    PreferenceCriterion.PAYOUT: "payout_priority",
    PreferenceCriterion.DURATION: "duration_priority",
    PreferenceCriterion.FLEXIBILITY: "flexibility_priority",
    PreferenceCriterion.SAFETY: "safety_priority",
    PreferenceCriterion.GOAL_ALIGNMENT: "goal_alignment_priority",
}


def _validate_weight(val: Any, field_name: str) -> Optional[float]:
    """Validates that a preference weight is a finite float in [0.0, 100.0]."""
    if val is None:
        return None
    try:
        f_val = float(val)
    except (ValueError, TypeError):
        raise ValueError(f"Weight for '{field_name}' must be numeric, got {type(val).__name__}")

    if math.isnan(f_val) or math.isinf(f_val):
        raise ValueError(f"Weight for '{field_name}' must be finite, got {f_val}")
    if f_val < 0.0 or f_val > 100.0:
        raise ValueError(f"Weight for '{field_name}' must be between 0.0 and 100.0, got {f_val}")
    return f_val


class CitizenPreferences(BaseModel):
    """
    Citizen preference weights across decision criteria.
    Scale: 0.0 (Unimportant) to 100.0 (Critical).
    Zero-inference guarantee: Missing criteria remain None (UNKNOWN).
    Equal weights are NEVER assumed automatically.
    """
    return_priority: Optional[float] = Field(None, description="Importance of interest rate / yield (0-100)")
    liquidity_priority: Optional[float] = Field(None, description="Importance of early exit / liquidity (0-100)")
    tax_benefit_priority: Optional[float] = Field(None, description="Importance of 80C / tax exemption (0-100)")
    payout_priority: Optional[float] = Field(None, description="Importance of regular periodic cash flow (0-100)")
    duration_priority: Optional[float] = Field(None, description="Importance of matching exact tenure (0-100)")
    flexibility_priority: Optional[float] = Field(None, description="Importance of partial withdrawal/loan (0-100)")
    safety_priority: Optional[float] = Field(None, description="Importance of sovereign capital guarantee (0-100)")
    goal_alignment_priority: Optional[float] = Field(None, description="Importance of dedicated goal fit (0-100)")

    # User priority ordering context
    priority_order: List[str] = Field(default_factory=list, description="Ordered priority names preserved from citizen input")
    selected_needs: List[str] = Field(default_factory=list, description="Selected priority need tags")

    @field_validator(
        "return_priority",
        "liquidity_priority",
        "tax_benefit_priority",
        "payout_priority",
        "duration_priority",
        "flexibility_priority",
        "safety_priority",
        "goal_alignment_priority",
        mode="before"
    )
    @classmethod
    def validate_weights(cls, v: Any, info) -> Optional[float]:
        return _validate_weight(v, info.field_name)

    def get_weight(self, criterion: PreferenceCriterion) -> Optional[float]:
        """Returns numeric weight if KNOWN, else None (UNKNOWN)."""
        field_name = CRITERION_FIELD_MAP.get(criterion)
        if field_name:
            return getattr(self, field_name)
        return None

    def set_weight(self, criterion: PreferenceCriterion, weight: float) -> None:
        """Sets numeric weight with strict validation."""
        valid_val = _validate_weight(weight, criterion.value)
        field_name = CRITERION_FIELD_MAP.get(criterion)
        if field_name:
            setattr(self, field_name, valid_val)

    @property
    def known_criteria(self) -> List[PreferenceCriterion]:
        """Lists criteria where the citizen provided explicit weights."""
        return [
            crit for crit, f_name in CRITERION_FIELD_MAP.items()
            if getattr(self, f_name) is not None
        ]

    @property
    def unknown_criteria(self) -> List[PreferenceCriterion]:
        """Lists criteria where preference is UNKNOWN."""
        return [
            crit for crit, f_name in CRITERION_FIELD_MAP.items()
            if getattr(self, f_name) is None
        ]

    @property
    def has_any_preferences(self) -> bool:
        return len(self.known_criteria) > 0
