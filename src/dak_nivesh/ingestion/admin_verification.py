"""
Dak Nivesh: Human Admin Verification Service.
Provides the administrative review interface for approving, rejecting, or escalating
candidate policy proposals into the operational verified policy repository.
"""
import logging
from datetime import datetime, timezone
from typing import Dict, List, Literal, Optional, Any
from schemas.pydantic.staging_models import StagedPolicyProposal, ProposalReviewStatus, AuditLogEntry
from schemas.pydantic.temporal_models import TemporalParameterRecord
from schemas.pydantic.rule_models import TemporalSchemeRuleRecord, RuleASTExpression
from schemas.pydantic.common import VerificationStatus, SourceTier
from src.dak_nivesh.ingestion.staging_manager import StagingManager
from src.dak_nivesh.ingestion.document_manager import DocumentManager
from src.dak_nivesh.ingestion.sources_catalog import SourcesCatalog
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.conflict_detector import ConflictDetector
from src.dak_nivesh.knowledge.exceptions import PolicyConflictError, ProvenanceVerificationError

logger = logging.getLogger("dak_nivesh.ingestion.admin_verification")


class AdminVerificationService:
    """
    Administrative review workflow for human verifiers (researchers/developers).
    Enforces provenance checks, source tier constraints, and conflict detection
    before any proposal is promoted to the operational verified knowledge base.
    """

    def __init__(
        self,
        staging_manager: StagingManager,
        document_manager: DocumentManager,
        sources_catalog: SourcesCatalog,
        policy_repository: PolicyRepository
    ):
        self.staging_manager = staging_manager
        self.document_manager = document_manager
        self.sources_catalog = sources_catalog
        self.policy_repository = policy_repository
        self._audit_log: List[AuditLogEntry] = []
        self._next_audit_id: int = 1

    def _record_audit_event(
        self,
        event_type: str,
        entity_name: str,
        entity_id: str,
        old_state: Optional[Dict[str, Any]],
        new_state: Optional[Dict[str, Any]],
        triggered_by: str,
        provenance_doc_id: Optional[str]
    ) -> AuditLogEntry:
        entry = AuditLogEntry(
            audit_id=self._next_audit_id,
            event_type=event_type,
            entity_name=entity_name,
            entity_id=entity_id,
            old_state=old_state,
            new_state=new_state,
            triggered_by=triggered_by,
            provenance_doc_id=provenance_doc_id,
            timestamp=datetime.now(timezone.utc)
        )
        self._next_audit_id += 1
        self._audit_log.append(entry)
        return entry

    def inspect_proposal(self, proposal_id: int) -> Dict[str, Any]:
        """
        Retrieves all relevant evidence for a human reviewer to inspect.
        """
        proposal = self.staging_manager.get_proposal(proposal_id)
        if not proposal:
            raise ValueError(f"Proposal #{proposal_id} not found.")

        doc = self.document_manager.get_document_by_id(proposal.source_document_id)
        source = self.sources_catalog.get_source(doc.source_id) if doc else None

        return {
            "proposal_id": proposal.proposal_id,
            "target_entity": proposal.target_entity,
            "scheme_id": proposal.scheme_id,
            "entity_key": proposal.entity_key,
            "proposed_value": (
                proposal.proposed_value_numeric
                if proposal.proposed_value_numeric is not None
                else (proposal.proposed_value_text or proposal.proposed_value_json)
            ),
            "proposed_effective_from": proposal.proposed_effective_from,
            "proposed_effective_to": proposal.proposed_effective_to,
            "raw_extracted_text": proposal.raw_extracted_text,
            "citation_ref": proposal.citation_ref,
            "extraction_confidence": proposal.extraction_confidence,
            "review_status": proposal.review_status,
            "source_document": {
                "document_id": doc.document_id if doc else None,
                "document_title": doc.document_title if doc else None,
                "source_id": doc.source_id if doc else None,
                "sha256_checksum": doc.sha256_checksum if doc else None,
                "storage_path": doc.storage_path if doc else None,
            } if doc else None,
            "source_authority": {
                "name": source.name if source else "UNKNOWN",
                "source_tier": source.source_tier if source else "UNKNOWN",
                "trust_weight": source.trust_weight if source else 0.0,
            } if source else None
        }

    def review_proposal(
        self,
        proposal_id: int,
        action: Literal["APPROVE", "REJECT"],
        reviewer_id: str,
        reviewer_comments: str
    ) -> StagedPolicyProposal:
        """
        Processes human review on a candidate proposal.
        """
        proposal = self.staging_manager.get_proposal(proposal_id)
        if not proposal:
            raise ValueError(f"Proposal #{proposal_id} not found.")

        if proposal.review_status != ProposalReviewStatus.PENDING_HUMAN_REVIEW:
            raise ValueError(
                f"Proposal #{proposal_id} cannot be reviewed: current status is '{proposal.review_status}'"
            )

        doc = self.document_manager.get_document_by_id(proposal.source_document_id)
        if not doc:
            raise ProvenanceVerificationError(f"Proposal references missing source document '{proposal.source_document_id}'")

        source = self.sources_catalog.get_source(doc.source_id)
        if not source:
            raise ProvenanceVerificationError(f"Proposal references uncataloged source '{doc.source_id}'")

        # -------------------------------------------------------------
        # CASE 1: REJECT
        # -------------------------------------------------------------
        if action == "REJECT":
            old_status = proposal.review_status
            proposal.review_status = ProposalReviewStatus.REJECTED_HALLUCINATION
            proposal.reviewed_by = reviewer_id
            proposal.reviewed_at = datetime.now(timezone.utc)
            proposal.reviewer_comments = reviewer_comments

            self._record_audit_event(
                event_type="PROPOSAL_REJECTED",
                entity_name=f"{proposal.target_entity}:{proposal.scheme_id}:{proposal.entity_key}",
                entity_id=str(proposal_id),
                old_state={"review_status": old_status},
                new_state={"review_status": proposal.review_status, "comments": reviewer_comments},
                triggered_by=reviewer_id,
                provenance_doc_id=doc.document_id
            )
            logger.info(f"Proposal #{proposal_id} REJECTED by {reviewer_id}: {reviewer_comments}")
            return proposal

        # -------------------------------------------------------------
        # CASE 2: APPROVE
        # -------------------------------------------------------------
        # 1. Tier Enforcement: Tier 5 sources can never independently become VERIFIED
        if source.source_tier == SourceTier.TIER_5_THIRD_PARTY:
            proposal.review_status = ProposalReviewStatus.REJECTED_LOWER_TIER
            proposal.reviewed_by = reviewer_id
            proposal.reviewed_at = datetime.now(timezone.utc)
            proposal.reviewer_comments = (
                f"REJECTED_LOWER_TIER: Third-party Tier 5 sources cannot independently create VERIFIED policy facts. "
                f"{reviewer_comments}"
            )
            self._record_audit_event(
                event_type="PROPOSAL_REJECTED_TIER5",
                entity_name=f"{proposal.target_entity}:{proposal.scheme_id}:{proposal.entity_key}",
                entity_id=str(proposal_id),
                old_state={"review_status": ProposalReviewStatus.PENDING_HUMAN_REVIEW},
                new_state={"review_status": proposal.review_status},
                triggered_by=reviewer_id,
                provenance_doc_id=doc.document_id
            )
            raise ValueError(f"Approval rejected: Source '{source.name}' is Tier 5 (Third Party).")

        # 2. Conflict Safety Check against operational repository
        if proposal.target_entity == "PARAMETER":
            prospective_param = TemporalParameterRecord(
                parameter_record_id=proposal_id,
                scheme_id=proposal.scheme_id,
                parameter_key=proposal.entity_key,
                effective_from=proposal.proposed_effective_from,
                effective_to=proposal.proposed_effective_to,
                value_numeric=proposal.proposed_value_numeric,
                value_text=proposal.proposed_value_text,
                value_json=proposal.proposed_value_json,
                verification_status=VerificationStatus.VERIFIED,
                source_document_id=doc.document_id,
                citation_ref=proposal.citation_ref,
                verifier_identity=reviewer_id
            )
            existing_records = self.policy_repository.get_parameter_records(
                proposal.scheme_id, proposal.entity_key
            )
            conflicts = ConflictDetector.detect_parameter_conflicts(
                existing_records + [prospective_param]
            )
            if conflicts:
                proposal.review_status = ProposalReviewStatus.CONFLICT_RAISED
                proposal.reviewed_by = reviewer_id
                proposal.reviewed_at = datetime.now(timezone.utc)
                proposal.reviewer_comments = f"CONFLICT DETECTED: {conflicts[0].description}"
                self._record_audit_event(
                    event_type="CONFLICT_RAISED",
                    entity_name=f"PARAMETER:{proposal.scheme_id}:{proposal.entity_key}",
                    entity_id=str(proposal_id),
                    old_state={"review_status": ProposalReviewStatus.PENDING_HUMAN_REVIEW},
                    new_state={"review_status": proposal.review_status, "conflicts": [c.model_dump() for c in conflicts]},
                    triggered_by=reviewer_id,
                    provenance_doc_id=doc.document_id
                )
                raise PolicyConflictError(
                    message=f"Cannot approve proposal #{proposal_id}: Overlapping contradictory verified records exist.",
                    scheme_id=proposal.scheme_id,
                    key=proposal.entity_key,
                    conflicting_records=conflicts
                )

            # Ensure source and document are present in policy_repository
            if not self.policy_repository.get_source(source.source_id):
                self.policy_repository.add_source(source)
            if not self.policy_repository.get_source_document(doc.document_id):
                self.policy_repository.add_source_document(doc)

            # Promote prospective record into production repository
            self.policy_repository.add_parameter_record(prospective_param, enforce_provenance=True)

        elif proposal.target_entity == "RULE":
            condition_expr = (
                RuleASTExpression.model_validate(proposal.proposed_value_json)
                if proposal.proposed_value_json
                else RuleASTExpression()
            )
            prospective_rule = TemporalSchemeRuleRecord(
                rule_record_id=proposal_id,
                rule_id=f"RULE_{proposal.scheme_id}_{proposal.entity_key}",
                scheme_id=proposal.scheme_id,
                rule_code=proposal.entity_key,
                effective_from=proposal.proposed_effective_from,
                effective_to=proposal.proposed_effective_to,
                condition_expression=condition_expr,
                failure_message=proposal.proposed_value_text or "Eligibility condition failed.",
                verification_status=VerificationStatus.VERIFIED,
                source_document_id=doc.document_id,
                citation_ref=proposal.citation_ref,
                verifier_identity=reviewer_id
            )
            existing_rules = self.policy_repository.get_rule_records(proposal.scheme_id, proposal.entity_key)
            conflicts = ConflictDetector.detect_rule_conflicts(existing_rules + [prospective_rule])
            if conflicts:
                proposal.review_status = ProposalReviewStatus.CONFLICT_RAISED
                raise PolicyConflictError(
                    message=f"Cannot approve rule proposal #{proposal_id}: Overlapping contradictory rule exists.",
                    scheme_id=proposal.scheme_id,
                    key=proposal.entity_key,
                    conflicting_records=conflicts
                )

            if not self.policy_repository.get_source(source.source_id):
                self.policy_repository.add_source(source)
            if not self.policy_repository.get_source_document(doc.document_id):
                self.policy_repository.add_source_document(doc)

            self.policy_repository.add_rule_record(
                prospective_rule, proposal.scheme_id, proposal.entity_key, enforce_provenance=True
            )

        # 3. Update proposal status
        old_status = proposal.review_status
        proposal.review_status = ProposalReviewStatus.APPROVED_AND_PROMOTED
        proposal.reviewed_by = reviewer_id
        proposal.reviewed_at = datetime.now(timezone.utc)
        proposal.reviewer_comments = reviewer_comments

        # 4. Record audit event
        self._record_audit_event(
            event_type="PROPOSAL_PROMOTED",
            entity_name=f"{proposal.target_entity}:{proposal.scheme_id}:{proposal.entity_key}",
            entity_id=str(proposal_id),
            old_state={"review_status": old_status},
            new_state={"review_status": proposal.review_status, "verified": True},
            triggered_by=reviewer_id,
            provenance_doc_id=doc.document_id
        )

        logger.info(f"Proposal #{proposal_id} APPROVED and PROMOTED to VERIFIED policy by {reviewer_id}")
        return proposal

    def get_audit_log(self) -> List[AuditLogEntry]:
        return list(self._audit_log)
