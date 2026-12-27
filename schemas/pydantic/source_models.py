from datetime import date, datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field, HttpUrl
from schemas.pydantic.common import SourceTier


class SourceBase(BaseModel):
    source_id: str = Field(..., description="Unique source identifier, e.g. SRC_GAZETTE_OF_INDIA")
    name: str = Field(..., description="Full source authority name")
    source_tier: SourceTier
    authority_type: str = Field(..., description="Issuing authority e.g. Central Government, Dept of Posts")
    base_url: Optional[str] = None
    trust_weight: float = Field(..., ge=0.0, le=1.0, description="Algorithmic trust weight between 0.0 and 1.0")
    is_active: bool = True


class SourceDocumentBase(BaseModel):
    document_id: str = Field(..., description="Deterministic SHA-256 checksum or unique ID of stored document")
    source_id: str
    document_title: str
    document_type: str = Field(..., description="GAZETTE_NOTIFICATION, CIRCULAR, WEBPAGE_SNAPSHOT, etc.")
    notification_number: Optional[str] = Field(None, description="Official Gazette or OM circular reference number")
    publication_date: Optional[date] = None
    source_url: str = Field(..., description="Canonical URL from which document was retrieved")
    storage_path: Optional[str] = Field(None, description="Internal storage path to raw archived artifact")
    sha256_checksum: str = Field(..., description="Cryptographic SHA-256 checksum of raw content")
    fetched_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ProvenanceCitation(BaseModel):
    """Immutable provenance envelope attached to every scheme parameter and rule."""
    source_authority: str
    source_tier: SourceTier
    source_url: str
    document_title: str
    notification_number: Optional[str] = None
    publication_date: Optional[date] = None
    effective_date: date
    retrieval_date: datetime
    citation_ref: str = Field(..., description="Specific clause, section, paragraph, or table page")
    sha256_checksum: str
    verifier_identity: str
