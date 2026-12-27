"""
Dak Nivesh: Deterministic Tri-State Rule Evaluator.
Evaluates declarative rule ASTs without dynamic code execution (no eval/exec).
Implements Kleene 3-valued logic (TRUE, FALSE, UNKNOWN).
"""
import logging
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional, Tuple, Union
from schemas.pydantic.rule_models import (
    RuleASTCondition,
    RuleASTExpression,
    TemporalSchemeRuleRecord,
)
from schemas.pydantic.source_models import ProvenanceCitation
from schemas.pydantic.citizen_models import CitizenProfileDomain, CitizenProfileAttributes
from src.dak_nivesh.knowledge.policy_state import RuleEvaluationResult, RuleResultStatus
from src.dak_nivesh.knowledge.exceptions import InvalidRuleExpressionError

logger = logging.getLogger("dak_nivesh.knowledge.rule_evaluator")

# Permitted operators mapping
OP_EQUALS = {"EQ", "equals", "eq"}
OP_NOT_EQUALS = {"NEQ", "not_equals", "neq"}
OP_GREATER_THAN = {"GT", "greater_than", "gt"}
OP_GREATER_THAN_OR_EQUAL = {"GTE", "greater_than_or_equal", "gte"}
OP_LESS_THAN = {"LT", "less_than", "lt"}
OP_LESS_THAN_OR_EQUAL = {"LTE", "less_than_or_equal", "lte"}
OP_IN = {"IN", "in"}
OP_NOT_IN = {"NOT_IN", "not_in"}
OP_BETWEEN = {"BETWEEN", "between"}
OP_EXISTS = {"EXISTS", "exists"}
OP_MISSING = {"MISSING", "missing"}

ALL_VALID_OPERATORS = (
    OP_EQUALS | OP_NOT_EQUALS | OP_GREATER_THAN | OP_GREATER_THAN_OR_EQUAL
    | OP_LESS_THAN | OP_LESS_THAN_OR_EQUAL | OP_IN | OP_NOT_IN | OP_BETWEEN
    | OP_EXISTS | OP_MISSING
)


class DeterministicRuleEvaluator:
    """
    Evaluates declarative eligibility rules against citizen context in strict 3-valued logic.
    Guarantees:
    1. No eval() or exec().
    2. Missing information never treated as FALSE.
    3. Missing attributes are explicitly surfaced for subsequent ASK actions.
    """

    @classmethod
    def extract_field_value(cls, citizen_context: Any, field_name: str) -> Tuple[bool, Any]:
        """
        Extracts a named field from citizen context (dict, CitizenProfileAttributes, or CitizenProfileDomain).
        Returns (is_present, value).
        If value is None or field not present, returns (False, None).
        """
        if citizen_context is None:
            return False, None

        # 1. If citizen_context is a dict
        if isinstance(citizen_context, dict):
            if field_name in citizen_context and citizen_context[field_name] is not None:
                return True, citizen_context[field_name]
            # Check nested 'attributes' dict if present
            if "attributes" in citizen_context and isinstance(citizen_context["attributes"], dict):
                if field_name in citizen_context["attributes"] and citizen_context["attributes"][field_name] is not None:
                    return True, citizen_context["attributes"][field_name]
            return False, None

        # 2. If citizen_context is CitizenProfileDomain
        if isinstance(citizen_context, CitizenProfileDomain):
            # Check in direct attributes
            if hasattr(citizen_context.attributes, field_name):
                val = getattr(citizen_context.attributes, field_name)
                if val is not None:
                    return True, val
            # Check in preferences
            if hasattr(citizen_context.preferences, field_name):
                val = getattr(citizen_context.preferences, field_name)
                if val is not None:
                    return True, val
            return False, None

        # 3. If citizen_context is CitizenProfileAttributes or other BaseModel
        if hasattr(citizen_context, field_name):
            val = getattr(citizen_context, field_name)
            if val is not None:
                return True, val

        return False, None

    @classmethod
    def evaluate_condition(
        cls,
        condition: RuleASTCondition,
        citizen_context: Any
    ) -> Tuple[RuleResultStatus, List[str], str]:
        """
        Evaluates an atomic RuleASTCondition.
        Returns: (RuleResultStatus, missing_attributes_list, explanation_text)
        """
        op = condition.operator
        if op not in ALL_VALID_OPERATORS:
            msg = f"Disallowed or unknown operator '{op}' in rule condition."
            logger.error(msg)
            raise InvalidRuleExpressionError(msg)

        is_present, actual_value = cls.extract_field_value(citizen_context, condition.field)

        # Handling existence checks
        if op in OP_EXISTS:
            if is_present:
                return RuleResultStatus.TRUE, [], f"Field '{condition.field}' exists in profile."
            return RuleResultStatus.FALSE, [], f"Field '{condition.field}' does not exist in profile."

        if op in OP_MISSING:
            if not is_present:
                return RuleResultStatus.TRUE, [], f"Field '{condition.field}' is missing as expected."
            return RuleResultStatus.FALSE, [], f"Field '{condition.field}' is present (not missing)."

        # For all comparison operators: if field is missing/None, return UNKNOWN
        if not is_present:
            return (
                RuleResultStatus.UNKNOWN,
                [condition.field],
                f"Attribute '{condition.field}' is required to evaluate eligibility condition but is missing."
            )

        expected_value = condition.value

        try:
            if op in OP_EQUALS:
                is_match = actual_value == expected_value
            elif op in OP_NOT_EQUALS:
                is_match = actual_value != expected_value
            elif op in OP_GREATER_THAN:
                is_match = actual_value > expected_value
            elif op in OP_GREATER_THAN_OR_EQUAL:
                is_match = actual_value >= expected_value
            elif op in OP_LESS_THAN:
                is_match = actual_value < expected_value
            elif op in OP_LESS_THAN_OR_EQUAL:
                is_match = actual_value <= expected_value
            elif op in OP_IN:
                is_match = actual_value in expected_value
            elif op in OP_NOT_IN:
                is_match = actual_value not in expected_value
            elif op in OP_BETWEEN:
                if not isinstance(expected_value, (list, tuple)) or len(expected_value) != 2:
                    raise InvalidRuleExpressionError(f"Operator BETWEEN requires [min, max] list, got {expected_value}")
                is_match = expected_value[0] <= actual_value <= expected_value[1]
            else:
                raise InvalidRuleExpressionError(f"Unhandled operator {op}")

            res = RuleResultStatus.TRUE if is_match else RuleResultStatus.FALSE
            explanation = (
                f"Condition satisfied: {condition.field} ({actual_value}) {op} {expected_value}"
                if is_match
                else f"Condition NOT satisfied: {condition.field} ({actual_value}) {op} {expected_value}"
            )
            return res, [], explanation

        except TypeError as e:
            logger.error(f"Type mismatch evaluating '{condition.field}': {e}")
            return (
                RuleResultStatus.UNKNOWN,
                [condition.field],
                f"Cannot compare attribute '{condition.field}' value ({type(actual_value)}) with {expected_value} ({type(expected_value)}): {e}"
            )

    @classmethod
    def evaluate_expression(
        cls,
        expression: RuleASTExpression,
        citizen_context: Any
    ) -> Tuple[RuleResultStatus, List[str], str]:
        """
        Evaluates a composite RuleASTExpression using Kleene 3-valued logic.
        Returns: (RuleResultStatus, missing_attributes, explanation)
        """
        logic = expression.logic.upper()
        operand_results: List[Tuple[RuleResultStatus, List[str], str]] = []

        # 1. Evaluate all direct conditions
        for cond in expression.conditions:
            res, missing, exp = cls.evaluate_condition(cond, citizen_context)
            operand_results.append((res, missing, exp))

        # 2. Evaluate all sub-expressions
        for sub_expr in expression.sub_expressions:
            res, missing, exp = cls.evaluate_expression(sub_expr, citizen_context)
            operand_results.append((res, missing, exp))

        if not operand_results:
            return RuleResultStatus.TRUE, [], "Empty expression evaluates to TRUE."

        # Collect missing attributes
        all_missing: List[str] = []
        for _, missing, _ in operand_results:
            for m in missing:
                if m not in all_missing:
                    all_missing.append(m)

        # 3. Apply Kleene 3-Valued Logic
        if logic == "AND":
            # If ANY operand is FALSE -> result is FALSE (Kleene: FALSE AND UNKNOWN = FALSE)
            false_operands = [exp for res, _, exp in operand_results if res == RuleResultStatus.FALSE]
            if false_operands:
                return RuleResultStatus.FALSE, [], "; ".join(false_operands)

            # If ANY operand is UNKNOWN -> result is UNKNOWN
            unknown_operands = [exp for res, _, exp in operand_results if res == RuleResultStatus.UNKNOWN]
            if unknown_operands:
                return RuleResultStatus.UNKNOWN, all_missing, "; ".join(unknown_operands)

            # All operands are TRUE -> result is TRUE
            true_operands = [exp for res, _, exp in operand_results if res == RuleResultStatus.TRUE]
            return RuleResultStatus.TRUE, [], "; ".join(true_operands)

        elif logic == "OR":
            # If ANY operand is TRUE -> result is TRUE (Kleene: TRUE OR UNKNOWN = TRUE)
            true_operands = [exp for res, _, exp in operand_results if res == RuleResultStatus.TRUE]
            if true_operands:
                return RuleResultStatus.TRUE, [], "; ".join(true_operands)

            # If ANY operand is UNKNOWN -> result is UNKNOWN
            unknown_operands = [exp for res, _, exp in operand_results if res == RuleResultStatus.UNKNOWN]
            if unknown_operands:
                return RuleResultStatus.UNKNOWN, all_missing, "; ".join(unknown_operands)

            # All operands are FALSE -> result is FALSE
            false_operands = [exp for res, _, exp in operand_results if res == RuleResultStatus.FALSE]
            return RuleResultStatus.FALSE, [], "; ".join(false_operands)

        elif logic == "NOT":
            if len(operand_results) != 1:
                raise InvalidRuleExpressionError("NOT logic requires exactly one condition or sub-expression.")
            inner_res, inner_missing, inner_exp = operand_results[0]
            if inner_res == RuleResultStatus.TRUE:
                return RuleResultStatus.FALSE, [], f"NOT ({inner_exp})"
            elif inner_res == RuleResultStatus.FALSE:
                return RuleResultStatus.TRUE, [], f"NOT ({inner_exp})"
            else:
                return RuleResultStatus.UNKNOWN, inner_missing, f"NOT ({inner_exp})"

        else:
            raise InvalidRuleExpressionError(f"Unsupported logic connector '{logic}'. Expected AND, OR, or NOT.")

    @classmethod
    def evaluate_rule(
        cls,
        rule_record: TemporalSchemeRuleRecord,
        citizen_context: Any,
        as_of_date: date,
        provenance: Optional[ProvenanceCitation] = None
    ) -> RuleEvaluationResult:
        """
        Public entry point to evaluate a temporal scheme rule against a citizen context.
        """
        rule_identifier = rule_record.rule_code or rule_record.rule_id
        # Log without citizen PII
        logger.info(f"Evaluating rule '{rule_identifier}' as of {as_of_date}")

        # Check temporal validity
        if not rule_record.is_effective_on(as_of_date):
            return RuleEvaluationResult(
                rule_code=rule_identifier,
                result=RuleResultStatus.UNKNOWN,
                explanation=f"Rule '{rule_identifier}' is not legally in effect on evaluation date {as_of_date}.",
                missing_attributes=[],
                provenance=provenance,
                evaluated_at=datetime.now(timezone.utc),
                as_of_policy_date=as_of_date
            )

        status, missing, explanation = cls.evaluate_expression(
            rule_record.condition_expression,
            citizen_context
        )

        # If rule evaluated to FALSE, use custom failure_message if provided
        final_explanation = explanation
        if status == RuleResultStatus.FALSE and rule_record.failure_message:
            final_explanation = f"{rule_record.failure_message} Details: {explanation}"
        elif status == RuleResultStatus.UNKNOWN and rule_record.ask_prompt:
            final_explanation = f"{rule_record.ask_prompt} Details: {explanation}"

        return RuleEvaluationResult(
            rule_code=rule_identifier,
            result=status,
            explanation=final_explanation,
            missing_attributes=missing,
            provenance=provenance,
            evaluated_at=datetime.now(timezone.utc),
            as_of_policy_date=as_of_date
        )
