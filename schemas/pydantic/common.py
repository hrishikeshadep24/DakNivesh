from enum import Enum


class VerificationStatus(str, Enum):
    """Data and policy verification state machine states."""
    VERIFIED = "VERIFIED"
    UNVERIFIED = "UNVERIFIED"
    CONFLICT = "CONFLICT"
    OUTDATED = "OUTDATED"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    UNKNOWN = "UNKNOWN"


class SourceTier(str, Enum):
    """Authoritative source hierarchy tiers."""
    TIER_1_STATUTORY = "TIER_1_STATUTORY"          # Gazette of India, Central Acts, MoF Notifications (Weight: 1.00)
    TIER_2_OFFICIAL_PORTAL = "TIER_2_OFFICIAL_PORTAL"  # India Post, NSI, PLI Directorate, POSB Manual (Weight: 0.85)
    TIER_3_GOV_AUXILIARY = "TIER_3_GOV_AUXILIARY"      # PIB Releases, National Portal (Weight: 0.70)
    TIER_4_AGENCY = "TIER_4_AGENCY"                    # NSDL CRA, RBI Agency Bank Master Circulars (Weight: 0.50)
    TIER_5_THIRD_PARTY = "TIER_5_THIRD_PARTY"          # Financial blogs, aggregators (Weight: 0.20)


class DecisionState(str, Enum):
    """Recommendation engine decision output."""
    RECOMMEND = "RECOMMEND"
    ELIGIBLE_WITH_TRADEOFFS = "ELIGIBLE_WITH_TRADEOFFS"
    ASK = "ASK"
    ABSTAIN_ESCALATE = "ABSTAIN_ESCALATE"
    NO_ELIGIBLE_SCHEMES = "NO_ELIGIBLE_SCHEMES"
    NO_FINANCIALLY_FEASIBLE_SCHEMES = "NO_FINANCIALLY_FEASIBLE_SCHEMES"


class UncertaintyType(str, Enum):
    """
    Tripartite Uncertainty Classification in Dak Nivesh:
    - POLICY_UNCERTAINTY: Ambiguity, conflict, or lack of verification in statutory rules/rates.
    - USER_INFO_UNCERTAINTY: Missing, incomplete, or ambiguous citizen inputs.
    - SUITABILITY_UNCERTAINTY: Trade-offs or borderline alignment in financial goals/liquidity.
    """
    POLICY_UNCERTAINTY = "POLICY_UNCERTAINTY"
    USER_INFO_UNCERTAINTY = "USER_INFO_UNCERTAINTY"
    SUITABILITY_UNCERTAINTY = "SUITABILITY_UNCERTAINTY"


class AdminVerifierRole(str, Enum):
    """Prototype verification roles for human-in-the-loop audit (Admin / Dev workflow)."""
    ADMIN_DEVELOPER = "ADMIN_DEVELOPER"
    DOMAIN_RESEARCHER = "DOMAIN_RESEARCHER"
    AUTOMATED_PRECHECK = "AUTOMATED_PRECHECK"


class DataType(str, Enum):
    NUMERIC = "NUMERIC"
    DECIMAL_PERCENTAGE = "DECIMAL_PERCENTAGE"
    CURRENCY_INR = "CURRENCY_INR"
    INTEGER_MONTHS = "INTEGER_MONTHS"
    INTEGER_DAYS = "INTEGER_DAYS"
    BOOLEAN = "BOOLEAN"
    JSON_STRUCTURE = "JSON_STRUCTURE"


class UpdateCadence(str, Enum):
    QUARTERLY = "QUARTERLY"
    ANNUAL = "ANNUAL"
    IRREGULAR_GAZETTE = "IRREGULAR_GAZETTE"
    STATIC = "STATIC"


class RuleCategory(str, Enum):
    ELIGIBILITY_AGE = "ELIGIBILITY_AGE"
    ELIGIBILITY_GENDER = "ELIGIBILITY_GENDER"
    ELIGIBILITY_DOMICILE = "ELIGIBILITY_DOMICILE"
    ELIGIBILITY_OCCUPATION = "ELIGIBILITY_OCCUPATION"
    DEPOSIT_LIMIT = "DEPOSIT_LIMIT"
    PREMATURE_CLOSURE = "PREMATURE_CLOSURE"
    LOAN_FACILITY = "LOAN_FACILITY"
    TAXATION_REGIME = "TAXATION_REGIME"
    NOMINATION = "NOMINATION"
