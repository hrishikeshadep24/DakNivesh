"""
DakNivesh - Adaptive Question Engine Models (Phase 2.3)

Defines strongly-typed data contracts for adaptive questioning:
- Question priority levels (Statutory Eligibility > Feasibility > Suitability > Explanation)
- Citizen-safe question representations (no internal field names exposed)
- Answer types and choice options
- Evaluation results returning at most ONE next question or NO_MORE_QUESTIONS.
"""

from enum import Enum, IntEnum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class QuestionPriority(IntEnum):
    """
    Conceptual hierarchy of question decision-value:
    Priority 1: Statutory Eligibility (determines legal qualification under scheme rules)
    Priority 2: Financial Capacity (essential financial inputs: lump-sum capital, recurring surplus, holdings)
    Priority 3: Suitability & Ranking (differentiates candidate fit based on citizen preferences)
    Priority 4: Optional Refinement (non-blocking clarifications, allocation intent)
    """
    STATUTORY_ELIGIBILITY = 1
    FINANCIAL_CAPACITY = 2
    MANDATORY_FEASIBILITY = 2  # Backward compatibility alias
    SUITABILITY_RANKING = 3
    OPTIONAL_REFINEMENT = 4
    EXPLANATION_QUALITY = 4   # Backward compatibility alias


class AnswerType(str, Enum):
    """Expected data type for citizen response."""
    INTEGER = "INTEGER"
    FLOAT = "FLOAT"
    BOOLEAN = "BOOLEAN"
    CHOICE = "CHOICE"
    CURRENCY = "CURRENCY"
    TEXT = "TEXT"


class AdaptiveEngineStatus(str, Enum):
    """Overall outcome of the information sufficiency evaluation."""
    NEED_MORE_INFORMATION = "NEED_MORE_INFORMATION"
    NO_MORE_QUESTIONS = "NO_MORE_QUESTIONS"


class QuestionChoice(BaseModel):
    """Pre-defined option for multiple-choice questions."""
    label: str = Field(..., description="Citizen-friendly label for the option")
    value: Any = Field(..., description="Internal value mapped to domain model")
    description: Optional[str] = Field(None, description="Optional clarifying text")


class AdaptiveQuestion(BaseModel):
    """
    Citizen-facing question contract.
    Never exposes internal technical attribute names to the citizen.
    """
    question_id: str = Field(..., description="Stable, unique question identifier (e.g. Q_SSA_GIRL_CHILD_AGE)")
    citizen_text: str = Field(..., description="Clear, plain-language question addressed to citizen")
    help_text: Optional[str] = Field(None, description="Citizen-friendly guidance or statutory context")
    answer_type: AnswerType = Field(..., description="Expected response data type")
    choices: List[QuestionChoice] = Field(default_factory=list, description="List of options for choice-based questions")
    target_model: str = Field(..., description="'profile', 'goal', or 'financial_profile'")
    target_field: str = Field(..., description="Internal attribute name updated by this question")
    priority: QuestionPriority = Field(..., description="Question priority category")
    affected_schemes: List[str] = Field(default_factory=list, description="Canonical scheme IDs influenced by this answer")
    affects_eligibility: bool = Field(False, description="True if answer can change statutory eligibility")
    affects_feasibility: bool = Field(False, description="True if answer can change financial feasibility")
    affects_ranking: bool = Field(False, description="True if answer changes goal suitability/ranking")
    is_optional: bool = Field(False, description="True if citizen can skip this question without blocking")


class AdaptiveEvaluationResult(BaseModel):
    """
    Result of evaluating information sufficiency.
    Guarantees returning at most ONE question when more information is needed.
    """
    status: AdaptiveEngineStatus = Field(..., description="NEED_MORE_INFORMATION or NO_MORE_QUESTIONS")
    next_question: Optional[AdaptiveQuestion] = Field(
        None, description="The single highest-value question to ask next; None if NO_MORE_QUESTIONS"
    )
    internal_reason: Optional[str] = Field(
        None, description="Internal architectural reason why this question was selected (for diagnostics/audit)"
    )
    priority: Optional[QuestionPriority] = Field(
        None, description="Priority level of the selected next question"
    )
    affected_schemes: List[str] = Field(
        default_factory=list, description="Schemes whose evaluation depends on this question"
    )
    evaluated_questions_count: int = Field(
        default=0, description="Total number of candidate questions evaluated"
    )
