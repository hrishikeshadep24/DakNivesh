"""
Dak Nivesh: Extraction Staging Manager.
Receives, validates, and isolates candidate policy facts in an air-gapped staging queue.
Guarantees zero direct writes to operational policy tables.
"""
import logging
from typing import Dict, List, Optional
from schemas.pydantic.staging_models import StagedPolicyProposal, ProposalReviewStatus
from src.dak_nivesh.ingestion.document_manager import DocumentManager

logger = logging.getLogger("dak_nivesh.ingestion.staging_manager")


class StagingManager:
    """
    Quarantine manager for extracted policy candidates.
    No candidate can be promoted to operational policy tables without explicit human approval.
    """

    def __init__(self, document_manager: DocumentManager):
        self.document_manager = document_manager
        self._proposals: Dict[int, StagedPolicyProposal] = {}
        self._next_id: int = 1

    def submit_proposal(self, proposal: StagedPolicyProposal) -> StagedPolicyProposal:
        """
        Validates candidate proposal metadata and places it into the quarantine queue.
        DOES NOT write to operational tables.
        """
        # 1. Verify source document exists
        doc = self.document_manager.get_document_by_id(proposal.source_document_id)
        if not doc:
            raise ValueError(
                f"Cannot stage proposal: source_document_id '{proposal.source_document_id}' "
                f"does not exist in document repository."
            )

        # 2. Verify verbatim evidence is present
        if not proposal.raw_extracted_text or not proposal.raw_extracted_text.strip():
            raise ValueError("Cannot stage proposal: raw_extracted_text snippet is mandatory.")

        if not proposal.citation_ref or not proposal.citation_ref.strip():
            raise ValueError("Cannot stage proposal: citation_ref (clause/page/para) is mandatory.")

        # Assign unique proposal ID
        proposal_id = self._next_id
        self._next_id += 1
        proposal.proposal_id = proposal_id
        proposal.review_status = ProposalReviewStatus.PENDING_HUMAN_REVIEW

        self._proposals[proposal_id] = proposal
        logger.info(
            f"Staged candidate proposal #{proposal_id}: scheme='{proposal.scheme_id}', "
            f"key='{proposal.entity_key}', effective_from={proposal.proposed_effective_from} "
            f"(Status: PENDING_HUMAN_REVIEW)"
        )
        return proposal

    def get_proposal(self, proposal_id: int) -> Optional[StagedPolicyProposal]:
        return self._proposals.get(proposal_id)

    def list_pending_proposals(self, scheme_id: Optional[str] = None) -> List[StagedPolicyProposal]:
        proposals = [
            p for p in self._proposals.values()
            if p.review_status == ProposalReviewStatus.PENDING_HUMAN_REVIEW
        ]
        if scheme_id:
            proposals = [p for p in proposals if p.scheme_id == scheme_id]
        return proposals

    def list_all_proposals(self) -> List[StagedPolicyProposal]:
        return list(self._proposals.values())
