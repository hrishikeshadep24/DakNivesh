"""
Dak Nivesh: Authoritative Source Ingestion Test Suite.
Tests all 12 mandatory requirements for hashing, duplicate prevention,
staging quarantine, provenance verification, and conflict safety.
"""
import pytest
from datetime import date
from pathlib import Path
from schemas.pydantic.common import SourceTier, VerificationStatus
from schemas.pydantic.staging_models import StagedPolicyProposal, ProposalReviewStatus
from schemas.pydantic.temporal_models import TemporalParameterRecord
from src.dak_nivesh.ingestion.hasher import DocumentHasher
from src.dak_nivesh.ingestion.sources_catalog import SourcesCatalog
from src.dak_nivesh.ingestion.document_manager import DocumentManager
from src.dak_nivesh.ingestion.staging_manager import StagingManager
from src.dak_nivesh.ingestion.admin_verification import AdminVerificationService
from src.dak_nivesh.ingestion.status_tracker import IngestionStatusTracker
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.exceptions import PolicyConflictError

from tests.fixtures.synthetic_policy_fixtures import (
    SYNTHETIC_SOURCE_STATUTORY,
    SYNTHETIC_SOURCE_PORTAL,
    SYNTHETIC_SOURCE_THIRD_PARTY,
)


@pytest.fixture
def catalog():
    cat = SourcesCatalog()
    cat.register_source(SYNTHETIC_SOURCE_STATUTORY)
    cat.register_source(SYNTHETIC_SOURCE_PORTAL)
    cat.register_source(SYNTHETIC_SOURCE_THIRD_PARTY)
    return cat


@pytest.fixture
def doc_manager(tmp_path, catalog):
    storage_dir = tmp_path / "raw_sources"
    return DocumentManager(storage_base_dir=storage_dir, sources_catalog=catalog)


@pytest.fixture
def staging_mgr(doc_manager):
    return StagingManager(document_manager=doc_manager)


@pytest.fixture
def policy_repo(catalog):
    repo = PolicyRepository()
    repo.add_source(SYNTHETIC_SOURCE_STATUTORY)
    repo.add_source(SYNTHETIC_SOURCE_PORTAL)
    repo.add_source(SYNTHETIC_SOURCE_THIRD_PARTY)
    return repo


@pytest.fixture
def admin_service(staging_mgr, doc_manager, catalog, policy_repo):
    return AdminVerificationService(
        staging_manager=staging_mgr,
        document_manager=doc_manager,
        sources_catalog=catalog,
        policy_repository=policy_repo
    )


# =====================================================================
# TEST 1 & 2: Deterministic SHA-256 generation on identical content
# =====================================================================
def test_sha256_generation_is_deterministic():
    content = b"SYNTHETIC GAZETTE NOTIFICATION BODY TEXT VERSION 1"
    hash1 = DocumentHasher.hash_bytes(content)
    hash2 = DocumentHasher.hash_bytes(content)

    assert isinstance(hash1, str)
    assert len(hash1) == 64
    assert hash1 == hash2


# =====================================================================
# TEST 3: Changed document produces different checksum
# =====================================================================
def test_changed_document_produces_different_checksum():
    content_v1 = b"SYNTHETIC NOTIFICATION RATE = 5.0%"
    content_v2 = b"SYNTHETIC NOTIFICATION RATE = 5.5%"

    hash_v1 = DocumentHasher.hash_bytes(content_v1)
    hash_v2 = DocumentHasher.hash_bytes(content_v2)

    assert hash_v1 != hash_v2


# =====================================================================
# TEST 4: Duplicate ingestion is detected
# =====================================================================
def test_duplicate_ingestion_is_detected(doc_manager):
    raw_content = b"OFFICIAL CIRCULAR CONTENT FOR DUPLICATE TEST"

    # First ingestion
    doc1, is_new1 = doc_manager.ingest_bytes(
        content=raw_content,
        filename="circular_01.pdf",
        source_id="SRC_SYNTHETIC_GAZETTE",
        document_title="Circular 01",
        document_type="GAZETTE_NOTIFICATION",
        source_url="https://example.gov.in/c1.pdf",
        publication_date=date(2025, 1, 1),
    )
    assert is_new1 is True

    # Second ingestion of identical content
    doc2, is_new2 = doc_manager.ingest_bytes(
        content=raw_content,
        filename="circular_01_copy.pdf",
        source_id="SRC_SYNTHETIC_GAZETTE",
        document_title="Circular 01 Duplicate",
        document_type="GAZETTE_NOTIFICATION",
        source_url="https://example.gov.in/c1.pdf",
        publication_date=date(2025, 1, 1),
    )
    assert is_new2 is False
    assert doc1.document_id == doc2.document_id
    assert doc1.sha256_checksum == doc2.sha256_checksum
    assert doc_manager.get_duplicate_count(doc1.sha256_checksum) == 2


# =====================================================================
# TEST 5: Missing source provenance is rejected
# =====================================================================
def test_missing_source_provenance_is_rejected(staging_mgr):
    invalid_proposal = StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="synthetic_rate",
        scheme_id="SYNTH_SCHEME_A",
        proposed_effective_from=date(2025, 1, 1),
        proposed_value_numeric=5.0,
        source_document_id="NON_EXISTENT_DOCUMENT_ID",  # Invalid doc ID
        citation_ref="Section 2, Page 1",
        extraction_confidence=0.95,
        raw_extracted_text="...rate shall be 5.0%..."
    )
    with pytest.raises(ValueError) as exc_info:
        staging_mgr.submit_proposal(invalid_proposal)

    assert "does not exist in document repository" in str(exc_info.value)


# =====================================================================
# TEST 6: Tier-5 source cannot independently become VERIFIED
# =====================================================================
def test_tier_5_source_cannot_independently_become_verified(doc_manager, staging_mgr, admin_service):
    # Ingest document from Tier 5 source
    doc, _ = doc_manager.ingest_bytes(
        content=b"UNOFFICIAL THIRD PARTY BLOG ESTIMATE",
        filename="blog_post.html",
        source_id="SRC_SYNTHETIC_BLOG",  # Tier 5 Source
        document_title="Blog Post",
        document_type="WEBPAGE_SNAPSHOT",
        source_url="https://blog.example.com",
    )

    proposal = StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="synthetic_rate",
        scheme_id="SYNTH_SCHEME_A",
        proposed_effective_from=date(2025, 1, 1),
        proposed_value_numeric=8.8,
        source_document_id=doc.document_id,
        citation_ref="Paragraph 1",
        extraction_confidence=0.70,
        raw_extracted_text="...we estimate rate at 8.8%..."
    )
    staged = staging_mgr.submit_proposal(proposal)

    with pytest.raises(ValueError) as exc_info:
        admin_service.review_proposal(
            proposal_id=staged.proposal_id,
            action="APPROVE",
            reviewer_id="reviewer:dev",
            reviewer_comments="Attempting to approve from blog"
        )

    assert "Tier 5" in str(exc_info.value)
    updated_prop = staging_mgr.get_proposal(staged.proposal_id)
    assert updated_prop.review_status == ProposalReviewStatus.REJECTED_LOWER_TIER


# =====================================================================
# TEST 7: Staged proposal does NOT directly modify production tables
# =====================================================================
def test_staged_proposal_does_not_modify_production_tables(doc_manager, staging_mgr, policy_repo):
    doc, _ = doc_manager.ingest_bytes(
        content=b"OFFICIAL NOTIFICATION CONTENT",
        filename="gazette.pdf",
        source_id="SRC_SYNTHETIC_GAZETTE",
        document_title="Gazette Notification",
        document_type="GAZETTE_NOTIFICATION",
        source_url="https://example.gov.in/gazette.pdf",
    )

    proposal = StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="candidate_rate",
        scheme_id="SYNTH_SCHEME_A",
        proposed_effective_from=date(2025, 4, 1),
        proposed_value_numeric=6.25,
        source_document_id=doc.document_id,
        citation_ref="Table 1, Page 2",
        extraction_confidence=0.98,
        raw_extracted_text="...nominal interest is 6.25%..."
    )
    staged = staging_mgr.submit_proposal(proposal)

    assert staged.review_status == ProposalReviewStatus.PENDING_HUMAN_REVIEW

    # Operational policy repository must remain completely empty for this key
    records = policy_repo.get_parameter_records("SYNTH_SCHEME_A", "candidate_rate")
    assert len(records) == 0


# =====================================================================
# TEST 8: Rejected proposal remains auditable
# =====================================================================
def test_rejected_proposal_remains_auditable(doc_manager, staging_mgr, admin_service):
    doc, _ = doc_manager.ingest_bytes(
        content=b"OFFICIAL NOTIFICATION CONTENT",
        filename="gazette.pdf",
        source_id="SRC_SYNTHETIC_GAZETTE",
        document_title="Gazette Notification",
        document_type="GAZETTE_NOTIFICATION",
        source_url="https://example.gov.in/gazette.pdf",
    )
    staged = staging_mgr.submit_proposal(
        StagedPolicyProposal(
            target_entity="PARAMETER",
            entity_key="bad_extracted_rate",
            scheme_id="SYNTH_SCHEME_A",
            proposed_effective_from=date(2025, 4, 1),
            proposed_value_numeric=99.0,  # Obvious extraction hallucination
            source_document_id=doc.document_id,
            citation_ref="Misread Clause",
            extraction_confidence=0.40,
            raw_extracted_text="...scrambled OCR text..."
        )
    )

    rejected = admin_service.review_proposal(
        proposal_id=staged.proposal_id,
        action="REJECT",
        reviewer_id="reviewer:admin",
        reviewer_comments="OCR error detected; rejected."
    )

    assert rejected.review_status == ProposalReviewStatus.REJECTED_HALLUCINATION
    assert rejected.reviewed_by == "reviewer:admin"

    # Verify audit log recorded event
    audit_entries = admin_service.get_audit_log()
    assert len(audit_entries) == 1
    assert audit_entries[0].event_type == "PROPOSAL_REJECTED"
    assert audit_entries[0].triggered_by == "reviewer:admin"

    # Verify proposal is preserved and still queryable
    re_fetched = staging_mgr.get_proposal(staged.proposal_id)
    assert re_fetched is not None
    assert re_fetched.review_status == ProposalReviewStatus.REJECTED_HALLUCINATION


# =====================================================================
# TEST 9: Approved proposal preserves provenance and promotes to verified
# =====================================================================
def test_approved_proposal_preserves_provenance(doc_manager, staging_mgr, admin_service, policy_repo):
    doc, _ = doc_manager.ingest_bytes(
        content=b"GENUINE STATUTORY NOTIFICATION CONTENT",
        filename="official_order.pdf",
        source_id="SRC_SYNTHETIC_GAZETTE",
        document_title="Official Statutory Order 2025",
        document_type="GAZETTE_NOTIFICATION",
        source_url="https://example.gov.in/order.pdf",
        publication_date=date(2025, 3, 20),
        notification_number="ORDER-2025-01"
    )

    staged = staging_mgr.submit_proposal(
        StagedPolicyProposal(
            target_entity="PARAMETER",
            entity_key="valid_rate",
            scheme_id="SYNTH_SCHEME_A",
            proposed_effective_from=date(2025, 4, 1),
            proposed_effective_to=date(2026, 3, 31),
            proposed_value_numeric=7.1,
            source_document_id=doc.document_id,
            citation_ref="Paragraph 3, Table A, Page 1",
            extraction_confidence=0.99,
            raw_extracted_text="...interest rate for the period shall be 7.1%..."
        )
    )

    approved = admin_service.review_proposal(
        proposal_id=staged.proposal_id,
        action="APPROVE",
        reviewer_id="reviewer:senior_analyst",
        reviewer_comments="Verified against official Gazette PDF."
    )

    assert approved.review_status == ProposalReviewStatus.APPROVED_AND_PROMOTED

    # Check operational repository contains the verified record
    records = policy_repo.get_parameter_records("SYNTH_SCHEME_A", "valid_rate")
    assert len(records) == 1
    rec = records[0]
    assert rec.value_numeric == 7.1
    assert rec.effective_from == date(2025, 4, 1)
    assert rec.effective_to == date(2026, 3, 31)
    assert rec.verification_status == VerificationStatus.VERIFIED
    assert rec.source_document_id == doc.document_id
    assert rec.citation_ref == "Paragraph 3, Table A, Page 1"
    assert rec.verifier_identity == "reviewer:senior_analyst"


# =====================================================================
# TEST 10: Historical documents are never silently overwritten
# =====================================================================
def test_historical_documents_never_overwritten(doc_manager, tmp_path):
    # Ingest original document version
    content_v1 = b"GAZETTE NOTIFICATION 2024 INITIAL RELEASE"
    doc_v1, is_new1 = doc_manager.ingest_bytes(
        content=content_v1,
        filename="gazette_2024.pdf",
        source_id="SRC_SYNTHETIC_GAZETTE",
        document_title="Gazette 2024 v1",
        document_type="GAZETTE_NOTIFICATION",
        source_url="https://example.gov.in/gazette_2024.pdf",
    )
    path_v1 = Path(doc_v1.storage_path)
    assert path_v1.is_file()

    # Ingest revised / updated document content with same original filename
    content_v2 = b"GAZETTE NOTIFICATION 2024 CORRIGENDUM RELEASE"
    doc_v2, is_new2 = doc_manager.ingest_bytes(
        content=content_v2,
        filename="gazette_2024.pdf",
        source_id="SRC_SYNTHETIC_GAZETTE",
        document_title="Gazette 2024 v2 Corrigendum",
        document_type="GAZETTE_NOTIFICATION",
        source_url="https://example.gov.in/gazette_2024.pdf",
    )
    path_v2 = Path(doc_v2.storage_path)
    assert path_v2.is_file()

    # Both physical files must exist simultaneously on disk with distinct checksums
    assert doc_v1.document_id != doc_v2.document_id
    assert doc_v1.sha256_checksum != doc_v2.sha256_checksum
    assert path_v1 != path_v2
    assert path_v1.read_bytes() == content_v1
    assert path_v2.read_bytes() == content_v2


# =====================================================================
# TEST 11: Conflicting temporal proposals are detected
# =====================================================================
def test_conflicting_temporal_proposals_are_detected(
    doc_manager, staging_mgr, admin_service, policy_repo
):
    doc, _ = doc_manager.ingest_bytes(
        content=b"OFFICIAL ORDERS",
        filename="orders.pdf",
        source_id="SRC_SYNTHETIC_GAZETTE",
        document_title="Orders",
        document_type="GAZETTE_NOTIFICATION",
        source_url="https://example.gov.in/orders.pdf",
    )

    # Pre-populate operational repository with an active verified record
    # Interval: [2025-01-01, 2025-12-31) Value: 6.0
    existing_record = TemporalParameterRecord(
        parameter_record_id=888,
        scheme_id="SYNTH_SCHEME_B",
        parameter_key="disputed_rate",
        effective_from=date(2025, 1, 1),
        effective_to=date(2025, 12, 31),
        value_numeric=6.0,
        verification_status=VerificationStatus.VERIFIED,
        source_document_id=doc.document_id,
        citation_ref="Page 1",
        verifier_identity="reviewer:existing"
    )
    policy_repo.add_parameter_record(existing_record, enforce_provenance=False)

    # Candidate proposal overlaps: [2025-06-01, 2026-06-01) with conflicting value: 8.5
    staged = staging_mgr.submit_proposal(
        StagedPolicyProposal(
            target_entity="PARAMETER",
            entity_key="disputed_rate",
            scheme_id="SYNTH_SCHEME_B",
            proposed_effective_from=date(2025, 6, 1),
            proposed_effective_to=date(2026, 6, 1),
            proposed_value_numeric=8.5,
            source_document_id=doc.document_id,
            citation_ref="Conflicting Paragraph",
            extraction_confidence=0.90,
            raw_extracted_text="...rate is 8.5%..."
        )
    )

    with pytest.raises(PolicyConflictError) as exc_info:
        admin_service.review_proposal(
            proposal_id=staged.proposal_id,
            action="APPROVE",
            reviewer_id="reviewer:admin",
            reviewer_comments="Approval should be blocked by conflict detector"
        )

    assert "Overlapping contradictory verified records exist" in str(exc_info.value)
    updated_prop = staging_mgr.get_proposal(staged.proposal_id)
    assert updated_prop.review_status == ProposalReviewStatus.CONFLICT_RAISED


# =====================================================================
# TEST 12: Effective dates are preserved exactly
# =====================================================================
def test_effective_dates_preserved_exactly(doc_manager, staging_mgr, admin_service, policy_repo):
    doc, _ = doc_manager.ingest_bytes(
        content=b"EXACT DATE ORDER CONTENT",
        filename="order_dates.pdf",
        source_id="SRC_SYNTHETIC_GAZETTE",
        document_title="Exact Date Order",
        document_type="GAZETTE_NOTIFICATION",
        source_url="https://example.gov.in/dates.pdf",
    )

    exact_from = date(2025, 7, 1)
    exact_to = date(2025, 9, 30)

    staged = staging_mgr.submit_proposal(
        StagedPolicyProposal(
            target_entity="PARAMETER",
            entity_key="quarterly_rate",
            scheme_id="SYNTH_SCHEME_C",
            proposed_effective_from=exact_from,
            proposed_effective_to=exact_to,
            proposed_value_numeric=7.4,
            source_document_id=doc.document_id,
            citation_ref="Table 2",
            extraction_confidence=0.99,
            raw_extracted_text="...effective from 1st July 2025 to 30th September 2025..."
        )
    )

    admin_service.review_proposal(
        proposal_id=staged.proposal_id,
        action="APPROVE",
        reviewer_id="reviewer:admin",
        reviewer_comments="Exact dates verified."
    )

    records = policy_repo.get_parameter_records("SYNTH_SCHEME_C", "quarterly_rate")
    assert len(records) == 1
    assert records[0].effective_from == exact_from
    assert records[0].effective_to == exact_to


# =====================================================================
# Pipeline Status Tracker Metrics Verification
# =====================================================================
def test_ingestion_status_tracker_metrics(doc_manager, staging_mgr, admin_service):
    tracker = IngestionStatusTracker(
        document_manager=doc_manager,
        staging_manager=staging_mgr,
        admin_service=admin_service
    )
    metrics = tracker.get_summary_metrics()
    assert "total_documents_ingested" in metrics
    assert "duplicate_ingestions_detected" in metrics
    assert "total_staged_proposals" in metrics
    assert "proposal_status_breakdown" in metrics
