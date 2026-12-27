"""
Dak Nivesh Recommendation Engine.
Coordinates the complete end-to-end decision support pipeline:
Citizen Profile -> Hard Eligibility -> Suitability -> Preference Weighting -> Weighted Scoring -> Session Result.
Strictly guarantees:
1. Eligibility != Suitability != Preference
2. INELIGIBLE schemes NEVER enter ranked recommendations.
3. ELIGIBLE + UNSUITABLE schemes are segregated into unsuitable_alternatives.
4. Only ELIGIBLE + SUITABLE schemes are recommended.
5. Zero-inference: No arbitrary constants, complete decision trace.
"""
import logging
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional, List, Dict, Any, Union, Set
import uuid

from schemas.pydantic.common import DecisionState
from src.dak_nivesh.citizen_domain import (
    CitizenProfile,
    CitizenBeliefState,
    EligibilityFilter,
    EligibilityStatus,
    SchemeEligibilityResult,
    CitizenGoal,
    GoalCategory,
    TimeHorizon,
    LiquidityRequirement,
    CitizenPreferences,
    PreferenceCriterion,
    SuitabilityEngine,
    SuitabilityStatus,
    SuitabilityAssessment,
    SchemeSuitabilityRegistry,
    SchemeSuitabilityFactors,
)
from src.dak_nivesh.citizen_domain.scheme_factors import is_scheme_horizon_feasible
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.scoring.criteria_evaluators import CriteriaEvaluator, EvaluatedCriterionScore
from src.dak_nivesh.scoring.weight_normalizer import WeightNormalizer, NormalizedWeightProfile
from src.dak_nivesh.scoring.weighted_scorer import WeightedScorer
from src.dak_nivesh.recommendation_contract.result_models import (
    ScoredSchemeRecommendation,
    RecommendationSessionResult,
    RecommendedCandidate,
    PortfolioAllocation,
    SchemeAllocation,
)
from src.dak_nivesh.citizen_domain.citizen_financial_profile import CitizenFinancialProfile
from src.dak_nivesh.recommendation_contract.financial_adapter import (
    FinancialRecommendationAdapter,
    SchemeFinancialContext,
    FinancialGateResult,
)
from src.dak_nivesh.recommendation_contract.candidate_selector import CandidateSelector
from src.dak_nivesh.recommendation_contract.portfolio_allocator import PortfolioAllocator
from src.dak_nivesh.financial_engine.engine import FinancialOutcomeEngine

from src.dak_nivesh.mcdm import (
    CitizenAHPJudgments,
    AHPPreferenceEngine,
    AHPPreferenceAssessment,
    AHPPreferenceElicitationStatus,
    TOPSSolver,
    TOPSISMatrixResult,
    TOPSISSchemeEvaluation,
)

logger = logging.getLogger("dak_nivesh.recommendation_contract.engine")


class RecommendationEngine:
    """
    Transparent, deterministic recommendation engine for postal schemes.
    Consumes policy KB and temporal engine in strictly read-only mode.
    """

    def __init__(
        self,
        repository: Optional[PolicyRepository] = None,
        engine: Optional[TemporalPolicyEngine] = None,
        schemes_master_path: Optional[Path] = None
    ):
        if repository is None and engine is None:
            raise ValueError("RecommendationEngine requires PolicyRepository or TemporalPolicyEngine")

        if repository is not None and isinstance(repository, TemporalPolicyEngine) and engine is None:
            engine = repository
            repository = None

        if engine is not None:
            self.engine = engine
            self.repository = engine.repository
        else:
            self.repository = repository
            self.engine = TemporalPolicyEngine(repository=repository)

        self.eligibility_filter = EligibilityFilter(
            engine=self.engine,
            schemes_master_path=schemes_master_path
        )
        self.suitability_engine = SuitabilityEngine(
            engine=self.engine,
            schemes_master_path=schemes_master_path
        )
        self.financial_adapter = FinancialRecommendationAdapter()

    @classmethod
    def _identify_material_questions(
        cls,
        missing_questions: List[str],
        citizen: CitizenProfile,
        goal: Optional[CitizenGoal],
        indeterminate_schemes: List[SchemeEligibilityResult],
    ) -> List[str]:
        """
        Identifies material unresolved questions that directly affect statutory eligibility,
        candidate-set membership, or suitability for the citizen's stated goal.

        Enforces strict domain dependencies:
        1. has_girl_child = False: SSA is ineligible; NEVER ask daughter's age or girl child status.
        2. has_girl_child = True and girl_child_age_years is missing: SSA is indeterminate.
           If investing for child or goal is child-focused (or SSA indeterminate), ASK daughter's age.
        3. has_girl_child = None / UNKNOWN: If goal is child-focused, ASK "Do you have a girl child?"
           (Q_SSA_HAS_GIRL_CHILD) first. Do NOT jump to age!
        4. SCSS retirement verification for retired citizens aged 50-59 seeking regular income/retirement.
        5. Core demographic requirements (e.g. age_years).
        """
        material: List[str] = []
        indet_sids = {er.scheme_id for er in indeterminate_schemes}

        is_child_focused = False
        if goal:
            g_val = goal.primary_goal.value if hasattr(goal.primary_goal, "value") else str(goal.primary_goal)
            if g_val == "CHILD_EDUCATION" or getattr(goal, "investing_for", None) == "CHILD":
                is_child_focused = True
        if getattr(citizen, "has_children", None) is True:
            is_child_focused = True

        has_gc = citizen.has_girl_child
        has_only_older_children = (
            (citizen.child_age_years is not None and citizen.child_age_years > 10)
            or (citizen.children_ages and all(a > 10 for a in citizen.children_ages))
        )

        if has_gc is False or has_only_older_children:
            # Case B1 (or older children only): SSA is ineligible/not applicable. NEVER ask girl-child questions.
            pass
        elif has_gc is True:
            # Case B2: User confirmed having a daughter, but her age is missing.
            if ("PO_SSA" in indet_sids or is_child_focused) and citizen.girl_child_age_years is None and not citizen.girl_children_ages:
                material.append("girl_child_age_years")
        else:
            # Case B3: has_girl_child is None / UNKNOWN
            # If goal is child-focused and SSA is indeterminate, ask has_girl_child first
            if is_child_focused and ("PO_SSA" in indet_sids or any("girl_child" in str(q) for q in missing_questions)):
                material.append("has_girl_child")

        # SCSS handling for retirement
        citizen_age = citizen.age_years or 0
        occ = str(getattr(citizen, "occupation_category", "")).upper()
        if "PO_SCSS" in indet_sids:
            if 55 <= citizen_age < 60 and citizen.is_retired_vrs_superannuation_55_plus is None:
                if occ in ("RETIRED", "RETIRED_VRS", "UNKNOWN", "OTHER", "") or (goal and getattr(goal.primary_goal, "value", str(goal.primary_goal)) in ("REGULAR_INCOME", "RETIREMENT", "WEALTH_PRESERVATION")):
                    material.append("is_retired_vrs_superannuation_55_plus")
            if 50 <= citizen_age < 60 and citizen.is_retired_defense_50_plus is None:
                if occ in ("DEFENSE", "DEFENCE", "RETIRED_DEFENSE") or (citizen_age < 55 and occ in ("RETIRED", "UNKNOWN", "OTHER", "")):
                    material.append("is_retired_defense_50_plus")

        # Core demographics
        if citizen.age_years is None and "age_years" in missing_questions:
            material.append("age_years")

        return material

    def evaluate_session(
        self,
        citizen: Union[CitizenBeliefState, CitizenProfile, Dict[str, Any]],
        goal: Optional[CitizenGoal] = None,
        preferences: Optional[CitizenPreferences] = None,
        as_of_date: Optional[date] = None,
        session_id: Optional[str] = None,
        weight_method: str = "BASELINE_WEIGHTED",
        ahp_judgments: Optional[CitizenAHPJudgments] = None,
        ranking_algorithm: Optional[str] = None,
        custom_weight_profile: Optional[NormalizedWeightProfile] = None,
        financial_profile: Optional[CitizenFinancialProfile] = None,
        target_distribution: Optional[Dict[str, float]] = None,
        is_capacity_mode: Optional[bool] = None,
    ) -> RecommendationSessionResult:
        as_of = as_of_date or date.today()
        sid = session_id or f"sess_{uuid.uuid4().hex[:12]}"

        # Validate method and algorithm arguments strictly
        valid_weight_methods = {"BASELINE_WEIGHTED", "AHP_WEIGHTED"}
        if weight_method not in valid_weight_methods:
            raise ValueError(
                f"Invalid weight_method '{weight_method}'. Supported methods: {sorted(list(valid_weight_methods))}"
            )

        valid_ranking_algorithms = {"WEIGHTED_SCORING", "TOPSIS", "DIRECT_TOPSIS"}
        if ranking_algorithm is not None and ranking_algorithm not in valid_ranking_algorithms:
            raise ValueError(
                f"Invalid ranking_algorithm '{ranking_algorithm}'. Supported algorithms: {sorted(list(valid_ranking_algorithms))}"
            )

        # Production defaults:
        # BASELINE_WEIGHTED defaults to TOPSIS (DIRECT_TOPSIS)
        # AHP_WEIGHTED defaults to WEIGHTED_SCORING (AHP_WEIGHTED) unless TOPSIS is explicitly specified
        if ranking_algorithm is None:
            requested_ranking_algorithm = "WEIGHTED_SCORING" if weight_method == "AHP_WEIGHTED" else "TOPSIS"
        else:
            requested_ranking_algorithm = "TOPSIS" if ranking_algorithm in ("TOPSIS", "DIRECT_TOPSIS") else "WEIGHTED_SCORING"

        default_ranking_method = (
            ("AHP_TOPSIS" if requested_ranking_algorithm == "TOPSIS" else "AHP_WEIGHTED")
            if weight_method == "AHP_WEIGHTED"
            else ("DIRECT_TOPSIS" if requested_ranking_algorithm == "TOPSIS" else "WEIGHTED_SCORING")
        )

        logger.info(
            f"Evaluating recommendation session {sid} as of {as_of} "
            f"[weight_method={weight_method}, ranking_algorithm={requested_ranking_algorithm}]"
        )

        # 1. Evaluate Hard Statutory Eligibility across all 27 schemes
        all_eligibility_results = self.eligibility_filter.evaluate_all_schemes(citizen, as_of)

        # Check if age is known. Age is a fundamental statutory prerequisite across Indian small savings schemes.
        normalized_belief = self.eligibility_filter._normalize_belief_state(citizen)
        if not normalized_belief.is_known("age_years") or normalized_belief.get("age_years") is None:
            missing_questions = ["age_years"]
            for er in all_eligibility_results:
                for attr in er.missing_information:
                    if attr not in missing_questions:
                        missing_questions.append(attr)
            return RecommendationSessionResult(
                session_id=sid,
                as_of_policy_date=as_of,
                decision_state=DecisionState.ASK,
                ranked_recommendations=[],
                unsuitable_alternatives=[],
                ineligible_schemes=[],
                indeterminate_schemes=all_eligibility_results,
                active_weights={},
                missing_critical_questions=missing_questions,
                decision_trace={
                    "reason": "Citizen age is unknown. Age is required to verify statutory scheme eligibility.",
                    "missing_attributes": ["age_years"],
                    "ranking_algorithm": requested_ranking_algorithm,
                    "ranking_method": default_ranking_method,
                    "fallback_used": False,
                    "fallback_reason": None,
                },
                ranking_algorithm=requested_ranking_algorithm,
                ranking_method=default_ranking_method,
                fallback_used=False,
                fallback_reason=None,
            )

        eligible_schemes: List[SchemeEligibilityResult] = []
        ineligible_schemes: List[SchemeEligibilityResult] = []
        indeterminate_schemes: List[SchemeEligibilityResult] = []

        for er in all_eligibility_results:
            if er.status == EligibilityStatus.ELIGIBLE:
                eligible_schemes.append(er)
            elif er.status == EligibilityStatus.INELIGIBLE:
                ineligible_schemes.append(er)
            else:
                indeterminate_schemes.append(er)

        # 2. Check candidate eligibility state
        if not eligible_schemes and indeterminate_schemes:
            # Critical citizen attributes are missing preventing any eligibility determination
            missing_questions = list(dict.fromkeys([
                attr for er in indeterminate_schemes for attr in er.missing_information
            ]))
            return RecommendationSessionResult(
                session_id=sid,
                as_of_policy_date=as_of,
                decision_state=DecisionState.ASK,
                ranked_recommendations=[],
                unsuitable_alternatives=[],
                ineligible_schemes=ineligible_schemes,
                indeterminate_schemes=indeterminate_schemes,
                active_weights={},
                missing_critical_questions=missing_questions,
                decision_trace={
                    "reason": "Missing critical demographic attributes prevent statutory eligibility evaluation.",
                    "total_indeterminate": len(indeterminate_schemes),
                    "ranking_algorithm": requested_ranking_algorithm,
                    "ranking_method": default_ranking_method,
                    "fallback_used": False,
                    "fallback_reason": None,
                },
                ranking_algorithm=requested_ranking_algorithm,
                ranking_method=default_ranking_method,
                fallback_used=False,
                fallback_reason=None,
            )

        if not eligible_schemes:
            # Citizen is statutorily disqualified from all schemes
            return RecommendationSessionResult(
                session_id=sid,
                as_of_policy_date=as_of,
                decision_state=DecisionState.ABSTAIN_ESCALATE,
                ranked_recommendations=[],
                unsuitable_alternatives=[],
                ineligible_schemes=ineligible_schemes,
                indeterminate_schemes=indeterminate_schemes,
                active_weights={},
                missing_critical_questions=[],
                decision_trace={
                    "reason": "Citizen is statutorily ineligible for all canonical schemes.",
                    "total_ineligible": len(ineligible_schemes),
                    "ranking_algorithm": requested_ranking_algorithm,
                    "ranking_method": default_ranking_method,
                    "fallback_used": False,
                    "fallback_reason": None,
                },
                ranking_algorithm=requested_ranking_algorithm,
                ranking_method=default_ranking_method,
                fallback_used=False,
                fallback_reason=None,
            )

        # 2b. Evaluate Financial Feasibility Gate across all ELIGIBLE schemes
        if isinstance(citizen, CitizenProfile):
            citizen_domain_profile = citizen
        elif isinstance(citizen, CitizenBeliefState):
            citizen_domain_profile = citizen.to_citizen_profile()
        elif isinstance(citizen, dict):
            citizen_domain_profile = CitizenProfile(**citizen)
        else:
            citizen_domain_profile = CitizenProfile()

        financial_gate_result = self.financial_adapter.evaluate_financial_gate(
            citizen=citizen_domain_profile,
            financial_profile=financial_profile,
            goal=goal,
            eligible_schemes=eligible_schemes,
            target_distribution=target_distribution,
        )
        financially_available_sids = {er.scheme_id for er in financial_gate_result.financially_available_candidates}

        # 3. Evaluate Suitability for all ELIGIBLE schemes
        suitability_by_scheme: Dict[str, SuitabilityAssessment] = {}
        factors_by_scheme: Dict[str, SchemeSuitabilityFactors] = {}
        candidate_rates: List[float] = []

        for er in eligible_schemes:
            s_id = er.scheme_id
            s_name = er.scheme_name
            suit_res = self.suitability_engine.assess_scheme(goal, preferences, s_id, as_of, allow_neutral_defaults=True)
            suitability_by_scheme[s_id] = suit_res

            factors = SchemeSuitabilityRegistry.get_factors(s_id, s_name, self.engine, as_of)
            factors_by_scheme[s_id] = factors
            if factors.interest_rate_nominal is not None:
                candidate_rates.append(factors.interest_rate_nominal)

        min_rate = min(candidate_rates) if candidate_rates else 4.0
        max_rate = max(candidate_rates) if candidate_rates else 8.2

        # 4. Evaluate Criteria Scores for all eligible schemes
        scheme_criteria_scores: Dict[str, Dict[PreferenceCriterion, EvaluatedCriterionScore]] = {}
        uncomputable_reasons: Dict[PreferenceCriterion, str] = {}
        computable_criteria: Set[PreferenceCriterion] = set(PreferenceCriterion)

        for er in eligible_schemes:
            s_id = er.scheme_id
            factors = factors_by_scheme[s_id]
            scores = CriteriaEvaluator.evaluate_scheme_criteria(s_id, factors, goal, min_rate, max_rate)
            scheme_criteria_scores[s_id] = scores

            for crit, ev in scores.items():
                if not ev.is_computable and ev.masking_reason:
                    computable_criteria.discard(crit)
                    uncomputable_reasons[crit] = ev.masking_reason

        # 5. Normalize Preference Weights with Dynamic Criteria Masking
        ahp_assessment: Optional[AHPPreferenceAssessment] = None

        if custom_weight_profile is not None:
            weight_profile = custom_weight_profile
        elif weight_method == "AHP_WEIGHTED":
            if ahp_judgments is None:
                missing_pairs = []
                comp_list = list(computable_criteria)
                for i in range(len(comp_list)):
                    for j in range(i + 1, len(comp_list)):
                        missing_pairs.append((comp_list[i], comp_list[j]))

                missing_prompts = [
                    f"How important is {p[0].value.replace('_', ' ').title()} compared with {p[1].value.replace('_', ' ').title()} (1-9 scale)?"
                    for p in missing_pairs[:5]
                ]
                return RecommendationSessionResult(
                    session_id=sid,
                    as_of_policy_date=as_of,
                    decision_state=DecisionState.ASK,
                    ranked_recommendations=[],
                    unsuitable_alternatives=[],
                    ineligible_schemes=ineligible_schemes,
                    indeterminate_schemes=indeterminate_schemes,
                    active_weights={},
                    missing_critical_questions=[
                        "No AHP pairwise comparisons provided. Please provide pairwise preferences across key decision criteria."
                    ] + missing_prompts,
                    decision_trace={
                        "weight_method": "AHP_WEIGHTED",
                        "ahp_status": AHPPreferenceElicitationStatus.AHP_NEEDS_INPUT.value,
                        "reason": "Missing citizen pairwise comparisons.",
                        "ranking_algorithm": requested_ranking_algorithm,
                        "ranking_method": default_ranking_method,
                        "fallback_used": False,
                        "fallback_reason": None,
                    },
                    weight_method="AHP_WEIGHTED",
                    ahp_consistency_status=AHPPreferenceElicitationStatus.AHP_NEEDS_INPUT.value,
                    missing_pairwise_comparisons=[f"({p[0].value}, {p[1].value})" for p in missing_pairs],
                    ranking_algorithm=requested_ranking_algorithm,
                    ranking_method=default_ranking_method,
                    fallback_used=False,
                    fallback_reason=None,
                )

            # Assess citizen AHP judgments
            ahp_assessment = AHPPreferenceEngine.assess_preferences(
                judgments=ahp_judgments,
                required_criteria=ahp_judgments.criteria if ahp_judgments.criteria else None
            )

            if ahp_assessment.status == AHPPreferenceElicitationStatus.AHP_NEEDS_INPUT:
                return RecommendationSessionResult(
                    session_id=sid,
                    as_of_policy_date=as_of,
                    decision_state=DecisionState.ASK,
                    ranked_recommendations=[],
                    unsuitable_alternatives=[],
                    ineligible_schemes=ineligible_schemes,
                    indeterminate_schemes=indeterminate_schemes,
                    active_weights={},
                    missing_critical_questions=ahp_assessment.clarification_questions,
                    decision_trace={
                        "weight_method": "AHP_WEIGHTED",
                        "ahp_status": AHPPreferenceElicitationStatus.AHP_NEEDS_INPUT.value,
                        "reason": ahp_assessment.diagnostic_explanation,
                        "ranking_algorithm": requested_ranking_algorithm,
                        "ranking_method": default_ranking_method,
                        "fallback_used": False,
                        "fallback_reason": None,
                    },
                    weight_method="AHP_WEIGHTED",
                    ahp_consistency_status=AHPPreferenceElicitationStatus.AHP_NEEDS_INPUT.value,
                    missing_pairwise_comparisons=[f"({p[0].value}, {p[1].value})" for p in ahp_assessment.missing_comparisons],
                    ranking_algorithm=requested_ranking_algorithm,
                    ranking_method=default_ranking_method,
                    fallback_used=False,
                    fallback_reason=None,
                )

            if ahp_assessment.status == AHPPreferenceElicitationStatus.AHP_INCONSISTENT:
                w_res = ahp_assessment.weight_result
                return RecommendationSessionResult(
                    session_id=sid,
                    as_of_policy_date=as_of,
                    decision_state=DecisionState.ASK,
                    ranked_recommendations=[],
                    unsuitable_alternatives=[],
                    ineligible_schemes=ineligible_schemes,
                    indeterminate_schemes=indeterminate_schemes,
                    active_weights={},
                    missing_critical_questions=ahp_assessment.clarification_questions,
                    decision_trace={
                        "weight_method": "AHP_WEIGHTED",
                        "ahp_status": AHPPreferenceElicitationStatus.AHP_INCONSISTENT.value,
                        "reason": ahp_assessment.diagnostic_explanation,
                        "consistency_ratio": w_res.consistency_ratio if w_res else None,
                        "consistency_index": w_res.consistency_index if w_res else None,
                        "lambda_max": w_res.principal_eigenvalue if w_res else None,
                        "ranking_algorithm": requested_ranking_algorithm,
                        "ranking_method": default_ranking_method,
                        "fallback_used": False,
                        "fallback_reason": None,
                    },
                    weight_method="AHP_WEIGHTED",
                    ahp_weights=w_res.weights if w_res else None,
                    ahp_consistency_ratio=w_res.consistency_ratio if w_res else None,
                    ahp_consistency_index=w_res.consistency_index if w_res else None,
                    ahp_lambda_max=w_res.principal_eigenvalue if w_res else None,
                    ahp_consistency_status=AHPPreferenceElicitationStatus.AHP_INCONSISTENT.value,
                    ahp_warnings=w_res.warnings if w_res else [],
                    ranking_algorithm=requested_ranking_algorithm,
                    ranking_method=default_ranking_method,
                    fallback_used=False,
                    fallback_reason=None,
                )

            # AHP_CONSISTENT
            w_res = ahp_assessment.weight_result
            raw_ahp_weights = w_res.weights

            # Apply Dynamic Criteria Masking: mask criteria that are not computable
            active_ahp_criteria = [
                c for c in raw_ahp_weights.keys()
                if c in computable_criteria and c not in uncomputable_reasons
            ]
            masked_criteria = {
                c: uncomputable_reasons.get(c, "Criterion uncomputable for citizen context")
                for c in raw_ahp_weights.keys()
                if c not in active_ahp_criteria
            }

            if not active_ahp_criteria:
                return RecommendationSessionResult(
                    session_id=sid,
                    as_of_policy_date=as_of,
                    decision_state=DecisionState.ASK,
                    ranked_recommendations=[],
                    unsuitable_alternatives=[],
                    ineligible_schemes=ineligible_schemes,
                    indeterminate_schemes=indeterminate_schemes,
                    active_weights={},
                    missing_critical_questions=["None of the AHP-evaluated criteria can be computed for the current citizen context."],
                    decision_trace={
                        "weight_method": "AHP_WEIGHTED",
                        "error": "No computable AHP criteria",
                        "ranking_algorithm": requested_ranking_algorithm,
                        "ranking_method": default_ranking_method,
                        "fallback_used": False,
                        "fallback_reason": None,
                    },
                    weight_method="AHP_WEIGHTED",
                    ahp_weights=raw_ahp_weights,
                    ahp_consistency_status=AHPPreferenceElicitationStatus.AHP_CONSISTENT.value,
                    ranking_algorithm=requested_ranking_algorithm,
                    ranking_method=default_ranking_method,
                    fallback_used=False,
                    fallback_reason=None,
                )

            total_active_raw = sum(raw_ahp_weights[c] for c in active_ahp_criteria)
            normalized_ahp_weights: Dict[PreferenceCriterion, float] = {}
            accum = 0.0
            for idx, c in enumerate(active_ahp_criteria):
                if idx == len(active_ahp_criteria) - 1:
                    w = max(0.0, round(1.0 - accum, 6))
                else:
                    w = round(raw_ahp_weights[c] / total_active_raw, 6) if total_active_raw > 0.0 else round(1.0 / len(active_ahp_criteria), 6)
                    accum += w
                normalized_ahp_weights[c] = w

            original_raw = {c: round(raw_ahp_weights.get(c, 0.0) * 100.0, 4) for c in raw_ahp_weights.keys()}

            weight_profile = NormalizedWeightProfile(
                preference_mode="AHP_DERIVED",
                normalized_weights=normalized_ahp_weights,
                original_raw_weights=original_raw,
                masked_criteria=masked_criteria,
                total_raw_weight=round(total_active_raw * 100.0, 2),
                is_valid=True
            )
        else:
            # Phase 4 Update: Remove SAFETY completely from the TOPSIS decision model.
            # When evaluating with TOPSIS in BASELINE_WEIGHTED (Direct TOPSIS), SAFETY is excluded from criteria and weights.
            if requested_ranking_algorithm == "TOPSIS":
                direct_topsis_criteria = [c for c in computable_criteria if c != PreferenceCriterion.SAFETY]
                weight_profile = WeightNormalizer.normalize_weights(
                    preferences=preferences,
                    computable_criteria=set(direct_topsis_criteria),
                    uncomputable_reasons=uncomputable_reasons,
                    criteria_subset=direct_topsis_criteria,
                )
            else:
                weight_profile = WeightNormalizer.normalize_weights(
                    preferences=preferences,
                    computable_criteria=computable_criteria,
                    uncomputable_reasons=uncomputable_reasons
                )

            # Handle zero-weight case
            if weight_profile.preference_mode == "ALL_ZERO_WEIGHTS":
                return RecommendationSessionResult(
                    session_id=sid,
                    as_of_policy_date=as_of,
                    decision_state=DecisionState.ASK,
                    ranked_recommendations=[],
                    unsuitable_alternatives=[],
                    ineligible_schemes=ineligible_schemes,
                    indeterminate_schemes=indeterminate_schemes,
                    active_weights={},
                    missing_critical_questions=[
                        "All preference weights are zero (0.0). Please specify positive priority weights for key criteria (e.g. Return, Safety, Tax Benefit)."
                    ],
                    decision_trace={
                        "preference_mode": weight_profile.preference_mode,
                        "error": weight_profile.error_message,
                        "ranking_algorithm": requested_ranking_algorithm,
                        "ranking_method": default_ranking_method,
                        "fallback_used": False,
                        "fallback_reason": None,
                    },
                    weight_method="BASELINE_WEIGHTED",
                    ranking_algorithm=requested_ranking_algorithm,
                    ranking_method=default_ranking_method,
                    fallback_used=False,
                    fallback_reason=None,
                )

        # 6. Score all eligible candidate schemes
        scored_candidates: List[ScoredSchemeRecommendation] = []
        for er in eligible_schemes:
            s_id = er.scheme_id
            s_name = er.scheme_name
            cat_id = er.category_id
            suit = suitability_by_scheme[s_id]
            scores = scheme_criteria_scores[s_id]

            rec = WeightedScorer.score_candidate(
                scheme_id=s_id,
                scheme_name=s_name,
                category_id=cat_id,
                eligibility_status=er.status,
                suitability_status=suit.overall_status,
                suitability_reasons=suit.reasons,
                criteria_scores=scores,
                weight_profile=weight_profile,
                provenance=er.provenance
            )
            scored_candidates.append(rec)

        # Attach Phase 2.6 Financial Intelligence context to scored candidate objects
        self.financial_adapter.attach_financial_context(
            scored_candidates=scored_candidates,
            financial_contexts=financial_gate_result.financial_contexts,
        )

        # 6b. If requested_ranking_algorithm == "TOPSIS", compute compromise ranking on eligible candidates
        closeness_coefficients: Dict[str, float] = {}
        ideal_distances: Dict[str, Dict[str, float]] = {}
        topsis_result: Optional[TOPSISMatrixResult] = None
        pos_ideal: Dict[PreferenceCriterion, float] = {}
        neg_ideal: Dict[PreferenceCriterion, float] = {}

        fallback_used = False
        fallback_reason: Optional[str] = None

        if requested_ranking_algorithm == "TOPSIS":
            suitable_eligible_schemes = [
                er for er in financial_gate_result.financially_available_candidates
                if suitability_by_scheme[er.scheme_id].overall_status == SuitabilityStatus.SUITABLE
            ]
            if len(suitable_eligible_schemes) < 2:
                # Valid numerical/data condition: Insufficient candidates for relative Euclidean distance separation (m < 2)
                # D+ = D- = 0 causes C_i = 0/0 indeterminate division. Fallback deterministically to WeightedScorer score.
                fallback_used = True
                fallback_reason = f"Candidate pool size ({len(suitable_eligible_schemes)}) insufficient for relative multi-attribute distance calculation (m < 2). Deterministic fallback to Weighted Scoring."
            else:
                try:
                    active_crit_list = list(weight_profile.normalized_weights.keys())
                    candidate_scores = {
                        er.scheme_id: {
                            c: float(scheme_criteria_scores[er.scheme_id][c].normalized_score)
                            for c in active_crit_list
                        }
                        for er in suitable_eligible_schemes
                    }
                    candidate_names = {er.scheme_id: er.scheme_name for er in suitable_eligible_schemes}

                    topsis_result = TOPSSolver.rank_candidates(
                        candidate_scores=candidate_scores,
                        candidate_names=candidate_names,
                        weights=weight_profile.normalized_weights,
                        active_criteria=active_crit_list,
                    )

                    # Update final_score in scored_candidates for suitable schemes to match TOPSIS C_i * 100.0
                    eval_by_id = {ev.scheme_id: ev for ev in topsis_result.evaluations}
                    for rec in scored_candidates:
                        if rec.scheme_id in eval_by_id:
                            ev = eval_by_id[rec.scheme_id]
                            rec.final_score = ev.final_score
                            closeness_coefficients[rec.scheme_id] = ev.closeness_coefficient
                            ideal_distances[rec.scheme_id] = {
                                "D_plus": ev.distance_positive_ideal,
                                "D_minus": ev.distance_negative_ideal,
                            }
                    pos_ideal = topsis_result.positive_ideal
                    neg_ideal = topsis_result.negative_ideal
                except Exception as e:
                    # Deterministic fallback to WEIGHTED_SCORING only upon genuine execution/numerical failure
                    logger.error(f"TOPSIS execution failure, falling back to WEIGHTED_SCORING: {e}")
                    fallback_used = True
                    fallback_reason = f"TOPSIS execution failed: {type(e).__name__} ({str(e)})"

        if fallback_used:
            effective_ranking_method = "WEIGHTED_SCORING"
            # Re-score using full weighted scoring profile (incorporating full computable criteria)
            full_weighted_profile = WeightNormalizer.normalize_weights(
                preferences=preferences,
                computable_criteria=computable_criteria,
                uncomputable_reasons=uncomputable_reasons
            )
            for rec in scored_candidates:
                full_rec = WeightedScorer.score_candidate(
                    scheme_id=rec.scheme_id,
                    scheme_name=rec.scheme_name,
                    category_id=rec.category_id,
                    eligibility_status=rec.eligibility_status,
                    suitability_status=rec.suitability_status,
                    suitability_reasons=rec.suitability_reasons,
                    criteria_scores=scheme_criteria_scores[rec.scheme_id],
                    weight_profile=full_weighted_profile,
                    provenance=rec.provenance
                )
                rec.final_score = full_rec.final_score
                rec.criterion_breakdown = full_rec.criterion_breakdown
                rec.positive_drivers = full_rec.positive_drivers
                rec.trade_offs = full_rec.trade_offs
        elif requested_ranking_algorithm == "TOPSIS":
            effective_ranking_method = "AHP_TOPSIS" if weight_method == "AHP_WEIGHTED" else "DIRECT_TOPSIS"
        else:
            effective_ranking_method = "AHP_WEIGHTED" if weight_method == "AHP_WEIGHTED" else "WEIGHTED_SCORING"

        # 7. Strictly partition into Ranked Recommendations vs Unsuitable Alternatives
        # INVARIANT: Only ELIGIBLE + FINANCIALLY AVAILABLE + SUITABLE schemes enter ranked_recommendations
        ranked_recs: List[ScoredSchemeRecommendation] = [
            c for c in scored_candidates
            if c.suitability_status == SuitabilityStatus.SUITABLE
            and c.scheme_id in financially_available_sids
        ]
        unsuitable_alts: List[ScoredSchemeRecommendation] = [
            c for c in scored_candidates
            if c.suitability_status != SuitabilityStatus.SUITABLE
            and c.scheme_id in financially_available_sids
        ]

        # Sort both groups descending by final_score with deterministic tie-breaking.
        # For rural residents, prioritize RPLI schemes over PLI schemes on tied scores.
        is_rural = normalized_belief.is_known("is_rural_resident") and normalized_belief.get("is_rural_resident") is True

        def _sort_key(c: ScoredSchemeRecommendation):
            rural_bias = 0
            if is_rural:
                if c.scheme_id.startswith("RPLI_"):
                    rural_bias = -1
                elif c.scheme_id.startswith("PLI_"):
                    rural_bias = 1
            return (-round(c.final_score, 2), rural_bias, c.scheme_id)

        ranked_recs.sort(key=_sort_key)
        for rank_idx, rec in enumerate(ranked_recs, start=1):
            rec.rank = rank_idx

        unsuitable_alts.sort(key=_sort_key)
        for rank_idx, rec in enumerate(unsuitable_alts, start=1):
            rec.rank = rank_idx

        # If no scheme satisfies 100% of preferences without conflict, but eligible + financially available
        # candidates exist that align with the citizen's goal category, evaluate trade-offs and promote top-scored
        # schemes as recommendations with trade-offs.
        # This eliminates the advisory dead-end when citizen preferences clash.
        has_tradeoffs_only = False
        tradeoff_candidates = [
            c for c in unsuitable_alts
            if suitability_by_scheme[c.scheme_id].goal_alignment.status != SuitabilityStatus.UNSUITABLE
        ]
        if not ranked_recs and tradeoff_candidates:
            # 1. Resolve required horizon H_max and preferred duration generically
            max_h: Optional[float] = goal.get_max_required_horizon_years() if goal else None
            pref_duration: Optional[float] = None
            if goal:
                if goal.preferred_duration_years is not None:
                    pref_duration = float(goal.preferred_duration_years)
                elif max_h is not None:
                    pref_duration = max_h

            if max_h is not None:
                # 2. General Partitioning: Horizon-Feasible vs Infeasible Schemes
                # Uses each product's actual contractual maturity, lock-in, and liquidity rules
                horizon_matches: List[ScoredSchemeRecommendation] = []
                duration_tradeoffs: List[ScoredSchemeRecommendation] = []

                for c in tradeoff_candidates:
                    f = factors_by_scheme.get(c.scheme_id)
                    if is_scheme_horizon_feasible(f, max_h):
                        horizon_matches.append(c)
                    else:
                        duration_tradeoffs.append(c)

                # 3. Identify user priority preferences generically
                has_tax_priority = False
                has_income_priority = False
                if preferences:
                    tax_w = preferences.get_weight(PreferenceCriterion.TAX_BENEFIT)
                    p_order = [p.lower() for p in (preferences.priority_order or [])]
                    s_needs = [n.lower() for n in (preferences.selected_needs or [])]
                    if (tax_w is not None and tax_w >= 70.0) or "tax_benefits" in p_order or "tax_saving" in s_needs or "tax" in s_needs:
                        has_tax_priority = True
                    if "regular_income" in p_order or "income" in s_needs or (goal and goal.primary_goal == GoalCategory.REGULAR_INCOME):
                        has_income_priority = True

                # Check if any horizon match offers the desired priority
                hm_has_tax = any(
                    factors_by_scheme.get(c.scheme_id) and factors_by_scheme[c.scheme_id].is_tax_saving_80c
                    for c in horizon_matches
                )
                hm_has_income = any(
                    factors_by_scheme.get(c.scheme_id) and factors_by_scheme[c.scheme_id].has_regular_income
                    for c in horizon_matches
                )

                clashing_tradeoff: Optional[ScoredSchemeRecommendation] = None
                tradeoff_type: Optional[str] = None

                if has_tax_priority and not hm_has_tax:
                    tax_tradeoffs = [
                        c for c in duration_tradeoffs
                        if factors_by_scheme.get(c.scheme_id) and factors_by_scheme[c.scheme_id].is_tax_saving_80c
                    ]
                    if tax_tradeoffs:
                        clashing_tradeoff = sorted(tax_tradeoffs, key=_sort_key)[0]
                        tradeoff_type = "TAX"
                elif has_income_priority and not hm_has_income:
                    income_tradeoffs = [
                        c for c in duration_tradeoffs
                        if factors_by_scheme.get(c.scheme_id) and factors_by_scheme[c.scheme_id].has_regular_income
                    ]
                    if income_tradeoffs:
                        clashing_tradeoff = sorted(income_tradeoffs, key=_sort_key)[0]
                        tradeoff_type = "INCOME"

                if horizon_matches:
                    best_horizon = sorted(horizon_matches, key=_sort_key)[0]
                    if clashing_tradeoff is not None:
                        f_to = factors_by_scheme.get(clashing_tradeoff.scheme_id)
                        to_mat = f_to.statutory_tenure_years if f_to else 5.0

                        if tradeoff_type == "TAX":
                            h_note = (
                                f"[HORIZON] Requires {to_mat:g}-year statutory lock-in "
                                f"(exceeds required {max_h:g}-year horizon) to claim Section 80C tax deduction."
                            )
                            t_note = (
                                f"[TAX_BENEFIT] Matches your {max_h:g}-year investment horizon, "
                                f"but does not qualify for Section 80C tax deduction (postal 80C tax-saving options require a 5-year lock-in which exceeds your required horizon)."
                            )
                        else:
                            h_note = (
                                f"[HORIZON] Requires {to_mat:g}-year statutory lock-in "
                                f"(exceeds required {max_h:g}-year horizon) to provide regular income payout."
                            )
                            t_note = (
                                f"[REGULAR_INCOME] Matches your {max_h:g}-year investment horizon, "
                                f"but provides cumulative return rather than regular periodic payout."
                            )

                        if h_note not in clashing_tradeoff.trade_offs:
                            clashing_tradeoff.trade_offs.insert(0, h_note)
                        if t_note not in best_horizon.trade_offs:
                            best_horizon.trade_offs.insert(0, t_note)

                    # MANDATORY RULE: The actual recommended portfolio MUST NOT contain
                    # any product whose mandatory maturity/lock-in exceeds the user's required horizon.
                    # clashing_tradeoff remains in unsuitable_alts with its informational trade-off note.
                    ranked_recs = sorted(horizon_matches, key=_sort_key)
                else:
                    ranked_recs = []
            else:
                ranked_recs = list(tradeoff_candidates)

            for rank_idx, rec in enumerate(ranked_recs, start=1):
                rec.rank = rank_idx
            unsuitable_alts = [c for c in unsuitable_alts if c not in ranked_recs]
            for rank_idx, rec in enumerate(unsuitable_alts, start=1):
                rec.rank = rank_idx
            has_tradeoffs_only = bool(ranked_recs)

        # 7b. Select 1 -> N Principled Candidate Set
        selected_candidates = CandidateSelector.select_candidates(
            ranked_schemes=ranked_recs,
            citizen=citizen_domain_profile,
            goal=goal,
            preferences=preferences,
            financial_profile=financial_profile,
            factors_by_scheme=factors_by_scheme,
            max_candidates=4,
        )

        # 7c. Portfolio Allocation / Capacity Mode Decision Gate
        total_inv_capital = 0.0
        if financial_profile and financial_profile.available_lump_sum_inr is not None:
            total_inv_capital = float(financial_profile.available_lump_sum_inr)
        elif goal and goal.approximate_investment_amount is not None:
            total_inv_capital = float(goal.approximate_investment_amount)
        elif goal and goal.lump_sum_investment_inr is not None:
            total_inv_capital = float(goal.lump_sum_investment_inr)

        # Check for Phase 2.5 Capacity Mode:
        # If financial_profile was evaluated and target_distribution is None,
        # or if the financial gate indicates capacity mode without explicit target distribution:
        if is_capacity_mode is not None:
            is_cap_mode = is_capacity_mode
        else:
            is_explicit_capacity_eval = (financial_profile is not None and not target_distribution)
            is_cap_mode = financial_gate_result.is_capacity_mode and is_explicit_capacity_eval

        if is_cap_mode:
            # PHASE 2.5 CAPACITY MODE: Strictly enforce no capital deployment
            portfolio_allocation = PortfolioAllocation(
                total_investment_inr=total_inv_capital,
                total_allocated_inr=0.0,
                unallocated_amount_inr=total_inv_capital,
                allocation_status="CAPACITY_MODE",
                allocation_method="CAPACITY_MODE",
                allocation_explanation=(
                    "Capacity Mode: Reports statutory headroom and maximum allocatable capacity "
                    "per scheme without actual capital deployment. Actual deployment requires explicit target distribution."
                ),
                allocations=[],
                policy_assumptions={},
                audit_notes=["Phase 2.5 Capacity Mode: No explicit target distribution provided."],
                is_capacity_mode=True,
            )
            portfolio_financial_summary = None

            # Strictly ensure candidate allocated amounts and percentages remain None
            for cand in selected_candidates:
                cand.allocated_amount_inr = None
                cand.allocation_percentage = None
                cand.allocation_reason = None

        elif target_distribution:
            # PHASE 2.5 EXPLICIT ALLOCATION MODE:
            # Translate MultiSchemeAllocationEngine verified targets into PortfolioAllocation
            alloc_res = financial_gate_result.allocation_result
            explicit_allocs: List[SchemeAllocation] = []
            rec_names_by_id = {r.scheme_id: r.scheme_name for r in ranked_recs}
            for c in selected_candidates:
                rec_names_by_id[c.scheme_id] = c.scheme_name

            if alloc_res:
                for sid, a_item in alloc_res.allocations.items():
                    if a_item.allocated_amount_inr is not None and a_item.allocated_amount_inr > 0:
                        pct = round((a_item.allocated_amount_inr / total_inv_capital) * 100.0, 2) if total_inv_capital > 0 else 0.0
                        explicit_allocs.append(SchemeAllocation(
                            scheme_id=sid,
                            scheme_name=rec_names_by_id.get(sid, sid),
                            role="CORE_PORTFOLIO",
                            allocated_amount_inr=a_item.allocated_amount_inr,
                            allocation_percentage=pct,
                            topsis_score=0.0,
                            allocation_reason=a_item.reason or f"Explicit allocation of ₹{a_item.allocated_amount_inr:,.2f}",
                            constraints_applied=[],
                            primary_driver=f"Explicit target allocation of ₹{a_item.allocated_amount_inr:,.2f}",
                            limiting_factor="Available capital or scheme headroom" if a_item.allocation_status.value == "PARTIALLY_FEASIBLE" else "None",
                            trade_off_considered="Explicit user target distribution",
                        ))
                total_alloc = alloc_res.total_allocated_lump_sum_inr
                unalloc = alloc_res.remaining_unallocated_lump_sum_inr if alloc_res.remaining_unallocated_lump_sum_inr is not None else max(0.0, total_inv_capital - total_alloc)
                status_str = "FULLY_ALLOCATED" if unalloc <= 0.01 else "PARTIALLY_ALLOCATED"
            else:
                total_alloc = sum(target_distribution.values())
                unalloc = max(0.0, total_inv_capital - total_alloc)
                status_str = "FULLY_ALLOCATED" if unalloc <= 0.01 else "PARTIALLY_ALLOCATED"

            portfolio_allocation = PortfolioAllocation(
                total_investment_inr=total_inv_capital,
                total_allocated_inr=total_alloc,
                unallocated_amount_inr=unalloc,
                allocation_status=status_str,
                allocation_method="EXPLICIT_TARGET_ALLOCATION",
                allocation_explanation=f"Deployed ₹{total_alloc:,.2f} across {len(explicit_allocs)} scheme(s) based on explicit target distribution.",
                allocations=explicit_allocs,
                policy_assumptions={},
                audit_notes=["Explicit target distribution supplied and validated against statutory headroom."],
                is_capacity_mode=False,
            )

            fin_outcome_engine = FinancialOutcomeEngine(temporal_engine=self.engine)
            portfolio_financial_summary = fin_outcome_engine.calculate_portfolio_outcome(
                portfolio_allocation=portfolio_allocation,
                investment_date=as_of,
                as_of_date=as_of,
            )

            # Enrich candidates
            alloc_map = {a.scheme_id: a for a in portfolio_allocation.allocations}
            for cand in selected_candidates:
                if cand.scheme_id in alloc_map:
                    a_item = alloc_map[cand.scheme_id]
                    cand.allocated_amount_inr = a_item.allocated_amount_inr
                    cand.allocation_percentage = a_item.allocation_percentage
                    cand.allocation_reason = a_item.allocation_reason
                else:
                    cand.allocated_amount_inr = None
                    cand.allocation_percentage = None
                    cand.allocation_reason = None
        else:
            # Complete Feasible Lump-Sum Universe Candidate Construction:
            # Evaluates all eligible, horizon-feasible, lump-sum-compatible schemes without arbitrary pre-truncation
            all_feasible_candidates = CandidateSelector.build_all_feasible_candidates(
                ranked_schemes=scored_candidates,
                total_amount=total_inv_capital,
                factors_by_scheme=factors_by_scheme,
                goal=goal,
            )

            # Standard questionnaire portfolio allocation (PortfolioAllocator across complete feasible universe)
            portfolio_allocation = PortfolioAllocator.allocate(
                candidates=all_feasible_candidates if all_feasible_candidates else selected_candidates,
                total_capital=total_inv_capital,
                goal=goal,
                preferences=preferences,
                financial_profile=financial_profile,
                factors_by_scheme=factors_by_scheme,
                citizen=citizen_domain_profile,
            )

            # Step 5: Execute Financial Outcome & Projection Calculations
            fin_outcome_engine = FinancialOutcomeEngine(temporal_engine=self.engine)
            portfolio_financial_summary = fin_outcome_engine.calculate_portfolio_outcome(
                portfolio_allocation=portfolio_allocation,
                investment_date=as_of,
                as_of_date=as_of,
            )

            # Synthesize final candidate set for API & UI:
            # 1. Include all actually allocated schemes from the winning portfolio
            # 2. Plus top unallocated trade-off alternative(s) from selected_candidates / ranked_recs up to max_candidates=4
            cands_by_id = {c.scheme_id: c for c in all_feasible_candidates}
            for c in selected_candidates:
                if c.scheme_id not in cands_by_id:
                    cands_by_id[c.scheme_id] = c

            final_candidates: List[RecommendedCandidate] = []
            for a_item in portfolio_allocation.allocations:
                if a_item.allocated_amount_inr > 0:
                    cand = cands_by_id.get(a_item.scheme_id)
                    if cand:
                        cand.allocated_amount_inr = a_item.allocated_amount_inr
                        cand.allocation_percentage = a_item.allocation_percentage
                        cand.allocation_reason = a_item.allocation_reason
                        if cand.role != "HORIZON_MATCH":
                            cand.role = a_item.role
                        final_candidates.append(cand)

            allocated_sids = {c.scheme_id for c in final_candidates}
            for cand in selected_candidates:
                if cand.scheme_id not in allocated_sids and len(final_candidates) < 4:
                    cand.allocated_amount_inr = None
                    cand.allocation_percentage = None
                    cand.allocation_reason = None
                    final_candidates.append(cand)
                    allocated_sids.add(cand.scheme_id)

            for idx, c in enumerate(final_candidates, start=1):
                c.rank = idx

            selected_candidates = final_candidates

        # 8. Collect missing questions and determine final DecisionState
        raw_missing: List[str] = []
        if indeterminate_schemes:
            for er in indeterminate_schemes:
                for attr in er.missing_information:
                    if attr not in raw_missing:
                        raw_missing.append(attr)

        for s_id, suit in suitability_by_scheme.items():
            for f in suit.missing_information:
                if f not in raw_missing:
                    raw_missing.append(f)

        # Clean missing questions based on explicit citizen profile declarations:
        if citizen_domain_profile.has_girl_child is False:
            cleaned_missing = [
                q for q in raw_missing
                if q not in ("girl_child_age_years", "girl_children_ages", "has_girl_child", "Q_SSA_GIRL_CHILD_AGE", "Q_SSA_HAS_GIRL_CHILD")
            ]
        elif citizen_domain_profile.has_girl_child is None:
            cleaned_missing = [
                q for q in raw_missing
                if q not in ("girl_child_age_years", "girl_children_ages", "Q_SSA_GIRL_CHILD_AGE")
            ]
        else:
            cleaned_missing = list(raw_missing)

        material_questions = self._identify_material_questions(
            missing_questions=raw_missing,
            citizen=citizen_domain_profile,
            goal=goal,
            indeterminate_schemes=indeterminate_schemes,
        )

        has_unknown_candidates = any(c.suitability_status == SuitabilityStatus.UNKNOWN for c in scored_candidates)

        if material_questions:
            # A material unresolved question directly affects statutory eligibility, candidate-set membership,
            # financial feasibility, or suitability for the stated goal.
            decision_state = DecisionState.ASK
            missing_questions = material_questions
        elif len(eligible_schemes) == 0:
            # Genuinely no scheme satisfies mandatory statutory eligibility
            decision_state = DecisionState.NO_ELIGIBLE_SCHEMES
            missing_questions = []
        elif (
            len(financial_gate_result.financially_available_candidates) == 0
            or (
                total_inv_capital > 0
                and total_inv_capital < 100.0
                and (not financial_profile or not financial_profile.monthly_contribution_capacity_inr or financial_profile.monthly_contribution_capacity_inr < 100.0)
            )
        ):
            # Statutorily eligible schemes exist, but none is financially feasible
            decision_state = DecisionState.NO_FINANCIALLY_FEASIBLE_SCHEMES
            missing_questions = []
        elif has_tradeoffs_only:
            # Statutorily eligible and financially available, but choices involve trade-offs
            decision_state = DecisionState.ELIGIBLE_WITH_TRADEOFFS
            missing_questions = cleaned_missing
        elif not ranked_recs:
            if cleaned_missing or has_unknown_candidates:
                # Information is missing: ask citizen for clarification
                decision_state = DecisionState.ASK
                missing_questions = cleaned_missing
            else:
                # All attributes are fully known, but all eligible schemes are unsuitable
                decision_state = DecisionState.ABSTAIN_ESCALATE
                missing_questions = []
        else:
            decision_state = DecisionState.RECOMMEND
            missing_questions = cleaned_missing

        # 9. Build Decision Trace
        trace = {
            "rate_universe": {
                "min_rate": min_rate,
                "max_rate": max_rate,
                "normalization": "min_max_linear_scale_0_to_100"
            },
            "weight_profile": {
                "preference_mode": weight_profile.preference_mode,
                "total_raw_weight": weight_profile.total_raw_weight,
                "active_criteria": list(weight_profile.normalized_weights.keys()),
                "masked_criteria": weight_profile.masked_criteria
            },
            "counts": {
                "total_canonical_schemes": len(all_eligibility_results),
                "eligible": len(eligible_schemes),
                "ineligible": len(ineligible_schemes),
                "indeterminate": len(indeterminate_schemes),
                "financially_available": len(financial_gate_result.financially_available_candidates),
                "financially_infeasible": len(financial_gate_result.financially_infeasible_schemes),
                "suitable_recommendations": len(ranked_recs),
                "unsuitable_alternatives": len(unsuitable_alts)
            },
            "ranking_algorithm": requested_ranking_algorithm,
            "ranking_method": effective_ranking_method,
            "fallback_used": fallback_used,
            "fallback_reason": fallback_reason,
        }

        if topsis_result is not None:
            trace["topsis"] = {
                "positive_ideal": topsis_result.positive_ideal,
                "negative_ideal": topsis_result.negative_ideal,
                "candidate_count": topsis_result.candidate_count,
            }

        ahp_w = ahp_assessment.weight_result.weights if ahp_assessment and ahp_assessment.weight_result else None
        ahp_cr = ahp_assessment.weight_result.consistency_ratio if ahp_assessment and ahp_assessment.weight_result else None
        ahp_ci = ahp_assessment.weight_result.consistency_index if ahp_assessment and ahp_assessment.weight_result else None
        ahp_lambda = ahp_assessment.weight_result.principal_eigenvalue if ahp_assessment and ahp_assessment.weight_result else None
        ahp_status_val = ahp_assessment.status.value if ahp_assessment else None
        ahp_warns = ahp_assessment.weight_result.warnings if ahp_assessment and ahp_assessment.weight_result else []

        return RecommendationSessionResult(
            session_id=sid,
            as_of_policy_date=as_of,
            decision_state=decision_state,
            candidates=selected_candidates,
            portfolio_allocation=portfolio_allocation,
            portfolio_financial_summary=portfolio_financial_summary,
            ranked_recommendations=ranked_recs,
            unsuitable_alternatives=unsuitable_alts,
            ineligible_schemes=ineligible_schemes,
            indeterminate_schemes=indeterminate_schemes,
            active_weights=weight_profile.normalized_weights,
            missing_critical_questions=missing_questions,
            decision_trace=trace,
            weight_method=weight_method,
            ahp_weights=ahp_w,
            ahp_consistency_ratio=ahp_cr,
            ahp_consistency_index=ahp_ci,
            ahp_lambda_max=ahp_lambda,
            ahp_consistency_status=ahp_status_val,
            ahp_warnings=ahp_warns,
            ranking_algorithm=requested_ranking_algorithm,
            ranking_method=effective_ranking_method,
            fallback_used=fallback_used,
            fallback_reason=fallback_reason,
            closeness_coefficients=closeness_coefficients,
            ideal_distances=ideal_distances,
            positive_ideal=pos_ideal,
            negative_ideal=neg_ideal,
            financially_infeasible_schemes=financial_gate_result.financially_infeasible_schemes,
            financial_context=financial_gate_result.allocation_result.model_dump() if financial_gate_result.allocation_result else None,
            financial_profile=financial_profile,
            is_capacity_mode=portfolio_allocation.is_capacity_mode if portfolio_allocation else financial_gate_result.is_capacity_mode,
        )
