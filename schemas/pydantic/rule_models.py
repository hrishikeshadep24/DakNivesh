from datetime import date, datetime, timezone
from typing import Optional, Any, Dict, List, Literal, Union
from pydantic import BaseModel, Field, model_validator
from schemas.pydantic.common import VerificationStatus, RuleCategory


# Supported comparison operators (both uppercase and lowercase/human-readable)
RuleOperator = Literal[
    "EQ", "NEQ", "GT", "GTE", "LT", "LTE", "IN", "NOT_IN", "BETWEEN", "EXISTS", "MISSING",
    "equals", "not_equals", "greater_than", "greater_than_or_equal", "less_than", "less_than_or_equal",
    "in", "not_in", "between", "exists", "missing"
]


class RuleASTCondition(BaseModel):
    """Declarative condition element for safe deterministic evaluation."""
    field: str = Field(..., description="Target citizen attribute e.g. age_years, gender, is_rural_resident")
    operator: RuleOperator
    value: Optional[Any] = Field(default=None, description="Scalar value, list, or [min, max] range for comparison. Optional for EXISTS/MISSING.")
    unit: Optional[str] = None


class RuleASTExpression(BaseModel):
    """Composite rule expression supporting logical conjunctions, disjunctions, and negation."""
    logic: Literal["AND", "OR", "NOT", "and", "or", "not"] = "AND"
    conditions: List[RuleASTCondition] = Field(default_factory=list)
    sub_expressions: List["RuleASTExpression"] = Field(default_factory=list)


class SchemeRuleBase(BaseModel):
    rule_id: str
    scheme_id: str
    rule_code: str
    rule_category: RuleCategory
    name: str
    description: str


class TemporalSchemeRuleRecord(BaseModel):
    rule_record_id: Optional[int] = None
    rule_id: str
    scheme_id: Optional[str] = None
    rule_code: Optional[str] = None
    
    # Valid / Business Time
    effective_from: date
    effective_to: Optional[date] = None
    
    # Declarative AST Condition Expression
    condition_expression: RuleASTExpression
    failure_message: str
    ask_prompt: Optional[str] = None
    
    # Verification & Provenance
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    source_document_id: str
    citation_ref: str
    verifier_identity: str
    
    # System Time
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    superseded_at: Optional[datetime] = None

    @model_validator(mode="after")
    def validate_temporal_bounds(self):
        if self.effective_to and self.effective_to <= self.effective_from:
            raise ValueError(f"effective_to ({self.effective_to}) must be strictly after effective_from ({self.effective_from})")
        return self

    def is_effective_on(self, as_of: date) -> bool:
        if as_of < self.effective_from:
            return False
        if self.effective_to is not None and as_of >= self.effective_to:
            return False
        return True
