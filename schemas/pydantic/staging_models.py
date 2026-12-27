"""
Dak Nivesh: Staging and Proposal Review Pydantic Models.
"""
from datetime import date, datetime, timezone
from enum import Enum
from typing import Optional, Any, Dict, Literal
from pydantic import BaseModel, Field, model_validator
from schemas.pydantic.common import SourceTier


class ProposalReviewStatus(str, Enum):
    """Review states for staged policy proposals."""
    PENDING_HUMAN_REVIEW = "PENDING_HUMAN_REVIEW"
    APPROVED_AND_PROMOTED = "APPROVED_AND_PROMOTED"
    REJECTED_HALLUCINATION = "REJECTED_HALLUCINATION"
    REJECTED_DUPLICATE = "REJECTED_DUPLICATE"
    REJECTED_LOWER_TIER = "REJECTED_LOWER_TIER"
    REJECTED_OTHER = "REJECTED_OTHER"
    CONFLICT_RAISED = "CONFLICT_RAISED"


class StagedPolicyProposal(BaseModel):
    """
    Isolated candidate proposal extracted from raw source documents.
    Quarantined from operational policy tables until explicit human review.
    """
    proposal_id: Optional[int] = None
    target_entity: Literal["PARAMETER", "RULE", "SCHEME"]
    entity_key: str = Field(..., description="e.g., 'interest_rate_nominal' or 'RULE_AGE_LIMIT'")
    scheme_id: str = Field(..., description="Target canonical scheme identifier, e.g. 'PO_SSA'")
    
    # Proposed temporal validity
    proposed_effective_from: date
    proposed_effective_to: Optional[date] = None
    
    # Proposed values
    proposed_value_numeric: Optional[float] = None
    proposed_value_text: Optional[str] = None
    proposed_value_json: Optional[Dict[str, Any]] = None
    
    # Provenance and evidence
    source_document_id: str
    citation_ref: str = Field(..., description="Specific clause, page, or paragraph citation")
    extraction_confidence: float = Field(..., ge=0.0, le=1.0)
    raw_extracted_text: str = Field(..., description="Exact verbatim text snippet extracted from document")
    
    # Review status & audit
    review_status: ProposalReviewStatus = ProposalReviewStatus.PENDING_HUMAN_REVIEW
    reviewer_comments: Optional[str] = None
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @model_validator(mode="after")
    def validate_dates(self):
        if self.proposed_effective_to and self.proposed_effective_to <= self.proposed_effective_from:
            raise ValueError("proposed_effective_to must be strictly after proposed_effective_from")
        return self


class AuditLogEntry(BaseModel):
    """Immutable audit record capturing proposal promotions and status transitions."""
    audit_id: Optional[int] = None
    event_type: str
    entity_name: str
    entity_id: str
    old_state: Optional[Dict[str, Any]] = None
    new_state: Optional[Dict[str, Any]] = None
    triggered_by: str
    provenance_doc_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
