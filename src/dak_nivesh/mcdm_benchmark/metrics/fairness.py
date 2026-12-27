"""
Personalization and Fairness Metrics for MCDM Benchmarking.
Evaluates:
  1. Profile Differentiation (Normalized Shannon Entropy of Top-1)
  2. Equivalent-Profile Consistency (Determinism on identical inputs)
  3. Cohort Performance Parity (Fairness across demographics)
"""
from collections import Counter
import math
from typing import Dict, List, Set


def calculate_profile_differentiation_entropy(top1_recommendations: List[str]) -> float:
    """
    Computes normalized Shannon entropy of Top-1 scheme distribution.
    H = - sum(p * log2(p)) / log2(K)
    Guards against degenerate monopolar algorithms that always recommend one single scheme.
    """
    if not top1_recommendations:
        return 0.0

    total = len(top1_recommendations)
    counts = Counter(top1_recommendations)
    num_unique = len(counts)

    if num_unique <= 1:
        return 0.0

    entropy = -sum((cnt / total) * math.log2(cnt / total) for cnt in counts.values())
    max_possible_entropy = math.log2(num_unique)

    norm_entropy = entropy / max_possible_entropy if max_possible_entropy > 0.0 else 0.0
    return round(max(0.0, min(1.0, norm_entropy)), 4)


def evaluate_equivalent_profile_consistency(
    ranks_run1: Dict[str, int],
    ranks_run2: Dict[str, int],
) -> float:
    """Returns 1.0 if rankings are identical on identical citizen inputs, else 0.0."""
    return 1.0 if ranks_run1 == ranks_run2 else 0.0


def calculate_cohort_parity(cohort_accuracies: Dict[str, float]) -> float:
    """
    Measures performance parity across demographic cohorts:
    Parity = 1.0 - (max_accuracy - min_accuracy).
    A score of 1.0 indicates zero disparate impact.
    """
    if not cohort_accuracies:
        return 1.0

    vals = list(cohort_accuracies.values())
    gap = max(vals) - min(vals)
    parity = 1.0 - gap
    return round(max(0.0, min(1.0, parity)), 4)
