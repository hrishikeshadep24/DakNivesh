"""
Citizen Profile Model for Dak Nivesh.
Represents citizen demographic, occupational, and family attributes
strictly required for deterministic postal scheme eligibility evaluation.
"""
from typing import Optional, List, Dict, Any, Union
import re
from pydantic import BaseModel, Field, field_validator, model_validator
from schemas.pydantic.citizen_models import (
    CitizenProfileAttributes,
    CitizenProfileDomain,
    CitizenConsentRecord,
    CitizenPreferences,
)


class CitizenProfile(BaseModel):
    """
    Strongly typed citizen profile for eligibility evaluation.
    Zero-inference principle: Unprovided fields remain None/UNKNOWN.
    Never silently defaulted to False, 0, or arbitrary values.
    """
    citizen_id: Optional[str] = None
    age_years: Optional[int] = Field(None, ge=0, le=120, description="Age of citizen in completed years")
    gender: Optional[str] = Field(None, description="MALE, FEMALE, TRANSGENDER, PREFER_NOT_TO_SAY")
    pincode: Optional[str] = Field(None, description="6-digit Indian postal PIN code")
    is_rural_resident: Optional[bool] = Field(None, description="True if residing in rural branch jurisdiction (RPLI requirement)")
    is_resident_indian: Optional[bool] = Field(
        None,
        description="True: explicitly confirmed resident Indian; False: explicitly confirmed NRI; None: UNKNOWN (proceeds on an assumption-based path in simplified flows)"
    )
    is_income_tax_payer: Optional[bool] = Field(None, description="True if individual is an income tax assessee (APY requirement)")
    is_retired_vrs_superannuation_55_plus: Optional[Union[bool, str]] = Field(None, description="True/False or 'NOT_SURE' if retired on VRS/superannuation aged 55-60 (SCSS exception)")
    is_retired_defense_50_plus: Optional[Union[bool, str]] = Field(None, description="True/False or 'NOT_SURE' if retired defense services personnel aged 50-60 (SCSS exception)")
    
    # Family and dependent context (SSA / Children Policy)
    # NOTE: The domain model stores dependent age in completed integer years; exact DOB-level boundary validation is outside current input model.
    has_girl_child: Optional[bool] = Field(None, description="True if citizen has a daughter, False if explicitly none")
    girl_child_age_years: Optional[int] = Field(None, ge=0, le=120, description="Age of girl child beneficiary in completed integer years")
    girl_children_ages: List[int] = Field(default_factory=list, description="Ages of all girl children")
    child_age_years: Optional[int] = Field(None, ge=0, le=120, description="Age of qualifying dependent child in completed years")
    children_ages: List[int] = Field(default_factory=list, description="Ages of all dependent children")
    has_children: Optional[bool] = Field(None, description="True if citizen has children, False if explicitly childless")

    # Occupational context (PLI / General)
    occupation_category: Optional[str] = Field(None, description="GOVERNMENT, DEFENSE, PSU, PRIVATE, PROFESSIONAL, SELF_EMPLOYED, FARMER, OTHER")
    annual_income_inr: Optional[float] = Field(None, ge=0, description="Annual income in INR")

    # Contextual user metadata (preserved without hard-filtering schemes)
    investor_type: Optional[str] = Field(None, description="MYSELF, CHILD, FAMILY, GENERAL context")
    user_context: Dict[str, Any] = Field(default_factory=dict, description="Preserved user contextual parameters")

    @field_validator("gender", mode="before")
    @classmethod
    def normalize_gender(cls, v: Any) -> Optional[str]:
        if v is None:
            return None
        if isinstance(v, str):
            v_clean = v.strip().upper()
            allowed = {"MALE", "FEMALE", "TRANSGENDER", "OTHER", "PREFER_NOT_TO_SAY"}
            if v_clean in allowed:
                return v_clean
            # If unrecognized, raise ValueError to trigger validation failure
            raise ValueError(f"Invalid gender '{v}'. Allowed values: {sorted(allowed)}")
        raise ValueError(f"Gender must be a string, got {type(v).__name__}")

    @field_validator("pincode", mode="before")
    @classmethod
    def validate_pincode(cls, v: Any) -> Optional[str]:
        if v is None:
            return None
        if isinstance(v, str):
            v_clean = v.strip()
            if not v_clean:
                return None
            if re.fullmatch(r"[1-9][0-9]{5}", v_clean):
                return v_clean
            raise ValueError(f"Invalid PIN code '{v}'. Must be a 6-digit Indian PIN code.")
        if isinstance(v, int):
            str_v = str(v)
            if re.fullmatch(r"[1-9][0-9]{5}", str_v):
                return str_v
            raise ValueError(f"Invalid PIN code '{v}'. Must be a 6-digit Indian PIN code.")
        raise ValueError("PIN code must be a string or integer")

    @model_validator(mode="after")
    def populate_girl_child_context(self) -> "CitizenProfile":
        # If user explicitly declared having no children:
        if self.has_children is False:
            self.has_girl_child = False
            self.girl_child_age_years = None
            self.girl_children_ages = []
            self.child_age_years = None
            self.children_ages = []
            return self

        # If user explicitly declared having no girl child:
        if self.has_girl_child is False:
            self.girl_child_age_years = None
            self.girl_children_ages = []

        # If girl_child_age_years is not explicitly set, but girl_children_ages is provided:
        if self.has_girl_child is not False and self.girl_child_age_years is None and self.girl_children_ages:
            # Pick youngest girl child if available
            valid_ages = [a for a in self.girl_children_ages if isinstance(a, int) and 0 <= a <= 120]
            if valid_ages:
                self.girl_child_age_years = min(valid_ages)

        if self.girl_child_age_years is not None or bool(self.girl_children_ages):
            if self.has_girl_child is None:
                self.has_girl_child = True

        # Consolidate girl children and general children context
        if self.child_age_years is None and self.girl_child_age_years is not None:
            self.child_age_years = self.girl_child_age_years
        if not self.children_ages and self.girl_children_ages:
            self.children_ages = list(self.girl_children_ages)
        elif self.child_age_years is not None and not self.children_ages:
            self.children_ages = [self.child_age_years]
        elif self.children_ages and self.child_age_years is None:
            valid_child_ages = [a for a in self.children_ages if isinstance(a, int) and 0 <= a <= 120]
            if valid_child_ages:
                self.child_age_years = min(valid_child_ages)

        if self.has_children is None:
            if self.child_age_years is not None or self.children_ages or self.has_girl_child is True:
                self.has_children = True
        return self

    @model_validator(mode="after")
    def deduce_age_dependent_eligibility_flags(self) -> "CitizenProfile":
        """
        Deduces mathematical impossibility of age-bounded exceptions.
        Under SCSS statutory rules:
        - VRS/Superannuation exception strictly requires age between 55 and 60.
        - Defense personnel exception strictly requires age between 50 and 60.
        If age is known and < 50, neither exception can mathematically be true.
        If age is known and < 55, VRS cannot mathematically be true.
        """
        if self.age_years is not None:
            if self.age_years < 50:
                if self.is_retired_defense_50_plus is None:
                    self.is_retired_defense_50_plus = False
                if self.is_retired_vrs_superannuation_55_plus is None:
                    self.is_retired_vrs_superannuation_55_plus = False
            elif self.age_years < 55:
                if self.is_retired_vrs_superannuation_55_plus is None:
                    self.is_retired_vrs_superannuation_55_plus = False
        return self

    def to_attributes(self) -> CitizenProfileAttributes:
        """Converts to underlying CitizenProfileAttributes schema."""
        return CitizenProfileAttributes(
            age_years=self.age_years,
            gender=self.gender,
            pincode=self.pincode,
            is_rural_resident=self.is_rural_resident,
            occupation_category=self.occupation_category,
            is_income_tax_payer=self.is_income_tax_payer,
            girl_children_under_10_count=len([a for a in self.girl_children_ages if a <= 10]) if self.girl_children_ages else (1 if (self.girl_child_age_years is not None and self.girl_child_age_years <= 10) else 0),
            girl_children_ages=self.girl_children_ages if self.girl_children_ages else ([self.girl_child_age_years] if self.girl_child_age_years is not None else []),
            girl_child_age_years=self.girl_child_age_years,
            is_resident_indian=self.is_resident_indian,
            is_retired_vrs_superannuation_55_plus=self.is_retired_vrs_superannuation_55_plus,
            is_retired_defense_50_plus=self.is_retired_defense_50_plus,
        )

    def to_domain(self, consent_granted: bool = True) -> CitizenProfileDomain:
        """Wraps in full CitizenProfileDomain with default consent."""
        from datetime import datetime, timezone, timedelta
        now = datetime.now(timezone.utc)
        cid = self.citizen_id or "anonymous_session"
        consent = CitizenConsentRecord(
            consent_id=f"consent_{cid}_{int(now.timestamp())}",
            citizen_id=cid,
            consent_granted=consent_granted,
            granted_at=now,
            expires_at=now + timedelta(days=365)
        )
        return CitizenProfileDomain(
            citizen_id=cid,
            consent=consent,
            attributes=self.to_attributes(),
            preferences=CitizenPreferences()
        )

    @classmethod
    def from_attributes(cls, attrs: CitizenProfileAttributes, citizen_id: Optional[str] = None) -> "CitizenProfile":
        return cls(
            citizen_id=citizen_id,
            age_years=attrs.age_years,
            gender=attrs.gender,
            pincode=attrs.pincode,
            is_rural_resident=attrs.is_rural_resident,
            occupation_category=attrs.occupation_category,
            is_income_tax_payer=attrs.is_income_tax_payer,
            girl_child_age_years=attrs.girl_child_age_years,
            girl_children_ages=attrs.girl_children_ages,
            is_resident_indian=attrs.is_resident_indian,
            is_retired_vrs_superannuation_55_plus=attrs.is_retired_vrs_superannuation_55_plus,
            is_retired_defense_50_plus=attrs.is_retired_defense_50_plus,
        )

    @classmethod
    def from_domain(cls, domain: CitizenProfileDomain) -> "CitizenProfile":
        return cls.from_attributes(domain.attributes, citizen_id=domain.citizen_id)
