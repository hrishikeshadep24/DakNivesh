"""
Dak Nivesh Research Evaluation Models.
Provides strongly typed Pydantic contracts for comprehensive multi-scenario MCDM evaluation:
- ResearchScenario: Structured specification of citizen demographic, goal, preferences, and cohort.
- ScenarioSensitivityResult: Outcome of controlled preference weight perturbation testing.
- AlgorithmAggregateMetrics: Macro-level performance indicators aggregated across all test scenarios.
- ProductionSelectionEvidence: Objective comparative evidence report to guide eventual production algorithm selection.
- ResearchEvaluationBatchResult: Complete cross-scenario benchmark report.

STRICT INVARIANTS:
1. Purely for research, evaluation, and academic publication.
2. Completely isolated from customer-facing RecommendationSessionResult.
3. No fabricated data, no ground-truth claims, no LLM involvement.
"""
from typing import Dict, List, Optional, Any, Union
from pydantic import BaseModel, Field

from src.dak_nivesh.citizen_domain import (
    CitizenProfile,
    CitizenGoal,
    CitizenPreferences,
    PreferenceCriterion,
)
from src.dak_nivesh.mcdm import CitizenAHPJudgments
from src.dak_nivesh.research.comparison_models import (
    ResearchAlgorithmConfiguration,
    ResearchAlgorithmResult,
    ResearchComparisonResult,
)


class ResearchScenario(BaseModel):
    """
    Specification of a realistic, policy-compliant citizen scenario for MCDM evaluation.
    """
    scenario_id: str
    name: str
    description: str
    cohort: str  # e.g., "YOUNG_ACCUMULATOR", "SENIOR_INCOME", "CHILD_EDUCATION", "TAX_PLANNING"
    profile: CitizenProfile
    goal: CitizenGoal
    preferences: Optional[CitizenPreferences] = None
    ahp_judgments: Optional[CitizenAHPJudgments] = None
    as_of_date_str: str = "2024-06-01"
    expected_decision_context: Optional[str] = None
    experimental_classes: List[str] = Field(
        default_factory=lambda: ["RECOMMENDATION"],
        description="One or more experimental categories: 'CORRECTNESS', 'RECOMMENDATION', 'STRESS'"
    )
    intended_purpose: Optional[str] = Field(
        default=None,
        description="Clear scientific or evaluation purpose for this scenario"
    )
    statutory_boundary: Optional[str] = Field(
        default=None,
        description="Name of the statutory policy rule/boundary exercised, if applicable"
    )


class ScenarioSensitivityResult(BaseModel):
    """
    Metrics evaluating the stability of algorithm rankings under controlled preference perturbations.
    """
    algorithm_key: str
    perturbation_level: float = Field(..., description="Perturbation fraction, e.g. 0.05 for +/-5%, 0.10 for +/-10%")
    baseline_winner: str
    perturbed_winner: str
    winner_is_stable: bool
    ranking_is_identical: bool = Field(default=True, description="True if full candidate rank vector was unchanged")
    stability_classification: str = Field(
        default="WINNER_UNCHANGED_RANKS_UNCHANGED",
        description="'WINNER_UNCHANGED_RANKS_UNCHANGED', 'WINNER_UNCHANGED_RANKS_CHANGED', or 'WINNER_CHANGED'"
    )
    average_rank_displacement: float = Field(..., ge=0.0, description="Mean absolute rank shift across candidates")
    median_rank_displacement: float = Field(default=0.0, ge=0.0, description="Median absolute rank shift across candidates")
    max_rank_displacement: int = Field(..., ge=0, description="Maximum single-scheme rank shift")
    displaced_schemes: Dict[str, int] = Field(default_factory=dict, description="Scheme ID -> (perturbed_rank - baseline_rank)")


class AlgorithmAggregateMetrics(BaseModel):
    """
    Aggregated performance indicators for a specific MCDM configuration across the scenario catalog.
    """
    algorithm_key: str
    algorithm_name: str
    total_scenarios_evaluated: int = Field(default=0, ge=0)
    applicable_scenarios_count: int = Field(default=0, ge=0)
    applicability_rate: float = Field(default=0.0, ge=0.0, le=1.0)

    # Winner distribution: Scheme ID -> count of scenarios where it won
    winner_counts: Dict[str, int] = Field(default_factory=dict)
    winner_frequencies: Dict[str, float] = Field(default_factory=dict)

    # Consensus & Agreement
    consensus_agreement_count: int = Field(default=0, ge=0, description="Scenarios where this algorithm agreed with the multi-algorithm consensus winner")
    consensus_agreement_rate: float = Field(default=0.0, ge=0.0, le=1.0)

    # Disagreement & Divergence
    disagreement_count: int = Field(default=0, ge=0, description="Scenarios where this algorithm diverged from the consensus winner")
    disagreement_rate: float = Field(default=0.0, ge=0.0, le=1.0)

    # Stability under perturbation
    sensitivity_evaluations_count: int = Field(default=0, ge=0)
    winner_stability_rate: float = Field(default=0.0, ge=0.0, le=1.0, description="Fraction of perturbation tests where the winner remained invariant")
    full_ranking_stability_rate: float = Field(default=0.0, ge=0.0, le=1.0, description="Fraction of tests where complete ranking remained identical")
    rank_changed_winner_unchanged_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    winner_changed_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    mean_rank_displacement_under_perturbation: float = Field(default=0.0, ge=0.0)
    median_rank_displacement_under_perturbation: float = Field(default=0.0, ge=0.0)

    # Ordinal ranks across all suitable schemes
    average_rank_of_consensus_winner: float = Field(default=0.0, ge=0.0)
    average_rank_all_candidates: float = Field(default=0.0, ge=0.0)
    median_rank_all_candidates: float = Field(default=0.0, ge=0.0)
    mean_spearman_valid_n: Optional[float] = Field(default=None, description="Mean Spearman rho over scenarios with n >= 3")
    mean_kendall_valid_n: Optional[float] = Field(default=None, description="Mean Kendall tau over scenarios with n >= 3")
    mean_top3_jaccard: Optional[float] = Field(default=None, description="Mean Jaccard similarity of Top-3 recommendation sets")

    # Qualitative methodology characteristics
    input_burden: str = Field(default="LOW", description="Citizen preference elicitation burden")
    interpretability: str = Field(default="HIGH", description="Auditability and explainability level")
    computational_complexity: str = Field(default="O(m*n)", description="Asymptotic time complexity")


class ProductionSelectionEvidence(BaseModel):
    """
    Structured comparative evidence synthesis to inform eventual production algorithm selection.
    Provides empirical evidence without asserting unsupported 'objective truth'.
    """
    evaluation_summary: str
    total_scenarios: int
    most_stable_algorithm: Optional[str] = None
    highest_consensus_algorithm: Optional[str] = None
    highest_divergence_algorithm: Optional[str] = None
    notable_methodological_divergences: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Scenarios where algorithms produced distinct winners with explainable trade-offs"
    )
    operational_complexity_notes: Dict[str, str] = Field(default_factory=dict)
    ground_truth_limitation_notice: str = (
        "There is currently no external ground truth proving that any one algorithm is 'correct'. "
        "All metrics reflect empirical stability, consensus, and sensitivity across defined cohorts."
    )
    production_strategy_recommendation: str = (
        "Retain BASELINE_WEIGHTED + WEIGHTED_SCORING as the production default due to 100% applicability, "
        "zero elicitation barrier, high interpretability, and robust performance."
    )


class ResearchEvaluationBatchResult(BaseModel):
    """
    Complete output of a multi-scenario benchmark evaluation run.
    """
    batch_id: str
    evaluation_timestamp: str
    total_scenarios: int
    scenarios_evaluated: List[str] = Field(default_factory=list)
    scenario_comparisons: Dict[str, ResearchComparisonResult] = Field(default_factory=dict)
    scenario_sensitivities: Dict[str, List[ScenarioSensitivityResult]] = Field(default_factory=dict)
    aggregate_metrics: Dict[str, AlgorithmAggregateMetrics] = Field(default_factory=dict)
    selection_evidence: ProductionSelectionEvidence
    fair_comparison_all_passed: bool = True
    candidate_pool_distribution: Dict[str, int] = Field(default_factory=dict)
    divergence_cases: List[Dict[str, Any]] = Field(default_factory=list)
    experiment_manifest: Dict[str, Any] = Field(default_factory=dict)

