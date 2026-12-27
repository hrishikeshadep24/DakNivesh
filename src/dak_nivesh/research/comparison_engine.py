"""
Dak Nivesh Research Comparison Engine.
Executes multiple Multi-Criteria Decision-Making (MCDM) recommendation algorithms
against the EXACT SAME evaluated candidate pool, ensuring a scientifically rigorous,
fair comparison for academic research, stability analysis, and evaluation.

STRICT INVARIANTS:
1. Customer vs Research separation: This engine is strictly for internal research/evaluation.
2. Fair comparison: All algorithms receive identical candidate pools, eligibility facts,
   suitability assessments, and criteria scores.
3. Zero inference: Incomplete or inconsistent AHP models are never fabricated or autofixed.
4. Read-only Policy KB: PolicyRepository and TemporalPolicyEngine are never mutated.
5. Zero LLM involvement: All metrics and correlations are deterministic closed-form mathematics.
"""
from collections import Counter
from datetime import date
import logging
import math
from typing import Dict, List, Optional, Any, Union, Tuple, Sequence, Set

from src.dak_nivesh.citizen_domain import (
    CitizenProfile,
    CitizenBeliefState,
    CitizenGoal,
    CitizenPreferences,
)
from src.dak_nivesh.mcdm import CitizenAHPJudgments
from src.dak_nivesh.recommendation_contract import (
    RecommendationEngine,
    RecommendationSessionResult,
)
from src.dak_nivesh.research.comparison_models import (
    ResearchAlgorithmConfiguration,
    ResearchAlgorithmResult,
    ResearchComparisonResult,
)

logger = logging.getLogger("dak_nivesh.research.comparison_engine")

# The 4 Canonical MCDM Research Configurations
CANONICAL_RESEARCH_CONFIGURATIONS: List[ResearchAlgorithmConfiguration] = [
    ResearchAlgorithmConfiguration(
        algorithm_key="WEIGHTED_SCORING",
        name="Weighted Scoring (Baseline Linear)",
        weight_method="BASELINE_WEIGHTED",
        ranking_algorithm="WEIGHTED_SCORING",
        description="Simple Additive Weighting (SAW) using direct normalized user preferences.",
    ),
    ResearchAlgorithmConfiguration(
        algorithm_key="AHP_WEIGHTED",
        name="AHP + Weighted Scoring",
        weight_method="AHP_WEIGHTED",
        ranking_algorithm="WEIGHTED_SCORING",
        description="Simple Additive Weighting using preference weights derived via Analytic Hierarchy Process (AHP).",
    ),
    ResearchAlgorithmConfiguration(
        algorithm_key="DIRECT_TOPSIS",
        name="Direct TOPSIS",
        weight_method="BASELINE_WEIGHTED",
        ranking_algorithm="TOPSIS",
        description="TOPSIS compromise ranking using direct normalized user preferences.",
    ),
    ResearchAlgorithmConfiguration(
        algorithm_key="AHP_TOPSIS",
        name="AHP + TOPSIS (Integrated MCDM)",
        weight_method="AHP_WEIGHTED",
        ranking_algorithm="TOPSIS",
        description="Integrated MCDM pipeline: AHP derived preference weights + TOPSIS compromise ranking.",
    ),
]


def calculate_spearman_rank_correlation(
    ranks_x: Dict[str, int], ranks_y: Dict[str, int]
) -> Tuple[Optional[float], str]:
    """
    Computes Spearman's rank correlation coefficient rho between two ranking sets.
    rho = 1 - (6 * sum(d_i^2)) / (n * (n^2 - 1))
    Where d_i = rank_x(i) - rank_y(i).

    Statistical Safeguards:
    - n == 0 or n == 1: Spearman correlation is mathematically undefined. Returns (None, "NOT_APPLICABLE (n <= 1)").
    - n == 2: Can only take values +/- 1.0 with zero statistical power. Returns (rho, "LOW_POWER (n=2)").
    - n >= 3: Valid non-trivial ranking correlation. Returns (rho, f"VALID (n={n})").
    """
    common_schemes = [s for s in ranks_x if s in ranks_y]
    n = len(common_schemes)
    if n <= 1:
        return None, f"NOT_APPLICABLE (n={n})"

    d_sq_sum = sum((ranks_x[s] - ranks_y[s]) ** 2 for s in common_schemes)
    denom = n * (n ** 2 - 1)
    if denom == 0:
        return None, f"NOT_APPLICABLE (n={n})"

    rho = 1.0 - (6.0 * d_sq_sum) / denom
    # Clamp within [-1.0, 1.0] to guard float rounding
    bounded_rho = round(max(-1.0, min(1.0, rho)), 4)

    if n == 2:
        return bounded_rho, "LOW_POWER (n=2)"
    return bounded_rho, f"VALID (n={n})"


def calculate_kendall_tau(
    ranks_x: Dict[str, int], ranks_y: Dict[str, int]
) -> Tuple[Optional[float], str]:
    """
    Computes Kendall's rank correlation coefficient tau-b between two ranking sets,
    incorporating explicit adjustment for tied ranks.

    tau_b = (P - Q) / sqrt((P + Q + T_x) * (P + Q + U_y))
    Where:
      P   = concordant pairs
      Q   = discordant pairs
      T_x = pairs tied in x but not in y
      U_y = pairs tied in y but not in x

    Statistical Safeguards & Invariants:
    - n <= 1: Mathematically undefined. Returns (None, "NOT_APPLICABLE (n <= 1)").
    - n == 2: Only 1 pair; takes only +/- 1.0 with zero statistical power. Returns (tau, "LOW_POWER (n=2)").
    - n >= 3: Valid non-trivial ranking correlation. Returns (tau, f"VALID (n={n})").
    - If all pairs are tied (denominator == 0): Returns (None, "TIED_DEGENERATE").
    - Result is clamped in [-1.0, 1.0] and rounded to 4 decimal places.

    IMPORTANT STATISTICAL LIMITATION & NOTICE:
    For very small candidate pools (e.g. n = 2, n = 3), Kendall's tau can only assume
    a very small discrete set of values (e.g. for n=2, only {-1.0, 1.0}; for n=3, {-1.0, -0.3333, 0.3333, 1.0}).
    It has extremely low statistical power for small n and must NOT be interpreted as indicating
    statistical significance or recommendation quality. Kendall's tau merely measures the relative
    agreement of pairwise orderings between two algorithms on the same candidate set.
    """
    common_schemes = [s for s in ranks_x if s in ranks_y]
    n = len(common_schemes)
    if n <= 1:
        return None, f"NOT_APPLICABLE (n={n})"

    p = 0
    q = 0
    t_x = 0
    u_y = 0

    for i in range(n):
        s_i = common_schemes[i]
        x_i, y_i = ranks_x[s_i], ranks_y[s_i]
        for j in range(i + 1, n):
            s_j = common_schemes[j]
            x_j, y_j = ranks_x[s_j], ranks_y[s_j]

            dx = x_i - x_j
            dy = y_i - y_j

            if dx == 0 and dy == 0:
                # Tied in both rankings: does not contribute to P, Q, T_x, or U_y
                continue
            elif dx == 0:
                t_x += 1
            elif dy == 0:
                u_y += 1
            elif (dx > 0 and dy > 0) or (dx < 0 and dy < 0):
                p += 1
            else:
                q += 1

    denom_sq = (p + q + t_x) * (p + q + u_y)
    if denom_sq <= 0:
        return None, "TIED_DEGENERATE"

    tau = (p - q) / (denom_sq ** 0.5)
    bounded_tau = round(max(-1.0, min(1.0, tau)), 4)

    if n == 2:
        return bounded_tau, "LOW_POWER (n=2)"
    return bounded_tau, f"VALID (n={n})"


def calculate_top_k_jaccard_similarity(
    recs_a: Union[Sequence[str], Set[str]],
    recs_b: Union[Sequence[str], Set[str]],
    k: int = 3,
) -> float:
    """
    Computes Jaccard set similarity between the Top-K recommendations of two algorithms:
    J(A_K, B_K) = |A_K ∩ B_K| / |A_K ∪ B_K|

    Where A_K = set(recs_a[:k]) and B_K = set(recs_b[:k]).

    CRITICAL METHODOLOGICAL NOTE:
    This metric measures purely un-ordered SET OVERLAP of the Top-K recommendations,
    NOT their internal rank ordering. For rank correlation, use Spearman's rho or Kendall's tau.

    Deterministic Edge-Case Definitions:
    - If both sets are empty (|A_K ∪ B_K| == 0): returns 1.0 (exact agreement on empty set).
    - If one set is empty and the other non-empty: returns 0.0 (complete divergence).
    - If fewer than K items are available: compares the actual returned items (min(len, k)).
    - Result is bounded in [0.0, 1.0] and rounded to 4 decimal places.
    """
    if isinstance(recs_a, (set, frozenset)):
        list_a = list(recs_a)[:k]
    else:
        list_a = list(recs_a)[:k]

    if isinstance(recs_b, (set, frozenset)):
        list_b = list(recs_b)[:k]
    else:
        list_b = list(recs_b)[:k]

    set_a = set(list_a)
    set_b = set(list_b)

    union_len = len(set_a | set_b)
    if union_len == 0:
        return 1.0

    inter_len = len(set_a & set_b)
    return round(inter_len / union_len, 4)


class ResearchComparisonEngine:
    """
    Experimental engine for multi-algorithm MCDM evaluation.
    Wraps RecommendationEngine to execute multiple configurations against the same citizen scenario.
    """

    def __init__(self, recommendation_engine: RecommendationEngine):
        self.recommendation_engine = recommendation_engine

    def compare_scenario(
        self,
        citizen: Union[CitizenBeliefState, CitizenProfile, Dict[str, Any]],
        goal: Optional[CitizenGoal] = None,
        preferences: Optional[CitizenPreferences] = None,
        as_of_date: Optional[date] = None,
        ahp_judgments: Optional[CitizenAHPJudgments] = None,
        scenario_id: Optional[str] = None,
        scenario_description: Optional[str] = None,
        configurations: Optional[List[ResearchAlgorithmConfiguration]] = None,
    ) -> ResearchComparisonResult:
        """
        Executes all configured recommendation algorithms on the citizen scenario,
        extracting and synthesizing multi-algorithm comparative metrics.
        """
        as_of = as_of_date or date.today()
        scen_id = scenario_id or "research_scenario"
        configs = configurations or CANONICAL_RESEARCH_CONFIGURATIONS

        # Step 1: Run each configuration through the RecommendationEngine
        session_results: Dict[str, RecommendationSessionResult] = {}
        algo_results: Dict[str, ResearchAlgorithmResult] = {}

        for cfg in configs:
            try:
                res = self.recommendation_engine.evaluate_session(
                    citizen=citizen,
                    goal=goal,
                    preferences=preferences,
                    as_of_date=as_of,
                    session_id=f"{scen_id}_{cfg.algorithm_key}",
                    weight_method=cfg.weight_method,
                    ranking_algorithm=cfg.ranking_algorithm,
                    ahp_judgments=ahp_judgments,
                )
                session_results[cfg.algorithm_key] = res

                # Check applicability: Did AHP fail due to missing/inconsistent input?
                if cfg.weight_method == "AHP_WEIGHTED" and res.ahp_consistency_status != "AHP_CONSISTENT":
                    algo_results[cfg.algorithm_key] = ResearchAlgorithmResult(
                        configuration=cfg,
                        is_applicable=False,
                        inapplicability_reason=f"AHP status: {res.ahp_consistency_status}. {res.decision_trace.get('reason', '')}",
                        candidate_count=0,
                        ranks_by_scheme={},
                        scores_by_scheme={},
                        raw_scores_by_scheme={},
                        score_type="AHP_NOT_APPLICABLE",
                        ahp_consistency_ratio=res.ahp_consistency_ratio,
                        ahp_consistency_status=res.ahp_consistency_status,
                    )
                    continue

                # Successful execution
                ranks = {rec.scheme_id: rec.rank for rec in res.ranked_recommendations}
                scores = {rec.scheme_id: rec.final_score for rec in res.ranked_recommendations}

                # Raw mathematical scores
                raw_scores: Dict[str, float] = {}
                if cfg.ranking_algorithm == "TOPSIS":
                    score_type = "TOPSIS_CLOSENESS_COEFFICIENT"
                    for rec in res.ranked_recommendations:
                        raw_scores[rec.scheme_id] = res.closeness_coefficients.get(rec.scheme_id, rec.final_score / 100.0)
                else:
                    score_type = "WEIGHTED_SUM_PERCENT"
                    for rec in res.ranked_recommendations:
                        raw_scores[rec.scheme_id] = rec.final_score

                top_winner_id = res.ranked_recommendations[0].scheme_id if res.ranked_recommendations else None
                top_winner_name = res.ranked_recommendations[0].scheme_name if res.ranked_recommendations else None
                top_winner_score = res.ranked_recommendations[0].final_score if res.ranked_recommendations else None

                ahp_weights_str = {c.value: w for c, w in res.ahp_weights.items()} if res.ahp_weights else {}

                algo_results[cfg.algorithm_key] = ResearchAlgorithmResult(
                    configuration=cfg,
                    is_applicable=True,
                    winner_scheme_id=top_winner_id,
                    winner_scheme_name=top_winner_name,
                    winner_score=top_winner_score,
                    candidate_count=len(res.ranked_recommendations),
                    ranks_by_scheme=ranks,
                    scores_by_scheme=scores,
                    raw_scores_by_scheme=raw_scores,
                    score_type=score_type,
                    closeness_coefficients=res.closeness_coefficients,
                    ideal_distances=res.ideal_distances,
                    ahp_consistency_ratio=res.ahp_consistency_ratio,
                    ahp_consistency_status=res.ahp_consistency_status,
                    ahp_weights=ahp_weights_str,
                )

            except Exception as exc:
                logger.error(f"Error executing research configuration {cfg.algorithm_key}: {exc}")
                algo_results[cfg.algorithm_key] = ResearchAlgorithmResult(
                    configuration=cfg,
                    is_applicable=False,
                    inapplicability_reason=str(exc),
                    candidate_count=0,
                    ranks_by_scheme={},
                    scores_by_scheme={},
                    raw_scores_by_scheme={},
                    score_type="ERROR",
                )

        # Step 2: Establish common candidate universe and fair comparison verification
        # Reference session: Choose the first applicable result
        ref_session = next((s for s in session_results.values() if s.ranked_recommendations), None)
        if ref_session is None:
            ref_session = next(iter(session_results.values()))

        eligible_ids = [s.scheme_id for s in ref_session.ranked_recommendations] + [s.scheme_id for s in ref_session.unsuitable_alternatives]
        suitable_ids = [s.scheme_id for s in ref_session.ranked_recommendations]
        unsuitable_ids = [s.scheme_id for s in ref_session.unsuitable_alternatives]
        ineligible_ids = [s.scheme_id for s in ref_session.ineligible_schemes]

        # Fair comparison check: Verify all applicable runs have identical suitable candidates
        fair_comparison = True
        applicable_keys = [k for k, v in algo_results.items() if v.is_applicable]
        for k in applicable_keys:
            if set(algo_results[k].ranks_by_scheme.keys()) != set(suitable_ids):
                fair_comparison = False
                break

        # Step 3: Synthesize Rank & Score Matrices
        winner_by_algo: Dict[str, Optional[str]] = {}
        rank_matrix: Dict[str, Dict[str, Optional[int]]] = {s: {} for s in suitable_ids}
        score_matrix: Dict[str, Dict[str, Optional[float]]] = {s: {} for s in suitable_ids}

        for k in configs:
            key = k.algorithm_key
            res_k = algo_results[key]
            winner_by_algo[key] = res_k.winner_scheme_id

            for s in suitable_ids:
                rank_matrix[s][key] = res_k.ranks_by_scheme.get(s)
                score_matrix[s][key] = res_k.scores_by_scheme.get(s)

        # Step 4: Calculate Comparative Research Metrics
        # A. Winner Agreement
        applicable_winners = [algo_results[k].winner_scheme_id for k in applicable_keys if algo_results[k].winner_scheme_id]
        if applicable_winners:
            counts = Counter(applicable_winners)
            consensus_winner, top_count = counts.most_common(1)[0]
            agreement_ratio = round(top_count / len(applicable_winners), 4)
        else:
            consensus_winner = None
            agreement_ratio = 0.0

        # B. Pairwise Rank Correlations, Kendall's Tau, Top-3 Jaccard & Rank Displacements
        pairwise_correlations: Dict[str, Optional[float]] = {}
        correlation_diagnostics: Dict[str, str] = {}
        pairwise_kendall_taus: Dict[str, Optional[float]] = {}
        kendall_diagnostics: Dict[str, str] = {}
        pairwise_top3_jaccard: Dict[str, float] = {}
        pairwise_displacements: Dict[str, Dict[str, int]] = {}

        for i in range(len(applicable_keys)):
            for j in range(i + 1, len(applicable_keys)):
                k1 = applicable_keys[i]
                k2 = applicable_keys[j]
                pair_key = f"({k1}, {k2})"

                ranks1 = algo_results[k1].ranks_by_scheme
                ranks2 = algo_results[k2].ranks_by_scheme

                rho, diag = calculate_spearman_rank_correlation(ranks1, ranks2)
                pairwise_correlations[pair_key] = rho
                correlation_diagnostics[pair_key] = diag

                tau, kdiag = calculate_kendall_tau(ranks1, ranks2)
                pairwise_kendall_taus[pair_key] = tau
                kendall_diagnostics[pair_key] = kdiag

                # Top-3 recommendations extracted by rank
                top3_k1 = sorted([s for s, r in ranks1.items() if r is not None], key=lambda s: ranks1[s])[:3]
                top3_k2 = sorted([s for s, r in ranks2.items() if r is not None], key=lambda s: ranks2[s])[:3]
                pairwise_top3_jaccard[pair_key] = calculate_top_k_jaccard_similarity(top3_k1, top3_k2, k=3)

                # Displacement: rank in k1 - rank in k2
                displacements = {}
                for s in suitable_ids:
                    if s in ranks1 and s in ranks2:
                        displacements[s] = ranks1[s] - ranks2[s]
                pairwise_displacements[pair_key] = displacements

        return ResearchComparisonResult(
            scenario_id=scen_id,
            scenario_description=scenario_description,
            as_of_policy_date=str(as_of),
            decision_state=ref_session.decision_state.value if hasattr(ref_session.decision_state, "value") else str(ref_session.decision_state),
            eligible_candidate_scheme_ids=eligible_ids,
            suitable_candidate_scheme_ids=suitable_ids,
            unsuitable_alternative_scheme_ids=unsuitable_ids,
            ineligible_scheme_ids=ineligible_ids,
            algorithm_results=algo_results,
            winner_by_algorithm=winner_by_algo,
            rank_matrix=rank_matrix,
            score_matrix=score_matrix,
            winner_agreement_ratio=agreement_ratio,
            consensus_winner=consensus_winner,
            pairwise_rank_correlations=pairwise_correlations,
            correlation_diagnostics=correlation_diagnostics,
            pairwise_kendall_taus=pairwise_kendall_taus,
            kendall_diagnostics=kendall_diagnostics,
            pairwise_top3_jaccard=pairwise_top3_jaccard,
            rank_displacements=pairwise_displacements,
            fair_comparison_verified=fair_comparison,
            metadata={
                "total_configurations_tested": len(configs),
                "applicable_configurations_count": len(applicable_keys),
            },
        )
