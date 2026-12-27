"""
Recommendation Quality Metrics for MCDM Benchmarking.
Evaluates:
  1. Top-1 Expert / Reference Agreement
  2. Top-3 Relevance (Jaccard / Set Recall)
  3. NDCG@3 (Normalized Discounted Cumulative Gain at Rank 3)
  4. Pairwise Ranking Agreement
"""
import math
from typing import Dict, List, Set, Tuple
from src.dak_nivesh.mcdm_benchmark.common import MCDMRankingResult
from src.dak_nivesh.mcdm_benchmark.dataset.reference_protocol import ScenarioReferenceGroundTruth


def evaluate_top1_agreement(
    result: MCDMRankingResult,
    ground_truth: ScenarioReferenceGroundTruth,
) -> float:
    """Returns 1.0 if algorithm's Top-1 is in acceptable reference Top-1 set, else 0.0."""
    top1 = result.top_1
    if not top1:
        return 0.0
    return 1.0 if top1 in ground_truth.acceptable_top1_alternatives else 0.0


def evaluate_top3_relevance(
    result: MCDMRankingResult,
    ground_truth: ScenarioReferenceGroundTruth,
) -> float:
    """Computes Jaccard overlap between algorithm Top-3 and reference Top-3 set."""
    alg_top3 = set(result.top_3)
    ref_top3 = set(ground_truth.reference_top3_set)
    if not alg_top3 or not ref_top3:
        return 0.0
    intersection = alg_top3.intersection(ref_top3)
    union = alg_top3.union(ref_top3)
    return len(intersection) / len(union) if union else 0.0


def evaluate_ndcg_at_3(
    result: MCDMRankingResult,
    ground_truth: ScenarioReferenceGroundTruth,
) -> float:
    """
    Computes NDCG@3.
    Relevance grading:
      - 3.0: Primary reference top-1
      - 2.0: Acceptable top-1
      - 1.0: Present in reference top-3
      - 0.0: Outside reference top-3
    """
    alts = result.top_3
    if not alts:
        return 0.0

    def get_rel(sid: str) -> float:
        if sid == ground_truth.primary_reference_top1:
            return 3.0
        if sid in ground_truth.acceptable_top1_alternatives:
            return 2.0
        if sid in ground_truth.reference_top3_set:
            return 1.0
        return 0.0

    # DCG@3
    dcg = 0.0
    for idx, sid in enumerate(alts, start=1):
        rel = get_rel(sid)
        dcg += rel / math.log2(idx + 1)

    # Ideal DCG@3
    # Ideal ranking places primary top-1 first (3.0), then acceptable or top3 (2.0/1.0)
    ideal_rels = sorted([get_rel(s) for s in ground_truth.reference_top3_set], reverse=True)[:3]
    while len(ideal_rels) < 3:
        ideal_rels.append(0.0)

    idcg = sum(r / math.log2(idx + 1) for idx, r in enumerate(ideal_rels, start=1))

    if idcg <= 0.0:
        return 1.0 if dcg <= 0.0 else 0.0

    return min(1.0, max(0.0, round(dcg / idcg, 4)))


def evaluate_pairwise_agreement(
    result: MCDMRankingResult,
    ground_truth: ScenarioReferenceGroundTruth,
) -> float:
    """
    Evaluates pairwise agreement between algorithm ranking and reference hierarchy:
    Primary Top-1 should outrank any scheme outside the reference set.
    """
    ranks = result.ranks_by_scheme
    prim = ground_truth.primary_reference_top1
    if prim not in ranks:
        return 0.0

    prim_rank = ranks[prim]
    comparisons = 0
    concordant = 0

    for sid, r in ranks.items():
        if sid != prim and sid not in ground_truth.acceptable_top1_alternatives:
            comparisons += 1
            if prim_rank < r:  # prim is ranked higher (smaller rank number)
                concordant += 1

    return concordant / comparisons if comparisons > 0 else 1.0
