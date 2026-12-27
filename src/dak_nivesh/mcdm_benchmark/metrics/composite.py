"""
Composite Multi-Criteria Evaluation & Statistical Aggregation.
Combines 6 normalized evaluation dimensions according to the research mandate:
  - Recommendation Quality: 30%
  - Robustness: 20%
  - Explainability: 15%
  - Personalization and Fairness: 15%
  - Computational Efficiency: 10%
  - Operational Reliability: 10%
Calculates 100-point composite index, bootstrap 95% confidence intervals, and paired significance tests.
"""
from dataclasses import dataclass, field
import math
import random
from typing import Dict, List, Tuple, Any

DIMENSION_WEIGHTS = {
    "recommendation_quality": 0.30,
    "robustness": 0.20,
    "explainability": 0.15,
    "personalization_fairness": 0.15,
    "computational_efficiency": 0.10,
    "operational_reliability": 0.10,
}


@dataclass
class AlgorithmDimensionScores:
    """Individual normalized dimension scores [0.0, 1.0]."""
    recommendation_quality: float
    robustness: float
    explainability: float
    personalization_fairness: float
    computational_efficiency: float
    operational_reliability: float
    constraint_compliance_gate: bool = True  # Hard gate


@dataclass
class CompositeScoreResult:
    """Composite score out of 100 with confidence interval."""
    algorithm_key: str
    algorithm_name: str
    dimension_scores: AlgorithmDimensionScores
    composite_score_out_of_100: float
    ci_95_lower: float
    ci_95_upper: float
    rank: int = 1


def calculate_composite_score(
    scores: AlgorithmDimensionScores,
) -> float:
    """Calculates overall score out of 100.0 based on canonical weights."""
    if not scores.constraint_compliance_gate:
        return 0.0  # Fails hard gate

    raw_sum = (
        DIMENSION_WEIGHTS["recommendation_quality"] * scores.recommendation_quality +
        DIMENSION_WEIGHTS["robustness"] * scores.robustness +
        DIMENSION_WEIGHTS["explainability"] * scores.explainability +
        DIMENSION_WEIGHTS["personalization_fairness"] * scores.personalization_fairness +
        DIMENSION_WEIGHTS["computational_efficiency"] * scores.computational_efficiency +
        DIMENSION_WEIGHTS["operational_reliability"] * scores.operational_reliability
    )
    return round(max(0.0, min(100.0, raw_sum * 100.0)), 2)


def compute_bootstrap_confidence_interval(
    scenario_scores: List[float],
    n_resamples: int = 1000,
    alpha: float = 0.05,
    seed: int = 42,
) -> Tuple[float, float]:
    """
    Computes 95% bootstrap confidence interval (percentile method) for scenario scores.
    """
    if not scenario_scores:
        return 0.0, 0.0

    n = len(scenario_scores)
    rng = random.Random(seed)
    bootstrap_means = []

    for _ in range(n_resamples):
        sample = [rng.choice(scenario_scores) for _ in range(n)]
        bootstrap_means.append(sum(sample) / n)

    bootstrap_means.sort()
    lower_idx = int((alpha / 2.0) * n_resamples)
    upper_idx = int((1.0 - alpha / 2.0) * n_resamples)

    ci_lower = round(bootstrap_means[lower_idx], 2)
    ci_upper = round(bootstrap_means[upper_idx], 2)
    return ci_lower, ci_upper


def paired_difference_test(
    scores_a: List[float],
    scores_b: List[float],
) -> Dict[str, Any]:
    """
    Computes paired t-statistic and difference metric between two configurations.
    """
    if len(scores_a) != len(scores_b) or not scores_a:
        return {"mean_difference": 0.0, "t_statistic": 0.0, "is_statistically_significant": False}

    n = len(scores_a)
    diffs = [scores_a[i] - scores_b[i] for i in range(n)]
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1) if n > 1 else 0.0
    std_err = math.sqrt(var_d / n) if var_d > 0.0 else 1e-9

    t_stat = mean_d / std_err
    # For df > 100, two-tailed critical value at alpha=0.05 is ~1.984
    is_sig = abs(t_stat) > 1.984

    return {
        "mean_difference": round(mean_d, 4),
        "t_statistic": round(t_stat, 4),
        "is_statistically_significant": is_sig,
        "sample_size": n,
    }
