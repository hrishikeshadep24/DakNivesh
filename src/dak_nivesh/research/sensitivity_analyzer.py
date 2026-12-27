"""
Dak Nivesh MCDM Preference Sensitivity Analyzer.
Provides controlled, mathematically valid preference perturbations (e.g. +/-5%, +/-10%, +/-20%)
to evaluate whether ranking outputs and top winners are stable or hypersensitive.

STRICT INVARIANTS:
1. Valid simplex weights: sum(w_j') == 1.0, w_j' >= 0.0.
2. Controlled deterministic shifts (no pseudo-random noise).
3. Evaluates ranking stability across both direct and AHP-derived weights without altering
   the PolicyRepository, TemporalPolicyEngine, or customer-facing flow.
4. Distinguishes:
   - WINNER_UNCHANGED_RANKS_UNCHANGED (Full stability)
   - WINNER_UNCHANGED_RANKS_CHANGED   (Winner stable, alternative ordering shifted)
   - WINNER_CHANGED                   (Winner reversal / flip)
"""
from statistics import median
from typing import Dict, List, Optional, Tuple
import copy

from src.dak_nivesh.citizen_domain import (
    CitizenProfile,
    CitizenGoal,
    CitizenPreferences,
    PreferenceCriterion,
)
from src.dak_nivesh.mcdm import CitizenAHPJudgments
from src.dak_nivesh.scoring.weight_normalizer import NormalizedWeightProfile
from src.dak_nivesh.recommendation_contract import RecommendationEngine
from src.dak_nivesh.research.comparison_models import ResearchAlgorithmConfiguration
from src.dak_nivesh.research.evaluation_models import ScenarioSensitivityResult


def perturb_citizen_preferences(
    preferences: Optional[CitizenPreferences],
    primary_criterion: PreferenceCriterion,
    delta_fraction: float,
) -> Optional[CitizenPreferences]:
    """
    Applies a controlled directional perturbation to preferences by shifting weight toward or away
    from the primary criterion, re-normalizing across criteria so weights remain non-negative and valid.
    delta_fraction: e.g. +0.05 (+5%) or -0.05 (-5%).
    """
    if preferences is None or not preferences.has_any_preferences:
        return None

    all_criteria = list(PreferenceCriterion)
    current_weights: Dict[PreferenceCriterion, float] = {}
    for c in all_criteria:
        w = preferences.get_weight(c)
        if w is not None and w > 0.0:
            current_weights[c] = float(w)

    if not current_weights:
        return None

    # If primary criterion not in current weights, pick the one with highest weight
    if primary_criterion not in current_weights:
        primary_criterion = max(current_weights.items(), key=lambda x: x[1])[0]

    new_weights = dict(current_weights)
    old_p_val = new_weights[primary_criterion]
    perturbed_p_val = max(0.0, old_p_val * (1.0 + delta_fraction))
    new_weights[primary_criterion] = perturbed_p_val

    max_w = max(new_weights.values())
    if max_w > 100.0:
        scale = 100.0 / max_w
        new_weights = {c: round(w * scale, 2) for c, w in new_weights.items()}

    field_map = {
        PreferenceCriterion.RETURN: "return_priority",
        PreferenceCriterion.SAFETY: "safety_priority",
        PreferenceCriterion.LIQUIDITY: "liquidity_priority",
        PreferenceCriterion.TAX_BENEFIT: "tax_benefit_priority",
        PreferenceCriterion.PAYOUT: "payout_priority",
        PreferenceCriterion.DURATION: "duration_priority",
        PreferenceCriterion.FLEXIBILITY: "flexibility_priority",
        PreferenceCriterion.GOAL_ALIGNMENT: "goal_alignment_priority",
    }

    kwargs = {}
    for crit, val in new_weights.items():
        fname = field_map[crit]
        kwargs[fname] = min(100.0, max(0.0, round(val, 2)))

    return CitizenPreferences(**kwargs)


class SensitivityAnalyzer:
    """
    Analyzes algorithmic ranking stability under controlled preference perturbations.
    Guarantees mathematically rigorous simplex perturbation across all configurations.
    """

    @classmethod
    def perturb_weight_simplex(
        cls,
        weights: Dict[PreferenceCriterion, float],
        primary_criterion: PreferenceCriterion,
        delta: float,
    ) -> Dict[PreferenceCriterion, float]:
        """
        Applies a mathematically valid simplex perturbation to a normalized weight vector (sum=1.0).
        w_k' = clamp(w_k * (1 + delta), 0.0, 1.0)
        w_j' = (1.0 - w_k') * (w_j / sum_{i != k} w_i) for all j != k
        Guarantees:
        1. sum(w') == 1.0
        2. w_i' >= 0.0 for all i
        3. Relative proportions among non-perturbed criteria remain strictly invariant.
        """
        if not weights:
            return {}

        active_criteria = [c for c, w in weights.items() if w > 0.0]
        if not active_criteria:
            return dict(weights)

        if primary_criterion not in active_criteria:
            primary_criterion = max(active_criteria, key=lambda c: weights[c])

        w_k = weights[primary_criterion]
        w_k_prime = max(0.0, min(1.0, w_k * (1.0 + delta)))

        rest_criteria = [c for c in active_criteria if c != primary_criterion]
        rest_sum = sum(weights[c] for c in rest_criteria)
        perturbed: Dict[PreferenceCriterion, float] = {}

        if not rest_criteria or rest_sum <= 1e-9:
            # Degenerate single active criterion case
            for c in weights:
                perturbed[c] = 1.0 if c == primary_criterion else 0.0
            return perturbed

        remaining_budget = max(0.0, 1.0 - w_k_prime)
        accum = 0.0

        perturbed[primary_criterion] = round(w_k_prime, 6)
        accum += perturbed[primary_criterion]

        for idx, c in enumerate(rest_criteria):
            if idx == len(rest_criteria) - 1:
                w_c = round(1.0 - accum, 6)
            else:
                w_c = round(remaining_budget * (weights[c] / rest_sum), 6)
                accum += w_c
            perturbed[c] = max(0.0, w_c)

        for c in weights:
            if c not in perturbed:
                perturbed[c] = 0.0

        return perturbed

    @classmethod
    def evaluate_sensitivity(
        cls,
        rec_engine: RecommendationEngine,
        citizen: CitizenProfile,
        goal: CitizenGoal,
        baseline_preferences: Optional[CitizenPreferences],
        baseline_ahp: Optional[CitizenAHPJudgments],
        as_of_date,
        configuration: ResearchAlgorithmConfiguration,
        baseline_ranks: Dict[str, int],
        perturbation_levels: Optional[List[float]] = None,
    ) -> List[ScenarioSensitivityResult]:
        """
        Executes controlled perturbations at specified fractions (e.g. +0.05, -0.05, +0.10, -0.10)
        and computes winner stability, rank identity, and displacements against baseline ranks.
        """
        levels = perturbation_levels or [0.05, -0.05, 0.10, -0.10]
        results: List[ScenarioSensitivityResult] = []

        if not baseline_ranks:
            return results

        baseline_winner = min(baseline_ranks.items(), key=lambda x: x[1])[0]

        # Execute baseline session to extract the active normalized weights used by this algorithm
        base_session = rec_engine.evaluate_session(
            citizen=citizen,
            goal=goal,
            preferences=baseline_preferences,
            as_of_date=as_of_date,
            weight_method=configuration.weight_method,
            ranking_algorithm=configuration.ranking_algorithm,
            ahp_judgments=baseline_ahp,
        )

        active_weights = base_session.active_weights
        if not active_weights or sum(active_weights.values()) <= 1e-9:
            return results

        # Determine primary criterion (highest active weight)
        primary_crit = max(active_weights.items(), key=lambda x: x[1])[0]

        for p_frac in levels:
            perturbed_weights = cls.perturb_weight_simplex(active_weights, primary_crit, p_frac)

            perturbed_profile = NormalizedWeightProfile(
                preference_mode="PERTURBED_SENSITIVITY",
                normalized_weights=perturbed_weights,
                original_raw_weights={c: round(w * 100.0, 4) for c, w in perturbed_weights.items()},
                masked_criteria={},
                total_raw_weight=100.0,
                is_valid=True,
            )

            try:
                pert_session = rec_engine.evaluate_session(
                    citizen=citizen,
                    goal=goal,
                    as_of_date=as_of_date,
                    ranking_algorithm=configuration.ranking_algorithm,
                    custom_weight_profile=perturbed_profile,
                )

                pert_ranks = {rec.scheme_id: rec.rank for rec in pert_session.ranked_recommendations}
                if not pert_ranks:
                    continue

                perturbed_winner = min(pert_ranks.items(), key=lambda x: x[1])[0]
                winner_stable = (baseline_winner == perturbed_winner)
                ranking_identical = (pert_ranks == baseline_ranks)

                if winner_stable and ranking_identical:
                    classification = "WINNER_UNCHANGED_RANKS_UNCHANGED"
                elif winner_stable and not ranking_identical:
                    classification = "WINNER_UNCHANGED_RANKS_CHANGED"
                else:
                    classification = "WINNER_CHANGED"

                common_schemes = [s for s in baseline_ranks if s in pert_ranks]
                if common_schemes:
                    displacements = {s: pert_ranks[s] - baseline_ranks[s] for s in common_schemes}
                    abs_displacements = [abs(d) for d in displacements.values()]
                    avg_disp = round(sum(abs_displacements) / len(common_schemes), 4)
                    med_disp = round(float(median(abs_displacements)), 4)
                    max_disp = max(abs_displacements)
                else:
                    displacements = {}
                    avg_disp = 0.0
                    med_disp = 0.0
                    max_disp = 0

                results.append(
                    ScenarioSensitivityResult(
                        algorithm_key=configuration.algorithm_key,
                        perturbation_level=p_frac,
                        baseline_winner=baseline_winner,
                        perturbed_winner=perturbed_winner,
                        winner_is_stable=winner_stable,
                        ranking_is_identical=ranking_identical,
                        stability_classification=classification,
                        average_rank_displacement=avg_disp,
                        median_rank_displacement=med_disp,
                        max_rank_displacement=max_disp,
                        displaced_schemes=displacements,
                    )
                )
            except Exception:
                continue

        return results
