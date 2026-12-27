"""
Dak Nivesh: Real Ground-Truth Baseline Tests for SSA and SCSS.
Verifies all 13 data quality checks using genuine statutory government documents.
"""
import pytest
from datetime import date
from pathlib import Path
import json

from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.knowledge.policy_state import PolicyQueryState, RuleResultStatus
from src.dak_nivesh.knowledge.rule_evaluator import DeterministicRuleEvaluator
from src.dak_nivesh.ingestion.curate_ground_truth import build_real_ground_truth_pipeline
from schemas.pydantic.common import VerificationStatus, SourceTier
from schemas.pydantic.staging_models import StagedPolicyProposal, ProposalReviewStatus


@pytest.fixture(scope="module")
def ground_truth_env(tmp_path_factory):
    """
    Initializes the real statutory ground truth environment using actual documents in data/raw_sources/.
    """
    raw_dir = Path("data/raw_sources")
    config_yaml = Path("config/sources_registry.yaml")
    repo = PolicyRepository()

    summary = build_real_ground_truth_pipeline(
        raw_sources_dir=raw_dir,
        config_sources_yaml=config_yaml,
        policy_repository=repo
    )
    engine = TemporalPolicyEngine(repository=repo)

    return {
        "summary": summary,
        "repo": repo,
        "engine": engine,
        "staging_manager": summary["staging_manager"],
        "admin_service": summary["admin_service"],
        "doc_manager": summary["doc_manager"],
    }


# =====================================================================
# TEST 1 & 2: Canonical scheme registry checks (SSA and SCSS)
# =====================================================================
def test_ssa_and_scss_exist_in_canonical_registry():
    schemes_master_path = Path("data/seed_placeholders/schemes_master.json")
    with open(schemes_master_path, "r", encoding="utf-8") as f:
        schemes = json.load(f)

    scheme_ids = [s["scheme_id"] for s in schemes]
    assert "PO_SSA" in scheme_ids, "Sukanya Samriddhi Account (PO_SSA) must exist in canonical registry"
    assert "PO_SCSS" in scheme_ids, "Senior Citizens Savings Scheme (PO_SCSS) must exist in canonical registry"


# =====================================================================
# TEST 3, 4, 5: Every VERIFIED fact has provenance, source doc, citation
# =====================================================================
def test_all_verified_facts_have_complete_provenance(ground_truth_env):
    repo: PolicyRepository = ground_truth_env["repo"]

    # Check SSA parameters
    ssa_params = repo.get_parameter_records("PO_SSA", "interest_rate_nominal")
    assert len(ssa_params) >= 2
    for p in ssa_params:
        assert p.verification_status == VerificationStatus.VERIFIED
        assert p.source_document_id is not None and len(p.source_document_id) > 0
        assert p.citation_ref is not None and len(p.citation_ref) > 0
        doc = repo.get_source_document(p.source_document_id)
        assert doc is not None, f"Source document {p.source_document_id} must exist in repository"
        assert doc.source_id is not None

    # Check SCSS parameters
    scss_params = repo.get_parameter_records("PO_SCSS", "max_deposit_limit")
    assert len(scss_params) >= 2
    for p in scss_params:
        assert p.verification_status == VerificationStatus.VERIFIED
        assert p.source_document_id is not None
        assert p.citation_ref is not None
        doc = repo.get_source_document(p.source_document_id)
        assert doc is not None


# =====================================================================
# TEST 6: Every source document has a valid SHA-256 checksum
# =====================================================================
def test_every_source_document_has_sha256(ground_truth_env):
    doc_mgr = ground_truth_env["doc_manager"]
    documents = doc_mgr.list_documents()

    assert len(documents) >= 5, "At least 5 official statutory documents must be ingested"
    for doc in documents:
        assert doc.sha256_checksum is not None
        assert len(doc.sha256_checksum) == 64, f"SHA-256 for {doc.document_id} must be 64 characters"
        assert all(c in "0123456789abcdef" for c in doc.sha256_checksum.lower())


# =====================================================================
# TEST 7: No Tier 5 source can become VERIFIED
# =====================================================================
def test_tier_5_source_cannot_become_verified(ground_truth_env):
    staging_mgr = ground_truth_env["staging_manager"]
    admin_service = ground_truth_env["admin_service"]
    doc_mgr = ground_truth_env["doc_manager"]

    # Register a third-party document
    doc, _ = doc_mgr.ingest_bytes(
        content=b"UNOFFICIAL BLOG SPECULATION ON SSY",
        filename="blog_speculation.html",
        source_id="SRC_THIRD_PARTY_MONITORING",
        document_title="Speculative Blog Post",
        document_type="WEBPAGE_SNAPSHOT",
        source_url="https://cleartax.in/speculation"
    )

    prop = staging_mgr.submit_proposal(StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="speculative_rate",
        scheme_id="PO_SSA",
        proposed_effective_from=date(2025, 1, 1),
        proposed_value_numeric=9.5,
        source_document_id=doc.document_id,
        citation_ref="Blog paragraph 2",
        extraction_confidence=0.5,
        raw_extracted_text="...we predict rate could be 9.5%..."
    ))

    with pytest.raises(ValueError) as exc_info:
        admin_service.review_proposal(
            proposal_id=prop.proposal_id,
            action="APPROVE",
            reviewer_id="reviewer:test",
            reviewer_comments="Must be blocked"
        )
    assert "Tier 5" in str(exc_info.value)


# =====================================================================
# TEST 8 & 9: Historical records not overwritten & temporal intervals valid
# =====================================================================
def test_historical_records_not_overwritten_and_intervals_correct(ground_truth_env):
    repo: PolicyRepository = ground_truth_env["repo"]

    # SCSS max_deposit_limit has 2 historical versions:
    # 1. 2019-12-12 to 2023-04-01: ₹15,00,000
    # 2. 2023-04-01 to None: ₹30,00,000
    records = repo.get_parameter_records("PO_SCSS", "max_deposit_limit")
    assert len(records) == 2

    v1 = next(r for r in records if r.effective_from == date(2019, 12, 12))
    v2 = next(r for r in records if r.effective_from == date(2023, 4, 1))

    assert v1.value_numeric == 1500000.0
    assert v1.effective_to == date(2023, 4, 1)

    assert v2.value_numeric == 3000000.0
    assert v2.effective_to is None

    # Intervals must touch exactly without overlap: [2019-12-12, 2023-04-01) and [2023-04-01, inf)
    assert v1.effective_to == v2.effective_from


# =====================================================================
# TEST 10: Current point-in-time query returns correct verified record
# =====================================================================
def test_current_point_in_time_query(ground_truth_env):
    engine: TemporalPolicyEngine = ground_truth_env["engine"]

    # In 2024 (e.g. May 2024), SSA interest rate is 8.2%
    res_ssa_rate = engine.get_parameter("PO_SSA", "interest_rate_nominal", date(2024, 5, 1))
    assert res_ssa_rate.state == PolicyQueryState.FOUND
    assert res_ssa_rate.value == 8.2
    assert res_ssa_rate.is_usable_for_recommendation is True

    # In 2024, SCSS max deposit is ₹30,00,000
    res_scss_limit = engine.get_parameter("PO_SCSS", "max_deposit_limit", date(2024, 5, 1))
    assert res_scss_limit.state == PolicyQueryState.FOUND
    assert res_scss_limit.value == 3000000.0
    assert res_scss_limit.is_usable_for_recommendation is True


# =====================================================================
# TEST 11: Historical point-in-time query returns historical record
# =====================================================================
def test_historical_point_in_time_query(ground_truth_env):
    engine: TemporalPolicyEngine = ground_truth_env["engine"]

    # In November 2023, SSA interest rate was 8.0%
    res_ssa_hist = engine.get_parameter("PO_SSA", "interest_rate_nominal", date(2023, 11, 15))
    assert res_ssa_hist.state == PolicyQueryState.FOUND
    assert res_ssa_hist.value == 8.0
    assert res_ssa_hist.effective_from == date(2023, 10, 1)
    assert res_ssa_hist.effective_to == date(2024, 1, 1)

    # In 2021, SCSS deposit limit was ₹15,00,000
    res_scss_hist = engine.get_parameter("PO_SCSS", "max_deposit_limit", date(2021, 6, 1))
    assert res_scss_hist.state == PolicyQueryState.FOUND
    assert res_scss_hist.value == 1500000.0
    assert res_scss_hist.effective_from == date(2019, 12, 12)
    assert res_scss_hist.effective_to == date(2023, 4, 1)


# =====================================================================
# TEST 12: Missing or unverified facts produce UNKNOWN
# =====================================================================
def test_missing_or_unverified_facts_produce_unknown(ground_truth_env):
    engine: TemporalPolicyEngine = ground_truth_env["engine"]

    # Querying a non-existent parameter
    res_unknown = engine.get_parameter("PO_SSA", "non_existent_statutory_param", date(2024, 5, 1))
    assert res_unknown.state == PolicyQueryState.UNKNOWN
    assert res_unknown.is_usable_for_recommendation is False

    # Querying a date before the scheme existed (e.g., 2010)
    res_early = engine.get_parameter("PO_SSA", "min_deposit_annual", date(2010, 1, 1))
    assert res_early.state == PolicyQueryState.UNKNOWN
    assert "not yet in effect" in res_early.explanation


# =====================================================================
# TEST 13: Real Declarative Eligibility Rules Evaluation
# =====================================================================
def test_real_eligibility_rules_evaluation(ground_truth_env):
    engine: TemporalPolicyEngine = ground_truth_env["engine"]

    # Query SSA age rule
    rule_query = engine.get_rule("PO_SSA", "RULE_SSA_GIRL_AGE_LIMIT", date(2024, 5, 1))
    assert rule_query.state == PolicyQueryState.FOUND
    rule_record = rule_query.rule

    # Case A: Girl child age 7 (<= 10) -> TRUE
    res_eligible = DeterministicRuleEvaluator.evaluate_rule(
        rule_record, {"girl_child_age_years": 7}, date(2024, 5, 1)
    )
    assert res_eligible.result == RuleResultStatus.TRUE

    # Case B: Girl child age 12 (> 10) -> FALSE
    res_ineligible = DeterministicRuleEvaluator.evaluate_rule(
        rule_record, {"girl_child_age_years": 12}, date(2024, 5, 1)
    )
    assert res_ineligible.result == RuleResultStatus.FALSE

    # Case C: Girl child age unknown -> UNKNOWN
    res_unknown = DeterministicRuleEvaluator.evaluate_rule(
        rule_record, {}, date(2024, 5, 1)
    )
    assert res_unknown.result == RuleResultStatus.UNKNOWN
    assert "girl_child_age_years" in res_unknown.missing_attributes

    # Query SCSS age rule
    scss_rule_query = engine.get_rule("PO_SCSS", "RULE_SCSS_AGE_ELIGIBILITY", date(2024, 5, 1))
    assert scss_rule_query.state == PolicyQueryState.FOUND
    scss_rule = scss_rule_query.rule

    # Senior aged 62 -> TRUE
    res_senior = DeterministicRuleEvaluator.evaluate_rule(
        scss_rule, {"age_years": 62}, date(2024, 5, 1)
    )
    assert res_senior.result == RuleResultStatus.TRUE

    # Retired VRS aged 56 -> TRUE
    res_vrs = DeterministicRuleEvaluator.evaluate_rule(
        scss_rule, {"age_years": 56, "is_retired_vrs_superannuation_55_plus": True}, date(2024, 5, 1)
    )
    assert res_vrs.result == RuleResultStatus.TRUE

    # Non-retired 45 year old -> FALSE
    res_young = DeterministicRuleEvaluator.evaluate_rule(
        scss_rule, {
            "age_years": 45,
            "is_retired_vrs_superannuation_55_plus": False,
            "is_retired_defense_50_plus": False
        }, date(2024, 5, 1)
    )
    assert res_young.result == RuleResultStatus.FALSE
