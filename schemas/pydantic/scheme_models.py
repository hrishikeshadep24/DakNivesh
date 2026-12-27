from datetime import date, datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class SchemeCategoryBase(BaseModel):
    category_id: str = Field(..., description="Unique category key e.g. CAT_SAVINGS, CAT_RPLI")
    name: str
    description: Optional[str] = None


class SchemeMasterBase(BaseModel):
    scheme_id: str = Field(..., description="Unique scheme identifier e.g. PO_SSA, PO_PPF, RPLI_GRAM_SURAKSHA")
    category_id: str
    name: str
    short_code: str
    governing_body: str
    statutory_act: Optional[str] = None
    is_active: bool = True


class SchemeVersionBase(BaseModel):
    version_id: str
    scheme_id: str
    version_label: str
    effective_from: date
    effective_to: Optional[date] = None
    summary_of_changes: Optional[str] = None
    source_document_id: str
