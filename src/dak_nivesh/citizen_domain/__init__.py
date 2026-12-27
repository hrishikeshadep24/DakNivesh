"""
Dak Nivesh Citizen Domain:
Segregated citizen information models, belief state representation,
deterministic eligibility filtering, goal modeling, preference weights,
scheme suitability factors, and multi-dimensional suitability assessment.
"""
from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile
from src.dak_nivesh.citizen_domain.belief_state import (
    BeliefStatus,
    AttributeBelief,
    CitizenBeliefState,
)
from src.dak_nivesh.citizen_domain.eligibility_filter import (
    EligibilityStatus,
    RuleEvaluationDetail,
    SchemeEligibilityResult,
    CandidatePoolResult,
    EligibilityFilter,
    evaluate_all_27_schemes,
)
from src.dak_nivesh.citizen_domain.goals import (
    GoalCategory,
    TimeHorizon,
    horizon_years_to_category,
    LiquidityRequirement,
    CitizenGoal,
)
from src.dak_nivesh.citizen_domain.preferences import (
    PreferenceCriterion,
    CitizenPreferences,
)
from src.dak_nivesh.citizen_domain.portfolio_requirements import PortfolioRequirements
from src.dak_nivesh.citizen_domain.scheme_factors import (
    PayoutNature,
    SchemeLiquidityLevel,
    SchemeSuitabilityFactors,
    SchemeSuitabilityRegistry,
    CANONICAL_SCHEME_FACTORS,
)
from src.dak_nivesh.citizen_domain.financial_model import (
    ProductFamily,
    ProductType,
    ContributionMode,
    ContributionFrequency,
    LimitScope,
    DepositFinancialProfile,
    InsuranceFinancialProfile,
    PensionFinancialProfile,
    SchemeFinancialProfile,
    CANONICAL_FINANCIAL_PROFILES,
)
from src.dak_nivesh.citizen_domain.citizen_financial_profile import (
    CitizenFinancialProfile,
    ExistingHolding,
    ExistingHoldingSource,
    AccountHoldingConfiguration,
    RegularIncomeRequirement,
)
from src.dak_nivesh.citizen_domain.suitability import (
    SuitabilityStatus,
    DimensionSuitability,
    SuitabilityAssessment,
    SuitabilityEngine,
)

__all__ = [
    # Step 1
    "CitizenProfile",
    "BeliefStatus",
    "AttributeBelief",
    "CitizenBeliefState",
    "EligibilityStatus",
    "RuleEvaluationDetail",
    "SchemeEligibilityResult",
    "CandidatePoolResult",
    "EligibilityFilter",
    "evaluate_all_27_schemes",
    # Step 2: Goals & Horizons
    "GoalCategory",
    "TimeHorizon",
    "horizon_years_to_category",
    "LiquidityRequirement",
    "CitizenGoal",
    # Step 2: Preferences
    "PreferenceCriterion",
    "CitizenPreferences",
    "PortfolioRequirements",
    # Step 2: Scheme Factors
    "PayoutNature",
    "SchemeLiquidityLevel",
    "SchemeSuitabilityFactors",
    "SchemeSuitabilityRegistry",
    "CANONICAL_SCHEME_FACTORS",
    # Step 2: Suitability Assessment
    "SuitabilityStatus",
    "DimensionSuitability",
    "SuitabilityAssessment",
    "SuitabilityEngine",
    # Phase 2.1: Financial / Product Model
    "ProductFamily",
    "ProductType",
    "ContributionMode",
    "ContributionFrequency",
    "LimitScope",
    "DepositFinancialProfile",
    "InsuranceFinancialProfile",
    "PensionFinancialProfile",
    "SchemeFinancialProfile",
    "CANONICAL_FINANCIAL_PROFILES",
    # Phase 2.2: User Financial Profile
    "CitizenFinancialProfile",
    "ExistingHolding",
    "ExistingHoldingSource",
    "AccountHoldingConfiguration",
    "RegularIncomeRequirement",
]
