"""
Dak Nivesh Recommendation Contract Package.
Contains result models, decision states, and the top-level RecommendationEngine.
"""
from src.dak_nivesh.recommendation_contract.result_models import (
    CriterionContribution,
    ScoredSchemeRecommendation,
    RecommendationSessionResult,
    RecommendedCandidate,
    SchemeAllocation,
    PortfolioAllocation,
)
from src.dak_nivesh.recommendation_contract.portfolio_allocator import (
    PortfolioAllocator,
)
from src.dak_nivesh.recommendation_contract.customer_models import (
    CustomerRecommendationStatus,
    KeyCharacteristic,
    PrimaryRecommendationCard,
    SecondaryAlternativeCard,
    ExcludedSchemeSummary,
    CustomerRecommendationView,
)
from src.dak_nivesh.recommendation_contract.customer_explanation_generator import (
    CustomerExplanationGenerator,
)
from src.dak_nivesh.recommendation_contract.recommendation_engine import (
    RecommendationEngine,
)
from src.dak_nivesh.recommendation_contract.financial_adapter import (
    FinancialRecommendationAdapter,
    SchemeFinancialContext,
    FinancialGateResult,
)
from src.dak_nivesh.recommendation_contract.candidate_selector import (
    CandidateSelector,
)
from src.dak_nivesh.recommendation_contract.grounded_ai_explanation import (
    GroundedAIExplanationEngine,
    GroundedContextBuilder,
    GroundingVerificationGate,
    GroundedExplanationResponse,
)

__all__ = [
    "CriterionContribution",
    "ScoredSchemeRecommendation",
    "RecommendationSessionResult",
    "RecommendedCandidate",
    "SchemeAllocation",
    "PortfolioAllocation",
    "PortfolioAllocator",
    "CustomerRecommendationStatus",
    "KeyCharacteristic",
    "PrimaryRecommendationCard",
    "SecondaryAlternativeCard",
    "ExcludedSchemeSummary",
    "CustomerRecommendationView",
    "CustomerExplanationGenerator",
    "RecommendationEngine",
    "FinancialRecommendationAdapter",
    "SchemeFinancialContext",
    "FinancialGateResult",
    "CandidateSelector",
    "GroundedAIExplanationEngine",
    "GroundedContextBuilder",
    "GroundingVerificationGate",
    "GroundedExplanationResponse",
]


