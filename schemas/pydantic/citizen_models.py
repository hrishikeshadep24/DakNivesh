"""
Citizen Profile Domain Models for Dak Nivesh.

ARCHITECTURAL SECURITY & PRIVACY MANDATE:
1. Citizen Profile models are strictly segregated from Scheme & Policy Knowledge.
2. Citizen data is stored in a dedicated secure database (dak_nivesh_citizen_db)
   governed by explicit consent and retention lifecycles.
3. UNDER NO CIRCUMSTANCES can citizen data write to, mutate, or influence
   official policy facts or statutory parameters.
4. Contains ONLY what is strictly necessary for personalization:
   - profile attributes (demographics, rural domicile, occupation)
   - financial goals
   - existing investments (to prevent statutory limit breaches)
   - previous answers (to avoid re-asking questions to returning users)
   - preferences (risk, liquidity, payout)
   - previous recommendation & query context
"""
from datetime import date, datetime, timezone
from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field
from schemas.pydantic.common import DecisionState, UncertaintyType


class CitizenConsentRecord(BaseModel):
    consent_id: str
    citizen_id: str
    consent_granted: bool = False
    consent_version: str = "v1.0"
    purpose: str = "PERSONALIZED_POSTAL_SCHEME_RECOMMENDATIONS"
    granted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime
    revoked_at: Optional[datetime] = None


class CitizenProfileAttributes(BaseModel):
    """Demographics and attributes strictly required for postal scheme eligibility."""
    age_years: Optional[int] = Field(None, ge=0, le=120)
    gender: Optional[str] = Field(None, description="FEMALE, MALE, TRANSGENDER, PREFER_NOT_TO_SAY")
    pincode: Optional[str] = None
    is_rural_resident: Optional[bool] = Field(None, description="Critical for Rural PLI (RPLI) eligibility")
    occupation_category: Optional[str] = Field(None, description="Government, Defense, Private, Self-employed, Farmer, etc.")
    is_income_tax_payer: Optional[bool] = Field(None, description="Affects Atal Pension Yojana (APY) eligibility rules")
    
    # Family context strictly for targeted schemes like Sukanya Samriddhi
    girl_children_under_10_count: int = Field(default=0, ge=0)
    girl_children_ages: List[int] = Field(default_factory=list)
    girl_child_age_years: Optional[int] = Field(None, ge=0, le=120, description="Age of girl child for SSA")

    # Residency and Retirement context for statutory eligibility rules
    is_resident_indian: Optional[bool] = Field(None, description="Resident Indian citizenship status")
    is_retired_vrs_superannuation_55_plus: Optional[Union[bool, str]] = Field(None, description="Retired on superannuation/VRS aged 55-60 for SCSS")
    is_retired_defense_50_plus: Optional[Union[bool, str]] = Field(None, description="Retired defense personnel aged 50-60 for SCSS")


class CitizenFinancialGoal(BaseModel):
    goal_id: Optional[int] = None
    goal_category: str = Field(..., description="RETIREMENT_SECURITY, GIRL_CHILD_FUTURE, REGULAR_INCOME, LIFE_INSURANCE, etc.")
    target_amount_inr: Optional[float] = Field(None, ge=0)
    investment_horizon_years: Optional[int] = Field(None, ge=1)
    monthly_disposable_inr: Optional[float] = Field(None, ge=0)
    lump_sum_available_inr: Optional[float] = Field(None, ge=0)
    priority_level: str = "PRIMARY"


class CitizenExistingInvestment(BaseModel):
    """Existing accounts to check against statutory ceilings (e.g. PPF max ₹1.5L/year, SCSS ₹30L)."""
    investment_id: Optional[int] = None
    scheme_code: str = Field(..., description="e.g. PPF, SSA, SCSS, PLI")
    existing_annual_deposit_inr: float = Field(default=0.0, ge=0)
    cumulative_balance_inr: float = Field(default=0.0, ge=0)
    accounts_count: int = Field(default=1, ge=1)
    opened_date: Optional[date] = None


class CitizenPreviousAnswer(BaseModel):
    """Caches answers to previous 'ASK' questions so returning users are not re-questioned."""
    question_key: str = Field(..., description="Unique key of the question, e.g. 'is_rural_branch_accessible'")
    question_text: str
    answer_value: Any
    answered_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_active: bool = True


class CitizenPreferences(BaseModel):
    risk_appetite: str = Field(default="CONSERVATIVE", description="VERY_CONSERVATIVE, CONSERVATIVE, MODERATE")
    liquidity_priority: str = Field(default="MEDIUM", description="HIGH_LIQUIDITY, MEDIUM, LOCK_IN_ACCEPTABLE")
    payout_preference: str = Field(default="MATURITY_LUMP_SUM", description="MATURITY_LUMP_SUM, MONTHLY_PENSION_INCOME, QUARTERLY_PAYOUT")
    avoid_market_linkage: bool = True


class UncertaintyDetail(BaseModel):
    uncertainty_type: UncertaintyType
    dimension: str = Field(..., description="Specific parameter, citizen field, or suitability clash")
    description: str
    action_required: str


class RecommendationHistorySnapshot(BaseModel):
    """Audit trail of previous recommendation sessions for returning users."""
    session_id: str
    evaluation_timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    as_of_policy_date: date
    decision_state: DecisionState
    uncertainty_breakdown: List[UncertaintyDetail] = Field(default_factory=list)
    recommended_schemes: Optional[List[Dict[str, Any]]] = None
    unanswered_questions: Optional[List[Dict[str, Any]]] = None
    abstain_reasons: Optional[List[str]] = None
    user_acknowledged: bool = False


class CitizenProfileDomain(BaseModel):
    """Complete aggregated returning-user profile loaded strictly under active consent."""
    citizen_id: str
    consent: CitizenConsentRecord
    attributes: CitizenProfileAttributes = Field(default_factory=CitizenProfileAttributes)
    goals: List[CitizenFinancialGoal] = Field(default_factory=list)
    existing_investments: List[CitizenExistingInvestment] = Field(default_factory=list)
    previous_answers: Dict[str, CitizenPreviousAnswer] = Field(default_factory=dict)
    preferences: CitizenPreferences = Field(default_factory=CitizenPreferences)
    recent_history: List[RecommendationHistorySnapshot] = Field(default_factory=list)
