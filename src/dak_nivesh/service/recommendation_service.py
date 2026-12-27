"""
Dak Nivesh Customer Recommendation Service Facade.
Provides high-level customer-facing methods:
- evaluate_customer_session: Executes full deterministic pipeline via RecommendationEngine and returns CustomerRecommendationView.
- validate_citizen_profile: Validates demographic and statutory citizen inputs.
- get_scheme_details: Retrieves verified statutory facts and suitability characteristics for a scheme.
- list_all_schemes: Lists all 27 canonical postal savings schemes with verified parameters.
- get_policy_catalog_metadata: Exposes point-in-time policy status and source provenance metadata.

Strictly adheres to:
1. Orchestration only: delegates all decision logic to RecommendationEngine.
2. Production default: weight_method="BASELINE_WEIGHTED", ranking_algorithm="WEIGHTED_SCORING".
3. Read-only PolicyRepository & TemporalPolicyEngine.
4. Absolute isolation: zero research fields returned in customer DTOs.
"""
from datetime import date
from typing import Optional, List, Dict, Any, Tuple, Union

from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.citizen_domain import (
    CitizenProfile,
    CitizenBeliefState,
    CitizenGoal,
    CitizenPreferences,
    CitizenFinancialProfile,
    SchemeSuitabilityRegistry,
    SchemeSuitabilityFactors,
    CandidatePoolResult,
)
from src.dak_nivesh.citizen_domain.scheme_factors import (
    CANONICAL_SCHEME_FACTORS,
    PayoutNature,
    SchemeLiquidityLevel,
)
from src.dak_nivesh.recommendation_contract.recommendation_engine import RecommendationEngine
from src.dak_nivesh.recommendation_contract.customer_models import (
    CustomerRecommendationView,
    CustomerRecommendationStatus,
)
from src.dak_nivesh.recommendation_contract.customer_explanation_generator import (
    CustomerExplanationGenerator,
)


class CustomerRecommendationService:
    """
    Customer service facade orchestrating the postal savings recommendation workflow.
    Ensures safe, single-recommendation output for citizens.
    """

    def __init__(
        self,
        repository: Optional[PolicyRepository] = None,
        engine: Optional[TemporalPolicyEngine] = None,
        recommendation_engine: Optional[RecommendationEngine] = None,
    ):
        if recommendation_engine is not None:
            self.rec_engine = recommendation_engine
            self.temporal_engine = recommendation_engine.engine
            self.repository = recommendation_engine.repository
        elif engine is not None:
            self.temporal_engine = engine
            self.repository = engine.repository
            self.rec_engine = RecommendationEngine(engine=engine)
        elif repository is not None:
            self.repository = repository
            self.temporal_engine = TemporalPolicyEngine(repository=repository)
            self.rec_engine = RecommendationEngine(repository=repository)
        else:
            raise ValueError("CustomerRecommendationService requires PolicyRepository, TemporalPolicyEngine, or RecommendationEngine")

    def evaluate_customer_session(
        self,
        citizen: Union[CitizenBeliefState, CitizenProfile, Dict[str, Any]],
        goal: Optional[CitizenGoal] = None,
        preferences: Optional[CitizenPreferences] = None,
        as_of_date: Optional[date] = None,
        session_id: Optional[str] = None,
        max_secondary_alternatives: int = 3,
        ranking_algorithm: str = "TOPSIS",
        financial_profile: Optional[CitizenFinancialProfile] = None,
        target_distribution: Optional[Dict[str, float]] = None,
        is_capacity_mode: Optional[bool] = None,
    ) -> CustomerRecommendationView:
        """
        Executes end-to-end recommendation pipeline and returns a citizen-safe CustomerRecommendationView.
        Production default: BASELINE_WEIGHTED + DIRECT_TOPSIS.
        """
        as_of = as_of_date or date.today()

        # Execute internal pipeline using production defaults (DIRECT_TOPSIS)
        # Customer view default: is_capacity_mode is False unless explicitly specified
        cap_mode = is_capacity_mode if is_capacity_mode is not None else False
        session_result = self.rec_engine.evaluate_session(
            citizen=citizen,
            goal=goal,
            preferences=preferences,
            as_of_date=as_of,
            session_id=session_id,
            weight_method="BASELINE_WEIGHTED",
            ranking_algorithm=ranking_algorithm,
            target_distribution=target_distribution,
            financial_profile=financial_profile,
            is_capacity_mode=cap_mode,
        )

        # Generate customer view via explanation generator
        return CustomerExplanationGenerator.generate_view(
            result=session_result,
            engine=self.temporal_engine,
            goal=goal,
            max_secondary_alternatives=max_secondary_alternatives,
        )

    def validate_citizen_profile(
        self,
        profile_data: Union[CitizenProfile, Dict[str, Any]]
    ) -> Tuple[bool, List[str]]:
        """
        Validates a citizen profile against demographic constraints and Pydantic rules.
        Returns (is_valid, validation_errors_or_notes).
        """
        if isinstance(profile_data, CitizenProfile):
            # Already validated by Pydantic
            errors: List[str] = []
            if profile_data.age_years is None:
                errors.append("age_years is missing")
            return len(errors) == 0, errors

        try:
            profile = CitizenProfile(**profile_data)
            notes: List[str] = []
            if profile.age_years is None:
                notes.append("Note: Age not specified; will limit eligibility for age-restricted schemes.")
            return True, notes
        except Exception as e:
            return False, [str(e)]

    def get_scheme_details(
        self,
        scheme_id: str,
        as_of_date: Optional[date] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Retrieves comprehensive verified facts and suitability parameters for a scheme.
        Returns None if scheme_id is not recognized.
        """
        as_of = as_of_date or date.today()
        if scheme_id not in CANONICAL_SCHEME_FACTORS:
            return None

        static_info = CANONICAL_SCHEME_FACTORS[scheme_id]
        factors: SchemeSuitabilityFactors = SchemeSuitabilityRegistry.get_factors(
            scheme_id=scheme_id,
            scheme_name=scheme_id.replace("_", " "),
            engine=self.temporal_engine,
            as_of_date=as_of
        )

        return {
            "scheme_id": scheme_id,
            "scheme_name": factors.scheme_name,
            "primary_goals": [g.value for g in factors.primary_goals],
            "interest_rate_nominal": factors.interest_rate_nominal,
            "statutory_tenure_years": factors.statutory_tenure_years,
            "lock_in_years": factors.lock_in_years,
            "payout_nature": factors.payout_nature.value if isinstance(factors.payout_nature, PayoutNature) else str(factors.payout_nature),
            "liquidity_level": factors.liquidity_level.value if isinstance(factors.liquidity_level, SchemeLiquidityLevel) else str(factors.liquidity_level),
            "is_tax_saving_80c": factors.is_tax_saving_80c,
            "has_regular_income": factors.has_regular_income,
            "min_investment_inr": factors.min_investment_inr,
            "max_investment_inr": factors.max_investment_inr,
            "safety_guarantee": factors.safety_category,
            "as_of_policy_date": as_of.isoformat(),
            "product_family": factors.financial_profile.family.value if factors.financial_profile else None,
            "product_type": factors.financial_profile.product_type.value if factors.financial_profile else None,
            "contribution_mode": factors.financial_profile.contribution_mode.value if factors.financial_profile else None,
            "limit_scope": factors.financial_profile.limit_scope.value if factors.financial_profile else None,
        }

    def list_all_schemes(
        self,
        as_of_date: Optional[date] = None
    ) -> List[Dict[str, Any]]:
        """
        Lists all 27 canonical postal savings schemes with verified rates and characteristics.
        """
        as_of = as_of_date or date.today()
        schemes: List[Dict[str, Any]] = []

        for s_id in sorted(CANONICAL_SCHEME_FACTORS.keys()):
            details = self.get_scheme_details(s_id, as_of_date=as_of)
            if details:
                schemes.append(details)

        return schemes

    def get_policy_catalog_metadata(
        self,
        as_of_date: Optional[date] = None
    ) -> Dict[str, Any]:
        """
        Returns metadata about the active policy repository and temporal engine.
        """
        as_of = as_of_date or date.today()
        total_schemes = len(CANONICAL_SCHEME_FACTORS)
        
        # Count verified records in repository
        param_count = sum(len(records) for records in self.repository._parameters.values())
        rule_count = sum(len(records) for records in self.repository._rules_by_code.values())
        sources_count = len(self.repository._sources)

        return {
            "catalog_status": "ONLINE_VERIFIED",
            "as_of_policy_date": as_of.isoformat(),
            "canonical_schemes_count": total_schemes,
            "registered_sources_count": sources_count,
            "verified_temporal_parameters_count": param_count,
            "verified_temporal_rules_count": rule_count,
            "default_recommendation_strategy": {
                "weight_method": "BASELINE_WEIGHTED",
                "ranking_algorithm": "DIRECT_TOPSIS",
                "single_output_contract": True,
            }
        }

    def evaluate_citizen_eligibility(
        self,
        citizen: Union[CitizenBeliefState, CitizenProfile, Dict[str, Any]],
        as_of_date: Optional[date] = None,
        investment_amount: Optional[float] = None,
        existing_investments: Optional[List[Any]] = None,
    ) -> CandidatePoolResult:
        """
        Evaluates the complete 27-scheme candidate pool for hard statutory eligibility
        and mandatory deposit feasibility without triggering recommendation ranking.
        """
        as_of = as_of_date or date.today()
        filter_engine = self.rec_engine.eligibility_filter
        return filter_engine.evaluate_candidate_pool(
            citizen=citizen,
            as_of_date=as_of,
            investment_amount=investment_amount,
            existing_investments=existing_investments,
        )
