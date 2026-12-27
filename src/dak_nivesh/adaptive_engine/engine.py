"""
DakNivesh - Adaptive Question Engine (Phase 2.3)

Determines what information is currently known, what critical information is missing,
which missing information has the highest decision impact, and returns at most ONE
next question to ask the citizen, or NO_MORE_QUESTIONS when information is sufficient.

STRICT PRINCIPLES:
1. Zero Technical Exposure: Technical field names are never shown to citizens.
2. Highest Impact Priority: Statutory Eligibility (P1) > Feasibility (P2) > Suitability (P3).
3. At Most One Question: Never returns multiple questions at once.
4. Deterministic & Reproducible: Same input always produces identical question ordering.
5. No TOPSIS or Allocation Logic: Operates solely as an information gathering evaluator.
"""

from datetime import date
from typing import Optional, List, Dict, Any, Tuple

from src.dak_nivesh.adaptive_engine.models import (
    AdaptiveQuestion,
    AdaptiveEvaluationResult,
    AdaptiveEngineStatus,
    QuestionPriority,
)
from src.dak_nivesh.adaptive_engine.registry import (
    CANONICAL_QUESTIONS,
    QuestionDefinition,
)
from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile
from src.dak_nivesh.citizen_domain.goals import CitizenGoal
from src.dak_nivesh.citizen_domain.citizen_financial_profile import CitizenFinancialProfile
from src.dak_nivesh.citizen_domain.eligibility_filter import (
    EligibilityFilter,
    CandidatePoolResult,
)
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository


class AdaptiveQuestionEngine:
    """
    Evaluates citizen profile completeness and provides sequential, single-question
    clarification to unlock deterministic recommendation pathways.
    """

    def __init__(self, engine: Optional[TemporalPolicyEngine] = None):
        self._engine = engine or TemporalPolicyEngine(PolicyRepository())
        self._eligibility_filter = EligibilityFilter(engine=self._engine)

    def evaluate_next_question(
        self,
        citizen: CitizenProfile,
        goal: Optional[CitizenGoal] = None,
        financial_profile: Optional[CitizenFinancialProfile] = None,
        as_of_date: Optional[date] = None,
    ) -> AdaptiveEvaluationResult:
        """
        Evaluates current citizen information and determines the single highest-value
        next question to ask, or returns NO_MORE_QUESTIONS if information is sufficient.
        """
        eval_date = as_of_date or date.today()

        # 1. Run statutory eligibility evaluation to obtain current candidate pool and undetermined schemes.
        # NOTE: We pass investment_amount=None because the Adaptive Question Engine evaluates
        # statutory eligibility only. Financial feasibility and deposit headroom calculations belong
        # to Phase 2.4 (Financial Feasibility / Headroom Engine), not the Adaptive Engine.
        cand_pool: CandidatePoolResult = self._eligibility_filter.evaluate_candidate_pool(
            citizen=citizen,
            as_of_date=eval_date,
            investment_amount=None,
        )

        # 2. Identify all unanswered, decision-relevant candidate questions
        candidate_q_defs: List[QuestionDefinition] = []
        for q_id, q_def in CANONICAL_QUESTIONS.items():
            # If already answered, skip
            if q_def.is_answered(citizen, goal, financial_profile):
                continue
            # If not relevant to current profile / candidate pool, skip
            if not q_def.is_relevant(citizen, goal, financial_profile, cand_pool):
                continue
            candidate_q_defs.append(q_def)

        # Filter candidate questions:
        # Separate material decision questions from optional/non-material refinements
        material_candidates = [
            qd for qd in candidate_q_defs
            if not qd.question.is_optional and qd.question.priority != QuestionPriority.OPTIONAL_REFINEMENT
        ]

        # 3. Stopping Condition:
        # The Adaptive Engine stops when:
        # - no unanswered question remains that is currently known to have material decision impact, OR
        # - all currently relevant clarification questions have been answered, OR
        # - remaining questions are only optional/non-material refinements.
        if not material_candidates:
            return AdaptiveEvaluationResult(
                status=AdaptiveEngineStatus.NO_MORE_QUESTIONS,
                next_question=None,
                internal_reason=(
                    "Clarification complete: all material questions have been answered. "
                    "Remaining questions (if any) are optional refinements."
                ),
                evaluated_questions_count=len(CANONICAL_QUESTIONS),
            )

        # 4. Deterministic Ranking of Candidate Questions
        # Priority Order:
        # a. QuestionPriority (1: Statutory Eligibility, 2: Financial Capacity, 3: Suitability & Ranking)
        # b. Dependency prerequisites (e.g. Q_HAS_CHILDREN before child age, Q_INVESTMENT_AMOUNT before secondary amounts)
        # c. Number of affected schemes (more affected schemes = higher priority)
        # d. Question ID alphabetical tie-breaker
        def _question_sort_key(qd: QuestionDefinition) -> Tuple[int, int, int, str]:
            p = int(qd.question.priority)
            
            # Prerequisite hierarchy:
            # Q_HAS_CHILDREN precedes specific child status questions
            # Q_SSA_HAS_GIRL_CHILD precedes Q_SSA_GIRL_CHILD_AGE
            # Q_INVESTMENT_AMOUNT precedes secondary capacity questions
            prereq_weight = 2
            if qd.question.question_id in ("Q_HAS_CHILDREN", "Q_INVESTMENT_AMOUNT"):
                prereq_weight = 0
            elif qd.question.question_id in ("Q_SSA_HAS_GIRL_CHILD", "Q_SCSS_RETIREMENT_STATUS"):
                prereq_weight = 1

            # More affected schemes = higher priority (negative for descending)
            affected_count = -len(qd.question.affected_schemes)
            
            return (p, prereq_weight, affected_count, qd.question.question_id)

        material_candidates.sort(key=_question_sort_key)

        # 5. Select exactly ONE next question
        selected_q = material_candidates[0]

        return AdaptiveEvaluationResult(
            status=AdaptiveEngineStatus.NEED_MORE_INFORMATION,
            next_question=selected_q.question,
            internal_reason=(
                f"Priority {selected_q.question.priority.name}: Attribute '{selected_q.question.target_field}' "
                f"is required to evaluate {len(selected_q.question.affected_schemes)} affected scheme(s)."
            ),
            priority=selected_q.question.priority,
            affected_schemes=selected_q.question.affected_schemes,
            evaluated_questions_count=len(material_candidates),
        )

    def apply_answer(
        self,
        question_id: str,
        answer: Any,
        citizen: CitizenProfile,
        goal: Optional[CitizenGoal] = None,
        financial_profile: Optional[CitizenFinancialProfile] = None,
    ) -> Tuple[CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile]]:
        """
        Safely validates and applies a citizen answer to the corresponding domain model,
        leaving all unrelated fields completely intact.
        """
        if question_id not in CANONICAL_QUESTIONS:
            raise KeyError(f"Unrecognized question_id '{question_id}'.")

        q_def = CANONICAL_QUESTIONS[question_id]
        return q_def.apply_answer(answer, citizen, goal, financial_profile)
