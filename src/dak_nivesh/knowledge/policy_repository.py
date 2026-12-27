"""
Dak Nivesh: Policy Knowledge Repository.
Stores and indexes verified sources, source documents, temporal parameters, and temporal rules.
"""
import logging
from typing import Dict, List, Optional, Tuple
from schemas.pydantic.source_models import SourceBase, SourceDocumentBase, ProvenanceCitation
from schemas.pydantic.temporal_models import TemporalParameterRecord
from schemas.pydantic.rule_models import TemporalSchemeRuleRecord
from schemas.pydantic.common import VerificationStatus
from src.dak_nivesh.knowledge.provenance import ProvenanceValidator
from src.dak_nivesh.knowledge.exceptions import ProvenanceVerificationError, TemporalIntervalError

logger = logging.getLogger("dak_nivesh.knowledge.repository")


class PolicyRepository:
    """
    In-memory policy knowledge repository implementing strict temporal indexing
    and mandatory provenance integrity checks.
    """

    def __init__(self):
        self._sources: Dict[str, SourceBase] = {}
        self._source_documents: Dict[str, SourceDocumentBase] = {}
        # Keyed by (scheme_id, parameter_key) -> list of temporal records
        self._parameters: Dict[Tuple[str, str], List[TemporalParameterRecord]] = {}
        # Keyed by (scheme_id, rule_code) -> list of temporal records
        self._rules_by_code: Dict[Tuple[str, str], List[TemporalSchemeRuleRecord]] = {}
        # Keyed by rule_id -> list of temporal records
        self._rules_by_id: Dict[str, List[TemporalSchemeRuleRecord]] = {}

    def add_source(self, source: SourceBase) -> None:
        self._sources[source.source_id] = source
        logger.debug(f"Registered source: {source.source_id} ({source.name})")

    def add_source_document(self, doc: SourceDocumentBase) -> None:
        self._source_documents[doc.document_id] = doc
        logger.debug(f"Registered source document: {doc.document_id} ({doc.document_title})")

    def get_source(self, source_id: str) -> Optional[SourceBase]:
        return self._sources.get(source_id)

    def get_source_document(self, doc_id: str) -> Optional[SourceDocumentBase]:
        return self._source_documents.get(doc_id)

    def add_parameter_record(
        self,
        record: TemporalParameterRecord,
        enforce_provenance: bool = True
    ) -> TemporalParameterRecord:
        """
        Adds a temporal parameter record after validating temporal bounds and provenance.
        """
        # Validate temporal interval
        if record.effective_to and record.effective_to <= record.effective_from:
            raise TemporalIntervalError(
                f"effective_to ({record.effective_to}) must be strictly after effective_from ({record.effective_from})"
            )

        # Enforce provenance if record is marked VERIFIED
        if enforce_provenance and record.verification_status == VerificationStatus.VERIFIED:
            doc = self.get_source_document(record.source_document_id)
            source = self.get_source(doc.source_id) if doc else None
            is_valid, citation, reason = ProvenanceValidator.construct_and_validate_citation(
                record, doc, source
            )
            if not is_valid:
                logger.warning(
                    f"Downgrading record '{record.scheme_id}:{record.parameter_key}' from VERIFIED to UNVERIFIED: {reason}"
                )
                record.verification_status = VerificationStatus.UNVERIFIED

        key = (record.scheme_id, record.parameter_key)
        if key not in self._parameters:
            self._parameters[key] = []
        self._parameters[key].append(record)
        return record

    def add_rule_record(
        self,
        record: TemporalSchemeRuleRecord,
        scheme_id: str,
        rule_code: str,
        enforce_provenance: bool = True
    ) -> TemporalSchemeRuleRecord:
        """
        Adds a temporal rule record indexed by (scheme_id, rule_code) and rule_id.
        """
        record.scheme_id = scheme_id
        record.rule_code = rule_code

        if record.effective_to and record.effective_to <= record.effective_from:
            raise TemporalIntervalError(
                f"effective_to ({record.effective_to}) must be strictly after effective_from ({record.effective_from})"
            )

        if enforce_provenance and record.verification_status == VerificationStatus.VERIFIED:
            doc = self.get_source_document(record.source_document_id)
            source = self.get_source(doc.source_id) if doc else None
            is_valid, citation, reason = ProvenanceValidator.construct_and_validate_citation(
                record, doc, source
            )
            if not is_valid:
                logger.warning(
                    f"Downgrading rule '{rule_code}' from VERIFIED to UNVERIFIED: {reason}"
                )
                record.verification_status = VerificationStatus.UNVERIFIED

        code_key = (scheme_id, rule_code)
        if code_key not in self._rules_by_code:
            self._rules_by_code[code_key] = []
        self._rules_by_code[code_key].append(record)

        if record.rule_id not in self._rules_by_id:
            self._rules_by_id[record.rule_id] = []
        self._rules_by_id[record.rule_id].append(record)
        return record

    def get_parameter_records(self, scheme_id: str, parameter_key: str) -> List[TemporalParameterRecord]:
        return self._parameters.get((scheme_id, parameter_key), [])

    def get_rule_records(self, scheme_id: str, rule_code: str) -> List[TemporalSchemeRuleRecord]:
        return self._rules_by_code.get((scheme_id, rule_code), [])

    def clear(self) -> None:
        """Clears all repository data (useful for test isolation)."""
        self._sources.clear()
        self._source_documents.clear()
        self._parameters.clear()
        self._rules_by_code.clear()
        self._rules_by_id.clear()
