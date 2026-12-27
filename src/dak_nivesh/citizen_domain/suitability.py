"""
Dak Nivesh Suitability Model and Deterministic Evaluation Engine.
Evaluates alignment between citizen goals, horizons, liquidity, and preferences
against scheme characteristics.
Strictly separated from statutory eligibility:
- Eligibility: Can the citizen legally use the scheme? (ELIGIBLE / INELIGIBLE / UNKNOWN)
- Suitability: Does the scheme fit the citizen's needs? (SUITABLE / UNSUITABLE / UNKNOWN)
"""
from enum import Enum
import json
import logging
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field

from src.dak_nivesh.citizen_domain.goals import (
    CitizenGoal,
    GoalCategory,
    TimeHorizon,
    LiquidityRequirement,
)
from src.dak_nivesh.citizen_domain.preferences import (
    CitizenPreferences,
    PreferenceCriterion,
)
from src.dak_nivesh.citizen_domain.scheme_factors import (
    SchemeSuitabilityFactors,
    SchemeSuitabilityRegistry,
    SchemeLiquidityLevel,
    PayoutNature,
)
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository

logger = logging.getLogger("dak_nivesh.citizen_domain.suitability")


class SuitabilityStatus(str, Enum):
    """Explicit suitability state for a scheme or individual dimension."""
    SUITABLE = "SUITABLE"
    UNSUITABLE = "UNSUITABLE"
    UNKNOWN = "UNKNOWN"


class DimensionSuitability(BaseModel):
    """Assessment result for a single suitability dimension."""
    dimension: str  # GOAL, HORIZON, LIQUIDITY, DURATION, AMOUNT, PAYOUT, PREFERENCE
    status: SuitabilityStatus
    score: Optional[float] = None
    explanation: str
    missing_fields: List[str] = Field(default_factory=list)


class SuitabilityAssessment(BaseModel):
    """
    Structured outcome of deterministic suitability analysis for a scheme.
    Distinct from statutory eligibility.
    """
    scheme_id: str
    scheme_name: str
    overall_status: SuitabilityStatus
    goal_alignment: DimensionSuitability
    horizon_alignment: DimensionSuitability
    liquidity_alignment: DimensionSuitability
    duration_alignment: DimensionSuitability
    amount_alignment: DimensionSuitability
    payout_alignment: DimensionSuitability
    preference_alignment: DimensionSuitability
    reasons: List[str] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    invalid_information: List[str] = Field(default_factory=list)
    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    as_of_policy_date: date


class SuitabilityEngine:
    """
    Deterministic suitability assessment engine.
    Consumes citizen goals and preferences, querying verified scheme facts from TemporalPolicyEngine.
    Maintains 100% read-only access to policy knowledge base.
    """

    def __init__(
        self,
        repository: Optional[PolicyRepository] = None,
        engine: Optional[TemporalPolicyEngine] = None,
        schemes_master_path: Optional[Path] = None
    ):
        if repository is None and engine is None:
            raise ValueError("SuitabilityEngine requires either a PolicyRepository or TemporalPolicyEngine")

        if engine is not None:
            self.engine = engine
            self.repository = engine.repository
        else:
            self.repository = repository
            self.engine = TemporalPolicyEngine(repository=repository)

        self.schemes_master_path = schemes_master_path or Path("data/seed_placeholders/schemes_master.json")
        self._schemes_cache: Dict[str, Dict[str, Any]] = self._load_schemes_master()

    def _load_schemes_master(self) -> Dict[str, Dict[str, Any]]:
        """Loads canonical 27 schemes metadata."""
        if self.schemes_master_path.exists():
            try:
                with open(self.schemes_master_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return {item["scheme_id"]: item for item in data}
            except Exception as e:
                logger.warning(f"Failed to load schemes master from {self.schemes_master_path}: {e}")
        return {}

    def assess_goal_alignment(
        self,
        goal: Optional[CitizenGoal],
        factors: SchemeSuitabilityFactors,
        allow_neutral_defaults: bool = False
    ) -> DimensionSuitability:
        if goal is None or goal.primary_goal is None:
            if allow_neutral_defaults:
                return DimensionSuitability(
                    dimension="GOAL",
                    status=SuitabilityStatus.SUITABLE,
                    score=None,
                    explanation="Primary financial goal is unspecified; evaluated neutrally without candidate discrimination.",
                    missing_fields=[]
                )
            return DimensionSuitability(
                dimension="GOAL",
                status=SuitabilityStatus.UNKNOWN,
                explanation="Primary financial goal is unspecified.",
                missing_fields=["primary_goal"]
            )

        pg = goal.primary_goal
        if pg in factors.primary_goals:
            return DimensionSuitability(
                dimension="GOAL",
                status=SuitabilityStatus.SUITABLE,
                score=100.0,
                explanation=f"Scheme directly matches primary goal '{pg.value}'."
            )

        # Check secondary goals
        if any(sg in factors.primary_goals for sg in goal.secondary_goals):
            matched = [sg.value for sg in goal.secondary_goals if sg in factors.primary_goals]
            return DimensionSuitability(
                dimension="GOAL",
                status=SuitabilityStatus.SUITABLE,
                score=70.0,
                explanation=f"Scheme supports secondary goal(s): {', '.join(matched)}."
            )

        # Special conflict cases: e.g. Life Insurance goal on a deposit scheme, or Pension goal on time deposit
        scheme_goal_names = [g.value for g in factors.primary_goals]
        return DimensionSuitability(
            dimension="GOAL",
            status=SuitabilityStatus.UNSUITABLE,
            score=0.0,
            explanation=f"Scheme primary purpose ({', '.join(scheme_goal_names)}) does not align with citizen goal '{pg.value}'."
        )

    @staticmethod
    def _infer_horizon_from_goal(primary_goal: GoalCategory) -> Optional[TimeHorizon]:
        mapping = {
            GoalCategory.RETIREMENT: TimeHorizon.LONG_TERM,
            GoalCategory.CHILD_EDUCATION: TimeHorizon.LONG_TERM,
            GoalCategory.CHILD_MARRIAGE: TimeHorizon.LONG_TERM,
            GoalCategory.PENSION: TimeHorizon.LONG_TERM,
            GoalCategory.WEALTH_GROWTH: TimeHorizon.LONG_TERM,
            GoalCategory.SAFE_CAPITAL_PRESERVATION: TimeHorizon.LONG_TERM,
            GoalCategory.LIFE_INSURANCE: TimeHorizon.LONG_TERM,
            GoalCategory.TAX_SAVING: TimeHorizon.LONG_TERM,
            GoalCategory.REGULAR_INCOME: TimeHorizon.MEDIUM_TERM,
            GoalCategory.EMERGENCY_SAVINGS: TimeHorizon.SHORT_TERM,
        }
        return mapping.get(primary_goal)

    def _evaluate_horizon_alignment(
        self,
        horizon: TimeHorizon,
        factors: SchemeSuitabilityFactors,
        is_inferred: bool = False,
        goal_name: str = ""
    ) -> DimensionSuitability:
        # Maturity compatibility: compare user's investment horizon against the
        # scheme's contractual/statutory maturity — NOT the lock-in period.
        # Lock-in only governs premature withdrawal; maturity is when the
        # investment completes and delivers its promised return.
        maturity = factors.statutory_tenure_years or 0.0
        prefix = f"[Inferred from goal '{goal_name}'] " if is_inferred else ""

        if horizon == TimeHorizon.SHORT_TERM:
            if maturity > 3.0:
                return DimensionSuitability(
                    dimension="HORIZON",
                    status=SuitabilityStatus.UNSUITABLE,
                    score=0.0,
                    explanation=f"{prefix}Citizen requires SHORT_TERM horizon (<= 3 years) but scheme has statutory maturity of {maturity} years."
                )
            return DimensionSuitability(
                dimension="HORIZON",
                status=SuitabilityStatus.SUITABLE,
                score=90.0,
                explanation=f"{prefix}Scheme maturity ({maturity} years) is within short-term horizon (<= 3 years)."
            )

        elif horizon == TimeHorizon.MEDIUM_TERM:
            if maturity > 5.0:
                return DimensionSuitability(
                    dimension="HORIZON",
                    status=SuitabilityStatus.UNSUITABLE,
                    score=0.0,
                    explanation=f"{prefix}Citizen requires MEDIUM_TERM horizon (3-5 years) but scheme has statutory maturity of {maturity} years."
                )
            return DimensionSuitability(
                dimension="HORIZON",
                status=SuitabilityStatus.SUITABLE,
                score=90.0,
                explanation=f"{prefix}Scheme maturity ({maturity} years) is compatible with medium-term horizon (3-5 years)."
            )

        elif horizon == TimeHorizon.LONG_TERM:
            return DimensionSuitability(
                dimension="HORIZON",
                status=SuitabilityStatus.SUITABLE,
                score=100.0,
                explanation=f"{prefix}Scheme maturity and tenure are compatible with long-term horizon (> 5 years)."
            )

        return DimensionSuitability(
            dimension="HORIZON",
            status=SuitabilityStatus.UNKNOWN,
            explanation="Time horizon is UNKNOWN.",
            missing_fields=["target_horizon"]
        )

    def assess_horizon_alignment(
        self,
        goal: Optional[CitizenGoal],
        factors: SchemeSuitabilityFactors,
        allow_neutral_defaults: bool = False,
    ) -> DimensionSuitability:
        if goal is None or (goal.target_horizon is None and goal.target_horizon_years is None):
            if allow_neutral_defaults and goal is not None and goal.primary_goal is not None:
                inferred = self._infer_horizon_from_goal(goal.primary_goal)
                if inferred is not None:
                    return self._evaluate_horizon_alignment(
                        inferred, factors, is_inferred=True, goal_name=goal.primary_goal.value
                    )

            return DimensionSuitability(
                dimension="HORIZON",
                status=SuitabilityStatus.UNKNOWN,
                explanation="Investment time horizon is unspecified.",
                missing_fields=["target_horizon"]
            )

        horizon = goal.target_horizon
        return self._evaluate_horizon_alignment(horizon, factors, is_inferred=False)

    def assess_liquidity_alignment(
        self,
        goal: Optional[CitizenGoal],
        factors: SchemeSuitabilityFactors,
        allow_neutral_defaults: bool = False,
    ) -> DimensionSuitability:
        if goal is None or goal.required_liquidity is None or goal.required_liquidity == LiquidityRequirement.UNKNOWN:
            if not allow_neutral_defaults:
                return DimensionSuitability(
                    dimension="LIQUIDITY",
                    status=SuitabilityStatus.UNKNOWN,
                    explanation="Liquidity requirement is unspecified.",
                    missing_fields=["required_liquidity"]
                )
            # When neutral defaults are allowed, missing liquidity preference is non-fatal neutral
            # and does not assign an arbitrary numeric score.
            return DimensionSuitability(
                dimension="LIQUIDITY",
                status=SuitabilityStatus.SUITABLE,
                score=None,
                explanation="Liquidity requirement not specified; evaluated neutrally without candidate discrimination.",
                missing_fields=[]
            )

        req = goal.required_liquidity
        sch_liq = factors.liquidity_level

        if req == LiquidityRequirement.HIGH:
            if sch_liq == SchemeLiquidityLevel.LOW:
                return DimensionSuitability(
                    dimension="LIQUIDITY",
                    status=SuitabilityStatus.UNSUITABLE,
                    score=0.0,
                    explanation="Citizen requires HIGH liquidity, but scheme has LOW liquidity with strict statutory lock-in."
                )
            elif sch_liq == SchemeLiquidityLevel.MEDIUM:
                return DimensionSuitability(
                    dimension="LIQUIDITY",
                    status=SuitabilityStatus.SUITABLE,
                    score=60.0,
                    explanation="Scheme provides moderate liquidity (premature exit or loan available subject to statutory conditions)."
                )
            elif sch_liq == SchemeLiquidityLevel.HIGH:
                return DimensionSuitability(
                    dimension="LIQUIDITY",
                    status=SuitabilityStatus.SUITABLE,
                    score=100.0,
                    explanation="Scheme provides HIGH on-demand liquidity matching citizen need."
                )

        # MEDIUM or LOW liquidity requirements tolerate standard postal terms
        return DimensionSuitability(
            dimension="LIQUIDITY",
            status=SuitabilityStatus.SUITABLE,
            score=90.0,
            explanation=f"Scheme liquidity level ({sch_liq.value}) is compatible with citizen tolerance ({req.value})."
        )

    def assess_duration_alignment(
        self,
        goal: Optional[CitizenGoal],
        factors: SchemeSuitabilityFactors
    ) -> DimensionSuitability:
        pref = None
        if goal is not None:
            pref = goal.preferred_duration_years
            if pref is None and goal.target_horizon_years is not None:
                pref = float(goal.target_horizon_years)
            elif pref is None and goal.target_horizon is not None:
                if goal.target_horizon == TimeHorizon.SHORT_TERM:
                    pref = 3.0
                elif goal.target_horizon == TimeHorizon.MEDIUM_TERM:
                    pref = 5.0
                elif goal.target_horizon == TimeHorizon.LONG_TERM:
                    pref = 10.0

        if pref is None:
            return DimensionSuitability(
                dimension="DURATION",
                status=SuitabilityStatus.UNKNOWN,
                explanation="Preferred duration in years is unspecified.",
                missing_fields=["preferred_duration_years"]
            )

        # Maturity compatibility: compare user's preferred investment duration
        # against the scheme's contractual/statutory maturity — NOT lock-in.
        # Lock-in governs premature withdrawal; maturity is the actual
        # investment completion timeline.
        maturity = factors.statutory_tenure_years or 0.0

        # For LONG_TERM horizon (> 5 years), long-term compounding schemes
        # (PPF 15y, SSA 21y, KVP 9.58y, PLI/RPLI 15-20y) are inherently compatible.
        if goal and goal.target_horizon == TimeHorizon.LONG_TERM and maturity >= 5.0:
            return DimensionSuitability(
                dimension="DURATION",
                status=SuitabilityStatus.SUITABLE,
                score=90.0,
                explanation=f"Scheme maturity of {maturity} years satisfies long-term investment horizon."
            )

        if pref < maturity:
            return DimensionSuitability(
                dimension="DURATION",
                status=SuitabilityStatus.UNSUITABLE,
                score=0.0,
                explanation=f"Preferred duration of {pref} years is less than scheme statutory maturity of {maturity} years."
            )

        return DimensionSuitability(
            dimension="DURATION",
            status=SuitabilityStatus.SUITABLE,
            score=85.0,
            explanation=f"Preferred duration of {pref} years is compatible with scheme maturity ({maturity} years)."
        )

    def assess_amount_alignment(
        self,
        goal: Optional[CitizenGoal],
        factors: SchemeSuitabilityFactors,
        allow_neutral_defaults: bool = False,
    ) -> DimensionSuitability:
        if goal is None:
            return DimensionSuitability(
                dimension="AMOUNT",
                status=SuitabilityStatus.UNKNOWN,
                explanation="Investment amount is unspecified.",
                missing_fields=["approximate_investment_amount"]
            )

        amount = (
            goal.approximate_investment_amount or
            goal.lump_sum_investment_inr or
            goal.monthly_investment_inr
        )

        if amount is None:
            if not allow_neutral_defaults:
                return DimensionSuitability(
                    dimension="AMOUNT",
                    status=SuitabilityStatus.UNKNOWN,
                    explanation="Investment amount is unspecified.",
                    missing_fields=["approximate_investment_amount"]
                )
            # When amount is unspecified and neutral defaults allowed, evaluate neutrally against statutory limits
            # without assigning an arbitrary numerical preference.
            return DimensionSuitability(
                dimension="AMOUNT",
                status=SuitabilityStatus.SUITABLE,
                score=None,
                explanation="Investment amount not specified; evaluated neutrally without candidate discrimination.",
                missing_fields=[]
            )

        # Check statutory minimum
        if factors.min_investment_inr is not None and amount < factors.min_investment_inr:
            return DimensionSuitability(
                dimension="AMOUNT",
                status=SuitabilityStatus.UNSUITABLE,
                score=0.0,
                explanation=f"Investment amount INR {amount:,.2f} is below statutory minimum INR {factors.min_investment_inr:,.2f}."
            )

        # Check statutory maximum
        if factors.max_investment_inr is not None and amount > factors.max_investment_inr:
            return DimensionSuitability(
                dimension="AMOUNT",
                status=SuitabilityStatus.UNSUITABLE,
                score=0.0,
                explanation=f"Investment amount INR {amount:,.2f} exceeds statutory ceiling INR {factors.max_investment_inr:,.2f}."
            )

        return DimensionSuitability(
            dimension="AMOUNT",
            status=SuitabilityStatus.SUITABLE,
            score=100.0,
            explanation=f"Investment amount INR {amount:,.2f} complies with statutory limits."
        )

    def assess_payout_alignment(
        self,
        goal: Optional[CitizenGoal],
        factors: SchemeSuitabilityFactors,
        allow_neutral_defaults: bool = False,
    ) -> DimensionSuitability:
        if goal is None or goal.regular_income_desired is None:
            if allow_neutral_defaults and goal and goal.primary_goal == GoalCategory.REGULAR_INCOME:
                if factors.has_regular_income:
                    return DimensionSuitability(
                        dimension="PAYOUT",
                        status=SuitabilityStatus.SUITABLE,
                        score=100.0,
                        explanation=f"[Inferred from goal '{goal.primary_goal.value}'] Scheme provides regular periodic payout ({factors.payout_nature.value})."
                    )
                else:
                    return DimensionSuitability(
                        dimension="PAYOUT",
                        status=SuitabilityStatus.UNSUITABLE,
                        score=0.0,
                        explanation=f"[Inferred from goal '{goal.primary_goal.value}'] Citizen seeks regular income, but scheme pays only upon maturity."
                    )

            if not allow_neutral_defaults:
                return DimensionSuitability(
                    dimension="PAYOUT",
                    status=SuitabilityStatus.UNKNOWN,
                    explanation="Regular income preference is unspecified.",
                    missing_fields=["regular_income_desired"]
                )

            return DimensionSuitability(
                dimension="PAYOUT",
                status=SuitabilityStatus.SUITABLE,
                score=80.0,
                explanation="Periodic income preference not specified; scheme payout terms apply.",
                missing_fields=[]
            )

        if goal.regular_income_desired is True:
            if factors.has_regular_income:
                return DimensionSuitability(
                    dimension="PAYOUT",
                    status=SuitabilityStatus.SUITABLE,
                    score=100.0,
                    explanation=f"Scheme provides regular periodic payout ({factors.payout_nature.value})."
                )
            else:
                return DimensionSuitability(
                    dimension="PAYOUT",
                    status=SuitabilityStatus.UNSUITABLE,
                    score=0.0,
                    explanation="Citizen requires regular periodic income, but scheme pays only upon maturity."
                )
        else:
            # Regular income is NOT desired
            if factors.payout_nature in [PayoutNature.LUMP_SUM_MATURITY, PayoutNature.ON_DEMAND]:
                return DimensionSuitability(
                    dimension="PAYOUT",
                    status=SuitabilityStatus.SUITABLE,
                    score=100.0,
                    explanation="Scheme provides lump-sum / on-demand payout without compulsory periodic disbursements."
                )
            return DimensionSuitability(
                dimension="PAYOUT",
                status=SuitabilityStatus.SUITABLE,
                score=70.0,
                explanation="Scheme provides periodic income which citizen can reinvest."
            )

    def assess_preference_alignment(
        self,
        preferences: Optional[CitizenPreferences],
        factors: SchemeSuitabilityFactors,
        goal: Optional[CitizenGoal] = None,
    ) -> DimensionSuitability:
        if preferences is None or not preferences.has_any_preferences:
            return DimensionSuitability(
                dimension="PREFERENCE",
                status=SuitabilityStatus.UNKNOWN,
                explanation="No explicit preference weights provided.",
                missing_fields=["preferences"]
            )

        unsuitable_notes: List[str] = []

        # Check Tax Benefit Preference
        tax_weight = preferences.get_weight(PreferenceCriterion.TAX_BENEFIT)
        if tax_weight is not None and tax_weight >= 70.0:
            if factors.is_tax_saving_80c is False:
                unsuitable_notes.append(
                    f"Citizen has high tax saving priority ({tax_weight:.0f}/100) but scheme offers no Section 80C deduction."
                )

        # Check Liquidity Preference
        liq_weight = preferences.get_weight(PreferenceCriterion.LIQUIDITY)
        if liq_weight is not None and liq_weight >= 75.0:
            is_portfolio_compatible = (
                goal is not None
                and (
                    goal.required_liquidity in (LiquidityRequirement.MEDIUM, LiquidityRequirement.LOW)
                    or goal.target_horizon in (TimeHorizon.MEDIUM_TERM, TimeHorizon.LONG_TERM)
                )
            )
            if factors.liquidity_level == SchemeLiquidityLevel.LOW and not is_portfolio_compatible:
                unsuitable_notes.append(
                    f"Citizen has high liquidity priority ({liq_weight:.0f}/100) but scheme enforces strict statutory lock-in."
                )

        # Check Regular Payout Preference
        payout_weight = preferences.get_weight(PreferenceCriterion.PAYOUT)
        if payout_weight is not None and payout_weight >= 75.0:
            if not factors.has_regular_income:
                unsuitable_notes.append(
                    f"Citizen has high regular payout priority ({payout_weight:.0f}/100) but scheme has no periodic disbursement."
                )

        if unsuitable_notes:
            return DimensionSuitability(
                dimension="PREFERENCE",
                status=SuitabilityStatus.UNSUITABLE,
                score=20.0,
                explanation="; ".join(unsuitable_notes)
            )

        return DimensionSuitability(
            dimension="PREFERENCE",
            status=SuitabilityStatus.SUITABLE,
            score=85.0,
            explanation="Scheme characteristics are aligned with citizen stated preference priorities."
        )

    def assess_scheme(
        self,
        goal: Optional[CitizenGoal],
        preferences: Optional[CitizenPreferences],
        scheme_id: str,
        as_of_date: date,
        allow_neutral_defaults: bool = False,
    ) -> SuitabilityAssessment:
        """
        Performs holistic multi-dimensional suitability analysis for a single scheme.
        """
        scheme_meta = self._schemes_cache.get(scheme_id, {})
        scheme_name = scheme_meta.get("name", scheme_id)

        # 1. Retrieve enriched scheme suitability factors
        factors = SchemeSuitabilityRegistry.get_factors(
            scheme_id=scheme_id,
            scheme_name=scheme_name,
            engine=self.engine,
            as_of_date=as_of_date
        )

        # 2. Assess individual dimensions
        dim_goal = self.assess_goal_alignment(goal, factors, allow_neutral_defaults=allow_neutral_defaults)
        dim_horizon = self.assess_horizon_alignment(goal, factors, allow_neutral_defaults=allow_neutral_defaults)
        dim_liquidity = self.assess_liquidity_alignment(goal, factors, allow_neutral_defaults=allow_neutral_defaults)
        dim_duration = self.assess_duration_alignment(goal, factors)
        dim_amount = self.assess_amount_alignment(goal, factors, allow_neutral_defaults=allow_neutral_defaults)
        dim_payout = self.assess_payout_alignment(goal, factors, allow_neutral_defaults=allow_neutral_defaults)
        dim_pref = self.assess_preference_alignment(preferences, factors, goal=goal)

        dimensions = [
            dim_goal, dim_horizon, dim_liquidity, dim_duration,
            dim_amount, dim_payout, dim_pref
        ]

        # 3. Aggregate missing fields
        missing_info: List[str] = []
        for d in dimensions:
            for f in d.missing_fields:
                if f not in missing_info:
                    missing_info.append(f)

        # 4. Determine overall suitability state
        # When allow_neutral_defaults is False (strict mode, e.g. scenario tests),
        # missing horizon, liquidity, or amount render the assessment UNKNOWN.
        # When allow_neutral_defaults is True (e.g. recommendation sessions),
        # only goal and horizon are critical, and optional dimensions are non-fatal.
        if allow_neutral_defaults:
            critical_dims = [dim_goal, dim_horizon]
        else:
            critical_dims = [dim_goal, dim_horizon, dim_liquidity, dim_amount]

        unsuitable_dims = [d for d in dimensions if d.status == SuitabilityStatus.UNSUITABLE]
        unknown_critical = [d for d in critical_dims if d.status == SuitabilityStatus.UNKNOWN]

        reasons: List[str] = []

        if unsuitable_dims:
            overall_status = SuitabilityStatus.UNSUITABLE
            reasons = [f"[{d.dimension}] {d.explanation}" for d in unsuitable_dims]
        elif unknown_critical:
            overall_status = SuitabilityStatus.UNKNOWN
            reasons = [f"[{d.dimension}] {d.explanation}" for d in unknown_critical]
        else:
            overall_status = SuitabilityStatus.SUITABLE
            reasons = ["Scheme satisfies all evaluated goal, horizon, liquidity, amount, and preference dimensions."]

        return SuitabilityAssessment(
            scheme_id=scheme_id,
            scheme_name=scheme_name,
            overall_status=overall_status,
            goal_alignment=dim_goal,
            horizon_alignment=dim_horizon,
            liquidity_alignment=dim_liquidity,
            duration_alignment=dim_duration,
            amount_alignment=dim_amount,
            payout_alignment=dim_payout,
            preference_alignment=dim_pref,
            reasons=reasons,
            missing_information=missing_info,
            invalid_information=[],
            as_of_policy_date=as_of_date
        )

    def assess_all_schemes(
        self,
        goal: Optional[CitizenGoal],
        preferences: Optional[CitizenPreferences],
        as_of_date: date,
        allow_neutral_defaults: bool = False,
    ) -> List[SuitabilityAssessment]:
        """
        Assesses suitability across all 27 canonical schemes.
        Guarantees deterministic ordering and complete coverage.
        """
        if self._schemes_cache:
            scheme_ids = list(self._schemes_cache.keys())
        else:
            scheme_ids = sorted(list(self.repository._rules_by_code.keys()))

        return [
            self.assess_scheme(goal, preferences, s_id, as_of_date, allow_neutral_defaults=allow_neutral_defaults)
            for s_id in scheme_ids
        ]
