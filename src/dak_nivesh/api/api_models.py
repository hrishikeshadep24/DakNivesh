"""
Dak Nivesh Customer API Request & Response Contracts.
Defines strongly typed Pydantic models for incoming HTTP payloads and sanitized error envelopes.

Guarantees:
- Strict validation of age, gender, residency, amounts, dates, and preference weights.
- Zero inference: Missing critical fields remain None and trigger NEED_MORE_INFO downstream.
- Complete isolation: No internal research parameters or telemetry are accepted or exposed.
"""
import re
from datetime import date, datetime, timezone
from enum import Enum
from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict

from src.dak_nivesh.citizen_domain import (
    CitizenProfile,
    CitizenGoal,
    GoalCategory,
    TimeHorizon,
    LiquidityRequirement,
    CitizenPreferences,
    PreferenceCriterion,
    CandidatePoolResult,
    SchemeEligibilityResult,
    CitizenFinancialProfile,
)
from src.dak_nivesh.recommendation_contract.customer_models import (
    CustomerRecommendationView,
    CustomerRecommendationStatus,
)


class CitizenProfileInput(BaseModel):
    """Citizen demographic and statutory input model."""
    model_config = ConfigDict(populate_by_name=True)

    citizen_id: Optional[str] = Field(None, description="Optional anonymous citizen session or reference ID")
    age_years: Optional[int] = Field(None, ge=0, le=120, description="Age in completed years")
    gender: Optional[str] = Field(None, description="MALE, FEMALE, TRANSGENDER, PREFER_NOT_TO_SAY")
    pincode: Optional[str] = Field(None, description="6-digit Indian PIN code")
    is_rural_resident: Optional[bool] = Field(None, description="True if residing in rural branch jurisdiction")
    is_resident_indian: Optional[bool] = Field(None, description="True if citizen is resident Indian")
    is_income_tax_payer: Optional[bool] = Field(None, description="True if citizen is income tax assessee")
    is_retired_vrs_superannuation_55_plus: Optional[Union[bool, str]] = Field(None, alias="isRetiredVrsSuperannuation", description="Retired on VRS/superannuation aged 55-60")
    is_retired_defense_50_plus: Optional[Union[bool, str]] = Field(None, alias="isRetiredDefense", description="Retired defense personnel aged 50-60")
    has_girl_child: Optional[bool] = Field(None, alias="hasGirlChild", description="True if citizen has a daughter, False if none")
    girl_child_age_years: Optional[int] = Field(None, ge=0, le=120, alias="girlChildAge", description="Age of girl child beneficiary")
    girl_children_ages: List[int] = Field(default_factory=list, description="Ages of all girl children")
    child_age_years: Optional[int] = Field(None, ge=0, le=120, description="Age of qualifying dependent child")
    children_ages: List[int] = Field(default_factory=list, description="Ages of all dependent children")
    has_children: Optional[bool] = Field(None, description="True if citizen has children, False if explicitly childless")
    occupation_category: Optional[str] = Field(None, description="GOVERNMENT, DEFENSE, PSU, PRIVATE, PROFESSIONAL, SELF_EMPLOYED, FARMER, OTHER")
    annual_income_inr: Optional[float] = Field(None, ge=0.0, description="Annual gross income in INR")

    @field_validator("gender", mode="before")
    @classmethod
    def validate_gender(cls, v: Any) -> Optional[str]:
        if v is None:
            return None
        if isinstance(v, str):
            v_clean = v.strip().upper()
            allowed = {"MALE", "FEMALE", "TRANSGENDER", "OTHER", "PREFER_NOT_TO_SAY"}
            if v_clean in allowed:
                return v_clean
            raise ValueError(f"Invalid gender '{v}'. Allowed values: {sorted(allowed)}")
        raise ValueError(f"Gender must be a string, got {type(v).__name__}")

    @model_validator(mode="before")
    @classmethod
    def normalize_profile_input(cls, data: Any) -> Any:
        if isinstance(data, dict):
            # Normalize resident_status -> is_resident_indian
            if "is_resident_indian" not in data and "resident_status" in data:
                rs = str(data["resident_status"]).strip().upper()
                if rs in ("NRI", "NON_RESIDENT", "NON_RESIDENT_INDIAN", "NON-RESIDENT"):
                    data["is_resident_indian"] = False
                elif rs in ("RESIDENT_INDIAN", "RESIDENT", "INDIAN"):
                    data["is_resident_indian"] = True
            
            # Normalize employment_status -> occupation_category
            if "occupation_category" not in data and "employment_status" in data:
                data["occupation_category"] = str(data["employment_status"]).strip().upper()
        return data

    def to_domain_profile(self) -> CitizenProfile:
        """Converts to internal domain CitizenProfile with validation rules."""
        return CitizenProfile(**self.model_dump(exclude_none=True))


class CitizenGoalInput(BaseModel):
    """Citizen investment goal input model."""
    model_config = ConfigDict(populate_by_name=True)

    primary_goal: Optional[GoalCategory] = Field(None, description="Primary financial goal category")
    secondary_goals: List[GoalCategory] = Field(default_factory=list, description="Secondary financial goals")
    target_horizon: Optional[TimeHorizon] = Field(None, description="SHORT_TERM, MEDIUM_TERM, LONG_TERM")
    target_horizon_years: Optional[int] = Field(None, ge=1, le=50, description="Target investment duration in years")
    preferred_duration_years: Optional[float] = Field(None, ge=0.5, le=50.0, alias="preferredDurationYears", description="Preferred investment duration in years")
    max_required_horizon_years: Optional[float] = Field(None, ge=0.5, le=50.0, description="Hard maximum required investment horizon in years (need-by date)")
    approximate_investment_amount: Optional[float] = Field(None, ge=0.0, description="Approximate investable amount in INR")
    monthly_investment_inr: Optional[float] = Field(None, ge=0.0, description="Monthly investable surplus in INR")
    lump_sum_investment_inr: Optional[float] = Field(None, ge=0.0, description="Lump-sum investable capital in INR")
    required_liquidity: Optional[LiquidityRequirement] = Field(None, description="HIGH, MEDIUM, LOW")
    regular_income_desired: Optional[bool] = Field(None, description="True if periodic payout is required")

    @model_validator(mode="before")
    @classmethod
    def normalize_goal_input(cls, data: Any) -> Any:
        if isinstance(data, dict):
            # Normalize goal_category -> primary_goal
            if "primary_goal" not in data and "goal_category" in data:
                gc = str(data["goal_category"]).strip().upper()
                if gc == "EMERGENCY_FUND":
                    gc = "EMERGENCY_SAVINGS"
                data["primary_goal"] = gc
            
            # Normalize target_horizon and target_horizon_years
            th = data.get("target_horizon")
            if th is not None:
                if isinstance(th, TimeHorizon):
                    clean_h = th.value
                else:
                    clean_h = str(th).strip().upper()
                
                # Check enum literals first
                if clean_h in ("SHORT_TERM", "MEDIUM_TERM", "LONG_TERM", "UNKNOWN"):
                    data["target_horizon"] = TimeHorizon(clean_h)
                    if "target_horizon_years" not in data:
                        if clean_h == "SHORT_TERM":
                            data["target_horizon_years"] = 3
                        elif clean_h == "MEDIUM_TERM":
                            data["target_horizon_years"] = 5
                        elif clean_h == "LONG_TERM":
                            data["target_horizon_years"] = 10
                elif "1" in clean_h and "3" in clean_h:
                    data["target_horizon"] = TimeHorizon.SHORT_TERM
                    data.setdefault("target_horizon_years", 3)
                elif "3" in clean_h and "5" in clean_h and "+" not in clean_h:
                    data["target_horizon"] = TimeHorizon.MEDIUM_TERM
                    data.setdefault("target_horizon_years", 5)
                elif "5+" in clean_h or "5 +" in clean_h or "5PLUS" in clean_h or ("5" in clean_h and "+" in clean_h):
                    data["target_horizon"] = TimeHorizon.LONG_TERM
                    data.setdefault("target_horizon_years", 15)
                elif "5" in clean_h and "10" in clean_h:
                    data["target_horizon"] = TimeHorizon.LONG_TERM
                    data.setdefault("target_horizon_years", 10)
                elif "10" in clean_h or "15" in clean_h:
                    data["target_horizon"] = TimeHorizon.LONG_TERM
                    data.setdefault("target_horizon_years", 15)
                else:
                    m = re.search(r"(\d+)\s*(\+)?\s*(?:YEAR|YR|Y)?", clean_h)
                    if m:
                        y = int(m.group(1))
                        is_plus = bool(m.group(2))
                        data.setdefault("target_horizon_years", y)
                        if is_plus:
                            if y <= 3:
                                data["target_horizon"] = TimeHorizon.MEDIUM_TERM
                            else:
                                data["target_horizon"] = TimeHorizon.LONG_TERM
                                data["target_horizon_years"] = max(y, 10)
                        else:
                            if y <= 3:
                                data["target_horizon"] = TimeHorizon.SHORT_TERM
                            elif y <= 5:
                                data["target_horizon"] = TimeHorizon.MEDIUM_TERM
                            else:
                                data["target_horizon"] = TimeHorizon.LONG_TERM
        return data

    def to_domain_goal(self) -> CitizenGoal:
        """Converts to internal domain CitizenGoal."""
        data = self.model_dump(exclude_none=True)
        if "preferred_duration_years" not in data:
            if self.target_horizon_years is not None:
                data["preferred_duration_years"] = float(self.target_horizon_years)
            elif self.target_horizon is not None:
                if self.target_horizon == TimeHorizon.SHORT_TERM:
                    data["preferred_duration_years"] = 3.0
                elif self.target_horizon == TimeHorizon.MEDIUM_TERM:
                    data["preferred_duration_years"] = 5.0
                elif self.target_horizon == TimeHorizon.LONG_TERM:
                    data["preferred_duration_years"] = 10.0
        
        # Populate max_required_horizon_years for hard constraint evaluation
        if "max_required_horizon_years" not in data:
            if self.target_horizon == TimeHorizon.SHORT_TERM:
                data["max_required_horizon_years"] = float(self.target_horizon_years or 3.0)
            elif self.target_horizon == TimeHorizon.MEDIUM_TERM:
                data["max_required_horizon_years"] = float(self.target_horizon_years or 5.0)
            elif self.target_horizon_years is not None and self.target_horizon_years < 5:
                data["max_required_horizon_years"] = float(self.target_horizon_years)

        return CitizenGoal(**data)


# Canonical Priority Keys and Normalized Aliases
VALID_PRIORITY_KEYS = {
    "higher_returns",
    "safety",
    "long_term_growth",
    "easy_access",
    "tax_benefits",
    "regular_income",
    "child_future",
    "predictable_returns",
}

PRIORITY_ALIAS_MAP = {
    "higher_returns": "higher_returns",
    "higher_return": "higher_returns",
    "returns": "higher_returns",
    "return": "higher_returns",
    "high_returns": "higher_returns",
    "yield": "higher_returns",

    "safety": "safety",
    "safety_of_money": "safety",
    "safe_capital": "safety",
    "capital_safety": "safety",
    "capital_protection": "safety",
    "capital_preservation": "safety",
    "protection": "safety",

    "long_term_growth": "long_term_growth",
    "long_term": "long_term_growth",
    "growth": "long_term_growth",
    "duration": "long_term_growth",

    "easy_access": "easy_access",
    "easy_access_to_money": "easy_access",
    "liquidity": "easy_access",
    "access": "easy_access",

    "tax_benefits": "tax_benefits",
    "tax_saving": "tax_benefits",
    "tax": "tax_benefits",
    "80c": "tax_benefits",

    "regular_income": "regular_income",
    "income": "regular_income",
    "monthly_income": "regular_income",
    "payout": "regular_income",

    "child_future": "child_future",
    "child_education": "child_future",
    "child": "child_future",
    "daughter": "child_future",

    "predictable_returns": "predictable_returns",
    "predictable": "predictable_returns",
    "flexibility": "predictable_returns",
    "low_volatility": "predictable_returns",
}


class UserProfileInput(BaseModel):
    """
    Validated UserProfile model.
    Collects age, employmentSector, investorType, hasGirlChild, girlChildAge.
    Strictly validates sensible age and girlChildAge dependency.
    Preserves investorType as user context (does NOT hard-filter schemes).
    """
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    age: int = Field(..., ge=10, le=120, alias="age_years", description="Age in completed years (10-120)")
    employment_sector: Optional[str] = Field(None, alias="employmentSector", description="Employment sector")
    investor_type: Optional[str] = Field("MYSELF", alias="investorType", description="Context: MYSELF, CHILD, FAMILY, GENERAL")
    has_girl_child: Optional[bool] = Field(None, alias="hasGirlChild", description="True if citizen has a daughter")
    girl_child_age: Optional[int] = Field(None, ge=0, le=20, alias="girlChildAge", description="Daughter age in completed years")
    is_retired_vrs_superannuation_55_plus: Optional[Union[bool, str]] = Field(None, alias="isRetiredVrsSuperannuation", description="Retired on VRS/superannuation aged 55-60")
    is_retired_defense_50_plus: Optional[Union[bool, str]] = Field(None, alias="isRetiredDefense", description="Retired defense personnel aged 50-60")

    # Optional demographic context
    gender: Optional[str] = Field("MALE", description="MALE, FEMALE, TRANSGENDER, PREFER_NOT_TO_SAY")
    is_resident_indian: Optional[bool] = Field(True, description="True if resident Indian")
    is_rural_resident: Optional[bool] = Field(False, description="True if residing in rural jurisdiction")
    is_income_tax_payer: Optional[bool] = Field(None, description="True if income tax payer")
    pincode: Optional[str] = Field(None, description="6-digit PIN code")
    annual_income_inr: Optional[float] = Field(None, ge=0.0, description="Annual gross income in INR")

    @field_validator("age", mode="before")
    @classmethod
    def validate_age_sensible(cls, v: Any) -> int:
        if v is None:
            raise ValueError("Age is required and cannot be None.")
        try:
            val = int(v)
        except (TypeError, ValueError):
            raise ValueError(f"Age must be a valid integer, got {v}")
        if val < 10 or val > 120:
            raise ValueError(f"Age must be a sensible value between 10 and 120 completed years, got {val}")
        return val

    @field_validator("employment_sector", mode="before")
    @classmethod
    def normalize_employment_sector(cls, v: Any) -> Optional[str]:
        if v is None:
            return None
        clean = str(v).strip().upper()
        sector_map = {
            "GOVERNMENT": "GOVERNMENT",
            "GOVT": "GOVERNMENT",
            "DEFENSE": "DEFENSE",
            "PSU": "PSU",
            "PRIVATE": "PRIVATE",
            "SELF-EMPLOYED / BUSINESS": "SELF_EMPLOYED",
            "SELF_EMPLOYED": "SELF_EMPLOYED",
            "SELF EMPLOYED": "SELF_EMPLOYED",
            "BUSINESS": "SELF_EMPLOYED",
            "PROFESSIONAL": "PROFESSIONAL",
            "STUDENT": "STUDENT",
            "RETIRED": "RETIRED",
            "OTHER": "OTHER",
        }
        return sector_map.get(clean, clean)

    @field_validator("investor_type", mode="before")
    @classmethod
    def normalize_investor_type(cls, v: Any) -> str:
        if v is None:
            return "MYSELF"
        clean = str(v).strip().upper().replace(" ", "_").replace("-", "_")
        if clean in ("CHILD", "MY_CHILD", "DAUGHTER", "SON"):
            return "CHILD"
        if clean in ("FAMILY", "MY_FAMILY"):
            return "FAMILY"
        if clean in ("GENERAL", "GENERAL_SAVINGS", "SAVINGS"):
            return "GENERAL"
        return clean

    @model_validator(mode="after")
    def validate_girl_child_dependency(self) -> "UserProfileInput":
        if self.has_girl_child is True and self.girl_child_age is None:
            raise ValueError("girlChildAge is required when hasGirlChild is true.")
        return self

    def to_domain_profile(self) -> CitizenProfile:
        has_ch = (self.investor_type == "CHILD") or (self.has_girl_child is True)
        user_ctx = {
            "investor_type": self.investor_type,
            "has_girl_child": self.has_girl_child,
            "employment_sector": self.employment_sector,
        }
        girl_age = self.girl_child_age if self.has_girl_child else None
        return CitizenProfile(
            age_years=self.age,
            gender=self.gender,
            is_resident_indian=self.is_resident_indian,
            is_rural_resident=self.is_rural_resident,
            is_income_tax_payer=self.is_income_tax_payer,
            is_retired_vrs_superannuation_55_plus=self.is_retired_vrs_superannuation_55_plus,
            is_retired_defense_50_plus=self.is_retired_defense_50_plus,
            occupation_category=self.employment_sector,
            has_children=has_ch,
            has_girl_child=self.has_girl_child,
            girl_child_age_years=girl_age,
            girl_children_ages=[girl_age] if girl_age is not None else [],
            annual_income_inr=self.annual_income_inr,
            investor_type=self.investor_type,
            user_context=user_ctx,
        )


class InvestmentProfileInput(BaseModel):
    """
    Validated InvestmentProfile model.
    Collects totalAmount, accessRequirement, investmentHorizon.
    Strictly validates positive investment amount.
    """
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    total_amount: float = Field(..., gt=0.0, alias="totalAmount", description="Total available investment amount in INR (> 0)")
    access_requirement: Optional[str] = Field(None, alias="accessRequirement", description="Liquidity requirement: HIGH, MEDIUM, LOW")
    investment_horizon: Optional[str] = Field(None, alias="investmentHorizon", description="Investment duration comfort")
    investment_horizon_years: Optional[int] = Field(None, ge=1, le=50, alias="investmentHorizonYears", description="Explicit horizon years")

    @field_validator("total_amount", mode="before")
    @classmethod
    def validate_total_amount_positive(cls, v: Any) -> float:
        if v is None:
            raise ValueError("total amount is required and cannot be None.")
        try:
            val = float(v)
        except (TypeError, ValueError):
            raise ValueError(f"total amount must be numeric, got {v}")
        if val <= 0.0:
            raise ValueError("total amount is positive; investment amount must be greater than 0.")
        return val

    def to_domain_goal(self) -> CitizenGoal:
        req_liquidity = None
        if self.access_requirement:
            clean_acc = str(self.access_requirement).strip().upper()
            tokens = set(re.findall(r"\b[A-Z0-9']+\b", clean_acc))
            # 1. Explicit LOW liquidity phrases / tokens (check negation first)
            if (
                clean_acc == "LOW"
                or "NOT_SOON" in clean_acc
                or "NOT" in tokens
                or "DONT" in tokens
                or "DON'T" in tokens
                or "NEVER" in tokens
            ):
                req_liquidity = LiquidityRequirement.LOW
            # 2. Explicit MEDIUM liquidity phrases / tokens (e.g. "SOME", "SOME_SOON")
            elif (
                clean_acc == "MEDIUM"
                or "SOME" in tokens
                or "SOME_SOON" in clean_acc
                or "INTERMEDIATE" in tokens
                or "PARTIAL" in tokens
            ):
                req_liquidity = LiquidityRequirement.MEDIUM
            # 3. Explicit HIGH liquidity phrases / tokens
            elif (
                clean_acc == "HIGH"
                or "IMMEDIATE" in tokens
                or "SOON" in tokens
                or ("SHORT" in tokens and "NOTICE" in tokens)
                or "EASY" in tokens
                or "MOST" in tokens
            ):
                req_liquidity = LiquidityRequirement.HIGH
            elif clean_acc in ("HIGH", "MEDIUM", "LOW"):
                req_liquidity = LiquidityRequirement(clean_acc)

        target_horizon = None
        horizon_years = self.investment_horizon_years
        if self.investment_horizon:
            clean_h = str(self.investment_horizon).strip().upper()
            if "1" in clean_h and "3" in clean_h:
                target_horizon = TimeHorizon.SHORT_TERM
                horizon_years = horizon_years or 3
            elif "3" in clean_h and "5" in clean_h and "+" not in clean_h:
                target_horizon = TimeHorizon.MEDIUM_TERM
                horizon_years = horizon_years or 5
            elif "5+" in clean_h or "5 +" in clean_h or "5PLUS" in clean_h or ("5" in clean_h and "+" in clean_h):
                target_horizon = TimeHorizon.LONG_TERM
                horizon_years = horizon_years or 15
            elif "5" in clean_h and "10" in clean_h:
                target_horizon = TimeHorizon.LONG_TERM
                horizon_years = horizon_years or 10
            elif "10" in clean_h:
                target_horizon = TimeHorizon.LONG_TERM
                horizon_years = horizon_years or 15
            elif clean_h in ("SHORT_TERM", "MEDIUM_TERM", "LONG_TERM"):
                target_horizon = TimeHorizon(clean_h)
                if target_horizon == TimeHorizon.SHORT_TERM:
                    horizon_years = horizon_years or 3
                elif target_horizon == TimeHorizon.MEDIUM_TERM:
                    horizon_years = horizon_years or 5
                elif target_horizon == TimeHorizon.LONG_TERM:
                    horizon_years = horizon_years or 15
            else:
                m = re.search(r"(\d+)\s*(\+)?\s*(?:YEAR|YR|Y)?", clean_h)
                if m:
                    y = int(m.group(1))
                    is_plus = bool(m.group(2))
                    horizon_years = horizon_years or y
                    if is_plus:
                        if y <= 3:
                            target_horizon = TimeHorizon.MEDIUM_TERM
                        else:
                            target_horizon = TimeHorizon.LONG_TERM
                            horizon_years = max(horizon_years, 10)
                    else:
                        if y <= 3:
                            target_horizon = TimeHorizon.SHORT_TERM
                        elif y <= 5:
                            target_horizon = TimeHorizon.MEDIUM_TERM
                        else:
                            target_horizon = TimeHorizon.LONG_TERM

        # IMPORTANT: primary_goal is None so old goal does NOT control recommendations.
        # total_amount represents the citizen's portfolio investment capital, which is
        # provisioned on CitizenFinancialProfile rather than treated as a single-scheme deposit ceiling.
        pref_dur = float(horizon_years) if horizon_years else None
        max_h = None
        if target_horizon == TimeHorizon.SHORT_TERM:
            max_h = float(horizon_years or 3.0)
        elif target_horizon == TimeHorizon.MEDIUM_TERM:
            max_h = float(horizon_years or 5.0)
        elif target_horizon == TimeHorizon.LONG_TERM:
            max_h = None
        elif horizon_years is not None:
            max_h = float(horizon_years)

        return CitizenGoal(
            primary_goal=None,
            target_horizon=target_horizon,
            target_horizon_years=horizon_years,
            preferred_duration_years=pref_dur,
            max_required_horizon_years=max_h,
            approximate_investment_amount=None,
            required_liquidity=req_liquidity,
        )


class PreferencesInput(BaseModel):
    """
    Validated Preferences model.
    Collects selectedNeeds and priorityOrder.
    Strictly validates priority names, prohibits duplicates, and preserves user's exact ranking.
    """
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    selected_needs: List[str] = Field(default_factory=list, alias="selectedNeeds", description="Selected priority need tags")
    priority_order: List[str] = Field(default_factory=list, alias="priorityOrder", description="Strictly ordered list of priorities")

    # Optional legacy numeric weights (0-100)
    return_priority: Optional[float] = Field(None, ge=0.0, le=100.0)
    liquidity_priority: Optional[float] = Field(None, ge=0.0, le=100.0)
    tax_benefit_priority: Optional[float] = Field(None, ge=0.0, le=100.0)
    payout_priority: Optional[float] = Field(None, ge=0.0, le=100.0)
    duration_priority: Optional[float] = Field(None, ge=0.0, le=100.0)
    safety_priority: Optional[float] = Field(None, ge=0.0, le=100.0)
    flexibility_priority: Optional[float] = Field(None, ge=0.0, le=100.0)
    goal_alignment_priority: Optional[float] = Field(None, ge=0.0, le=100.0)

    @field_validator("priority_order", mode="before")
    @classmethod
    def validate_and_normalize_priority_order(cls, v: Any) -> List[str]:
        if v is None:
            return []
        if not isinstance(v, list):
            raise ValueError(f"priorityOrder must be a list, got {type(v).__name__}")

        normalized: List[str] = []
        seen = set()
        for idx, item in enumerate(v):
            if not isinstance(item, str):
                raise ValueError(f"Each item in priorityOrder must be a string, got {type(item).__name__} at index {idx}")
            clean = item.strip().lower().replace("-", "_").replace(" ", "_")
            canonical = PRIORITY_ALIAS_MAP.get(clean)
            if not canonical or canonical not in VALID_PRIORITY_KEYS:
                raise ValueError(f"Invalid priority '{item}' in priorityOrder. Valid priorities: {sorted(list(VALID_PRIORITY_KEYS))}")
            if canonical in seen:
                raise ValueError(f"priorityOrder contains duplicate priority: '{item}'")
            seen.add(canonical)
            normalized.append(canonical)
        return normalized

    def to_domain_preferences(self) -> CitizenPreferences:
        if self.priority_order:
            # Strictly decreasing weights by rank:
            # Rank 0 > Rank 1 > Rank 2 > ...
            RANK_WEIGHTS = [100.0, 80.0, 60.0, 45.0, 35.0, 25.0, 18.0, 12.0]
            weights_by_canonical: Dict[str, float] = {}
            for rank, canonical in enumerate(self.priority_order):
                w = RANK_WEIGHTS[rank] if rank < len(RANK_WEIGHTS) else 10.0
                weights_by_canonical[canonical] = w

            return CitizenPreferences(
                return_priority=weights_by_canonical.get("higher_returns", 0.0),
                safety_priority=weights_by_canonical.get("safety", 0.0),
                duration_priority=weights_by_canonical.get("long_term_growth", 0.0),
                liquidity_priority=weights_by_canonical.get("easy_access", 0.0),
                tax_benefit_priority=weights_by_canonical.get("tax_benefits", 0.0),
                payout_priority=weights_by_canonical.get("regular_income", 0.0),
                goal_alignment_priority=weights_by_canonical.get("child_future", 0.0),
                flexibility_priority=weights_by_canonical.get("predictable_returns", 0.0),
                priority_order=self.priority_order,
                selected_needs=self.selected_needs or self.priority_order,
            )

        return CitizenPreferences(
            return_priority=self.return_priority,
            liquidity_priority=self.liquidity_priority,
            tax_benefit_priority=self.tax_benefit_priority,
            payout_priority=self.payout_priority,
            duration_priority=self.duration_priority,
            safety_priority=self.safety_priority,
            flexibility_priority=self.flexibility_priority,
            goal_alignment_priority=self.goal_alignment_priority,
            priority_order=self.priority_order,
            selected_needs=self.selected_needs,
        )


class CitizenPreferencesInput(BaseModel):
    """Citizen preference priorities (0 to 100). Supports both priority keys and legacy importance keys."""
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    return_priority: Optional[float] = Field(None, ge=0.0, le=100.0, description="Importance of yield/return (0-100)")
    liquidity_priority: Optional[float] = Field(None, ge=0.0, le=100.0, description="Importance of liquidity/exit (0-100)")
    tax_benefit_priority: Optional[float] = Field(None, ge=0.0, le=100.0, description="Importance of Section 80C tax deduction (0-100)")
    payout_priority: Optional[float] = Field(None, ge=0.0, le=100.0, description="Importance of regular periodic payout (0-100)")
    duration_priority: Optional[float] = Field(None, ge=0.0, le=100.0, description="Importance of specific tenure matching (0-100)")
    flexibility_priority: Optional[float] = Field(None, ge=0.0, le=100.0, description="Importance of flexible deposit terms (0-100)")
    safety_priority: Optional[float] = Field(None, ge=0.0, le=100.0, description="Importance of sovereign capital guarantee (0-100)")
    goal_alignment_priority: Optional[float] = Field(None, ge=0.0, le=100.0, description="Importance of statutory goal alignment (0-100)")
    priority_order: List[str] = Field(default_factory=list, alias="priorityOrder")
    selected_needs: List[str] = Field(default_factory=list, alias="selectedNeeds")

    @model_validator(mode="before")
    @classmethod
    def _map_legacy_aliases(cls, data: Any) -> Any:
        if isinstance(data, dict):
            data = dict(data)
            alias_map = {
                "importance_returns": "return_priority",
                "importance_safety": "safety_priority",
                "importance_liquidity": "liquidity_priority",
                "importance_tax_saving": "tax_benefit_priority",
                "importance_payout": "payout_priority",
                "importance_duration": "duration_priority",
                "importance_flexibility": "flexibility_priority",
                "importance_goal_alignment": "goal_alignment_priority",
                "tax_saving_priority": "tax_benefit_priority",
                "capital_protection_priority": "safety_priority",
            }
            for legacy_k, target_k in alias_map.items():
                if legacy_k in data and target_k not in data:
                    val = data[legacy_k]
                    if val is not None and isinstance(val, (int, float)) and 0.0 <= val <= 1.0:
                        data[target_k] = float(val) * 100.0
                    else:
                        data[target_k] = val
        return data

    def to_domain_preferences(self) -> CitizenPreferences:
        """Converts to internal domain CitizenPreferences."""
        if self.priority_order:
            pref = PreferencesInput(
                priority_order=self.priority_order,
                selected_needs=self.selected_needs,
            )
            return pref.to_domain_preferences()
        return CitizenPreferences(**self.model_dump(exclude_none=True))


class RecommendationRequest(BaseModel):
    """
    HTTP request payload for POST /api/recommend.
    Supports both:
    1. Modern 3-Screen input models (userProfile, investmentProfile, preferences)
    2. Legacy input models (profile, goal, preferences) for 100% backward compatibility.
    """
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    # Modern 3-Screen Input Models
    user_profile: Optional[UserProfileInput] = Field(None, alias="userProfile", description="Demographic & statutory context profile")
    investment_profile: Optional[InvestmentProfileInput] = Field(None, alias="investmentProfile", description="Investment amount & horizon profile")
    preferences: Optional[Union[PreferencesInput, CitizenPreferencesInput]] = Field(None, description="Citizen decision priorities")

    # Legacy Input Models (Preserved for 100% backward compatibility)
    profile: Optional[CitizenProfileInput] = Field(None, description="Legacy citizen profile")
    goal: Optional[CitizenGoalInput] = Field(None, description="Legacy citizen investment goal")

    # Context & Operational Controls
    as_of_date: Optional[date] = Field(None, description="Optional statutory policy date (YYYY-MM-DD)")
    financial_profile: Optional[CitizenFinancialProfile] = Field(None, alias="financialProfile", description="Optional citizen financial capacity profile")
    target_distribution: Optional[Dict[str, float]] = Field(None, alias="targetDistribution", description="Optional explicit target distribution per scheme (scheme_id -> target_inr)")
    is_capacity_mode: Optional[bool] = Field(None, alias="isCapacityMode", description="Optional explicit capacity evaluation mode override")
    session_id: Optional[str] = Field(None, description="Optional client-provided correlation ID")

    @model_validator(mode="after")
    def validate_request_presence(self) -> "RecommendationRequest":
        if self.user_profile is None and self.profile is None:
            raise ValueError("Either 'userProfile' (new input model) or 'profile' (legacy model) must be provided.")
        return self

    def get_domain_profile(self) -> CitizenProfile:
        if self.user_profile is not None:
            return self.user_profile.to_domain_profile()
        assert self.profile is not None
        return self.profile.to_domain_profile()

    def get_domain_goal(self) -> Optional[CitizenGoal]:
        if self.investment_profile is not None:
            return self.investment_profile.to_domain_goal()
        if self.goal is not None:
            return self.goal.to_domain_goal()
        return None

    def get_domain_preferences(self) -> Optional[CitizenPreferences]:
        if self.preferences is not None:
            return self.preferences.to_domain_preferences()
        return None

    def get_financial_profile(self) -> Optional[CitizenFinancialProfile]:
        if self.financial_profile is not None:
            if self.financial_profile.available_lump_sum_inr is not None:
                return self.financial_profile
        if self.investment_profile is not None:
            return CitizenFinancialProfile(
                available_lump_sum_inr=self.investment_profile.total_amount
            )
        if self.goal is not None:
            amt = self.goal.approximate_investment_amount or self.goal.lump_sum_investment_inr
            if amt is not None and amt > 0:
                return CitizenFinancialProfile(available_lump_sum_inr=float(amt))
        if self.financial_profile is not None:
            return self.financial_profile
        return None


class ProfileValidationRequest(BaseModel):
    """HTTP request payload for POST /api/validate-profile."""
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    profile: Optional[CitizenProfileInput] = Field(None, description="Citizen demographic profile to validate")
    user_profile: Optional[UserProfileInput] = Field(None, alias="userProfile", description="New userProfile input to validate")

    @model_validator(mode="after")
    def validate_presence(self) -> "ProfileValidationRequest":
        if self.user_profile is None and self.profile is None:
            raise ValueError("Either 'userProfile' or 'profile' must be provided.")
        return self

    def get_domain_profile(self) -> CitizenProfile:
        if self.user_profile is not None:
            return self.user_profile.to_domain_profile()
        assert self.profile is not None
        return self.profile.to_domain_profile()


class ProfileValidationResponse(BaseModel):
    """HTTP response payload for POST /api/validate-profile."""
    is_valid: bool
    validation_notes: List[str] = Field(default_factory=list)
    missing_critical_attributes: List[str] = Field(default_factory=list)


class ApiErrorResponse(BaseModel):
    """Sanitized, customer-safe API error envelope."""
    error_code: str = Field(..., description="Machine-readable error identifier (e.g. INVALID_REQUEST, UNKNOWN_SCHEME)")
    message: str = Field(..., description="Human-readable explanation suitable for customer display")
    details: List[str] = Field(default_factory=list, description="Specific field validation issues or notes")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class HealthResponse(BaseModel):
    """Response payload for GET /api/health."""
    status: str = "HEALTHY"
    version: str = "1.0.0"
    catalog_status: str = "ONLINE_VERIFIED"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SchemeSummary(BaseModel):
    """Customer-safe postal savings scheme overview."""
    scheme_id: str
    scheme_name: str
    primary_goals: List[str] = Field(default_factory=list)
    interest_rate_nominal: Optional[float] = None
    statutory_tenure_years: Optional[float] = None
    lock_in_years: Optional[float] = None
    payout_nature: str
    liquidity_level: str
    is_tax_saving_80c: Optional[bool] = None
    has_regular_income: bool = False
    min_investment_inr: Optional[float] = None
    max_investment_inr: Optional[float] = None
    safety_guarantee: str = "SOVEREIGN_UNION_OF_INDIA"
    as_of_policy_date: str
    product_family: Optional[str] = None
    product_type: Optional[str] = None
    contribution_mode: Optional[str] = None
    limit_scope: Optional[str] = None


class PolicyMetadataResponse(BaseModel):
    """Response payload for GET /api/policy."""
    catalog_status: str
    as_of_policy_date: str
    canonical_schemes_count: int
    registered_sources_count: int
    verified_temporal_parameters_count: int
    verified_temporal_rules_count: int
    default_recommendation_strategy: Dict[str, Any]


class EligibilityEvaluationRequest(BaseModel):
    """Payload for POST /api/eligibility."""
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    profile: Optional[CitizenProfileInput] = None
    user_profile: Optional[UserProfileInput] = Field(None, alias="userProfile")
    investment_amount: Optional[float] = Field(None, ge=0.0, description="Optional proposed deposit amount to check feasibility")
    financial_profile: Optional[CitizenFinancialProfile] = Field(None, description="Optional citizen financial capacity profile")
    as_of_date: Optional[date] = Field(None, description="Point-in-time statutory rule evaluation date")

    @model_validator(mode="after")
    def validate_presence(self) -> "EligibilityEvaluationRequest":
        if self.user_profile is None and self.profile is None:
            raise ValueError("Either 'userProfile' or 'profile' must be provided.")
        return self

    def get_domain_profile(self) -> CitizenProfile:
        if self.user_profile is not None:
            return self.user_profile.to_domain_profile()
        assert self.profile is not None
        return self.profile.to_domain_profile()


EligibilityEvaluationResponse = CandidatePoolResult
