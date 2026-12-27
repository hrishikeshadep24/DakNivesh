"""
Dak Nivesh: Complete 27-Scheme Authoritative Ground-Truth Test Suite.
Verifies all 14 mandatory test requirements for Phase 1 Step 3C.
"""
import pytest
from datetime import date
from pathlib import Path
import json

from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.knowledge.policy_state import PolicyQueryState, RuleResultStatus
from src.dak_nivesh.knowledge.rule_evaluator import DeterministicRuleEvaluator
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from schemas.pydantic.common import VerificationStatus, SourceTier
from schemas.pydantic.staging_models import StagedPolicyProposal


@pytest.fixture(scope="module")
def all_27_env():
    """
    Initializes the complete 27-scheme verified knowledge environment.
    """
    raw_dir = Path("data/raw_sources")
    config_yaml = Path("config/sources_registry.yaml")
    repo = PolicyRepository()

    summary = build_all_27_schemes_pipeline(
        raw_sources_dir=raw_dir,
        config_sources_yaml=config_yaml,
        policy_repository=repo
    )
    engine = TemporalPolicyEngine(repository=repo)

    with open("data/seed_placeholders/schemes_master.json", "r", encoding="utf-8") as f:
        schemes = json.load(f)

    return {
        "summary": summary,
        "repo": repo,
        "engine": engine,
        "staging_manager": summary["staging_manager"],
        "admin_service": summary["admin_service"],
        "doc_manager": summary["doc_manager"],
        "schemes": schemes
    }


# =====================================================================
# TEST 1, 2, 3: Canonical 27 Scheme Registry Integrity
# =====================================================================
def test_all_27_schemes_discovered_and_unique(all_27_env):
    schemes = all_27_env["schemes"]
    assert len(schemes) == 27, f"Expected exactly 27 canonical schemes, found {len(schemes)}"
    
    scheme_ids = [s["scheme_id"] for s in schemes]
    assert len(scheme_ids) == len(set(scheme_ids)), "Canonical scheme IDs must be strictly unique"
    
    expected_ids = {
        # Small Savings (12)
        "PO_SB", "PO_TD_1YR", "PO_TD_2YR", "PO_TD_3YR", "PO_TD_5YR",
        "PO_RD", "PO_MIS", "PO_SCSS", "PO_PPF", "PO_SSA", "PO_NSC", "PO_KVP",
        # PLI (6)
        "PLI_SURAKSHA", "PLI_SUVIDHA", "PLI_SANTOSH", "PLI_SUMANGAL", "PLI_YUGAL_SURAKSHA", "PLI_BAL_JEEVAN_BIMA",
        # RPLI (6)
        "RPLI_GRAM_SURAKSHA", "RPLI_GRAM_SUVIDHA", "RPLI_GRAM_SANTOSH", "RPLI_GRAM_SUMANGAL", "RPLI_GRAM_PRIYA", "RPLI_BAL_JEEVAN_BIMA",
        # Social Security (3)
        "SOC_SEC_PMJJBY", "SOC_SEC_PMSBY", "SOC_SEC_APY"
    }
    assert set(scheme_ids) == expected_ids, f"Mismatch in canonical IDs: {set(scheme_ids) ^ expected_ids}"


# =====================================================================
# TEST 4, 5, 6: Provenance and SHA-256 Checksums for Every Verified Fact
# =====================================================================
def test_every_verified_fact_has_provenance_and_valid_sha256(all_27_env):
    repo: PolicyRepository = all_27_env["repo"]

    total_verified = 0
    for (scheme_id, param_key), p_list in repo._parameters.items():
        for p in p_list:
            if p.verification_status == VerificationStatus.VERIFIED:
                total_verified += 1
                assert p.source_document_id is not None and len(p.source_document_id) > 0
                assert p.citation_ref is not None and len(p.citation_ref) > 0
                doc = repo.get_source_document(p.source_document_id)
                assert doc is not None, f"Doc {p.source_document_id} missing in repo for {scheme_id}:{param_key}"
                assert doc.sha256_checksum is not None and len(doc.sha256_checksum) == 64

    for (scheme_id, rule_code), r_list in repo._rules_by_code.items():
        for r in r_list:
            if r.verification_status == VerificationStatus.VERIFIED:
                total_verified += 1
                assert r.source_document_id is not None
                assert r.citation_ref is not None
                doc = repo.get_source_document(r.source_document_id)
                assert doc is not None
                assert doc.sha256_checksum is not None and len(doc.sha256_checksum) == 64

    assert total_verified >= 130, f"Expected >= 130 verified facts, found {total_verified}"


# =====================================================================
# TEST 7: Tier 5 Source Cannot Independently Become Verified
# =====================================================================
def test_tier_5_source_rejection(all_27_env):
    staging_mgr = all_27_env["staging_manager"]
    admin_service = all_27_env["admin_service"]
    doc_mgr = all_27_env["doc_manager"]

    doc, _ = doc_mgr.ingest_bytes(
        content=b"UNOFFICIAL BLOG RECOMMENDATION",
        filename="test_tier5_blog.html",
        source_id="SRC_THIRD_PARTY_MONITORING",
        document_title="Tier 5 Unofficial Blog",
        document_type="WEBPAGE_SNAPSHOT",
        source_url="https://informalblog.com/test"
    )

    prop = staging_mgr.submit_proposal(StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="speculative_limit",
        scheme_id="PO_PPF",
        proposed_effective_from=date(2025, 1, 1),
        proposed_value_numeric=300000.0,
        source_document_id=doc.document_id,
        citation_ref="Paragraph 1",
        extraction_confidence=0.4,
        raw_extracted_text="...limit could be raised to 3 lakhs..."
    ))

    with pytest.raises(ValueError) as exc_info:
        admin_service.review_proposal(
            proposal_id=prop.proposal_id,
            action="APPROVE",
            reviewer_id="reviewer:test",
            reviewer_comments="Must fail"
        )
    assert "Tier 5" in str(exc_info.value)


# =====================================================================
# TEST 8: Unverified Facts Never Enter Operational Policy Storage
# =====================================================================
def test_unverified_facts_never_enter_operational_storage(all_27_env):
    engine: TemporalPolicyEngine = all_27_env["engine"]

    # Future Q1 2027 interest rate was staged as SOURCE_ACCESS_PENDING
    res = engine.get_parameter("PO_SSA", "interest_rate_nominal", date(2027, 5, 1))
    assert res.value != 8.5, "Speculative / unverified rate must not enter operational policy knowledge"


# =====================================================================
# TEST 9: Temporal Intervals Follow [effective_from, effective_to)
# =====================================================================
def test_temporal_intervals_valid_and_non_overlapping(all_27_env):
    repo: PolicyRepository = all_27_env["repo"]

    # Check Time Deposits
    for td in ["PO_TD_1YR", "PO_TD_2YR", "PO_TD_3YR", "PO_TD_5YR"]:
        records = repo.get_parameter_records(td, "interest_rate_nominal")
        assert len(records) == 2, f"{td} must have exactly 2 temporal versions"
        v1 = next(r for r in records if r.effective_from == date(2023, 10, 1))
        v2 = next(r for r in records if r.effective_from == date(2024, 1, 1))
        assert v1.effective_to == date(2024, 1, 1)
        assert v2.effective_to is None
        assert v1.effective_to == v2.effective_from

    # Check PMJJBY premium: [2015-06-01, 2022-06-01) at 330, [2022-06-01, NULL) at 436
    pmjjby_records = repo.get_parameter_records("SOC_SEC_PMJJBY", "annual_premium_amount")
    assert len(pmjjby_records) == 2
    p1 = next(r for r in pmjjby_records if r.effective_from == date(2015, 6, 1))
    p2 = next(r for r in pmjjby_records if r.effective_from == date(2022, 6, 1))
    assert p1.value_numeric == 330.0 and p1.effective_to == date(2022, 6, 1)
    assert p2.value_numeric == 436.0 and p2.effective_to is None
    assert p1.effective_to == p2.effective_from

    # Check PMSBY premium: [2015-06-01, 2022-06-01) at 12, [2022-06-01, NULL) at 20
    pmsby_records = repo.get_parameter_records("SOC_SEC_PMSBY", "annual_premium_amount")
    assert len(pmsby_records) == 2
    s1 = next(r for r in pmsby_records if r.effective_from == date(2015, 6, 1))
    s2 = next(r for r in pmsby_records if r.effective_from == date(2022, 6, 1))
    assert s1.value_numeric == 12.0 and s1.effective_to == date(2022, 6, 1)
    assert s2.value_numeric == 20.0 and s2.effective_to is None
    assert s1.effective_to == s2.effective_from


# =====================================================================
# TEST 10: Point-in-Time Queries Across Scheme Families
# =====================================================================
def test_point_in_time_queries(all_27_env):
    engine: TemporalPolicyEngine = all_27_env["engine"]

    # Historical PMJJBY query in 2020: ₹330
    res_2020 = engine.get_parameter("SOC_SEC_PMJJBY", "annual_premium_amount", date(2020, 1, 1))
    assert res_2020.state == PolicyQueryState.FOUND
    assert res_2020.value == 330.0

    # Current PMJJBY query in 2024: ₹436
    res_2024 = engine.get_parameter("SOC_SEC_PMJJBY", "annual_premium_amount", date(2024, 1, 1))
    assert res_2024.state == PolicyQueryState.FOUND
    assert res_2024.value == 436.0


# =====================================================================
# TEST 11: PLI and RPLI Represented with Insurance Specific Attributes
# =====================================================================
def test_pli_and_rpli_insurance_attributes(all_27_env):
    repo: PolicyRepository = all_27_env["repo"]

    # Check Suraksha (PLI)
    sa_records = repo.get_parameter_records("PLI_SURAKSHA", "max_sum_assured")
    assert len(sa_records) == 1
    assert sa_records[0].value_numeric == 5000000.0

    # Check Gram Suraksha (RPLI)
    r_sa_records = repo.get_parameter_records("RPLI_GRAM_SURAKSHA", "max_sum_assured")
    assert len(r_sa_records) == 1
    assert r_sa_records[0].value_numeric == 1000000.0


# =====================================================================
# TEST 12: Declarative Eligibility Rules Evaluation Across Families
# =====================================================================
def test_declarative_rules_evaluation(all_27_env):
    engine: TemporalPolicyEngine = all_27_env["engine"]

    # APY rule: Age 18-40 AND is_income_tax_payer == False
    apy_rule_query = engine.get_rule("SOC_SEC_APY", "RULE_APY_ELIGIBILITY", date(2024, 1, 1))
    assert apy_rule_query.state == PolicyQueryState.FOUND
    apy_rule = apy_rule_query.rule

    # Eligible: 28 years old non-taxpayer
    res_apy_ok = DeterministicRuleEvaluator.evaluate_rule(
        apy_rule, {"age_years": 28, "is_income_tax_payer": False}, date(2024, 1, 1)
    )
    assert res_apy_ok.result == RuleResultStatus.TRUE

    # Ineligible: 28 years old taxpayer
    res_apy_tax = DeterministicRuleEvaluator.evaluate_rule(
        apy_rule, {"age_years": 28, "is_income_tax_payer": True}, date(2024, 1, 1)
    )
    assert res_apy_tax.result == RuleResultStatus.FALSE

    # Ineligible: 45 years old
    res_apy_old = DeterministicRuleEvaluator.evaluate_rule(
        apy_rule, {"age_years": 45, "is_income_tax_payer": False}, date(2024, 1, 1)
    )
    assert res_apy_old.result == RuleResultStatus.FALSE

    # RPLI rule: is_rural_resident == True AND age between 19 and 55
    rpli_rule_query = engine.get_rule("RPLI_GRAM_SURAKSHA", "RULE_RPLI_GRAM_SURAKSHA_ELIGIBILITY", date(2024, 1, 1))
    assert rpli_rule_query.state == PolicyQueryState.FOUND
    rpli_rule = rpli_rule_query.rule

    # Rural resident aged 30 -> TRUE
    res_rpli_ok = DeterministicRuleEvaluator.evaluate_rule(
        rpli_rule, {"is_rural_resident": True, "age_years": 30}, date(2024, 1, 1)
    )
    assert res_rpli_ok.result == RuleResultStatus.TRUE

    # Urban resident aged 30 -> FALSE
    res_rpli_urban = DeterministicRuleEvaluator.evaluate_rule(
        rpli_rule, {"is_rural_resident": False, "age_years": 30}, date(2024, 1, 1)
    )
    assert res_rpli_urban.result == RuleResultStatus.FALSE


# =====================================================================
# TEST 13: Baseline SSA and SCSS Facts Remain Intact
# =====================================================================
def test_ssa_and_scss_baseline_preserved(all_27_env):
    repo: PolicyRepository = all_27_env["repo"]

    # SSA nominal interest has 2 versions: 8.0% and 8.2%
    ssa_rate = repo.get_parameter_records("PO_SSA", "interest_rate_nominal")
    assert len(ssa_rate) == 2
    assert any(r.value_numeric == 8.0 for r in ssa_rate)
    assert any(r.value_numeric == 8.2 for r in ssa_rate)

    # SCSS max limit has 2 versions: ₹15L and ₹30L
    scss_limit = repo.get_parameter_records("PO_SCSS", "max_deposit_limit")
    assert len(scss_limit) == 2
    assert any(r.value_numeric == 1500000.0 for r in scss_limit)
    assert any(r.value_numeric == 3000000.0 for r in scss_limit)
