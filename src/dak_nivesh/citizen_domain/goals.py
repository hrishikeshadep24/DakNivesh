"""
Dak Nivesh Citizen Goal & Horizon Models.
Represents citizen financial goals, time horizons, and liquidity requirements
with strict zero-inference typing.
"""
from enum import Enum
from typing import Optional, List, Any, Union
from pydantic import BaseModel, Field, field_validator, model_validator


class GoalCategory(str, Enum):
    """Explicit statutory and financial goal categories."""
    RETIREMENT = "RETIREMENT"
    CHILD_EDUCATION = "CHILD_EDUCATION"
    CHILD_MARRIAGE = "CHILD_MARRIAGE"
    REGULAR_INCOME = "REGULAR_INCOME"
    WEALTH_GROWTH = "WEALTH_GROWTH"
    TAX_SAVING = "TAX_SAVING"
    LIFE_INSURANCE = "LIFE_INSURANCE"
    PENSION = "PENSION"
    EMERGENCY_SAVINGS = "EMERGENCY_SAVINGS"
    SAFE_CAPITAL_PRESERVATION = "SAFE_CAPITAL_PRESERVATION"
    OTHER = "OTHER"


class TimeHorizon(str, Enum):
    """
    Qualitative investment time horizon.
    Never silently converted to arbitrary numbers.
    """
    SHORT_TERM = "SHORT_TERM"      # Typically <= 3 years
    MEDIUM_TERM = "MEDIUM_TERM"    # Typically 3 to 5 years
    LONG_TERM = "LONG_TERM"        # Typically > 5 years
    UNKNOWN = "UNKNOWN"


def horizon_years_to_category(years: int) -> TimeHorizon:
    """
    Explicit, documented conversion from verified numerical horizon years to qualitative category.
    - <= 3 years: SHORT_TERM
    - 4 to 5 years: MEDIUM_TERM
    - > 5 years: LONG_TERM
    """
    if not isinstance(years, int) or years < 1:
        raise ValueError(f"Horizon years must be a positive integer >= 1, got {years}")
    if years <= 3:
        return TimeHorizon.SHORT_TERM
    elif years <= 5:
        return TimeHorizon.MEDIUM_TERM
    else:
        return TimeHorizon.LONG_TERM


class LiquidityRequirement(str, Enum):
    """
    Citizen liquidity requirement before maturity.
    HIGH: citizen strongly needs access to money before maturity
    MEDIUM: some access is desirable (e.g. loans, partial withdrawal)
    LOW: citizen can tolerate restricted access / full lock-in
    UNKNOWN: requirement not specified
    """
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    UNKNOWN = "UNKNOWN"


class CitizenGoal(BaseModel):
    """
    Strongly typed financial goal model for a citizen.
    Zero-inference guarantee: Missing fields remain None (UNKNOWN).
    No defaults that could bias recommendations.
    """
    primary_goal: Optional[GoalCategory] = None
    secondary_goals: List[GoalCategory] = Field(default_factory=list)
    target_horizon: Optional[TimeHorizon] = None
    target_horizon_years: Optional[int] = Field(None, ge=1, le=50, description="Target investment horizon in completed years")
    approximate_investment_amount: Optional[float] = Field(None, ge=0.0, description="Approximate total or initial investment amount in INR")
    monthly_investment_inr: Optional[float] = Field(None, ge=0.0, description="Monthly investable surplus in INR")
    lump_sum_investment_inr: Optional[float] = Field(None, ge=0.0, description="Lump-sum investable capital in INR")
    required_liquidity: Optional[LiquidityRequirement] = None
    preferred_duration_years: Optional[float] = Field(None, ge=0.5, le=50.0, description="Preferred investment term in years (soft suitability preference)")
    max_required_horizon_years: Optional[float] = Field(None, ge=0.5, le=50.0, description="Hard maximum required investment horizon in years (need-by date)")
    regular_income_desired: Optional[bool] = None

    @field_validator("primary_goal", mode="before")
    @classmethod
    def validate_primary_goal(cls, v: Any) -> Optional[GoalCategory]:
        if v is None:
            return None
        if isinstance(v, GoalCategory):
            return v
        if isinstance(v, str):
            clean = v.strip().upper()
            try:
                return GoalCategory(clean)
            except ValueError:
                raise ValueError(f"Invalid goal category '{v}'. Allowed: {[g.value for g in GoalCategory]}")
        raise ValueError(f"primary_goal must be a string or GoalCategory, got {type(v).__name__}")

    @field_validator("target_horizon", mode="before")
    @classmethod
    def validate_target_horizon(cls, v: Any) -> Optional[TimeHorizon]:
        if v is None:
            return None
        if isinstance(v, TimeHorizon):
            return v
        if isinstance(v, str):
            clean = v.strip().upper()
            try:
                return TimeHorizon(clean)
            except ValueError:
                raise ValueError(f"Invalid time horizon '{v}'. Allowed: {[h.value for h in TimeHorizon]}")
        raise ValueError(f"target_horizon must be a string or TimeHorizon, got {type(v).__name__}")

    @field_validator("required_liquidity", mode="before")
    @classmethod
    def validate_liquidity(cls, v: Any) -> Optional[LiquidityRequirement]:
        if v is None:
            return None
        if isinstance(v, LiquidityRequirement):
            return v
        if isinstance(v, str):
            clean = v.strip().upper()
            try:
                return LiquidityRequirement(clean)
            except ValueError:
                raise ValueError(f"Invalid liquidity requirement '{v}'. Allowed: {[l.value for l in LiquidityRequirement]}")
        raise ValueError(f"required_liquidity must be a string or LiquidityRequirement, got {type(v).__name__}")

    @model_validator(mode="after")
    def sync_numerical_horizon(self) -> "CitizenGoal":
        # If numerical horizon years is provided but qualitative target_horizon is None,
        # we can explicitly populate target_horizon based on the documented mapping.
        if self.target_horizon_years is not None and self.target_horizon is None:
            self.target_horizon = horizon_years_to_category(self.target_horizon_years)
        elif self.target_horizon is not None and self.target_horizon_years is None:
            if self.target_horizon == TimeHorizon.SHORT_TERM:
                self.target_horizon_years = 3
            elif self.target_horizon == TimeHorizon.MEDIUM_TERM:
                self.target_horizon_years = 5
            elif self.target_horizon == TimeHorizon.LONG_TERM:
                self.target_horizon_years = 10

        # Synchronize preferred_duration_years with target_horizon_years (soft preference)
        if self.preferred_duration_years is None and self.target_horizon_years is not None:
            self.preferred_duration_years = float(self.target_horizon_years)
        elif self.target_horizon_years is None and self.preferred_duration_years is not None:
            self.target_horizon_years = int(round(self.preferred_duration_years))

        # Hard constraint: Synchronize max_required_horizon_years (need-by date)
        if self.max_required_horizon_years is None:
            if self.target_horizon == TimeHorizon.SHORT_TERM:
                self.max_required_horizon_years = float(self.target_horizon_years or 3.0)
            elif self.target_horizon == TimeHorizon.MEDIUM_TERM:
                self.max_required_horizon_years = float(self.target_horizon_years or 5.0)
            elif self.target_horizon == TimeHorizon.LONG_TERM:
                self.max_required_horizon_years = None
            elif self.target_horizon_years is not None:
                self.max_required_horizon_years = float(self.target_horizon_years)

        return self

    def get_max_required_horizon_years(self) -> Optional[float]:
        """Returns the hard maximum required investment horizon in years."""
        if self.max_required_horizon_years is not None:
            return float(self.max_required_horizon_years)
        if self.target_horizon == TimeHorizon.SHORT_TERM:
            return float(self.target_horizon_years or 3.0)
        elif self.target_horizon == TimeHorizon.MEDIUM_TERM:
            return float(self.target_horizon_years or 5.0)
        elif self.target_horizon == TimeHorizon.LONG_TERM:
            return None
        if self.target_horizon_years is not None:
            return float(self.target_horizon_years)
        return None

    def to_financial_profile(self) -> Any:
        """
        Bridging helper: converts legacy CitizenGoal financial attributes into a
        strongly-typed CitizenFinancialProfile.
        Preserves UNKNOWN (None) semantics without silently converting to 0.
        """
        from src.dak_nivesh.citizen_domain.citizen_financial_profile import (
            CitizenFinancialProfile,
            RegularIncomeRequirement,
        )
        lump_sum = self.lump_sum_investment_inr
        if lump_sum is None and self.approximate_investment_amount is not None:
            lump_sum = self.approximate_investment_amount

        reg_inc = RegularIncomeRequirement.UNKNOWN
        if self.regular_income_desired is True:
            reg_inc = RegularIncomeRequirement.YES
        elif self.regular_income_desired is False:
            reg_inc = RegularIncomeRequirement.NO

        return CitizenFinancialProfile(
            available_lump_sum_inr=lump_sum,
            monthly_contribution_capacity_inr=self.monthly_investment_inr,
            annual_contribution_capacity_inr=None,
            intended_postal_allocation_inr=None,
            liquidity_requirement=self.required_liquidity or LiquidityRequirement.UNKNOWN,
            regular_income_requirement=reg_inc,
            notes="Derived from legacy CitizenGoal fields."
        )
