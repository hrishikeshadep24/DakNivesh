"""
MCDM Metrics Suite.
"""
from src.dak_nivesh.mcdm_benchmark.metrics.quality import (
    evaluate_top1_agreement,
    evaluate_top3_relevance,
    evaluate_ndcg_at_3,
    evaluate_pairwise_agreement,
)
from src.dak_nivesh.mcdm_benchmark.metrics.robustness import (
    calculate_kendall_tau,
    perturb_weights,
    evaluate_rank_reversal_on_removal,
    evaluate_weight_perturbation_stability,
)
from src.dak_nivesh.mcdm_benchmark.metrics.explainability import (
    evaluate_criterion_contribution_availability,
    evaluate_decision_trace_completeness,
    evaluate_explanation_driver_alignment,
)
from src.dak_nivesh.mcdm_benchmark.metrics.fairness import (
    calculate_profile_differentiation_entropy,
    evaluate_equivalent_profile_consistency,
    calculate_cohort_parity,
)
from src.dak_nivesh.mcdm_benchmark.metrics.efficiency import (
    calculate_efficiency_metrics,
)
from src.dak_nivesh.mcdm_benchmark.metrics.reliability import (
    evaluate_ranking_result_reliability,
)
from src.dak_nivesh.mcdm_benchmark.metrics.composite import (
    DIMENSION_WEIGHTS,
    AlgorithmDimensionScores,
    CompositeScoreResult,
    calculate_composite_score,
    compute_bootstrap_confidence_interval,
    paired_difference_test,
)

__all__ = [
    "evaluate_top1_agreement",
    "evaluate_top3_relevance",
    "evaluate_ndcg_at_3",
    "evaluate_pairwise_agreement",
    "calculate_kendall_tau",
    "perturb_weights",
    "evaluate_rank_reversal_on_removal",
    "evaluate_weight_perturbation_stability",
    "evaluate_criterion_contribution_availability",
    "evaluate_decision_trace_completeness",
    "evaluate_explanation_driver_alignment",
    "calculate_profile_differentiation_entropy",
    "evaluate_equivalent_profile_consistency",
    "calculate_cohort_parity",
    "calculate_efficiency_metrics",
    "evaluate_ranking_result_reliability",
    "DIMENSION_WEIGHTS",
    "AlgorithmDimensionScores",
    "CompositeScoreResult",
    "calculate_composite_score",
    "compute_bootstrap_confidence_interval",
    "paired_difference_test",
]
