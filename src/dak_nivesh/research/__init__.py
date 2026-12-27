"""
Dak Nivesh Research Package.
Provides dedicated research, evaluation, and experimental tools for comparative
decision analysis across Multi-Criteria Decision-Making (MCDM) algorithms.
Strictly separated from customer-facing recommendation contracts.
"""
from src.dak_nivesh.research.comparison_models import (
    ResearchAlgorithmConfiguration,
    ResearchAlgorithmResult,
    ResearchComparisonResult,
)
from src.dak_nivesh.research.comparison_engine import (
    CANONICAL_RESEARCH_CONFIGURATIONS,
    calculate_spearman_rank_correlation,
    calculate_kendall_tau,
    calculate_top_k_jaccard_similarity,
    ResearchComparisonEngine,
)
from src.dak_nivesh.research.evaluation_models import (
    ResearchScenario,
    ScenarioSensitivityResult,
    AlgorithmAggregateMetrics,
    ProductionSelectionEvidence,
    ResearchEvaluationBatchResult,
)
from src.dak_nivesh.research.scenario_catalog import (
    get_benchmark_scenario_catalog,
    SCENARIO_CATALOG,
    generate_benchmark_coverage_matrix,
    export_benchmark_coverage_matrix,
)
from src.dak_nivesh.research.sensitivity_analyzer import (
    perturb_citizen_preferences,
    SensitivityAnalyzer,
)
from src.dak_nivesh.research.evaluation_engine import ResearchEvaluationEngine
from src.dak_nivesh.research.data_exporter import export_research_artifacts
from src.dak_nivesh.research.explainability_evaluator import (
    ExplainabilityEvaluator,
    ExplainabilityBenchmarkResult,
    ScenarioExplainabilityAudit,
    WeightAblationTrialResult,
    CounterfactualTrialResult,
)

__all__ = [
    "ResearchAlgorithmConfiguration",
    "ResearchAlgorithmResult",
    "ResearchComparisonResult",
    "CANONICAL_RESEARCH_CONFIGURATIONS",
    "calculate_spearman_rank_correlation",
    "calculate_kendall_tau",
    "calculate_top_k_jaccard_similarity",
    "ResearchComparisonEngine",
    "ResearchScenario",
    "ScenarioSensitivityResult",
    "AlgorithmAggregateMetrics",
    "ProductionSelectionEvidence",
    "ResearchEvaluationBatchResult",
    "get_benchmark_scenario_catalog",
    "SCENARIO_CATALOG",
    "generate_benchmark_coverage_matrix",
    "export_benchmark_coverage_matrix",
    "perturb_citizen_preferences",
    "SensitivityAnalyzer",
    "ResearchEvaluationEngine",
    "export_research_artifacts",
    "ExplainabilityEvaluator",
    "ExplainabilityBenchmarkResult",
    "ScenarioExplainabilityAudit",
    "WeightAblationTrialResult",
    "CounterfactualTrialResult",
]
