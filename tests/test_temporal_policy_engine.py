"""
Dak Nivesh: Comprehensive Temporal Policy Engine and Rule Evaluator Test Suite.
Tests all 15+ mandatory requirements and edge cases.
"""
import pytest
from datetime import date, datetime
from schemas.pydantic.common import VerificationStatus, SourceTier
from schemas.pydantic.temporal_models import TemporalParameterRecord
from schemas.pydantic.rule_models import (
    TemporalSchemeRuleRecord,
    RuleASTExpression,
    RuleASTCondition,
)
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.knowledge.policy_state import PolicyQueryState, RuleResultStatus
from src.dak_nivesh.knowledge.rule_evaluator import DeterministicRuleEvaluator
from src.dak_nivesh.knowledge.conflict_detector import ConflictDetector
from src.dak_nivesh.knowledge.exceptions import PolicyConflictError, TemporalIntervalError

from tests.fixtures.synthetic_policy_fixtures import (
    SYNTHETIC_SOURCE_STATUTORY,
    SYNTHETIC_SOURCE_PORTAL,
    SYNTHETIC_SOURCE_THIRD_PARTY,
    SYNTHETIC_DOC_A,
    SYNTHETIC_DOC_B,
    SYNTHETIC_DOC_EXPIRED,
    SYNTHETIC_PARAM_PERIOD_1,
    SYNTHETIC_PARAM_PERIOD_2,
    SYNTHETIC_PARAM_EXPIRED,
    SYNTHETIC_PARAM_UNVERIFIED,
    SYNTHETIC_CONFLICT_REC_A,
    SYNTHETIC_CONFLICT_REC_B,
    SYNTHETIC_RULE_SENIOR,
    SYNTHETIC_RULE_OR,
    SYNTHETIC_RULE_COMPOUND_AND,
    SYNTHETIC_RULE_NOT,
)


@pytest.fixture
def populated_repository():
    """Sets up a clean repository populated with synthetic test fixtures."""
    repo = PolicyRepository()
    # Add sources
    repo.add_source(SYNTHETIC_SOURCE_STATUTORY)
    repo.add_source(SYNTHETIC_SOURCE_PORTAL)
    repo.add_source(SYNTHETIC_SOURCE_THIRD_PARTY)

    # Add documents
    repo.add_source_document(SYNTHETIC_DOC_A)
    repo.add_source_document(SYNTHETIC_DOC_B)
    repo.add_source_document(SYNTHETIC_DOC_EXPIRED)

    # Add parameters
    repo.add_parameter_record(SYNTHETIC_PARAM_PERIOD_1)
    repo.add_parameter_record(SYNTHETIC_PARAM_PERIOD_2)
    repo.add_parameter_record(SYNTHETIC_PARAM_EXPIRED)
    repo.add_parameter_record(SYNTHETIC_PARAM_UNVERIFIED, enforce_provenance=False)

    # Add rules
    repo.add_rule_record(SYNTHETIC_RULE_SENIOR, "SYNTH_SCHEME_ALPHA", "RULE_SYNTH_SENIOR_AGE")
    repo.add_rule_record(SYNTHETIC_RULE_OR, "SYNTH_SCHEME_ALPHA", "RULE_SYNTH_RURAL_OR_EMPLOYEE")
    repo.add_rule_record(SYNTHETIC_RULE_COMPOUND_AND, "SYNTH_SCHEME_ALPHA", "RULE_SYNTH_ADULT_RESIDENT")
    repo.add_rule_record(SYNTHETIC_RULE_NOT, "SYNTH_SCHEME_ALPHA", "RULE_SYNTH_NON_TAXPAYER")

    return repo


@pytest.fixture
def engine(populated_repository):
    return TemporalPolicyEngine(populated_repository)


# =====================================================================
# TEST 1: Retrieve a VERIFIED parameter valid on a given date.
# =====================================================================
def test_retrieve_verified_parameter_valid_date(engine):
    query_date = date(2025, 6, 15)
    result = engine.get_parameter("SYNTH_SCHEME_ALPHA", "synthetic_rate", query_date)

    assert result.state == PolicyQueryState.FOUND
    assert result.verification_status == VerificationStatus.VERIFIED
    assert result.value == 5.0
    assert result.effective_from == date(2025, 1, 1)
    assert result.effective_to == date(2026, 3, 31)
    assert result.is_usable_for_recommendation is True


# =====================================================================
# TEST 2: Retrieve the next temporal version after a policy change.
# =====================================================================
def test_retrieve_next_temporal_version_after_policy_change(engine):
    query_date = date(2026, 4, 1)
    result = engine.get_parameter("SYNTH_SCHEME_ALPHA", "synthetic_rate", query_date)

    assert result.state == PolicyQueryState.FOUND
    assert result.verification_status == VerificationStatus.VERIFIED
    assert result.value == 5.5
    assert result.effective_from == date(2026, 3, 31)
    assert result.effective_to is None
    assert result.is_usable_for_recommendation is True


# =====================================================================
# TEST 3: Query a date before the first effective date -> UNKNOWN.
# =====================================================================
def test_query_date_before_first_effective_date_returns_unknown(engine):
    query_date = date(2024, 6, 1)
    result = engine.get_parameter("SYNTH_SCHEME_ALPHA", "synthetic_rate", query_date)

    assert result.state == PolicyQueryState.UNKNOWN
    assert result.is_usable_for_recommendation is False
    assert "not yet in effect" in result.explanation


# =====================================================================
# TEST 4: Query a date after a record expires -> OUTDATED / UNKNOWN.
# =====================================================================
def test_query_date_after_record_expires_returns_outdated(engine):
    query_date = date(2022, 6, 1)
    result = engine.get_parameter("SYNTH_SCHEME_EXPIRED", "synthetic_rate", query_date)

    assert result.state == PolicyQueryState.OUTDATED
    assert result.is_usable_for_recommendation is False
    assert "expired" in result.explanation


# =====================================================================
# TEST 5: UNVERIFIED record must not support normal retrieval.
# =====================================================================
def test_unverified_record_cannot_support_recommendation(engine):
    query_date = date(2025, 6, 1)
    result = engine.get_parameter("SYNTH_SCHEME_UNVERIFIED", "synthetic_rate", query_date)

    assert result.state == PolicyQueryState.UNVERIFIED
    assert result.verification_status == VerificationStatus.UNVERIFIED
    assert result.is_usable_for_recommendation is False


# =====================================================================
# TEST 6: CONFLICTing overlapping records must raise PolicyConflictError.
# =====================================================================
def test_conflicting_overlapping_records_raises_conflict(engine, populated_repository):
    populated_repository.add_parameter_record(SYNTHETIC_CONFLICT_REC_A)
    populated_repository.add_parameter_record(SYNTHETIC_CONFLICT_REC_B)

    query_date = date(2025, 10, 1)
    with pytest.raises(PolicyConflictError) as exc_info:
        engine.get_parameter("SYNTH_SCHEME_CONFLICT", "disputed_parameter", query_date)

    assert "FATAL CONFLICT" in str(exc_info.value)
    assert exc_info.value.key == "disputed_parameter"

    # Also test safe return when raise_on_conflict is False
    safe_result = engine.get_parameter(
        "SYNTH_SCHEME_CONFLICT", "disputed_parameter", query_date, raise_on_conflict=False
    )
    assert safe_result.state == PolicyQueryState.CONFLICT
    assert safe_result.is_usable_for_recommendation is False


# =====================================================================
# TEST 7: Rule evaluates TRUE.
# =====================================================================
def test_rule_evaluates_true():
    citizen = {"age_years": 65}
    as_of = date(2025, 6, 1)
    res = DeterministicRuleEvaluator.evaluate_rule(SYNTHETIC_RULE_SENIOR, citizen, as_of)

    assert res.result == RuleResultStatus.TRUE
    assert len(res.missing_attributes) == 0
    assert "satisfied" in res.explanation.lower()


# =====================================================================
# TEST 8: Rule evaluates FALSE.
# =====================================================================
def test_rule_evaluates_false():
    citizen = {"age_years": 45}
    as_of = date(2025, 6, 1)
    res = DeterministicRuleEvaluator.evaluate_rule(SYNTHETIC_RULE_SENIOR, citizen, as_of)

    assert res.result == RuleResultStatus.FALSE
    assert len(res.missing_attributes) == 0
    assert "does not meet senior age threshold" in res.explanation


# =====================================================================
# TEST 9: Rule with missing citizen attribute evaluates UNKNOWN.
# =====================================================================
def test_rule_with_missing_citizen_attribute_evaluates_unknown():
    citizen = {}  # age_years not provided
    as_of = date(2025, 6, 1)
    res = DeterministicRuleEvaluator.evaluate_rule(SYNTHETIC_RULE_SENIOR, citizen, as_of)

    assert res.result == RuleResultStatus.UNKNOWN
    assert "age_years" in res.missing_attributes
    assert "Please specify applicant age" in res.explanation


# =====================================================================
# TEST 10: AND expression with one UNKNOWN correctly produces UNKNOWN.
# =====================================================================
def test_and_expression_with_unknown():
    # Rule requires: age >= 18 AND is_resident == True
    # Case A: citizen has age=25 (TRUE) and is_resident=None (UNKNOWN) -> Result: UNKNOWN
    citizen_a = {"age_years": 25}
    res_a = DeterministicRuleEvaluator.evaluate_rule(SYNTHETIC_RULE_COMPOUND_AND, citizen_a, date(2025, 6, 1))
    assert res_a.result == RuleResultStatus.UNKNOWN
    assert "is_resident" in res_a.missing_attributes

    # Case B: citizen has age=12 (FALSE) and is_resident=None (UNKNOWN) -> Result: FALSE (Kleene logic)
    citizen_b = {"age_years": 12}
    res_b = DeterministicRuleEvaluator.evaluate_rule(SYNTHETIC_RULE_COMPOUND_AND, citizen_b, date(2025, 6, 1))
    assert res_b.result == RuleResultStatus.FALSE


# =====================================================================
# TEST 11: OR expression with one TRUE correctly produces TRUE.
# =====================================================================
def test_or_expression_with_one_true_produces_true():
    # Rule requires: is_rural_resident == True OR is_postal_employee == True
    # If is_rural_resident is True, and postal employee is unknown/missing -> TRUE (Kleene logic)
    citizen = {"is_rural_resident": True}
    res = DeterministicRuleEvaluator.evaluate_rule(SYNTHETIC_RULE_OR, citizen, date(2025, 6, 1))

    assert res.result == RuleResultStatus.TRUE

    # If both are missing -> UNKNOWN
    citizen_empty = {}
    res_empty = DeterministicRuleEvaluator.evaluate_rule(SYNTHETIC_RULE_OR, citizen_empty, date(2025, 6, 1))
    assert res_empty.result == RuleResultStatus.UNKNOWN
    assert "is_rural_resident" in res_empty.missing_attributes
    assert "is_postal_employee" in res_empty.missing_attributes


# =====================================================================
# TEST 12: NOT expression works correctly for known boolean results.
# =====================================================================
def test_not_expression():
    # Rule: NOT (is_income_tax_payer == True)
    # Citizen is tax payer (True) -> NOT True = False
    res_taxpayer = DeterministicRuleEvaluator.evaluate_rule(
        SYNTHETIC_RULE_NOT, {"is_income_tax_payer": True}, date(2025, 6, 1)
    )
    assert res_taxpayer.result == RuleResultStatus.FALSE

    # Citizen is not tax payer (False) -> NOT False = True
    res_nontaxpayer = DeterministicRuleEvaluator.evaluate_rule(
        SYNTHETIC_RULE_NOT, {"is_income_tax_payer": False}, date(2025, 6, 1)
    )
    assert res_nontaxpayer.result == RuleResultStatus.TRUE

    # Citizen attribute unknown -> UNKNOWN
    res_unknown = DeterministicRuleEvaluator.evaluate_rule(
        SYNTHETIC_RULE_NOT, {}, date(2025, 6, 1)
    )
    assert res_unknown.result == RuleResultStatus.UNKNOWN
    assert "is_income_tax_payer" in res_unknown.missing_attributes


# =====================================================================
# TEST 13: Every VERIFIED policy result contains provenance.
# =====================================================================
def test_verified_policy_result_contains_provenance(engine):
    res = engine.get_parameter("SYNTH_SCHEME_ALPHA", "synthetic_rate", date(2025, 6, 1))
    assert res.state == PolicyQueryState.FOUND
    assert res.provenance is not None
    assert res.provenance.source_authority == SYNTHETIC_SOURCE_STATUTORY.name
    assert res.provenance.source_tier == SourceTier.TIER_1_STATUTORY
    assert res.provenance.document_title == SYNTHETIC_DOC_A.document_title
    assert res.provenance.citation_ref == SYNTHETIC_PARAM_PERIOD_1.citation_ref
    assert len(res.provenance.sha256_checksum) == 64


# =====================================================================
# TEST 14: Missing provenance cannot be treated as VERIFIED.
# =====================================================================
def test_missing_provenance_cannot_be_verified(populated_repository, engine):
    # Record referencing a non-existent document
    bad_record = TemporalParameterRecord(
        parameter_record_id=999,
        scheme_id="SYNTH_SCHEME_ALPHA",
        parameter_key="bad_provenance_param",
        effective_from=date(2025, 1, 1),
        effective_to=None,
        value_numeric=1.23,
        verification_status=VerificationStatus.VERIFIED,
        source_document_id="NON_EXISTENT_DOC",
        citation_ref="Para 1",
        verifier_identity="tester:dev"
    )
    # Repository automatically downgrades to UNVERIFIED
    saved = populated_repository.add_parameter_record(bad_record, enforce_provenance=True)
    assert saved.verification_status == VerificationStatus.UNVERIFIED

    res = engine.get_parameter("SYNTH_SCHEME_ALPHA", "bad_provenance_param", date(2025, 6, 1))
    assert res.state == PolicyQueryState.UNVERIFIED
    assert res.is_usable_for_recommendation is False


# =====================================================================
# TEST 15: Half-open interval [effective_from, effective_to) enforcement.
# Period 1: [2025-01-01, 2026-03-31) -> 5.0%
# Period 2: [2026-03-31, None)       -> 5.5%
# On 2026-03-31, Period 1 must NOT be active; Period 2 MUST be active!
# =====================================================================
def test_half_open_interval_boundary_transition(engine):
    boundary_date = date(2026, 3, 31)

    # Prior day: 2026-03-30 must return Period 1 (5.0%)
    res_prior = engine.get_parameter("SYNTH_SCHEME_ALPHA", "synthetic_rate", date(2026, 3, 30))
    assert res_prior.value == 5.0
    assert res_prior.effective_from == date(2025, 1, 1)

    # Exactly on transition date: 2026-03-31 must return Period 2 (5.5%)
    res_boundary = engine.get_parameter("SYNTH_SCHEME_ALPHA", "synthetic_rate", boundary_date)
    assert res_boundary.value == 5.5
    assert res_boundary.effective_from == date(2026, 3, 31)


# =====================================================================
# TEST 16: Temporal Edge Cases
# =====================================================================
def test_temporal_interval_error_on_reversed_dates():
    with pytest.raises(ValueError):
        TemporalParameterRecord(
            scheme_id="SYNTH_SCHEME_ALPHA",
            parameter_key="bad_dates",
            effective_from=date(2026, 5, 1),
            effective_to=date(2026, 4, 1),  # earlier than from!
            source_document_id="DOC_A",
            citation_ref="Ref 1",
            verifier_identity="dev"
        )


def test_duplicate_identical_records_do_not_conflict():
    # Two identical records in the same interval do not contradict
    rec1 = TemporalParameterRecord(
        parameter_record_id=1,
        scheme_id="SCHEME_A",
        parameter_key="rate",
        effective_from=date(2025, 1, 1),
        effective_to=date(2026, 1, 1),
        value_numeric=5.0,
        source_document_id="D1",
        citation_ref="C1",
        verifier_identity="dev"
    )
    rec2 = TemporalParameterRecord(
        parameter_record_id=2,
        scheme_id="SCHEME_A",
        parameter_key="rate",
        effective_from=date(2025, 1, 1),
        effective_to=date(2026, 1, 1),
        value_numeric=5.0,  # identical
        source_document_id="D1",
        citation_ref="C1",
        verifier_identity="dev"
    )
    conflicts = ConflictDetector.detect_parameter_conflicts([rec1, rec2])
    assert len(conflicts) == 0


def test_missing_policy_fact_returns_unknown(engine):
    res = engine.get_parameter("NON_EXISTENT_SCHEME", "non_existent_key", date(2025, 1, 1))
    assert res.state == PolicyQueryState.UNKNOWN
    assert res.is_usable_for_recommendation is False
