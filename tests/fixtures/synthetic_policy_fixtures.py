"""
SYNTHETIC TEST DATA FIXTURES FOR DAK NIVESH UNIT TESTS.

WARNING / DISCLAIMER:
ALL DATA IN THIS FILE IS PURELY SYNTHETIC AND ARTIFICIAL.
IT CONTAINS NO REAL GOVERNMENT SCHEME FACTS, INTEREST RATES,
AGE LIMITS, ELIGIBILITY RULES, OR DATES.
IT IS DESIGNED SOLELY TO VERIFY TEMPORAL INTERVAL LOGIC,
PROVENANCE ENFORCEMENT, CONFLICT DETECTION, AND RULE EVALUATION.
"""
from datetime import date, datetime
from schemas.pydantic.source_models import SourceBase, SourceDocumentBase
from schemas.pydantic.temporal_models import TemporalParameterRecord
from schemas.pydantic.rule_models import (
    TemporalSchemeRuleRecord,
    RuleASTExpression,
    RuleASTCondition,
)
from schemas.pydantic.common import SourceTier, VerificationStatus

# =====================================================================
# 1. SYNTHETIC SOURCES
# =====================================================================
SYNTHETIC_SOURCE_STATUTORY = SourceBase(
    source_id="SRC_SYNTHETIC_GAZETTE",
    name="Synthetic Official Gazette Notification Authority",
    source_tier=SourceTier.TIER_1_STATUTORY,
    authority_type="Central Test Authority",
    base_url="https://synthetic.example.gov.in/gazette",
    trust_weight=1.00,
    is_active=True
)

SYNTHETIC_SOURCE_PORTAL = SourceBase(
    source_id="SRC_SYNTHETIC_PORTAL",
    name="Synthetic Official Post Portal",
    source_tier=SourceTier.TIER_2_OFFICIAL_PORTAL,
    authority_type="Postal Test Directorate",
    base_url="https://synthetic.example.gov.in/portal",
    trust_weight=0.85,
    is_active=True
)

SYNTHETIC_SOURCE_THIRD_PARTY = SourceBase(
    source_id="SRC_SYNTHETIC_BLOG",
    name="Synthetic Third-Party Financial Blog",
    source_tier=SourceTier.TIER_5_THIRD_PARTY,
    authority_type="Commercial Aggregator",
    base_url="https://synthetic-blog.example.com",
    trust_weight=0.20,
    is_active=True
)

# =====================================================================
# 2. SYNTHETIC SOURCE DOCUMENTS
# =====================================================================
SYNTHETIC_DOC_A = SourceDocumentBase(
    document_id="DOC_SYNTHETIC_2025_Q1",
    source_id="SRC_SYNTHETIC_GAZETTE",
    document_title="Synthetic Notification Q1 2025",
    document_type="GAZETTE_NOTIFICATION",
    notification_number="SYNTH-GSR-001(E)",
    publication_date=date(2024, 12, 30),
    source_url="https://synthetic.example.gov.in/gazette/001.pdf",
    sha256_checksum="a" * 64,  # valid 64-character sha256 hex string
    fetched_at=datetime(2024, 12, 31, 10, 0, 0)
)

SYNTHETIC_DOC_B = SourceDocumentBase(
    document_id="DOC_SYNTHETIC_2026_Q1",
    source_id="SRC_SYNTHETIC_GAZETTE",
    document_title="Synthetic Notification Q1 2026 Revision",
    document_type="GAZETTE_NOTIFICATION",
    notification_number="SYNTH-GSR-002(E)",
    publication_date=date(2026, 3, 25),
    source_url="https://synthetic.example.gov.in/gazette/002.pdf",
    sha256_checksum="b" * 64,
    fetched_at=datetime(2026, 3, 26, 10, 0, 0)
)

SYNTHETIC_DOC_EXPIRED = SourceDocumentBase(
    document_id="DOC_SYNTHETIC_EXPIRED_2020",
    source_id="SRC_SYNTHETIC_GAZETTE",
    document_title="Synthetic Notification 2020 (Expired)",
    document_type="GAZETTE_NOTIFICATION",
    notification_number="SYNTH-GSR-2020(E)",
    publication_date=date(2019, 12, 30),
    source_url="https://synthetic.example.gov.in/gazette/2020.pdf",
    sha256_checksum="c" * 64,
    fetched_at=datetime(2020, 1, 1, 10, 0, 0)
)

SYNTHETIC_DOC_INVALID_CHECKSUM = SourceDocumentBase(
    document_id="DOC_SYNTHETIC_INVALID_CS",
    source_id="SRC_SYNTHETIC_GAZETTE",
    document_title="Synthetic Document Missing Checksum",
    document_type="GAZETTE_NOTIFICATION",
    notification_number="SYNTH-GSR-INVALID",
    source_url="https://synthetic.example.gov.in/invalid.pdf",
    sha256_checksum="",  # invalid empty checksum
    fetched_at=datetime(2025, 1, 1, 10, 0, 0)
)

# =====================================================================
# 3. SYNTHETIC TEMPORAL PARAMETERS
# =====================================================================
# Period 1: [2025-01-01, 2026-03-31) -> Value 5.0%
SYNTHETIC_PARAM_PERIOD_1 = TemporalParameterRecord(
    parameter_record_id=101,
    scheme_id="SYNTH_SCHEME_ALPHA",
    parameter_key="synthetic_rate",
    effective_from=date(2025, 1, 1),
    effective_to=date(2026, 3, 31),
    value_numeric=5.0,
    verification_status=VerificationStatus.VERIFIED,
    source_document_id="DOC_SYNTHETIC_2025_Q1",
    citation_ref="Paragraph 4, Table 1, Page 2",
    verifier_identity="tester:admin_dev"
)

# Period 2: [2026-03-31, None) -> Value 5.5% (adjacent same-day transition)
SYNTHETIC_PARAM_PERIOD_2 = TemporalParameterRecord(
    parameter_record_id=102,
    scheme_id="SYNTH_SCHEME_ALPHA",
    parameter_key="synthetic_rate",
    effective_from=date(2026, 3, 31),
    effective_to=None,
    value_numeric=5.5,
    verification_status=VerificationStatus.VERIFIED,
    source_document_id="DOC_SYNTHETIC_2026_Q1",
    citation_ref="Paragraph 2, Table 1, Page 1",
    verifier_identity="tester:admin_dev"
)

# Historical Expired Record: [2020-01-01, 2021-01-01) -> Value 4.0%
SYNTHETIC_PARAM_EXPIRED = TemporalParameterRecord(
    parameter_record_id=103,
    scheme_id="SYNTH_SCHEME_EXPIRED",
    parameter_key="synthetic_rate",
    effective_from=date(2020, 1, 1),
    effective_to=date(2021, 1, 1),
    value_numeric=4.0,
    verification_status=VerificationStatus.VERIFIED,
    source_document_id="DOC_SYNTHETIC_EXPIRED_2020",
    citation_ref="Section 3, Page 1",
    verifier_identity="tester:admin_dev"
)

# Unverified Record: [2025-01-01, None) -> Value 9.9%
SYNTHETIC_PARAM_UNVERIFIED = TemporalParameterRecord(
    parameter_record_id=104,
    scheme_id="SYNTH_SCHEME_UNVERIFIED",
    parameter_key="synthetic_rate",
    effective_from=date(2025, 1, 1),
    effective_to=None,
    value_numeric=9.9,
    verification_status=VerificationStatus.UNVERIFIED,
    source_document_id="DOC_SYNTHETIC_2025_Q1",
    citation_ref="Unverified draft blog",
    verifier_identity="tester:unverified_agent"
)

# Conflicting Overlapping Records on SYNTH_SCHEME_CONFLICT:
# Record A: [2025-06-01, 2025-12-31) -> Value 7.0
SYNTHETIC_CONFLICT_REC_A = TemporalParameterRecord(
    parameter_record_id=201,
    scheme_id="SYNTH_SCHEME_CONFLICT",
    parameter_key="disputed_parameter",
    effective_from=date(2025, 6, 1),
    effective_to=date(2025, 12, 31),
    value_numeric=7.0,
    verification_status=VerificationStatus.VERIFIED,
    source_document_id="DOC_SYNTHETIC_2025_Q1",
    citation_ref="Circular Section 1",
    verifier_identity="tester:admin_dev"
)

# Record B: [2025-09-01, 2026-03-31) -> Value 8.0 (Contradicts A between 2025-09-01 and 2025-12-31)
SYNTHETIC_CONFLICT_REC_B = TemporalParameterRecord(
    parameter_record_id=202,
    scheme_id="SYNTH_SCHEME_CONFLICT",
    parameter_key="disputed_parameter",
    effective_from=date(2025, 9, 1),
    effective_to=date(2026, 3, 31),
    value_numeric=8.0,
    verification_status=VerificationStatus.VERIFIED,
    source_document_id="DOC_SYNTHETIC_2026_Q1",
    citation_ref="Conflicting Order Clause B",
    verifier_identity="tester:admin_dev"
)

# =====================================================================
# 4. SYNTHETIC ELIGIBILITY RULES
# =====================================================================
# Rule: age_years >= 60 (Synthetic Senior Eligibility)
SYNTHETIC_RULE_SENIOR = TemporalSchemeRuleRecord(
    rule_record_id=301,
    rule_id="RULE_SYNTH_SENIOR_AGE",
    effective_from=date(2025, 1, 1),
    effective_to=None,
    condition_expression=RuleASTExpression(
        logic="AND",
        conditions=[
            RuleASTCondition(field="age_years", operator="GTE", value=60)
        ]
    ),
    failure_message="Applicant does not meet senior age threshold.",
    ask_prompt="Please specify applicant age in years.",
    verification_status=VerificationStatus.VERIFIED,
    source_document_id="DOC_SYNTHETIC_2025_Q1",
    citation_ref="Rule 3(1), Page 4",
    verifier_identity="tester:admin_dev"
)

# Rule: is_rural_resident == True OR is_postal_employee == True
SYNTHETIC_RULE_OR = TemporalSchemeRuleRecord(
    rule_record_id=302,
    rule_id="RULE_SYNTH_RURAL_OR_EMPLOYEE",
    effective_from=date(2025, 1, 1),
    effective_to=None,
    condition_expression=RuleASTExpression(
        logic="OR",
        conditions=[
            RuleASTCondition(field="is_rural_resident", operator="EQ", value=True),
            RuleASTCondition(field="is_postal_employee", operator="EQ", value=True),
        ]
    ),
    failure_message="Requires rural residence or postal employee status.",
    ask_prompt="Are you a rural resident or postal employee?",
    verification_status=VerificationStatus.VERIFIED,
    source_document_id="DOC_SYNTHETIC_2025_Q1",
    citation_ref="Rule 4(a), Page 5",
    verifier_identity="tester:admin_dev"
)

# Rule: age_years >= 18 AND is_resident == True
SYNTHETIC_RULE_COMPOUND_AND = TemporalSchemeRuleRecord(
    rule_record_id=303,
    rule_id="RULE_SYNTH_ADULT_RESIDENT",
    effective_from=date(2025, 1, 1),
    effective_to=None,
    condition_expression=RuleASTExpression(
        logic="AND",
        conditions=[
            RuleASTCondition(field="age_years", operator="GTE", value=18),
            RuleASTCondition(field="is_resident", operator="EQ", value=True),
        ]
    ),
    failure_message="Requires resident status and adult age (>= 18).",
    ask_prompt="Confirm adulthood and resident status.",
    verification_status=VerificationStatus.VERIFIED,
    source_document_id="DOC_SYNTHETIC_2025_Q1",
    citation_ref="Rule 5(1), Page 6",
    verifier_identity="tester:admin_dev"
)

# Rule: NOT (is_income_tax_payer == True)
SYNTHETIC_RULE_NOT = TemporalSchemeRuleRecord(
    rule_record_id=304,
    rule_id="RULE_SYNTH_NON_TAXPAYER",
    effective_from=date(2025, 1, 1),
    effective_to=None,
    condition_expression=RuleASTExpression(
        logic="NOT",
        conditions=[
            RuleASTCondition(field="is_income_tax_payer", operator="EQ", value=True),
        ]
    ),
    failure_message="Income tax payers are excluded.",
    ask_prompt="Are you an income tax payer?",
    verification_status=VerificationStatus.VERIFIED,
    source_document_id="DOC_SYNTHETIC_2025_Q1",
    citation_ref="Rule 6(b), Page 8",
    verifier_identity="tester:admin_dev"
)
