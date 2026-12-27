from datetime import date, datetime, timezone
from typing import Optional, Any, Dict
from pydantic import BaseModel, Field, model_validator
from schemas.pydantic.common import VerificationStatus, DataType, UpdateCadence


class ParameterDefinitionBase(BaseModel):
    parameter_key: str = Field(..., description="Unique key e.g. interest_rate_nominal, min_annual_deposit")
    name: str
    data_type: DataType
    description: Optional[str] = None
    update_cadence: UpdateCadence


class TemporalParameterRecord(BaseModel):
    parameter_record_id: Optional[int] = None
    scheme_id: str
    parameter_key: str
    
    # Valid / Business Time interval [effective_from, effective_to)
    effective_from: date
    effective_to: Optional[date] = None  # None indicates open-ended / valid until superseded
    
    # Typed values
    value_numeric: Optional[float] = None
    value_text: Optional[str] = None
    value_json: Optional[Dict[str, Any]] = None
    
    # Verification & Provenance
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    source_document_id: str
    citation_ref: str
    verifier_identity: str
    
    # System / Transaction Time
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    superseded_at: Optional[datetime] = None

    @model_validator(mode="after")
    def validate_temporal_bounds(self):
        if self.effective_to and self.effective_to <= self.effective_from:
            raise ValueError(f"effective_to ({self.effective_to}) must be strictly after effective_from ({self.effective_from})")
        return self

    def is_effective_on(self, as_of: date) -> bool:
        """Determines if this parameter record was legally effective on a specific date."""
        if as_of < self.effective_from:
            return False
        if self.effective_to is not None and as_of >= self.effective_to:
            return False
        return True
