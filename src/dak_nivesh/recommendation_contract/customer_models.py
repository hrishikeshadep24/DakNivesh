"""
Dak Nivesh Customer-Facing Recommendation Result Models.
Defines strongly typed, citizen-safe data transfer objects for the recommendation product.

Strictly enforces:
1. Exactly ONE primary recommendation card (when status is RECOMMEND).
2. Alternatives are explicitly secondary and clearly marked as such.
3. Absolutely NO exposure of internal research telemetry:
   - No AHP, TOPSIS, Spearman rho, Kendall tau
   - No closeness coefficients, ideal distances, eigenvalues
   - No rank matrices or multi-algorithm comparison data
4. Deterministic, zero-inference status (RECOMMEND, NEED_MORE_INFO, NO_MATCH).
5. All facts and figures are grounded in verified policy facts or explicit evaluations.
"""
from datetime import date, datetime, timezone
from enum import Enum
from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field, model_validator

from src.dak_nivesh.recommendation_contract.result_models import (
    RecommendedCandidate,
    PortfolioAllocation,
)


class CustomerRecommendationStatus(str, Enum):
    """Citizen-facing recommendation outcome status."""
    RECOMMEND = "RECOMMEND"                          # One clear primary recommendation with high suitability
    ELIGIBLE_WITH_TRADEOFFS = "ELIGIBLE_WITH_TRADEOFFS"  # Eligible schemes available with transparent trade-offs
    NEED_MORE_INFO = "NEED_MORE_INFO"                # Missing critical profile facts or clarifying choices
    NO_ELIGIBLE_SCHEMES = "NO_ELIGIBLE_SCHEMES"      # No schemes statutorily eligible (e.g. NRI)
    NO_FINANCIALLY_FEASIBLE_SCHEMES = "NO_FINANCIALLY_FEASIBLE_SCHEMES"  # Amount outside permissible scheme limits
    NO_MATCH = "NO_MATCH"                            # Deprecated fallback for backwards compatibility


class KeyCharacteristic(BaseModel):
    """Citizen-understandable characteristic of a postal savings scheme."""
    label: str = Field(..., description="Characteristic label (e.g. Current Interest Rate, Statutory Lock-in)")
    value: str = Field(..., description="Display value (e.g. 8.20% p.a., 5 Years, Exempt under 80C)")
    detail: Optional[str] = Field(None, description="Optional brief clarifying note")


class PrimaryRecommendationCard(BaseModel):
    """
    The single primary postal scheme recommendation presented to the citizen.
    Contains grounded reasons, key features, trade-offs, and sovereign backing details.
    """
    scheme_id: str = Field(..., description="Canonical scheme identifier (e.g. PO_SCSS, PO_PPF)")
    scheme_name: str = Field(..., description="Official citizen-facing name of the postal scheme")
    category_id: Optional[str] = Field(None, description="Broad category (e.g. SAVINGS, PENSION, LIFE_INSURANCE)")
    match_score: float = Field(..., ge=0.0, le=100.0, description="Citizen preference & goal match score (0-100)")
    summary_headline: str = Field(..., description="Concise headline highlighting the primary fit")
    why_recommended: List[str] = Field(default_factory=list, description="Bulleted reasons explaining the top match")
    key_characteristics: List[KeyCharacteristic] = Field(default_factory=list, description="Structured key attributes")
    trade_offs_to_consider: List[str] = Field(default_factory=list, description="Important limitations or liquidity lock-ins")
    statutory_eligibility_note: str = Field(..., description="Confirmation of eligibility rules and sovereign guarantee")


class SecondaryAlternativeCard(BaseModel):
    """
    A secondary suitable alternative provided strictly for comparison context.
    Clearly marked as secondary so the citizen never receives ambiguous multi-winner choices.
    """
    scheme_id: str = Field(..., description="Canonical scheme identifier")
    scheme_name: str = Field(..., description="Official scheme name")
    match_score: float = Field(..., ge=0.0, le=100.0, description="Match score for relative comparison")
    relative_fit: str = Field(..., description="Brief summary of where this scheme fits relative to citizen goals")
    distinguishing_trade_off: str = Field(..., description="The key trade-off explaining why it ranked behind the primary recommendation")


class ExcludedSchemeSummary(BaseModel):
    """Summary of schemes filtered out during statutory eligibility or goal suitability."""
    scheme_id: str
    scheme_name: str
    exclusion_type: str = Field(..., description="STATUTORY_INELIGIBLE or UNSUITABLE_FOR_GOAL")
    summary_reason: str = Field(..., description="High-level reason (e.g. Age requirement not met, Rural residency required)")


class ClarifyingQuestionChoice(BaseModel):
    label: str = Field(..., description="Citizen-friendly label for the option")
    value: Any = Field(..., description="Internal value mapped to domain model")
    description: Optional[str] = Field(None, description="Optional clarifying text")


class ClarifyingQuestion(BaseModel):
    id: str = Field(..., description="Unique question identifier, e.g. Q_SSA_GIRL_CHILD_AGE")
    prompt: str = Field(..., description="Plain-language question for citizen")
    input_type: str = Field(..., description="number, yes_no, or select")
    options: List[ClarifyingQuestionChoice] = Field(default_factory=list, description="Choices for yes_no or select")
    help_text: Optional[str] = Field(None, description="Optional guidance or statutory explanation")
    target_field: Optional[str] = Field(None, description="Target field in profile, goal, or financial_profile")
    target_model: Optional[str] = Field(None, description="'profile', 'goal', or 'financial_profile'")

    def lower(self) -> str:
        return self.prompt.lower()

    def __str__(self) -> str:
        return self.prompt

    def __contains__(self, item: str) -> bool:
        return item in self.prompt


class CustomerRecommendationView(BaseModel):
    """
    Complete citizen-facing recommendation response contract.
    Guarantees single primary recommendation, explainable rationales, and zero research leakage.
    """
    session_id: str = Field(..., description="Unique recommendation session audit ID")
    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    as_of_policy_date: date = Field(..., description="Statutory policy gazette effective date")
    status: CustomerRecommendationStatus = Field(..., description="RECOMMEND, NEED_MORE_INFO, or NO_MATCH")
    recommendation_status: Optional[str] = Field(None, description="Alias for status")
    recommended_candidates: List[Any] = Field(default_factory=list, description="Alias for candidates")

    @model_validator(mode="after")
    def sync_legacy_aliases(self) -> "CustomerRecommendationView":
        if self.recommendation_status is None:
            self.recommendation_status = str(self.status.value if hasattr(self.status, "value") else self.status)
        if not self.recommended_candidates and self.candidates:
            self.recommended_candidates = self.candidates
        return self

    # 1 -> N Principled Candidate Set selected for plan
    candidates: List[RecommendedCandidate] = Field(
        default_factory=list, description="1 -> N Principled Candidate Set selected for citizen portfolio plan"
    )

    # Consolidated Portfolio Allocation across candidates
    portfolio_allocation: Optional[PortfolioAllocation] = Field(
        None, description="Consolidated portfolio allocation across selected candidate schemes"
    )
    is_capacity_mode: bool = Field(
        default=False, description="Whether operating in Capacity Evaluation Mode (no actual capital deployment)"
    )

    # Step 5 Extensions: Financial Outcome & Projection Engine
    portfolio_financial_summary: Optional[Any] = Field(
        None, description="Aggregated portfolio financial projections, timelines, and maturity dates"
    )
    financial_outcomes: List[Any] = Field(
        default_factory=list, description="Scheme-by-scheme financial returns, maturity values, and calculation disclosures"
    )

    # Backward-compatible fields: Exactly ONE primary recommendation when status == RECOMMEND
    primary_recommendation: Optional[PrimaryRecommendationCard] = Field(
        None, description="The single primary recommended scheme; None if NEED_MORE_INFO or NO_MATCH"
    )

    # Secondary alternatives (top 2-3 suitable schemes, strictly secondary)
    secondary_alternatives: List[SecondaryAlternativeCard] = Field(
        default_factory=list, description="Top suitable alternative schemes, clearly subordinate to primary"
    )

    # High-level context counts
    eligible_schemes_count: int = Field(default=0, description="Count of schemes citizen is statutorily eligible for")
    suitable_schemes_count: int = Field(default=0, description="Count of schemes suitable for stated goals")
    excluded_schemes_count: int = Field(default=0, description="Count of schemes excluded by eligibility or suitability")

    # Interactive clarification prompts if status == NEED_MORE_INFO
    clarifying_questions: List[Union[ClarifyingQuestion, str]] = Field(
        default_factory=list, description="Citizen-friendly structured questions to unlock definitive recommendations"
    )

    # Statutory safety disclaimer
    disclaimer: str = Field(
        default=(
            "Dak Nivesh recommendations are based on verified Government of India Gazette notifications "
            "and statutory Post Office savings rules. All deposit schemes carry the Sovereign Guarantee "
            "of the Government of India. Please verify documentation and branch availability at your local Post Office."
        ),
        description="Statutory legal and sovereign guarantee disclaimer"
    )
