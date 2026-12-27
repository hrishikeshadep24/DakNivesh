"""
Dak Nivesh: Deterministic Temporal Conflict Detection.
"""
import logging
from datetime import date
from typing import Optional, List, Union, Dict, Any
from pydantic import BaseModel, Field
from schemas.pydantic.temporal_models import TemporalParameterRecord
from schemas.pydantic.rule_models import TemporalSchemeRuleRecord
from schemas.pydantic.source_models import SourceDocumentBase, SourceBase
from schemas.pydantic.common import SourceTier, VerificationStatus
from src.dak_nivesh.knowledge.exceptions import PolicyConflictError

logger = logging.getLogger("dak_nivesh.knowledge.conflict_detector")


class ConflictRecord(BaseModel):
    scheme_id: str
    fact_key: str  # parameter_key or rule_id
    record_a_id: Optional[Union[int, str]]
    record_b_id: Optional[Union[int, str]]
    effective_window: str
    conflict_type: str
    description: str
    source_a_tier: Optional[SourceTier] = None
    source_b_tier: Optional[SourceTier] = None


class ConflictDetector:
    """
    Deterministic detector for temporal overlaps and contradictory policy facts.
    """

    @staticmethod
    def intervals_overlap(
        start_a: date, end_a: Optional[date],
        start_b: date, end_b: Optional[date]
    ) -> bool:
        """
        Two intervals [start_a, end_a) and [start_b, end_b) overlap if and only if:
        start_a < end_b AND start_b < end_a
        where NULL end is treated as positive infinity (date.max).
        """
        effective_end_a = end_a if end_a is not None else date.max
        effective_end_b = end_b if end_b is not None else date.max
        return start_a < effective_end_b and start_b < effective_end_a

    @classmethod
    def records_overlap(
        cls,
        rec_a: Union[TemporalParameterRecord, TemporalSchemeRuleRecord],
        rec_b: Union[TemporalParameterRecord, TemporalSchemeRuleRecord]
    ) -> bool:
        return cls.intervals_overlap(
            rec_a.effective_from, rec_a.effective_to,
            rec_b.effective_from, rec_b.effective_to
        )

    @staticmethod
    def parameter_values_differ(a: TemporalParameterRecord, b: TemporalParameterRecord) -> bool:
        """Checks if two parameter records carry different substantive values."""
        if a.value_numeric is not None or b.value_numeric is not None:
            if a.value_numeric is None or b.value_numeric is None:
                return True
            return abs(float(a.value_numeric) - float(b.value_numeric)) > 1e-6

        if a.value_text is not None or b.value_text is not None:
            return (a.value_text or "").strip() != (b.value_text or "").strip()

        if a.value_json is not None or b.value_json is not None:
            return a.value_json != b.value_json

        return False

    @staticmethod
    def rule_conditions_differ(a: TemporalSchemeRuleRecord, b: TemporalSchemeRuleRecord) -> bool:
        """Checks if two rule records carry contradictory condition expressions."""
        return a.condition_expression.model_dump() != b.condition_expression.model_dump()

    @classmethod
    def detect_parameter_conflicts(
        cls,
        records: List[TemporalParameterRecord],
        sources_map: Optional[Dict[str, SourceBase]] = None,
        source_docs_map: Optional[Dict[str, SourceDocumentBase]] = None
    ) -> List[ConflictRecord]:
        """
        Scans a list of parameter records for a scheme+key and identifies overlapping contradictory records.
        """
        conflicts: List[ConflictRecord] = []
        n = len(records)
        for i in range(n):
            for j in range(i + 1, n):
                rec_a = records[i]
                rec_b = records[j]

                # Only check records with the same scheme_id and parameter_key
                if rec_a.scheme_id != rec_b.scheme_id or rec_a.parameter_key != rec_b.parameter_key:
                    continue

                if cls.records_overlap(rec_a, rec_b):
                    # Check if identical (duplicate record) or contradictory
                    if cls.parameter_values_differ(rec_a, rec_b):
                        window_str = (
                            f"A: [{rec_a.effective_from}, {rec_a.effective_to or 'INF'}) vs "
                            f"B: [{rec_b.effective_from}, {rec_b.effective_to or 'INF'})"
                        )
                        desc = (
                            f"Contradictory values for parameter '{rec_a.parameter_key}' on scheme '{rec_a.scheme_id}'. "
                            f"Record A value: {rec_a.value_numeric or rec_a.value_text} vs "
                            f"Record B value: {rec_b.value_numeric or rec_b.value_text}"
                        )
                        logger.error(f"CONFLICT DETECTED: {desc} ({window_str})")
                        conflicts.append(ConflictRecord(
                            scheme_id=rec_a.scheme_id,
                            fact_key=rec_a.parameter_key,
                            record_a_id=rec_a.parameter_record_id,
                            record_b_id=rec_b.parameter_record_id,
                            effective_window=window_str,
                            conflict_type="NUMERICAL_OR_TEXT_MISMATCH",
                            description=desc
                        ))
        return conflicts

    @classmethod
    def detect_rule_conflicts(
        cls,
        records: List[TemporalSchemeRuleRecord]
    ) -> List[ConflictRecord]:
        """
        Scans a list of rule records for overlapping contradictory conditions.
        """
        conflicts: List[ConflictRecord] = []
        n = len(records)
        for i in range(n):
            for j in range(i + 1, n):
                rec_a = records[i]
                rec_b = records[j]

                if rec_a.rule_id != rec_b.rule_id:
                    continue

                if cls.records_overlap(rec_a, rec_b):
                    if cls.rule_conditions_differ(rec_a, rec_b):
                        window_str = (
                            f"A: [{rec_a.effective_from}, {rec_a.effective_to or 'INF'}) vs "
                            f"B: [{rec_b.effective_from}, {rec_b.effective_to or 'INF'})"
                        )
                        desc = f"Contradictory AST conditions for rule '{rec_a.rule_id}'."
                        logger.error(f"CONFLICT DETECTED: {desc} ({window_str})")
                        conflicts.append(ConflictRecord(
                            scheme_id=getattr(rec_a, "scheme_id", "UNKNOWN"),
                            fact_key=rec_a.rule_id,
                            record_a_id=rec_a.rule_record_id,
                            record_b_id=rec_b.rule_record_id,
                            effective_window=window_str,
                            conflict_type="RULE_LOGIC_CONTRADICTION",
                            description=desc
                        ))
        return conflicts
