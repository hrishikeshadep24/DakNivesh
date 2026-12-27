"""
Dak Nivesh: Provenance Enforcement and Validation.
"""
import logging
from typing import Optional, Tuple, Union
from datetime import datetime
from schemas.pydantic.source_models import SourceBase, SourceDocumentBase, ProvenanceCitation
from schemas.pydantic.temporal_models import TemporalParameterRecord
from schemas.pydantic.rule_models import TemporalSchemeRuleRecord
from schemas.pydantic.common import VerificationStatus, SourceTier

logger = logging.getLogger("dak_nivesh.knowledge.provenance")


class ProvenanceValidator:
    """
    Enforces mandatory provenance for every policy fact.
    A record CANNOT be treated as VERIFIED if its provenance is incomplete or missing.
    """

    @staticmethod
    def construct_and_validate_citation(
        record: Union[TemporalParameterRecord, TemporalSchemeRuleRecord],
        source_doc: Optional[SourceDocumentBase],
        source: Optional[SourceBase],
    ) -> Tuple[bool, Optional[ProvenanceCitation], Optional[str]]:
        """
        Validates the provenance chain for a temporal record and constructs an immutable ProvenanceCitation.
        Returns:
            (is_valid, citation_object, failure_reason)
        """
        record_id_str = getattr(record, "parameter_key", getattr(record, "rule_id", "UNKNOWN_RECORD"))

        # 1. Check direct record citation reference
        if not record.citation_ref or not record.citation_ref.strip():
            reason = f"Record '{record_id_str}' lacks citation_ref (must cite clause, paragraph, or page)."
            logger.warning(reason)
            return False, None, reason

        # 2. Check verifier identity
        if not record.verifier_identity or not record.verifier_identity.strip():
            reason = f"Record '{record_id_str}' lacks verifier_identity."
            logger.warning(reason)
            return False, None, reason

        # 3. Check source document presence
        if not source_doc:
            reason = f"Record '{record_id_str}' references source_document_id '{record.source_document_id}' which does not exist in repository."
            logger.warning(reason)
            return False, None, reason

        # 4. Check source document SHA-256 checksum
        if not source_doc.sha256_checksum or len(source_doc.sha256_checksum.strip()) < 32:
            reason = f"Source document '{source_doc.document_id}' lacks a valid SHA-256 checksum."
            logger.warning(reason)
            return False, None, reason

        # 5. Check authority source
        source_authority = source.name if source else "Unknown Authority"
        source_tier = source.source_tier if source else SourceTier.TIER_5_THIRD_PARTY

        if not source:
            reason = f"Source document '{source_doc.document_id}' references unknown source_id '{source_doc.source_id}'."
            logger.warning(reason)
            return False, None, reason

        # Tier 5 sources can never be verified
        if source_tier == SourceTier.TIER_5_THIRD_PARTY and record.verification_status == VerificationStatus.VERIFIED:
            reason = f"Record '{record_id_str}' cannot be VERIFIED using Tier 5 source '{source.name}'."
            logger.warning(reason)
            return False, None, reason

        citation = ProvenanceCitation(
            source_authority=source.name,
            source_tier=source.source_tier,
            source_url=source_doc.source_url,
            document_title=source_doc.document_title,
            notification_number=source_doc.notification_number,
            publication_date=source_doc.publication_date,
            effective_date=record.effective_from,
            retrieval_date=source_doc.fetched_at,
            citation_ref=record.citation_ref,
            sha256_checksum=source_doc.sha256_checksum,
            verifier_identity=record.verifier_identity,
        )
        return True, citation, None
