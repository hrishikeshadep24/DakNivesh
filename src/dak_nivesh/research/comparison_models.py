"""
Dak Nivesh Research Comparison Models.
Provides strongly typed Pydantic contracts for multi-algorithm MCDM experimental comparison:
- ResearchAlgorithmConfiguration (weight_method + ranking_algorithm definition)
- ResearchAlgorithmResult (per-algorithm rankings, scores, closeness, consistency, metrics)
- ResearchComparisonResult (full scenario comparison, rank matrix, score matrix, winner agreement, rank correlations)

STRICT SEPARATION OF CONCERNS:
These models are purely for academic, research, and evaluation analysis.
They must NEVER be mixed into customer-facing RecommendationSessionResult.
"""
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field


class ResearchAlgorithmConfiguration(BaseModel):
    """
    Configuration specification for a specific MCDM recommendation pipeline.
    """
    algorithm_key: str = Field(..., description="Unique slug for this algorithm configuration (e.g. 'WEIGHTED_SCORING', 'AHP_TOPSIS')")
    name: str = Field(..., description="Human-readable display name")
    weight_method: str = Field(..., description="Preference derivation method: BASELINE_WEIGHTED or AHP_WEIGHTED")
    ranking_algorithm: str = Field(..., description="Candidate ranking method: WEIGHTED_SCORING or TOPSIS")
    description: Optional[str] = None


class ResearchAlgorithmResult(BaseModel):
    """
    Execution outcome of a single algorithm configuration on a shared candidate pool.
    """
    configuration: ResearchAlgorithmConfiguration
    is_applicable: bool = Field(default=True, description="True if configuration could execute, False if prerequisites (like AHP) were missing/invalid")
    inapplicability_reason: Optional[str] = None

    # Outcome summary
    winner_scheme_id: Optional[str] = None
    winner_scheme_name: Optional[str] = None
    winner_score: Optional[float] = None
    candidate_count: int = Field(default=0, ge=0)

    # Per-scheme maps
    ranks_by_scheme: Dict[str, int] = Field(default_factory=dict, description="Scheme ID -> Rank (1-based)")
    scores_by_scheme: Dict[str, float] = Field(default_factory=dict, description="Scheme ID -> final display score")
    raw_scores_by_scheme: Dict[str, float] = Field(default_factory=dict, description="Raw mathematical score (e.g. weighted score sum or TOPSIS C_i in [0,1])")
    score_type: str = Field(..., description="'WEIGHTED_SUM_PERCENT' or 'TOPSIS_CLOSENESS_COEFFICIENT'")

    # TOPSIS metrics if applicable
    closeness_coefficients: Dict[str, float] = Field(default_factory=dict)
    ideal_distances: Dict[str, Dict[str, float]] = Field(default_factory=dict)

    # AHP metrics if applicable
    ahp_consistency_ratio: Optional[float] = None
    ahp_consistency_status: Optional[str] = None
    ahp_weights: Dict[str, float] = Field(default_factory=dict)


class ResearchComparisonResult(BaseModel):
    """
    Complete empirical comparison of multiple MCDM algorithms evaluated against the EXACT SAME
    citizen, policy snapshot, eligibility result, suitability partition, and criteria scores.
    """
    scenario_id: str
    scenario_description: Optional[str] = None
    as_of_policy_date: str
    decision_state: str  # RECOMMEND | ASK | ABSTAIN_ESCALATE

    # The common candidate universe evaluated by all algorithms
    eligible_candidate_scheme_ids: List[str] = Field(default_factory=list)
    suitable_candidate_scheme_ids: List[str] = Field(default_factory=list)
    unsuitable_alternative_scheme_ids: List[str] = Field(default_factory=list)
    ineligible_scheme_ids: List[str] = Field(default_factory=list)

    # Individual algorithm results
    algorithm_results: Dict[str, ResearchAlgorithmResult] = Field(default_factory=dict)

    # Comparative synthesis matrices
    winner_by_algorithm: Dict[str, Optional[str]] = Field(default_factory=dict, description="Algorithm key -> Winner scheme ID")
    rank_matrix: Dict[str, Dict[str, Optional[int]]] = Field(
        default_factory=dict, description="Scheme ID -> {Algorithm key -> Rank}"
    )
    score_matrix: Dict[str, Dict[str, Optional[float]]] = Field(
        default_factory=dict, description="Scheme ID -> {Algorithm key -> Display Score}"
    )

    # Comparative evaluation metrics
    winner_agreement_ratio: float = Field(default=0.0, ge=0.0, le=1.0, description="Fraction of applicable algorithms agreeing on the top winner")
    consensus_winner: Optional[str] = Field(default=None, description="Winner agreed upon by plurality/majority, or None if tie")
    pairwise_rank_correlations: Dict[str, Optional[float]] = Field(
        default_factory=dict, description="Key '(algo_a, algo_b)' -> Spearman rank correlation coefficient rho in [-1.0, 1.0], or None if n < 3"
    )
    correlation_diagnostics: Dict[str, str] = Field(
        default_factory=dict, description="Key '(algo_a, algo_b)' -> Statistical validity note, e.g. 'VALID (n=4)', 'LOW_POWER (n=2)', 'NOT_APPLICABLE (n=1)'"
    )
    pairwise_kendall_taus: Dict[str, Optional[float]] = Field(
        default_factory=dict, description="Key '(algo_a, algo_b)' -> Kendall tau correlation coefficient in [-1.0, 1.0], or None if n <= 1"
    )
    kendall_diagnostics: Dict[str, str] = Field(
        default_factory=dict, description="Key '(algo_a, algo_b)' -> Statistical validity note for Kendall tau"
    )
    pairwise_top3_jaccard: Dict[str, float] = Field(
        default_factory=dict, description="Key '(algo_a, algo_b)' -> Jaccard similarity of Top-3 recommendation sets in [0.0, 1.0]"
    )
    rank_displacements: Dict[str, Dict[str, int]] = Field(
        default_factory=dict, description="Key '(algo_a, algo_b)' -> {Scheme ID -> (rank_a - rank_b)}"
    )

    # Metadata & audit
    fair_comparison_verified: bool = Field(
        default=True,
        description="Explicit proof that all algorithms evaluated identical candidate sets and identical criteria scores."
    )
    metadata: Dict[str, Any] = Field(default_factory=dict)
