"""
Dak Nivesh: Comprehensive Test Suite for Phase 2 Step 1.
Verifies Citizen Profile, Belief State, and Hard Eligibility Filtering.
Confirms zero-inference, tri-state logic, canonical 27-scheme coverage,
and strict policy repository immutability.
"""
import copy
from datetime import date
from pathlib import Path
import pytest

from schemas.pydantic.common import VerificationStatus
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.citizen_domain import (
    CitizenProfile,
    BeliefStatus,
    CitizenBeliefState,
    EligibilityStatus,
    EligibilityFilter,
)


@pytest.fixture(scope="module")
def eligibility_env():
    """Builds and caches the complete 27-scheme verified policy environment."""
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo
    )
    engine = TemporalPolicyEngine(repo)
    filter_engine = EligibilityFilter(engine=engine)
    return {
        "repo": repo,
        "engine": engine,
        "filter": filter_engine,
        "as_of_date": date(2024, 1, 1)
    }


# =====================================================================
# 1. CITIZEN PROFILE VALIDATION & TYPE SAFETY
# =====================================================================
def test_citizen_profile_creation_valid():
    profile = CitizenProfile(
        citizen_id="CIT_1001",
        age_years=35,
        gender="male",
        pincode="411001",
        is_rural_resident=True,
        is_resident_indian=True,
        is_income_tax_payer=False,
        occupation_category="FARMER",
        annual_income_inr=240000.0
    )
    assert profile.citizen_id == "CIT_1001"
    assert profile.age_years == 35
    assert profile.gender == "MALE"  # Normalized to uppercase
    assert profile.pincode == "411001"
    assert profile.is_rural_resident is True
    assert profile.is_resident_indian is True
    assert profile.is_income_tax_payer is False


def test_citizen_profile_missing_fields_remain_unknown():
    """Zero-inference mandate: missing fields MUST remain None."""
    profile = CitizenProfile(age_years=28)
    assert profile.gender is None
    assert profile.pincode is None
    assert profile.is_rural_resident is None
    assert profile.is_resident_indian is None
    assert profile.is_income_tax_payer is None
    assert profile.girl_child_age_years is None


# =====================================================================
# 2. BELIEF STATE: KNOWN, UNKNOWN, INVALID
# =====================================================================
def test_citizen_belief_state_tri_state_handling():
    data = {
        "age_years": -10,             # INVALID (< 0)
        "is_rural_resident": True,    # KNOWN
        "gender": "INVALID_GENDER"    # INVALID
    }
    belief = CitizenBeliefState.from_dict(data)

    assert belief.is_invalid("age_years")
    assert belief.is_invalid("gender")
    assert belief.is_known("is_rural_resident")
    assert belief.is_unknown("is_income_tax_payer")

    # Invalid fields must NOT appear in evaluation context
    ctx = belief.get_evaluation_context()
    assert "age_years" not in ctx
    assert "gender" not in ctx
    assert ctx.get("is_rural_resident") is True


# =====================================================================
# 3. SCSS ELIGIBILITY TESTS
# =====================================================================
def test_scss_eligible_over_60(eligibility_env):
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    profile = CitizenProfile(age_years=62, is_resident_indian=True)
    res = ef.evaluate_scheme(profile, "PO_SCSS", as_of)
    assert res.status == EligibilityStatus.ELIGIBLE


def test_scss_eligible_vrs_superannuation_55_to_59(eligibility_env):
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    profile = CitizenProfile(
        age_years=56,
        is_retired_vrs_superannuation_55_plus=True,
        is_resident_indian=True
    )
    res = ef.evaluate_scheme(profile, "PO_SCSS", as_of)
    assert res.status == EligibilityStatus.ELIGIBLE


def test_scss_eligible_defense_50_to_54(eligibility_env):
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    profile = CitizenProfile(
        age_years=52,
        is_retired_defense_50_plus=True,
        is_resident_indian=True
    )
    res = ef.evaluate_scheme(profile, "PO_SCSS", as_of)
    assert res.status == EligibilityStatus.ELIGIBLE


def test_scss_ineligible_under_50(eligibility_env):
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    profile = CitizenProfile(age_years=45, is_resident_indian=True)
    res = ef.evaluate_scheme(profile, "PO_SCSS", as_of)
    assert res.status == EligibilityStatus.INELIGIBLE
    assert any("RULE_SCSS_AGE_ELIGIBILITY" in r for r in res.reasons)


def test_scss_unknown_when_age_missing(eligibility_env):
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    profile = CitizenProfile(is_resident_indian=True)  # age missing
    res = ef.evaluate_scheme(profile, "PO_SCSS", as_of)
    assert res.status == EligibilityStatus.UNKNOWN
    assert "age_years" in res.missing_information


def test_scss_unknown_when_defense_status_unspecified(eligibility_env):
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    # Age 52 could be eligible IF retired defense, but it is unspecified
    profile = CitizenProfile(age_years=52, is_resident_indian=True)
    res = ef.evaluate_scheme(profile, "PO_SCSS", as_of)
    assert res.status == EligibilityStatus.UNKNOWN
    assert "is_retired_defense_50_plus" in res.missing_information


# =====================================================================
# 4. SSA (SUKANYA SAMRIDDHI) ELIGIBILITY TESTS
# =====================================================================
def test_ssa_eligible_girl_child_under_10(eligibility_env):
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    profile = CitizenProfile(girl_child_age_years=6, is_resident_indian=True)
    res = ef.evaluate_scheme(profile, "PO_SSA", as_of)
    assert res.status == EligibilityStatus.ELIGIBLE


def test_ssa_ineligible_girl_child_over_10(eligibility_env):
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    profile = CitizenProfile(girl_child_age_years=12, is_resident_indian=True)
    res = ef.evaluate_scheme(profile, "PO_SSA", as_of)
    assert res.status == EligibilityStatus.INELIGIBLE
    assert any("RULE_SSA_GIRL_AGE_LIMIT" in r for r in res.reasons)


def test_ssa_ineligible_non_resident_indian(eligibility_env):
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    profile = CitizenProfile(girl_child_age_years=5, is_resident_indian=False)
    res = ef.evaluate_scheme(profile, "PO_SSA", as_of)
    assert res.status == EligibilityStatus.INELIGIBLE
    assert any("RULE_SSA_RESIDENT_CITIZEN" in r for r in res.reasons)


def test_ssa_unknown_when_girl_child_age_missing(eligibility_env):
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    profile = CitizenProfile(is_resident_indian=True)
    res = ef.evaluate_scheme(profile, "PO_SSA", as_of)
    assert res.status == EligibilityStatus.UNKNOWN
    assert "girl_child_age_years" in res.missing_information


# =====================================================================
# 5. RPLI RURAL RESIDENCY TESTS
# =====================================================================
def test_rpli_eligible_for_rural_resident(eligibility_env):
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    profile = CitizenProfile(age_years=30, is_rural_resident=True)
    for scheme_id in ["RPLI_GRAM_SURAKSHA", "RPLI_GRAM_SUVIDHA", "RPLI_GRAM_SANTOSH", "RPLI_GRAM_SUMANGAL"]:
        res = ef.evaluate_scheme(profile, scheme_id, as_of)
        assert res.status == EligibilityStatus.ELIGIBLE, f"Expected {scheme_id} to be ELIGIBLE"


def test_rpli_ineligible_for_urban_resident(eligibility_env):
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    profile = CitizenProfile(age_years=30, is_rural_resident=False)
    res = ef.evaluate_scheme(profile, "RPLI_GRAM_SURAKSHA", as_of)
    assert res.status == EligibilityStatus.INELIGIBLE
    assert any("RULE_RPLI_GRAM_SURAKSHA_ELIGIBILITY" in r for r in res.reasons)


def test_rpli_unknown_when_residency_missing(eligibility_env):
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    profile = CitizenProfile(age_years=30)  # is_rural_resident is None
    res = ef.evaluate_scheme(profile, "RPLI_GRAM_SURAKSHA", as_of)
    assert res.status == EligibilityStatus.UNKNOWN
    assert "is_rural_resident" in res.missing_information


# =====================================================================
# 6. APY INCOME TAX PAYER TESTS
# =====================================================================
def test_apy_eligible_for_non_taxpayer(eligibility_env):
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    profile = CitizenProfile(age_years=25, is_income_tax_payer=False)
    res = ef.evaluate_scheme(profile, "SOC_SEC_APY", as_of)
    assert res.status == EligibilityStatus.ELIGIBLE


def test_apy_ineligible_for_taxpayer(eligibility_env):
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    profile = CitizenProfile(age_years=25, is_income_tax_payer=True)
    res = ef.evaluate_scheme(profile, "SOC_SEC_APY", as_of)
    assert res.status == EligibilityStatus.INELIGIBLE
    assert any("RULE_APY_ELIGIBILITY" in r for r in res.reasons)


def test_apy_ineligible_for_over_40(eligibility_env):
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    profile = CitizenProfile(age_years=45, is_income_tax_payer=False)
    res = ef.evaluate_scheme(profile, "SOC_SEC_APY", as_of)
    assert res.status == EligibilityStatus.INELIGIBLE


def test_apy_unknown_when_tax_status_missing(eligibility_env):
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    profile = CitizenProfile(age_years=25)  # is_income_tax_payer is None
    res = ef.evaluate_scheme(profile, "SOC_SEC_APY", as_of)
    assert res.status == EligibilityStatus.UNKNOWN
    assert "is_income_tax_payer" in res.missing_information


# =====================================================================
# 7. COMPLETE 27-SCHEME EVALUATION COVERAGE
# =====================================================================
def test_evaluate_all_27_schemes_structure_and_completeness(eligibility_env):
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    profile = CitizenProfile(
        age_years=35,
        is_rural_resident=True,
        is_income_tax_payer=False,
        is_resident_indian=True,
        girl_child_age_years=8
    )

    results = ef.evaluate_all_schemes(profile, as_of)
    assert len(results) == 27, f"Must evaluate all 27 schemes, got {len(results)}"

    scheme_ids = [r.scheme_id for r in results]
    assert len(set(scheme_ids)) == 27, "All 27 evaluated scheme IDs must be unique"

    for r in results:
        assert r.scheme_id is not None
        assert r.scheme_name is not None
        assert r.status in [EligibilityStatus.ELIGIBLE, EligibilityStatus.INELIGIBLE, EligibilityStatus.UNKNOWN]
        assert isinstance(r.reasons, list) and len(r.reasons) > 0
        assert r.as_of_policy_date == as_of


# =====================================================================
# 8. STRICT IMMUTABILITY OF POLICY KNOWLEDGE REPOSITORY
# =====================================================================
def test_policy_repository_immutability_during_filtering(eligibility_env):
    """
    CRITICAL ARCHITECTURAL SAFEGUARD:
    Citizen profile evaluations must NEVER mutate or write to the policy repository.
    """
    repo: PolicyRepository = eligibility_env["repo"]
    ef: EligibilityFilter = eligibility_env["filter"]
    as_of: date = eligibility_env["as_of_date"]

    # Baseline snapshot
    param_count_before = len(repo._parameters)
    rule_count_before = len(repo._rules_by_code)
    source_count_before = len(repo._sources)
    doc_count_before = len(repo._source_documents)

    # Run multiple evaluations across varied profiles
    profiles = [
        CitizenProfile(age_years=22, is_income_tax_payer=True),
        CitizenProfile(age_years=68, is_resident_indian=True),
        CitizenProfile(age_years=32, is_rural_resident=False),
        CitizenProfile(girl_child_age_years=4, is_resident_indian=True),
    ]

    for p in profiles:
        ef.evaluate_all_schemes(p, as_of)

    # Assert 100% immutability
    assert len(repo._parameters) == param_count_before, "Parameters count changed after evaluation!"
    assert len(repo._rules_by_code) == rule_count_before, "Rules count changed after evaluation!"
    assert len(repo._sources) == source_count_before, "Sources count changed after evaluation!"
    assert len(repo._source_documents) == doc_count_before, "Source documents count changed after evaluation!"
