"""
Dak Nivesh Recommendation Baseline Result Models.
Defines strongly typed contracts for scored recommendations,
decision states, and session audit traces.
"""
from datetime import date, datetime, timezone
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

from schemas.pydantic.common import DecisionState
from schemas.pydantic.source_models import ProvenanceCitation
from src.dak_nivesh.citizen_domain.eligibility_filter import EligibilityStatus, SchemeEligibilityResult
from src.dak_nivesh.citizen_domain.suitability import SuitabilityStatus
from src.dak_nivesh.citizen_domain.preferences import PreferenceCriterion
from src.dak_nivesh.scoring.scoring_models import (
    CriterionContribution,
    ScoredSchemeRecommendation,
)
from src.dak_nivesh.citizen_domain.citizen_financial_profile import CitizenFinancialProfile



class SchemeAllocation(BaseModel):
    """
    Detailed rupee and percentage allocation for a single scheme within the portfolio plan.
    Grounded in statutory headroom, role in portfolio, and priority weights.
    """
    scheme_id: str
    scheme_name: str
    role: str
    allocated_amount_inr: float = Field(..., ge=0.0)
    allocation_percentage: float = Field(..., ge=0.0, le=100.0)
    topsis_score: float
    allocation_reason: str
    constraints_applied: List[str] = Field(default_factory=list)
    primary_driver: Optional[str] = Field(None, description="Key financial or priority driver for this allocation")
    limiting_factor: Optional[str] = Field(None, description="Active constraint capping this allocation")
    trade_off_considered: Optional[str] = Field(None, description="Explicit trade-off evaluated during optimization")


class PortfolioAllocation(BaseModel):
    """
    Complete consolidated portfolio allocation across all selected candidate schemes.
    Enforces capital conservation, explains every rupee allocated, and summarizes status.
    """
    total_investment_inr: float = Field(..., ge=0.0)
    total_allocated_inr: float = Field(..., ge=0.0)
    unallocated_amount_inr: float = Field(default=0.0, ge=0.0)
    allocation_status: str = Field(default="FULLY_ALLOCATED")  # FULLY_ALLOCATED | PARTIALLY_ALLOCATED | CAPACITY_CONSTRAINED
    allocation_method: str = Field(default="CONSTRAINED_PORTFOLIO_OPTIMIZATION")
    allocation_explanation: str
    allocations: List[SchemeAllocation] = Field(default_factory=list)
    policy_assumptions: Dict[str, Any] = Field(default_factory=dict, description="Documented DakNivesh policy assumptions")
    audit_notes: List[str] = Field(default_factory=list, description="Audit trace of the constrained allocation optimization")
    is_capacity_mode: bool = Field(default=False, description="Whether operating in Capacity Evaluation Mode (no actual capital deployment)")


class RecommendedCandidate(BaseModel):
    """
    Principled candidate scheme selected for the citizen's portfolio plan (1 to N selection).
    Exposes full criteria scores, statutory constraints, complementary characteristics,
    and allocation capacity for downstream allocation and outcome calculation.
    """
    scheme_id: str
    scheme_name: str
    category_id: Optional[str] = None
    match_score: float = Field(..., ge=0.0, le=100.0)
    rank: int = Field(default=1, ge=1)
    role: str = Field(default="CORE_PORTFOLIO", description="PRIMARY_GROWTH, CAPITAL_ABSORPTION, LIQUIDITY_BUFFER, REGULAR_PAYOUT, TAX_EFFICIENCY, CORE_PORTFOLIO")
    suitability_status: SuitabilityStatus = Field(default=SuitabilityStatus.SUITABLE)
    suitability_reasons: List[str] = Field(default_factory=list)
    criteria_scores: Dict[str, float] = Field(default_factory=dict)
    positive_drivers: List[str] = Field(default_factory=list)
    trade_offs: List[str] = Field(default_factory=list)
    statutory_constraints: Dict[str, Any] = Field(default_factory=dict)
    complementary_characteristics: Dict[str, Any] = Field(default_factory=dict)
    allocation_capacity: Dict[str, Any] = Field(default_factory=dict)
    why_included: str = Field(default="", description="Citizen-facing rationale for why this scheme was selected into the candidate set")
    allocated_amount_inr: Optional[float] = Field(None, description="Actual rupee amount allocated by Portfolio Allocation Engine")
    allocation_percentage: Optional[float] = Field(None, description="Percentage of total investment capital allocated to this scheme")
    allocation_reason: Optional[str] = Field(None, description="Specific financial rationale for this scheme's allocated rupee figure")


class RecommendationSessionResult(BaseModel):
    """
    Complete output of a Dak Nivesh recommendation session.
    Strictly partitions:
    - ranked_recommendations: ELIGIBLE + SUITABLE
    - candidates: 1 -> N Principled Candidate Set selected for plan
    - portfolio_allocation: Final deterministic allocation across candidates
    - unsuitable_alternatives: ELIGIBLE + UNSUITABLE (for trade-off audit)
    - ineligible_schemes: INELIGIBLE (statutorily excluded)
    - indeterminate_schemes: UNKNOWN eligibility (blocked by missing facts)
    """
    session_id: str
    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    as_of_policy_date: date
    decision_state: DecisionState  # RECOMMEND | ASK | ABSTAIN_ESCALATE
    candidates: List[RecommendedCandidate] = Field(default_factory=list)
    portfolio_allocation: Optional[PortfolioAllocation] = None
    ranked_recommendations: List[ScoredSchemeRecommendation] = Field(default_factory=list)
    unsuitable_alternatives: List[ScoredSchemeRecommendation] = Field(default_factory=list)
    ineligible_schemes: List[SchemeEligibilityResult] = Field(default_factory=list)
    indeterminate_schemes: List[SchemeEligibilityResult] = Field(default_factory=list)
    active_weights: Dict[PreferenceCriterion, float] = Field(default_factory=dict)
    missing_critical_questions: List[str] = Field(default_factory=list)
    decision_trace: Dict[str, Any] = Field(default_factory=dict)

    # Phase 2 Step 4B Extensions: AHP Explainability & Audit
    weight_method: str = "BASELINE_WEIGHTED"
    ahp_weights: Optional[Dict[PreferenceCriterion, float]] = None
    ahp_consistency_ratio: Optional[float] = None
    ahp_consistency_index: Optional[float] = None
    ahp_lambda_max: Optional[float] = None
    ahp_consistency_status: Optional[str] = None
    ahp_warnings: List[str] = Field(default_factory=list)
    missing_pairwise_comparisons: List[str] = Field(default_factory=list)

    # Phase 2 Step 4C & Phase 11G Extensions: TOPSIS Compromise Ranking & Method Selection
    ranking_algorithm: str = "TOPSIS"
    ranking_method: str = "DIRECT_TOPSIS"
    fallback_used: bool = False
    fallback_reason: Optional[str] = None
    closeness_coefficients: Dict[str, float] = Field(default_factory=dict)
    ideal_distances: Dict[str, Dict[str, float]] = Field(default_factory=dict)
    positive_ideal: Dict[PreferenceCriterion, float] = Field(default_factory=dict)
    negative_ideal: Dict[PreferenceCriterion, float] = Field(default_factory=dict)

    # Phase 2.6 Extensions: Financial Intelligence & Feasibility Integration
    financially_infeasible_schemes: List[Dict[str, Any]] = Field(default_factory=list)
    financial_context: Optional[Dict[str, Any]] = None
    financial_profile: Optional[CitizenFinancialProfile] = None
    is_capacity_mode: bool = True

    # Step 5 Extensions: Financial Outcome & Projection Engine
    portfolio_financial_summary: Optional[Any] = None

