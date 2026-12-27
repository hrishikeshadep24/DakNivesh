"""
Dak Nivesh: Ingestion Status and Pipeline Metrics Tracker.
"""
from typing import Dict, Any
from src.dak_nivesh.ingestion.document_manager import DocumentManager
from src.dak_nivesh.ingestion.staging_manager import StagingManager
from src.dak_nivesh.ingestion.admin_verification import AdminVerificationService
from schemas.pydantic.staging_models import ProposalReviewStatus


class IngestionStatusTracker:
    """
    Monitors pipeline health, document inventory, duplicate prevention,
    and staging queue status.
    """

    def __init__(
        self,
        document_manager: DocumentManager,
        staging_manager: StagingManager,
        admin_service: AdminVerificationService
    ):
        self.document_manager = document_manager
        self.staging_manager = staging_manager
        self.admin_service = admin_service

    def get_summary_metrics(self) -> Dict[str, Any]:
        docs = self.document_manager.list_documents()
        proposals = self.staging_manager.list_all_proposals()
        audit_entries = self.admin_service.get_audit_log()

        status_counts = {
            ProposalReviewStatus.PENDING_HUMAN_REVIEW.value: 0,
            ProposalReviewStatus.APPROVED_AND_PROMOTED.value: 0,
            ProposalReviewStatus.REJECTED_HALLUCINATION.value: 0,
            ProposalReviewStatus.REJECTED_DUPLICATE.value: 0,
            ProposalReviewStatus.REJECTED_LOWER_TIER.value: 0,
            ProposalReviewStatus.CONFLICT_RAISED.value: 0,
        }
        for p in proposals:
            val = p.review_status.value
            status_counts[val] = status_counts.get(val, 0) + 1

        total_duplicates_detected = sum(
            self.document_manager.get_duplicate_count(d.sha256_checksum)
            for d in docs
        )

        return {
            "total_documents_ingested": len(docs),
            "duplicate_ingestions_detected": total_duplicates_detected,
            "total_staged_proposals": len(proposals),
            "proposal_status_breakdown": status_counts,
            "total_audit_events_logged": len(audit_entries)
        }
