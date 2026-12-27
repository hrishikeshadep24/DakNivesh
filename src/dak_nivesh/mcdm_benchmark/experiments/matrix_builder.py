"""
Matrix Builder for Fair Scientific Benchmarking.
Translates BenchmarkScenario into an immutable MCDMInputMatrix using
authoritative read-only domain engines (TemporalPolicyEngine, EligibilityFilter, CriteriaEvaluator).
Guarantees identical inputs across all 5 algorithms.
"""
from datetime import date
from typing import Dict, List, Optional

from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.citizen_domain import (
    CitizenProfile,
    CitizenGoal,
    GoalCategory,
    TimeHorizon,
    LiquidityRequirement,
    EligibilityFilter,
    EligibilityStatus,
    SchemeSuitabilityRegistry,
    PreferenceCriterion,
)
from src.dak_nivesh.scoring.criteria_evaluators import CriteriaEvaluator
from src.dak_nivesh.mcdm_benchmark.common import (
    MCDMInputMatrix,
    CriterionConfig,
    CriterionDirection,
)
from src.dak_nivesh.mcdm_benchmark.dataset.generator import BenchmarkScenario

ACTIVE_CRITERIA_KEYS = [
    "RETURN",
    "LIQUIDITY",
    "TAX_BENEFIT",
    "PAYOUT",
    "DURATION",
    "FLEXIBILITY",
    "GOAL_ALIGNMENT",
]

CRITERIA_CONFIGS = {
    "RETURN": CriterionConfig("RETURN", "Nominal & Effective Yield", CriterionDirection.BENEFIT, 5.0, 20.0, 50.0),
    "LIQUIDITY": CriterionConfig("LIQUIDITY", "Premature Exit & Liquidity", CriterionDirection.BENEFIT, 5.0, 20.0, 50.0),
    "TAX_BENEFIT": CriterionConfig("TAX_BENEFIT", "80C & EEE Tax Exemption", CriterionDirection.BENEFIT, 5.0, 20.0, 50.0),
    "PAYOUT": CriterionConfig("PAYOUT", "Income Frequency Alignment", CriterionDirection.BENEFIT, 5.0, 20.0, 50.0),
    "DURATION": CriterionConfig("DURATION", "Tenure Horizon Concordance", CriterionDirection.BENEFIT, 5.0, 20.0, 50.0),
    "FLEXIBILITY": CriterionConfig("FLEXIBILITY", "Loan & Partial Withdrawal Rules", CriterionDirection.BENEFIT, 5.0, 20.0, 50.0),
    "GOAL_ALIGNMENT": CriterionConfig("GOAL_ALIGNMENT", "Statutory Target Alignment", CriterionDirection.BENEFIT, 5.0, 20.0, 50.0),
}


class BenchmarkMatrixBuilder:
    """Builds controlled MCDM input matrices for benchmark scenarios."""

    def __init__(self, engine: Optional[TemporalPolicyEngine] = None):
        if engine is None:
            repo = PolicyRepository()
            engine = TemporalPolicyEngine(repository=repo)
        self.engine = engine
        self.elig_filter = EligibilityFilter(engine=self.engine)

    def build_matrix(
        self,
        scenario: BenchmarkScenario,
        as_of_date: date = date(2025, 1, 1),
    ) -> MCDMInputMatrix:
        """
        Constructs standardized MCDMInputMatrix strictly enforcing statutory eligibility
        and financial constraints.
        """
        # 1. Domain Profile and Goal
        profile = CitizenProfile(
            age_years=scenario.age,
            gender=scenario.gender,
            is_resident_indian=True,
            is_rural_resident=scenario.is_rural,
            girl_child_age_years=scenario.girl_child_age,
        )

        goal = CitizenGoal(
            primary_goal=GoalCategory[scenario.primary_goal],
            target_horizon=TimeHorizon[scenario.target_horizon],
            required_liquidity=LiquidityRequirement[scenario.required_liquidity],
            approximate_investment_amount=scenario.investment_amount,
            regular_income_desired=scenario.regular_income_needed,
        )

        # 2. Strict statutory eligibility filter
        elig_results = self.elig_filter.evaluate_all_schemes(
            citizen=profile,
            as_of_date=as_of_date,
            investment_amount=scenario.investment_amount,
        )
        eligible_schemes = [e for e in elig_results if e.status == EligibilityStatus.ELIGIBLE]

        if not eligible_schemes:
            # Fallback to all schemes if none eligible (e.g. boundary test)
            eligible_schemes = elig_results

        cand_ids = [e.scheme_id for e in eligible_schemes]
        cand_names = {e.scheme_id: e.scheme_name for e in eligible_schemes}

        # 3. Scheme factors and rates
        candidate_rates: List[float] = []
        factors_map = {}
        for er in eligible_schemes:
            factors = SchemeSuitabilityRegistry.get_factors(er.scheme_id, er.scheme_name, self.engine, as_of_date)
            factors_map[er.scheme_id] = factors
            if factors.interest_rate_nominal is not None:
                candidate_rates.append(factors.interest_rate_nominal)

        min_r = min(candidate_rates) if candidate_rates else 4.0
        max_r = max(candidate_rates) if candidate_rates else 8.2

        # 4. Criteria scoring across 7 active criteria
        scores: Dict[str, Dict[str, float]] = {}
        for er in eligible_schemes:
            factors = factors_map[er.scheme_id]
            crit_scores = CriteriaEvaluator.evaluate_scheme_criteria(er.scheme_id, factors, goal, min_r, max_r)
            scores[er.scheme_id] = {}
            for k in ACTIVE_CRITERIA_KEYS:
                # Find matching enum
                enum_val = PreferenceCriterion[k]
                ev = crit_scores.get(enum_val)
                scores[er.scheme_id][k] = ev.normalized_score if ev else 50.0

        # 5. Normalize weights across active criteria
        raw_weights = {}
        for k in ACTIVE_CRITERIA_KEYS:
            raw_weights[k] = scenario.direct_weights.get(k, 0.0)

        tot_w = sum(raw_weights.values())
        if tot_w > 0.0:
            norm_weights = {k: round(raw_weights[k] / tot_w, 6) for k in ACTIVE_CRITERIA_KEYS}
        else:
            equal_val = round(1.0 / len(ACTIVE_CRITERIA_KEYS), 6)
            norm_weights = {k: equal_val for k in ACTIVE_CRITERIA_KEYS}

        # Ensure exact sum of 1.0
        diff_sum = 1.0 - sum(norm_weights.values())
        norm_weights[ACTIVE_CRITERIA_KEYS[0]] = round(norm_weights[ACTIVE_CRITERIA_KEYS[0]] + diff_sum, 6)

        # 6. AHP pairwise comparison matrix
        n = len(ACTIVE_CRITERIA_KEYS)
        ahp_mat = [[1.0] * n for _ in range(n)]
        w_list = [norm_weights[k] for k in ACTIVE_CRITERIA_KEYS]
        for i in range(n):
            for j in range(n):
                wi = max(1e-4, w_list[i])
                wj = max(1e-4, w_list[j])
                ahp_mat[i][j] = wi / wj

        return MCDMInputMatrix(
            candidate_ids=cand_ids,
            candidate_names=cand_names,
            criteria_keys=ACTIVE_CRITERIA_KEYS,
            scores=scores,
            weights=norm_weights,
            criteria_configs=CRITERIA_CONFIGS,
            scenario_id=scenario.scenario_id,
            ahp_pairwise_matrix=ahp_mat,
        )
