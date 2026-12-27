"""
Dak Nivesh Scoring Models.
Defines explainable criterion contribution and scored scheme candidate models.
"""
from typing import Optional, List, Dict
from pydantic import BaseModel, Field

from schemas.pydantic.source_models import ProvenanceCitation
from src.dak_nivesh.citizen_domain.eligibility_filter import EligibilityStatus
from src.dak_nivesh.citizen_domain.suitability import SuitabilityStatus
from src.dak_nivesh.citizen_domain.preferences import PreferenceCriterion


class CriterionContribution(BaseModel):
    """Explainable contribution of a single decision criterion to final scheme score."""
    criterion: PreferenceCriterion
    raw_metric_display: str
    normalized_score: float = Field(..., ge=0.0, le=100.0)
    weight: float = Field(..., ge=0.0, le=1.0)
    weighted_score: float = Field(..., ge=0.0, le=100.0)
    explanation: str


class ScoredSchemeRecommendation(BaseModel):
    """
    Evaluated, scored, and explained scheme candidate.
    Maintains full transparency of drivers, trade-offs, and citations.
    """
    scheme_id: str
    scheme_name: str
    category_id: Optional[str] = None
    final_score: float = Field(..., ge=0.0, le=100.0)
    rank: int = Field(default=1, ge=1)
    eligibility_status: EligibilityStatus
    suitability_status: SuitabilityStatus
    criterion_breakdown: Dict[PreferenceCriterion, CriterionContribution] = Field(default_factory=dict)
    positive_drivers: List[str] = Field(default_factory=list)
    trade_offs: List[str] = Field(default_factory=list)
    suitability_reasons: List[str] = Field(default_factory=list)
    provenance: List[ProvenanceCitation] = Field(default_factory=list)

    # Phase 2.6 Financial Context Fields (Optional, backward-compatible)
    financial_feasibility_status: Optional[str] = Field(None, description="FEASIBLE, INFEASIBLE, UNKNOWN, or NOT_MODELED")
    maximum_allocatable_amount_inr: Optional[float] = Field(None, description="Statutory and financial capacity ceiling for citizen")
    remaining_headroom_inr: Optional[float] = Field(None, description="Remaining statutory headroom prior to allocation")
    contribution_mode: Optional[str] = Field(None, description="LUMP_SUM, RECURRING_MONTHLY, ANNUAL_CONTRIBUTION, etc.")
    product_family: Optional[str] = Field(None, description="POST_OFFICE_SAVINGS, SOCIAL_SECURITY, PLI, etc.")
    product_type: Optional[str] = Field(None, description="TERM_DEPOSIT, PROVIDENT_FUND, LIFE_INSURANCE, etc.")
    source_capacity: Optional[str] = Field(None, description="LUMP_SUM, MONTHLY_RECURRING, ANNUAL_RECURRING, etc.")
    financial_explanation: Optional[str] = Field(None, description="Clear statement of financial headroom or capacity")

