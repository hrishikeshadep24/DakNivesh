"""
Dak Nivesh: Deterministic Temporal Policy Engine.
Provides point-in-time retrieval of statutory scheme parameters and rules
using the half-open interval [effective_from, effective_to).
"""
import logging
from datetime import date
from typing import Optional, List, Union
from schemas.pydantic.common import VerificationStatus
from schemas.pydantic.temporal_models import TemporalParameterRecord
from schemas.pydantic.rule_models import TemporalSchemeRuleRecord
from src.dak_nivesh.knowledge.policy_state import PolicyQueryResult, PolicyQueryState
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.provenance import ProvenanceValidator
from src.dak_nivesh.knowledge.conflict_detector import ConflictDetector
from src.dak_nivesh.knowledge.exceptions import PolicyConflictError

logger = logging.getLogger("dak_nivesh.knowledge.temporal_engine")


class TemporalPolicyEngine:
    """
    Deterministic temporal retrieval engine evaluating statutory policy facts.
    Guarantees zero silent overwrites, strict half-open intervals [from, to),
    and mandatory provenance verification.
    """

    def __init__(self, repository: PolicyRepository):
        self.repository = repository

    def get_parameter(
        self,
        scheme_id: str,
        parameter_key: str,
        as_of_date: date,
        raise_on_conflict: bool = True
    ) -> PolicyQueryResult:
        """
        Point-in-time retrieval for a scheme parameter.
        Only returns VERIFIED facts valid on as_of_date [effective_from, effective_to).
        """
        entity_name = f"{scheme_id}:{parameter_key}"
        logger.info(f"Temporal lookup: parameter '{entity_name}' as of {as_of_date}")

        all_records = self.repository.get_parameter_records(scheme_id, parameter_key)

        # Case 1: No records exist at all for this scheme + parameter
        if not all_records:
            logger.info(f"Policy UNKNOWN: No records found for '{entity_name}'")
            return PolicyQueryResult(
                requested_entity=entity_name,
                requested_date=as_of_date,
                state=PolicyQueryState.UNKNOWN,
                explanation=f"Parameter '{parameter_key}' on scheme '{scheme_id}' is not present in policy knowledge base."
            )

        # Case 2: Filter records active on as_of_date: [effective_from, effective_to)
        active_records: List[TemporalParameterRecord] = [
            r for r in all_records
            if r.effective_from <= as_of_date and (r.effective_to is None or r.effective_to > as_of_date)
        ]

        # Case 3: No records active on as_of_date
        if not active_records:
            # Check if all records expired in the past
            max_effective_to = max((r.effective_to for r in all_records if r.effective_to is not None), default=None)
            min_effective_from = min(r.effective_from for r in all_records)

            if max_effective_to and as_of_date >= max_effective_to:
                logger.info(f"Policy OUTDATED: '{entity_name}' had records that expired prior to {as_of_date}")
                return PolicyQueryResult(
                    requested_entity=entity_name,
                    requested_date=as_of_date,
                    state=PolicyQueryState.OUTDATED,
                    explanation=f"Parameter '{parameter_key}' on scheme '{scheme_id}' expired before {as_of_date}."
                )
            elif as_of_date < min_effective_from:
                logger.info(f"Policy UNKNOWN (Future): '{entity_name}' not yet effective as of {as_of_date}")
                return PolicyQueryResult(
                    requested_entity=entity_name,
                    requested_date=as_of_date,
                    state=PolicyQueryState.UNKNOWN,
                    explanation=f"Parameter '{parameter_key}' on scheme '{scheme_id}' was not yet in effect on {as_of_date}."
                )
            else:
                return PolicyQueryResult(
                    requested_entity=entity_name,
                    requested_date=as_of_date,
                    state=PolicyQueryState.UNKNOWN,
                    explanation=f"No active record found for '{entity_name}' on date {as_of_date}."
                )

        # Case 4: Multiple active records (Check for overlaps / conflicts)
        verified_active = [r for r in active_records if r.verification_status == VerificationStatus.VERIFIED]

        if len(verified_active) > 1:
            # Check if values actually differ
            differing = any(
                ConflictDetector.parameter_values_differ(verified_active[0], other)
                for other in verified_active[1:]
            )
            if differing:
                err_msg = (
                    f"FATAL CONFLICT: Multiple contradictory VERIFIED records active on {as_of_date} "
                    f"for '{entity_name}'."
                )
                logger.error(err_msg)
                if raise_on_conflict:
                    raise PolicyConflictError(
                        message=err_msg,
                        scheme_id=scheme_id,
                        key=parameter_key,
                        conflicting_records=verified_active
                    )
                return PolicyQueryResult(
                    requested_entity=entity_name,
                    requested_date=as_of_date,
                    state=PolicyQueryState.CONFLICT,
                    explanation=err_msg
                )

        # If there are VERIFIED active records, select the primary one
        if verified_active:
            selected_record = verified_active[0]
            # Construct and validate provenance
            doc = self.repository.get_source_document(selected_record.source_document_id)
            source = self.repository.get_source(doc.source_id) if doc else None
            is_valid, citation, reason = ProvenanceValidator.construct_and_validate_citation(
                selected_record, doc, source
            )

            if not is_valid:
                logger.error(f"Provenance failure for '{entity_name}': {reason}")
                return PolicyQueryResult(
                    requested_entity=entity_name,
                    requested_date=as_of_date,
                    state=PolicyQueryState.UNVERIFIED,
                    explanation=f"Record exists for '{entity_name}' but provenance is incomplete: {reason}"
                )

            val = (
                selected_record.value_numeric
                if selected_record.value_numeric is not None
                else (selected_record.value_text if selected_record.value_text is not None else selected_record.value_json)
            )

            return PolicyQueryResult(
                requested_entity=entity_name,
                requested_date=as_of_date,
                state=PolicyQueryState.FOUND,
                value=val,
                effective_from=selected_record.effective_from,
                effective_to=selected_record.effective_to,
                verification_status=VerificationStatus.VERIFIED,
                provenance=citation,
                explanation=f"Successfully retrieved verified parameter '{parameter_key}' active on {as_of_date}."
            )

        # Case 5: No VERIFIED records active, but other statuses exist
        primary_record = active_records[0]
        status = primary_record.verification_status

        if status == VerificationStatus.CONFLICT:
            return PolicyQueryResult(
                requested_entity=entity_name,
                requested_date=as_of_date,
                state=PolicyQueryState.CONFLICT,
                verification_status=VerificationStatus.CONFLICT,
                explanation=f"Parameter '{parameter_key}' is in CONFLICT status on {as_of_date}."
            )
        elif status == VerificationStatus.NEEDS_REVIEW:
            return PolicyQueryResult(
                requested_entity=entity_name,
                requested_date=as_of_date,
                state=PolicyQueryState.NEEDS_REVIEW,
                verification_status=VerificationStatus.NEEDS_REVIEW,
                explanation=f"Parameter '{parameter_key}' requires review before use."
            )
        elif status == VerificationStatus.UNVERIFIED:
            return PolicyQueryResult(
                requested_entity=entity_name,
                requested_date=as_of_date,
                state=PolicyQueryState.UNVERIFIED,
                verification_status=VerificationStatus.UNVERIFIED,
                explanation=f"Parameter '{parameter_key}' is UNVERIFIED and cannot support recommendations."
            )
        else:
            return PolicyQueryResult(
                requested_entity=entity_name,
                requested_date=as_of_date,
                state=PolicyQueryState.UNKNOWN,
                verification_status=status,
                explanation=f"Parameter '{parameter_key}' status is {status}."
            )

    def get_rule(
        self,
        scheme_id: str,
        rule_code: str,
        as_of_date: date,
        raise_on_conflict: bool = True
    ) -> PolicyQueryResult:
        """
        Point-in-time retrieval for a scheme rule.
        Only returns VERIFIED rules valid on as_of_date [effective_from, effective_to).
        """
        entity_name = f"{scheme_id}:{rule_code}"
        logger.info(f"Temporal lookup: rule '{entity_name}' as of {as_of_date}")

        all_rules = self.repository.get_rule_records(scheme_id, rule_code)

        if not all_rules:
            logger.info(f"Policy UNKNOWN: No rules found for '{entity_name}'")
            return PolicyQueryResult(
                requested_entity=entity_name,
                requested_date=as_of_date,
                state=PolicyQueryState.UNKNOWN,
                explanation=f"Rule '{rule_code}' on scheme '{scheme_id}' is not present in policy knowledge base."
            )

        active_rules = [
            r for r in all_rules
            if r.effective_from <= as_of_date and (r.effective_to is None or r.effective_to > as_of_date)
        ]

        if not active_rules:
            max_effective_to = max((r.effective_to for r in all_rules if r.effective_to is not None), default=None)
            min_effective_from = min(r.effective_from for r in all_rules)

            if max_effective_to and as_of_date >= max_effective_to:
                return PolicyQueryResult(
                    requested_entity=entity_name,
                    requested_date=as_of_date,
                    state=PolicyQueryState.OUTDATED,
                    explanation=f"Rule '{rule_code}' expired before {as_of_date}."
                )
            elif as_of_date < min_effective_from:
                return PolicyQueryResult(
                    requested_entity=entity_name,
                    requested_date=as_of_date,
                    state=PolicyQueryState.UNKNOWN,
                    explanation=f"Rule '{rule_code}' was not yet in effect on {as_of_date}."
                )
            else:
                return PolicyQueryResult(
                    requested_entity=entity_name,
                    requested_date=as_of_date,
                    state=PolicyQueryState.UNKNOWN,
                    explanation=f"No active rule record found for '{entity_name}' on date {as_of_date}."
                )

        verified_rules = [r for r in active_rules if r.verification_status == VerificationStatus.VERIFIED]

        if len(verified_rules) > 1:
            differing = any(
                ConflictDetector.rule_conditions_differ(verified_rules[0], other)
                for other in verified_rules[1:]
            )
            if differing:
                err_msg = (
                    f"FATAL CONFLICT: Multiple contradictory VERIFIED rules active on {as_of_date} "
                    f"for '{entity_name}'."
                )
                logger.error(err_msg)
                if raise_on_conflict:
                    raise PolicyConflictError(
                        message=err_msg,
                        scheme_id=scheme_id,
                        key=rule_code,
                        conflicting_records=verified_rules
                    )
                return PolicyQueryResult(
                    requested_entity=entity_name,
                    requested_date=as_of_date,
                    state=PolicyQueryState.CONFLICT,
                    explanation=err_msg
                )

        if verified_rules:
            selected_rule = verified_rules[0]
            doc = self.repository.get_source_document(selected_rule.source_document_id)
            source = self.repository.get_source(doc.source_id) if doc else None
            is_valid, citation, reason = ProvenanceValidator.construct_and_validate_citation(
                selected_rule, doc, source
            )

            if not is_valid:
                logger.error(f"Provenance failure for rule '{entity_name}': {reason}")
                return PolicyQueryResult(
                    requested_entity=entity_name,
                    requested_date=as_of_date,
                    state=PolicyQueryState.UNVERIFIED,
                    explanation=f"Rule exists for '{entity_name}' but provenance is incomplete: {reason}"
                )

            return PolicyQueryResult(
                requested_entity=entity_name,
                requested_date=as_of_date,
                state=PolicyQueryState.FOUND,
                rule=selected_rule,
                effective_from=selected_rule.effective_from,
                effective_to=selected_rule.effective_to,
                verification_status=VerificationStatus.VERIFIED,
                provenance=citation,
                explanation=f"Successfully retrieved verified rule '{rule_code}' active on {as_of_date}."
            )

        primary_rule = active_rules[0]
        status = primary_rule.verification_status

        if status == VerificationStatus.CONFLICT:
            return PolicyQueryResult(
                requested_entity=entity_name,
                requested_date=as_of_date,
                state=PolicyQueryState.CONFLICT,
                verification_status=VerificationStatus.CONFLICT,
                explanation=f"Rule '{rule_code}' is in CONFLICT status on {as_of_date}."
            )
        elif status == VerificationStatus.UNVERIFIED:
            return PolicyQueryResult(
                requested_entity=entity_name,
                requested_date=as_of_date,
                state=PolicyQueryState.UNVERIFIED,
                verification_status=VerificationStatus.UNVERIFIED,
                explanation=f"Rule '{rule_code}' is UNVERIFIED."
            )
        else:
            return PolicyQueryResult(
                requested_entity=entity_name,
                requested_date=as_of_date,
                state=PolicyQueryState.UNKNOWN,
                verification_status=status,
                explanation=f"Rule '{rule_code}' status is {status}."
            )
