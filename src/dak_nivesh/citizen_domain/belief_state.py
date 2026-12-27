"""
Citizen Belief State for Dak Nivesh.
Represents citizen knowledge in tri-state epistemic logic:
- KNOWN: Validated value present with full certainty.
- UNKNOWN: Missing or not provided. System MUST NOT infer or default.
- INVALID: Provided value failed data validation. Must NOT be used as truth.
"""
from enum import Enum
from typing import Optional, Dict, Any, List, Union
from pydantic import BaseModel, Field, ValidationError
from schemas.pydantic.citizen_models import CitizenProfileDomain, CitizenProfileAttributes
from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile


class BeliefStatus(str, Enum):
    KNOWN = "KNOWN"
    UNKNOWN = "UNKNOWN"
    INVALID = "INVALID"


class AttributeBelief(BaseModel):
    """Epistemic belief status for a single citizen attribute."""
    name: str
    status: BeliefStatus
    value: Optional[Any] = None
    raw_value: Optional[Any] = None
    validation_error: Optional[str] = None

    @classmethod
    def known(cls, name: str, value: Any) -> "AttributeBelief":
        return cls(name=name, status=BeliefStatus.KNOWN, value=value, raw_value=value)

    @classmethod
    def unknown(cls, name: str) -> "AttributeBelief":
        return cls(name=name, status=BeliefStatus.UNKNOWN, value=None, raw_value=None)

    @classmethod
    def invalid(cls, name: str, raw_value: Any, error: str) -> "AttributeBelief":
        return cls(
            name=name,
            status=BeliefStatus.INVALID,
            value=None,
            raw_value=raw_value,
            validation_error=error
        )


# Core tracked attributes for postal eligibility rules
TRACKED_ATTRIBUTES = [
    "age_years",
    "gender",
    "pincode",
    "is_rural_resident",
    "is_resident_indian",
    "is_income_tax_payer",
    "is_retired_vrs_superannuation_55_plus",
    "is_retired_defense_50_plus",
    "has_girl_child",
    "girl_child_age_years",
    "girl_children_ages",
    "child_age_years",
    "children_ages",
    "has_children",
    "occupation_category",
    "annual_income_inr",
]


class CitizenBeliefState(BaseModel):
    """
    Structured belief state of a citizen's attributes.
    Maintains rigorous boundary between KNOWN, UNKNOWN, and INVALID information.
    Zero-hallucination guarantee: Missing fields are UNKNOWN, never defaulted.
    """
    citizen_id: Optional[str] = None
    beliefs: Dict[str, AttributeBelief] = Field(default_factory=dict)

    @property
    def known_fields(self) -> List[str]:
        return [k for k, b in self.beliefs.items() if b.status == BeliefStatus.KNOWN]

    @property
    def unknown_fields(self) -> List[str]:
        return [k for k, b in self.beliefs.items() if b.status == BeliefStatus.UNKNOWN]

    @property
    def invalid_fields(self) -> List[str]:
        return [k for k, b in self.beliefs.items() if b.status == BeliefStatus.INVALID]

    def is_known(self, name: str) -> bool:
        b = self.beliefs.get(name)
        return b is not None and b.status == BeliefStatus.KNOWN

    def is_unknown(self, name: str) -> bool:
        b = self.beliefs.get(name)
        return b is None or b.status == BeliefStatus.UNKNOWN

    def is_invalid(self, name: str) -> bool:
        b = self.beliefs.get(name)
        return b is not None and b.status == BeliefStatus.INVALID

    def get(self, name: str, default: Any = None) -> Any:
        b = self.beliefs.get(name)
        if b and b.status == BeliefStatus.KNOWN:
            return b.value
        return default

    def get_belief(self, name: str) -> AttributeBelief:
        if name in self.beliefs:
            return self.beliefs[name]
        return AttributeBelief.unknown(name)

    def get_evaluation_context(self) -> Dict[str, Any]:
        """
        Extracts a clean dictionary containing ONLY KNOWN attributes.
        UNKNOWN and INVALID attributes are omitted, ensuring RuleEvaluator
        evaluates them as missing/unknown without risk of corrupt data.
        """
        context: Dict[str, Any] = {}
        for name, belief in self.beliefs.items():
            if belief.status == BeliefStatus.KNOWN and belief.value is not None:
                context[name] = belief.value
        return context

    def to_dict(self) -> Dict[str, Any]:
        return self.get_evaluation_context()

    @classmethod
    def from_profile(cls, profile: CitizenProfile) -> "CitizenBeliefState":
        """Builds belief state from a validated CitizenProfile instance."""
        beliefs: Dict[str, AttributeBelief] = {}

        for attr in TRACKED_ATTRIBUTES:
            val = getattr(profile, attr, None)
            if val is not None:
                beliefs[attr] = AttributeBelief.known(attr, val)
            else:
                beliefs[attr] = AttributeBelief.unknown(attr)

        return cls(citizen_id=profile.citizen_id, beliefs=beliefs)

    @classmethod
    def from_domain(cls, domain: CitizenProfileDomain) -> "CitizenBeliefState":
        profile = CitizenProfile.from_domain(domain)
        return cls.from_profile(profile)

    @classmethod
    def from_dict(cls, data: Dict[str, Any], citizen_id: Optional[str] = None) -> "CitizenBeliefState":
        """
        Builds belief state from raw dictionary, catching field-level validation errors.
        Valid attributes -> KNOWN
        Missing/None attributes -> UNKNOWN
        Invalid attributes -> INVALID
        """
        cid = citizen_id or data.get("citizen_id")
        beliefs: Dict[str, AttributeBelief] = {}

        # 1. Attempt holistic validation first
        try:
            profile = CitizenProfile.model_validate(data)
            return cls.from_profile(profile)
        except ValidationError as e:
            # Parse field-level errors
            errors_by_field: Dict[str, str] = {}
            for err in e.errors():
                loc = err["loc"]
                field_name = str(loc[0]) if loc else "root"
                errors_by_field[field_name] = err["msg"]

            # Process tracked attributes
            for attr in TRACKED_ATTRIBUTES:
                if attr in errors_by_field:
                    beliefs[attr] = AttributeBelief.invalid(
                        name=attr,
                        raw_value=data.get(attr),
                        error=errors_by_field[attr]
                    )
                elif attr in data and data[attr] is not None:
                    # Validate individual field
                    try:
                        temp = CitizenProfile.model_validate({attr: data[attr]})
                        parsed_val = getattr(temp, attr)
                        beliefs[attr] = AttributeBelief.known(name=attr, value=parsed_val)
                    except ValidationError as fe:
                        beliefs[attr] = AttributeBelief.invalid(
                            name=attr,
                            raw_value=data[attr],
                            error=str(fe.errors()[0]["msg"])
                        )
                else:
                    beliefs[attr] = AttributeBelief.unknown(name=attr)

            # Include any other fields passed that had errors
            for field_name, err_msg in errors_by_field.items():
                if field_name not in beliefs:
                    beliefs[field_name] = AttributeBelief.invalid(
                        name=field_name,
                        raw_value=data.get(field_name),
                        error=err_msg
                    )

            return cls(citizen_id=cid, beliefs=beliefs)
