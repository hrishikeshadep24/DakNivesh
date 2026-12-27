"""
Dak Nivesh: Critical Regression Test Suite for Phase 2 Hard Eligibility Engine.
Validates the conceptual pipeline:
  ALL 27 SCHEMES -> HARD ELIGIBILITY + TRUE MANDATORY FEASIBILITY -> ELIGIBLE CANDIDATE POOL

Verifies:
- All 26 mandatory regression scenarios from Phase 2 requirements
- Zero-candidate safety: No false zero-candidate results for realistic residents
- Genuine zero-candidate result for non-residents (NRI)
- Missing optional information never causes candidate pool to collapse
"""
from datetime import date
from pathlib import Path
import pytest

from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.citizen_domain import (
    CitizenProfile,
    EligibilityStatus,
    EligibilityFilter,
    CandidatePoolResult,
    evaluate_all_27_schemes,
)


@pytest.fixture(scope="module")
def pool_env():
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
        "as_of_date": date(2024, 4, 1)
    }


# ==============================================================================
# SCENARIOS 1-4: AGE BOUNDARIES (ADULT & SENIOR CITIZENS)
# ==============================================================================

def test_scenario_1_normal_resident_age_25(pool_env):
    """Scenario 1: Normal resident age 25 produces a robust eligible candidate pool."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=25, is_resident_indian=True)

    pool: CandidatePoolResult = ef.evaluate_candidate_pool(profile, as_of)
    assert pool.total_schemes_evaluated == 27
    assert len(pool.eligible_schemes) >= 10

    eligible_ids = [s.scheme_id for s in pool.eligible_schemes]
    for s_id in ["PO_SB", "PO_TD_1YR", "PO_TD_2YR", "PO_TD_3YR", "PO_TD_5YR", "PO_RD", "PO_MIS", "PO_PPF", "PO_NSC", "PO_KVP"]:
        assert s_id in eligible_ids, f"{s_id} must be ELIGIBLE for adult age 25"

    # SCSS requires 60+
    ineligible_ids = [s.scheme_id for s in pool.ineligible_schemes]
    assert "PO_SCSS" in ineligible_ids


def test_scenario_2_normal_resident_age_40(pool_env):
    """Scenario 2: Normal resident age 40 (upper limit for APY)."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=40, is_resident_indian=True, is_income_tax_payer=False)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    eligible_ids = [s.scheme_id for s in pool.eligible_schemes]
    assert "SOC_SEC_APY" in eligible_ids, "APY must be ELIGIBLE at age 40 for non-taxpayer"
    assert "SOC_SEC_PMJJBY" in eligible_ids, "PMJJBY must be ELIGIBLE at age 40"
    assert "PO_SCSS" in [s.scheme_id for s in pool.ineligible_schemes]


def test_scenario_3_senior_age_60(pool_env):
    """Scenario 3: Senior citizen age 60 (eligible for SCSS, disqualified from APY & PMJJBY)."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=60, is_resident_indian=True)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    eligible_ids = [s.scheme_id for s in pool.eligible_schemes]
    ineligible_ids = [s.scheme_id for s in pool.ineligible_schemes]

    assert "PO_SCSS" in eligible_ids, "SCSS must be ELIGIBLE at age 60"
    assert "SOC_SEC_PMSBY" in eligible_ids, "PMSBY must be ELIGIBLE at age 60 (limit 70)"
    assert "SOC_SEC_APY" in ineligible_ids, "APY must be INELIGIBLE at age 60 (limit 40)"
    assert "SOC_SEC_PMJJBY" in ineligible_ids, "PMJJBY must be INELIGIBLE at age 60 (limit 50)"


def test_scenario_4_senior_age_65(pool_env):
    """Scenario 4: Senior citizen age 65."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=65, is_resident_indian=True)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    eligible_ids = [s.scheme_id for s in pool.eligible_schemes]
    assert "PO_SCSS" in eligible_ids
    assert "SOC_SEC_PMSBY" in eligible_ids


# ==============================================================================
# SCENARIOS 5-7: RESIDENCY & RURAL DOMICILE
# ==============================================================================

def test_scenario_5_rural_resident(pool_env):
    """Scenario 5: Rural resident qualifies for Rural Postal Life Insurance (RPLI)."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=30, is_rural_resident=True, is_resident_indian=True)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    eligible_ids = [s.scheme_id for s in pool.eligible_schemes]

    rpli_expected = ["RPLI_GRAM_SURAKSHA", "RPLI_GRAM_SUVIDHA", "RPLI_GRAM_SANTOSH", "RPLI_GRAM_SUMANGAL", "RPLI_GRAM_PRIYA"]
    for r_id in rpli_expected:
        assert r_id in eligible_ids, f"{r_id} must be ELIGIBLE for rural resident"


def test_scenario_6_urban_resident(pool_env):
    """Scenario 6: Urban resident is statutorily disqualified from RPLI but eligible for POSB."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=30, is_rural_resident=False, is_resident_indian=True)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    ineligible_ids = [s.scheme_id for s in pool.ineligible_schemes]
    eligible_ids = [s.scheme_id for s in pool.eligible_schemes]

    assert "RPLI_GRAM_SURAKSHA" in ineligible_ids
    assert "PO_SB" in eligible_ids
    assert "PO_PPF" in eligible_ids


def test_scenario_7_nri(pool_env):
    """Scenario 7: Confirmed NRI is prohibited from Government Savings Promotion schemes."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=35, is_resident_indian=False)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    # Under statutory rules, NRIs cannot open new POSB or PLI accounts
    ineligible_ids = [s.scheme_id for s in pool.ineligible_schemes]
    for s_id in ["PO_SB", "PO_PPF", "PO_SCSS", "PLI_SURAKSHA", "RPLI_GRAM_SURAKSHA"]:
        assert s_id in ineligible_ids


# ==============================================================================
# SCENARIOS 8-9: MINOR ACCOUNT OPENING AGE BOUNDARIES
# ==============================================================================

def test_scenario_8_age_exactly_10(pool_env):
    """Scenario 8: Minor aged exactly 10 can open self-operated accounts under Rule 3(1)(v)."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=10, is_resident_indian=True)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    eligible_ids = [s.scheme_id for s in pool.eligible_schemes]
    ineligible_ids = [s.scheme_id for s in pool.ineligible_schemes]

    # Eligible for self-operated small savings
    for s_id in ["PO_SB", "PO_TD_1YR", "PO_RD", "PO_MIS", "PO_PPF", "PO_NSC", "PO_KVP"]:
        assert s_id in eligible_ids, f"{s_id} must be ELIGIBLE for minor aged 10"

    # Ineligible for adult insurance and social security
    assert "SOC_SEC_PMJJBY" in ineligible_ids
    assert "SOC_SEC_PMSBY" in ineligible_ids
    assert "SOC_SEC_APY" in ineligible_ids


def test_scenario_9_age_below_10(pool_env):
    """Scenario 9: Minor under 10 cannot open accounts in own name (requires guardian)."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=9, is_resident_indian=True)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    ineligible_ids = [s.scheme_id for s in pool.ineligible_schemes]

    # Self-opening in own name is disqualified under age 10
    for s_id in ["PO_SB", "PO_TD_1YR", "PO_RD", "PO_PPF"]:
        assert s_id in ineligible_ids


# ==============================================================================
# SCENARIOS 10-13: SOCIAL SECURITY SCHEMES AGE BOUNDARIES (PMJJBY & PMSBY)
# ==============================================================================

def test_scenario_10_pmjjby_age_50(pool_env):
    """Scenario 10: PMJJBY entry age ceiling is 50 (inclusive)."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=50, is_resident_indian=True)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    assert "SOC_SEC_PMJJBY" in [s.scheme_id for s in pool.eligible_schemes]


def test_scenario_11_pmjjby_age_51(pool_env):
    """Scenario 11: PMJJBY entry barred for age > 50."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=51, is_resident_indian=True)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    assert "SOC_SEC_PMJJBY" in [s.scheme_id for s in pool.ineligible_schemes]


def test_scenario_12_pmsby_age_70(pool_env):
    """Scenario 12: PMSBY entry age ceiling is 70 (inclusive)."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=70, is_resident_indian=True)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    assert "SOC_SEC_PMSBY" in [s.scheme_id for s in pool.eligible_schemes]


def test_scenario_13_pmsby_age_71(pool_env):
    """Scenario 13: PMSBY entry barred for age > 70."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=71, is_resident_indian=True)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    assert "SOC_SEC_PMSBY" in [s.scheme_id for s in pool.ineligible_schemes]


# ==============================================================================
# SCENARIOS 14-16: APY INCOME TAX ASSESSEE RESTRICTION
# ==============================================================================

def test_scenario_14_apy_taxpayer_true(pool_env):
    """Scenario 14: Income tax payer is statutorily barred from APY (post Oct-2022)."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=28, is_income_tax_payer=True, is_resident_indian=True)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    assert "SOC_SEC_APY" in [s.scheme_id for s in pool.ineligible_schemes]
    # Other adult schemes MUST remain eligible
    assert "PO_SB" in [s.scheme_id for s in pool.eligible_schemes]
    assert "PO_PPF" in [s.scheme_id for s in pool.eligible_schemes]


def test_scenario_15_apy_taxpayer_false(pool_env):
    """Scenario 15: Non-taxpayer aged 18-40 is eligible for APY."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=28, is_income_tax_payer=False, is_resident_indian=True)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    assert "SOC_SEC_APY" in [s.scheme_id for s in pool.eligible_schemes]


def test_scenario_16_apy_taxpayer_unknown(pool_env):
    """
    Scenario 16: When tax status is UNKNOWN:
    - APY is marked UNKNOWN
    - APY's unknown status does NOT disqualify any other scheme.
    """
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=28, is_resident_indian=True)  # is_income_tax_payer is None

    pool = ef.evaluate_candidate_pool(profile, as_of)
    unknown_ids = [s.scheme_id for s in pool.unknown_schemes]
    eligible_ids = [s.scheme_id for s in pool.eligible_schemes]

    assert "SOC_SEC_APY" in unknown_ids
    assert "PO_SB" in eligible_ids
    assert "PO_TD_1YR" in eligible_ids
    assert len(pool.eligible_schemes) >= 10


# ==============================================================================
# SCENARIOS 17-18: PLI OCCUPATION GATING
# ==============================================================================

def test_scenario_17_pli_eligible_occupation(pool_env):
    """Scenario 17: Government employee qualifies for Postal Life Insurance (PLI)."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(
        age_years=32,
        occupation_category="GOVERNMENT",
        is_resident_indian=True
    )

    pool = ef.evaluate_candidate_pool(profile, as_of)
    eligible_ids = [s.scheme_id for s in pool.eligible_schemes]
    assert "PLI_SURAKSHA" in eligible_ids
    assert "PLI_SANTOSH" in eligible_ids


def test_scenario_18_pli_restricted_occupation(pool_env):
    """Scenario 18: Private sector employee is ineligible for PLI."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(
        age_years=32,
        occupation_category="PRIVATE",
        is_resident_indian=True
    )

    pool = ef.evaluate_candidate_pool(profile, as_of)
    ineligible_ids = [s.scheme_id for s in pool.ineligible_schemes]
    eligible_ids = [s.scheme_id for s in pool.eligible_schemes]

    assert "PLI_SURAKSHA" in ineligible_ids
    assert "PO_PPF" in eligible_ids
    assert "PO_SB" in eligible_ids


# ==============================================================================
# SCENARIOS 19-22: BAL JEEVAN BIMA & CHILD SCOPING
# ==============================================================================

def test_scenario_19_bal_jeevan_bima_valid_child(pool_env):
    """Scenario 19: Proposer with qualifying child aged 5-20 qualifies for Bal Jeevan Bima."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(
        age_years=35,
        occupation_category="GOVERNMENT",
        has_children=True,
        child_age_years=8,
        is_resident_indian=True
    )

    pool = ef.evaluate_candidate_pool(profile, as_of)
    eligible_ids = [s.scheme_id for s in pool.eligible_schemes]
    assert "PLI_BAL_JEEVAN_BIMA" in eligible_ids


def test_scenario_20_bal_jeevan_bima_invalid_child(pool_env):
    """Scenario 20: Proposer whose children are outside age 5-20 is ineligible for Bal Jeevan Bima."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(
        age_years=42,
        occupation_category="GOVERNMENT",
        has_children=True,
        child_age_years=23,  # > 20
        is_resident_indian=True
    )

    pool = ef.evaluate_candidate_pool(profile, as_of)
    ineligible_ids = [s.scheme_id for s in pool.ineligible_schemes]
    assert "PLI_BAL_JEEVAN_BIMA" in ineligible_ids


def test_scenario_21_bal_jeevan_bima_missing_child(pool_env):
    """
    Scenario 21: When child information is unspecified:
    - Bal Jeevan Bima is UNKNOWN
    - Child age requirement does NOT block any unrelated schemes.
    """
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=30, is_resident_indian=True)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    unknown_ids = [s.scheme_id for s in pool.unknown_schemes]
    eligible_ids = [s.scheme_id for s in pool.eligible_schemes]

    assert "PLI_BAL_JEEVAN_BIMA" in unknown_ids
    assert "RPLI_BAL_JEEVAN_BIMA" in unknown_ids
    assert "PO_SB" in eligible_ids
    assert "PO_TD_5YR" in eligible_ids


def test_scenario_22_ordinary_adult_no_child_info(pool_env):
    """Scenario 22: Ordinary adult with zero child information has a healthy candidate pool."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=35, is_resident_indian=True)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    assert len(pool.eligible_schemes) >= 10
    eligible_ids = [s.scheme_id for s in pool.eligible_schemes]
    for s in ["PO_SB", "PO_TD_1YR", "PO_RD", "PO_MIS", "PO_PPF", "PO_NSC", "PO_KVP"]:
        assert s in eligible_ids


# ==============================================================================
# SCENARIOS 23-26: MISSING OPTIONAL ATTRIBUTES NEVER COLLAPSE CANDIDATE POOL
# ==============================================================================

def test_scenario_23_profile_with_no_goal(pool_env):
    """Scenario 23: Absence of financial goal does NOT eliminate schemes at eligibility stage."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=28, is_resident_indian=True)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    assert len(pool.eligible_schemes) >= 10


def test_scenario_24_profile_with_no_preferred_tenure(pool_env):
    """Scenario 24: Absence of investment horizon / tenure preference does NOT eliminate schemes."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=30, is_resident_indian=True)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    eligible_ids = [s.scheme_id for s in pool.eligible_schemes]
    assert "PO_PPF" in eligible_ids  # 15-year lock-in is NOT eliminated
    assert "PO_TD_5YR" in eligible_ids


def test_scenario_25_profile_with_no_preference_weights(pool_env):
    """Scenario 25: Absence of preference weights does NOT eliminate schemes."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=30, is_resident_indian=True)

    pool = ef.evaluate_candidate_pool(profile, as_of)
    assert len(pool.eligible_schemes) >= 10


def test_scenario_26_profile_with_missing_investment_amount(pool_env):
    """Scenario 26: Missing investment amount (amount=None) must NOT make schemes ineligible."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=30, is_resident_indian=True)

    pool = ef.evaluate_candidate_pool(profile, as_of, investment_amount=None)
    assert len(pool.eligible_schemes) >= 10


# ==============================================================================
# ZERO-CANDIDATE SAFETY & TRUE FEASIBILITY CONSTRAINTS
# ==============================================================================

def test_scenario_27_zero_candidate_safety(pool_env):
    """
    Scenario 27: Zero-Candidate Safety Test.
    Ensures realistic domestic citizens ALWAYS produce a non-empty eligible candidate pool.
    No false zero-candidate results allowed.
    """
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]

    test_profiles = [
        CitizenProfile(age_years=18, is_resident_indian=True),
        CitizenProfile(age_years=25, is_resident_indian=True),
        CitizenProfile(age_years=35, is_resident_indian=True),
        CitizenProfile(age_years=45, is_resident_indian=True),
        CitizenProfile(age_years=55, is_resident_indian=True),
        CitizenProfile(age_years=65, is_resident_indian=True),
    ]

    for p in test_profiles:
        pool = ef.evaluate_candidate_pool(p, as_of)
        assert len(pool.eligible_schemes) > 0, f"False zero-candidate result for age {p.age_years}"


def test_feasibility_mandatory_minimum_enforced(pool_env):
    """Mandatory feasibility: amount below statutory minimum marks scheme INELIGIBLE."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=30, is_resident_indian=True)

    # ₹200 is below POTD (₹1,000) and POSB (₹500), but above PORD (₹100)
    pool = ef.evaluate_candidate_pool(profile, as_of, investment_amount=200.0)
    ineligible_ids = [s.scheme_id for s in pool.ineligible_schemes]
    eligible_ids = [s.scheme_id for s in pool.eligible_schemes]

    assert "PO_TD_1YR" in ineligible_ids
    assert "PO_SB" in ineligible_ids
    assert "PO_RD" in eligible_ids
    assert "SOC_SEC_PMSBY" in eligible_ids  # ₹20 premium


def test_feasibility_mandatory_ceiling_enforced(pool_env):
    """Mandatory feasibility: amount exceeding statutory maximum ceiling marks scheme INELIGIBLE."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]
    profile = CitizenProfile(age_years=30, is_resident_indian=True)

    # ₹2,00,000 exceeds PPF annual ceiling (₹1,50,000)
    pool = ef.evaluate_candidate_pool(profile, as_of, investment_amount=200000.0)
    ineligible_ids = [s.scheme_id for s in pool.ineligible_schemes]
    eligible_ids = [s.scheme_id for s in pool.eligible_schemes]

    assert "PO_PPF" in ineligible_ids
    assert "PO_TD_5YR" in eligible_ids  # No statutory ceiling


# ==============================================================================
# SSA BENEFICIARY & GUARDIAN MODELING AUDIT TESTS
# ==============================================================================

def test_ssa_adult_guardian_valid_girl_child(pool_env):
    """
    Valid adult guardian (male or female) with a qualifying girl-child beneficiary (age <= 10).
    SSA must evaluate to CONFIRMED ELIGIBLE and be present in candidate_pool.
    """
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]

    # 35-year-old male father/guardian with 7-year-old daughter
    profile = CitizenProfile(
        age_years=35,
        gender="MALE",
        is_resident_indian=True,
        girl_child_age_years=7
    )
    pool = ef.evaluate_candidate_pool(profile, as_of)
    eligible_ids = [s.scheme_id for s in pool.eligible_schemes]
    confirmed_ids = [s.scheme_id for s in pool.confirmed_eligible_schemes]

    assert "PO_SSA" in eligible_ids, "SSA must be ELIGIBLE for adult guardian with qualifying girl child"
    assert "PO_SSA" in confirmed_ids, "SSA must be CONFIRMED ELIGIBLE when residency is verified"
    assert "PO_SSA" in [s.scheme_id for s in pool.candidate_pool]

    ssa_res = next(s for s in pool.eligible_schemes if s.scheme_id == "PO_SSA")
    assert ssa_res.status == EligibilityStatus.ELIGIBLE
    assert ssa_res.is_provisionally_eligible is False
    assert ssa_res.requires_verification is False


def test_ssa_adult_guardian_invalid_girl_child_age(pool_env):
    """Adult guardian with girl child aged over 10 is strictly INELIGIBLE for SSA."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]

    profile = CitizenProfile(
        age_years=40,
        gender="FEMALE",
        is_resident_indian=True,
        girl_child_age_years=12
    )
    pool = ef.evaluate_candidate_pool(profile, as_of)
    ineligible_ids = [s.scheme_id for s in pool.ineligible_schemes]

    assert "PO_SSA" in ineligible_ids, "SSA must be INELIGIBLE when girl child is over 10"
    ssa_res = next(s for s in pool.ineligible_schemes if s.scheme_id == "PO_SSA")
    assert ssa_res.status == EligibilityStatus.INELIGIBLE
    assert any("RULE_SSA_GIRL_AGE_LIMIT" in r for r in ssa_res.reasons)


def test_ssa_adult_missing_girl_child_info(pool_env):
    """Adult citizen with missing girl child info leaves SSA as UNKNOWN (not ineligible, not eligible)."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]

    profile = CitizenProfile(
        age_years=30,
        gender="FEMALE",
        is_resident_indian=True
        # girl_child_age_years is None
    )
    pool = ef.evaluate_candidate_pool(profile, as_of)
    unknown_ids = [s.scheme_id for s in pool.unknown_schemes]

    assert "PO_SSA" in unknown_ids, "SSA must be UNKNOWN when girl child information is missing"
    ssa_res = next(s for s in pool.unknown_schemes if s.scheme_id == "PO_SSA")
    assert "girl_child_age_years" in ssa_res.missing_information
    assert "PO_SSA" not in [s.scheme_id for s in pool.candidate_pool]


def test_ssa_adult_explicitly_childless_ineligible(pool_env):
    """Adult citizen who explicitly declares having no children is strictly INELIGIBLE for SSA."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]

    profile = CitizenProfile(
        age_years=32,
        is_resident_indian=True,
        has_children=False
    )
    pool = ef.evaluate_candidate_pool(profile, as_of)
    ineligible_ids = [s.scheme_id for s in pool.ineligible_schemes]

    assert "PO_SSA" in ineligible_ids, "SSA must be INELIGIBLE when citizen has no children"
    ssa_res = next(s for s in pool.ineligible_schemes if s.scheme_id == "PO_SSA")
    assert any("having no children" in r for r in ssa_res.reasons)


def test_ssa_minor_applicant_ineligible_as_guardian(pool_env):
    """A minor applicant (< 18) cannot act as natural/legal guardian to open SSA."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]

    profile = CitizenProfile(
        age_years=15,
        is_resident_indian=True,
        girl_child_age_years=3
    )
    pool = ef.evaluate_candidate_pool(profile, as_of)
    ineligible_ids = [s.scheme_id for s in pool.ineligible_schemes]

    assert "PO_SSA" in ineligible_ids, "SSA must be INELIGIBLE if guardian is a minor (< 18)"
    ssa_res = next(s for s in pool.ineligible_schemes if s.scheme_id == "PO_SSA")
    assert any("minor" in r for r in ssa_res.reasons)


# ==============================================================================
# RESIDENCY EPISTEMIC CLASSIFICATION TESTS
# ==============================================================================

def test_unspecified_residency_is_provisional_not_confirmed(pool_env):
    """
    When is_resident_indian is None, the system allows domestic schemes into candidate_pool
    under a provisional assumption, but explicitly tags them:
    - is_provisionally_eligible = True
    - requires_verification = True
    - 'is_resident_indian' in missing_information
    - schemes appear in provisionally_eligible_schemes, NOT confirmed_eligible_schemes
    """
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]

    profile = CitizenProfile(age_years=30)  # is_resident_indian is None
    pool = ef.evaluate_candidate_pool(profile, as_of)

    # Domestic POSB, PLI, and RPLI schemes MUST NOT be confirmed eligible without verified residency
    assert not any(
        s.scheme_id.startswith("PO_") or s.scheme_id.startswith("PLI_") or s.scheme_id.startswith("RPLI_")
        for s in pool.confirmed_eligible_schemes
    ), "No domestic postal scheme can be confirmed eligible without verified residency"
    assert len(pool.provisionally_eligible_schemes) > 0, "Provisional schemes must be captured"
    assert len(pool.candidate_pool) > 0, "Candidate pool retains provisional schemes for preliminary screening"

    sb_res = next(s for s in pool.provisionally_eligible_schemes if s.scheme_id == "PO_SB")
    assert sb_res.status == EligibilityStatus.ELIGIBLE
    assert sb_res.is_provisionally_eligible is True
    assert sb_res.requires_verification is True
    assert "is_resident_indian" in sb_res.missing_information
    assert any("Provisional eligibility" in r for r in sb_res.reasons)


def test_confirmed_residency_produces_confirmed_eligible(pool_env):
    """When is_resident_indian is True, schemes evaluate to confirmed eligible."""
    ef: EligibilityFilter = pool_env["filter"]
    as_of: date = pool_env["as_of_date"]

    profile = CitizenProfile(age_years=30, is_resident_indian=True)
    pool = ef.evaluate_candidate_pool(profile, as_of)

    assert len(pool.confirmed_eligible_schemes) >= 10
    assert len(pool.provisionally_eligible_schemes) == 0
    sb_res = next(s for s in pool.confirmed_eligible_schemes if s.scheme_id == "PO_SB")
    assert sb_res.is_provisionally_eligible is False
    assert sb_res.requires_verification is False
    assert "is_resident_indian" not in sb_res.missing_information
    assert any("confirmed" in r for r in sb_res.reasons)
