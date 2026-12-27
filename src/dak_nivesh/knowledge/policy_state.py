"""
Dak Nivesh: Policy State and Query Contract Models.
"""
from datetime import date, datetime, timezone
from enum import Enum
from typing import Optional, Any, List, Dict
from pydantic import BaseModel, Field
from schemas.pydantic.common import VerificationStatus
from schemas.pydantic.source_models import ProvenanceCitation


class PolicyQueryState(str, Enum):
    """Result states for temporal policy queries."""
    FOUND = "FOUND"
    UNKNOWN = "UNKNOWN"
    CONFLICT = "CONFLICT"
    OUTDATED = "OUTDATED"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    UNVERIFIED = "UNVERIFIED"


class RuleResultStatus(str, Enum):
    """Tri-state rule evaluation output."""
    TRUE = "TRUE"
    FALSE = "FALSE"
    UNKNOWN = "UNKNOWN"


class PolicyQueryResult(BaseModel):
    """
    Domain-level contract for temporal policy queries.
    Directly informs the RECOMMEND / ASK / ABSTAIN decision pipeline.
    """
    requested_entity: str = Field(..., description="e.g., 'PO_SSA:interest_rate_nominal'")
    requested_date: date
    state: PolicyQueryState
    value: Optional[Any] = None
    rule: Optional[Any] = None
    effective_from: Optional[date] = None
    effective_to: Optional[date] = None
    verification_status: Optional[VerificationStatus] = None
    provenance: Optional[ProvenanceCitation] = None
    explanation: str = ""

    @property
    def is_usable_for_recommendation(self) -> bool:
        """
        Policy facts can only support a RECOMMEND decision if:
        1. Query state is FOUND
        2. Verification status is VERIFIED
        3. Full provenance is attached
        """
        return (
            self.state == PolicyQueryState.FOUND
            and self.verification_status == VerificationStatus.VERIFIED
            and self.provenance is not None
        )


class RuleEvaluationResult(BaseModel):
    """
    Tri-state result of evaluating an eligibility or operational rule.
    """
    rule_code: str
    result: RuleResultStatus
    explanation: str
    missing_attributes: List[str] = Field(
        default_factory=list,
        description="Attributes missing from citizen context that prevented deterministic TRUE/FALSE evaluation"
    )
    provenance: Optional[ProvenanceCitation] = None
    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    as_of_policy_date: Optional[date] = None
