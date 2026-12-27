"""
Dak Nivesh Domain-Level Portfolio Requirements Model.

Formalizes citizen financial requirements derived from their actual profile,
goal, preferences, financial profile, and statutory headroom.
"""

from typing import Optional, List, Dict, Any, Set
from pydantic import BaseModel, Field

from src.dak_nivesh.citizen_domain.goals import CitizenGoal, LiquidityRequirement, TimeHorizon, GoalCategory
from src.dak_nivesh.citizen_domain.preferences import CitizenPreferences, PreferenceCriterion
from src.dak_nivesh.citizen_domain.citizen_financial_profile import CitizenFinancialProfile
from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile


class PortfolioRequirements(BaseModel):
    """
    Domain-level representation of citizen financial requirements for portfolio optimization.
    """
    deployable_capital: float = Field(..., gt=0.0, description="Available lump-sum capital to deploy (INR)")
    required_horizon_years: Optional[float] = Field(None, description="Maximum required investment horizon (years)")

    # 1. Liquidity Requirement
    has_liquidity_requirement: bool = Field(False, description="Whether citizen requires on-demand/early liquid access")
    liquidity_level: Optional[LiquidityRequirement] = Field(None, description="Stated liquidity requirement level")
    target_liquidity_ratio: float = Field(0.0, ge=0.0, le=1.0, description="Target liquidity buffer ratio [0.0, 1.0]")
    liquidity_priority_weight: float = Field(0.0, ge=0.0, le=1.0, description="Normalized priority weight for liquidity")

    # 2. Tax Benefit Requirement
    has_tax_priority: bool = Field(False, description="Whether citizen explicitly prioritized tax-saving benefits")
    tax_priority_weight: float = Field(0.0, ge=0.0, le=1.0, description="Normalized priority weight for tax saving")
    target_80c_amount: float = Field(0.0, ge=0.0, description="Target Section 80C deduction amount (INR)")
    known_existing_80c_utilization: float = Field(0.0, ge=0.0, description="Known eligible Section 80C already utilized (INR)")
    desires_eee_exemption: bool = Field(False, description="Whether long-term tax-exempt sovereign compounding (EEE) is prioritized")

    # 3. Regular Income / Payout Requirement
    has_income_requirement: bool = Field(False, description="Whether citizen requires periodic income payouts")
    income_priority_weight: float = Field(0.0, ge=0.0, le=1.0, description="Normalized priority weight for regular income")

    # 4. Long-Term Growth / Wealth Accumulation
    has_growth_priority: bool = Field(False, description="Whether citizen prioritized long-term wealth growth")
    growth_priority_weight: float = Field(0.0, ge=0.0, le=1.0, description="Normalized priority weight for growth")

    # 5. Capital Safety / Preservation
    has_safety_priority: bool = Field(False, description="Whether citizen prioritized capital preservation / safety")
    safety_priority_weight: float = Field(0.0, ge=0.0, le=1.0, description="Normalized priority weight for safety")

    # 6. Goal-Specific Alignments
    primary_goal_category: Optional[GoalCategory] = Field(None, description="Primary citizen goal category")
    is_girl_child_goal: bool = Field(False, description="Whether citizen has eligible girl child for child-future schemes")
    is_senior_citizen: bool = Field(False, description="Whether citizen qualifies for senior citizen facilities")
    goal_alignment_priority_weight: float = Field(0.40, ge=0.0, le=1.0, description="Fiduciary baseline weight for suitability")

    # 7. Raw priority scores [0.0 - 100.0]
    raw_ret_priority: float = Field(50.0, description="Raw return priority score")
    raw_tax_priority: float = Field(30.0, description="Raw tax priority score")
    raw_liq_priority: float = Field(30.0, description="Raw liquidity priority score")
    raw_inc_priority: float = Field(10.0, description="Raw income priority score")
    raw_saf_priority: float = Field(40.0, description="Raw safety priority score")

    # 8. Audit & Diagnostics Metadata
    raw_needs: List[str] = Field(default_factory=list, description="Raw input needs / priorities detected")

    @classmethod
    def from_inputs(
        cls,
        total_capital: float,
        citizen: Optional[CitizenProfile] = None,
        goal: Optional[CitizenGoal] = None,
        preferences: Optional[CitizenPreferences] = None,
        financial_profile: Optional[CitizenFinancialProfile] = None,
    ) -> "PortfolioRequirements":
        """
        Derives PortfolioRequirements strictly from citizen inputs without fabricating unexpressed targets.
        """
        if total_capital <= 0.0:
            total_capital = 1.0  # safe non-zero fallback

        # 1. Extract horizon
        max_h = goal.get_max_required_horizon_years() if goal else None

        # 2. Extract citizen priority list
        p_order = [p.lower().strip() for p in (preferences.priority_order or [])] if preferences else []
        s_needs = [n.lower().strip() for n in (preferences.selected_needs or [])] if preferences else []
        all_needs = p_order + s_needs

        # 3. Liquidity Need Derivation
        req_liq = goal.required_liquidity if goal else None
        has_explicit_p_order = bool(p_order)
        has_liq_in_priorities = any(k in all_needs for k in ["easy_access", "liquidity", "emergency", "access"])

        if has_explicit_p_order and not has_liq_in_priorities:
            # User specified explicit priorities that omitted liquidity: only activate if liquidity is urgently HIGH
            has_liq = (req_liq == LiquidityRequirement.HIGH)
        else:
            has_liq = bool(
                req_liq in (LiquidityRequirement.HIGH, LiquidityRequirement.MEDIUM)
                or has_liq_in_priorities
                or (preferences and preferences.liquidity_priority is not None and preferences.liquidity_priority >= 60.0)
            )

        from src.dak_nivesh.recommendation_contract.portfolio_allocator import DakNiveshLiquidityPolicy
        target_liq_ratio, _ = DakNiveshLiquidityPolicy.resolve_target_ratio(goal, preferences)
        if not has_liq:
            target_liq_ratio = 0.0

        p_liq_val = preferences.liquidity_priority if (preferences and preferences.liquidity_priority is not None) else 30.0
        for term in ["easy_access", "liquidity", "access", "emergency"]:
            if term in p_order:
                rank = p_order.index(term)
                p_liq_val = max(p_liq_val, 90.0 - (rank * 15.0))
                break

        # 4. Tax Need Derivation (Only if citizen explicitly prioritized tax benefits)
        has_tax = bool(
            any(k in all_needs for k in ["tax_benefits", "tax", "tax_saving", "80c"])
            or (goal and goal.primary_goal == GoalCategory.TAX_SAVING)
            or (preferences and preferences.tax_benefit_priority is not None and preferences.tax_benefit_priority >= 60.0)
        )
        p_tax_val = preferences.tax_benefit_priority if (preferences and preferences.tax_benefit_priority is not None) else 30.0
        for term in ["tax_benefits", "tax", "tax_saving", "80c"]:
            if term in p_order:
                rank = p_order.index(term)
                p_tax_val = max(p_tax_val, 90.0 - (rank * 15.0))
                break

        # Respect existing 80C utilization if known; do NOT fabricate if unknown
        known_80c = 0.0
        if financial_profile and hasattr(financial_profile, "existing_80c_utilization_inr"):
            known_80c = max(0.0, float(getattr(financial_profile, "existing_80c_utilization_inr") or 0.0))

        target_80c = 0.0
        if has_tax:
            statutory_80c_headroom = max(0.0, 150000.0 - known_80c)
            target_80c = min(total_capital, statutory_80c_headroom)

        desires_eee = bool(has_tax and (max_h is None or max_h >= 5.0))

        # 5. Income Need Derivation
        has_inc = bool(
            (goal and goal.regular_income_desired)
            or (goal and goal.primary_goal == GoalCategory.REGULAR_INCOME)
            or any(k in all_needs for k in ["regular_income", "income", "monthly", "payout"])
            or (preferences and preferences.payout_priority is not None and preferences.payout_priority >= 60.0)
        )
        p_inc_val = preferences.payout_priority if (preferences and preferences.payout_priority is not None) else (70.0 if has_inc else 10.0)
        for term in ["regular_income", "income", "monthly", "payout"]:
            if term in p_order:
                rank = p_order.index(term)
                p_inc_val = max(p_inc_val, 90.0 - (rank * 15.0))
                break

        # 6. Growth Need Derivation
        has_growth = bool(
            (goal and goal.primary_goal == GoalCategory.WEALTH_GROWTH)
            or any(k in all_needs for k in ["higher_returns", "growth", "long_term_growth", "returns"])
            or (preferences and preferences.return_priority is not None and preferences.return_priority >= 60.0)
        )
        p_ret_val = preferences.return_priority if (preferences and preferences.return_priority is not None) else 50.0
        for term in ["higher_returns", "long_term_growth", "growth", "returns"]:
            if term in p_order:
                rank = p_order.index(term)
                p_ret_val = max(p_ret_val, 90.0 - (rank * 15.0))
                break

        # 7. Safety Need Derivation
        has_safety = bool(
            (goal and goal.primary_goal == GoalCategory.SAFE_CAPITAL_PRESERVATION)
            or any(k in all_needs for k in ["safety", "capital_preservation", "guaranteed"])
            or (preferences and preferences.safety_priority is not None and preferences.safety_priority >= 60.0)
        )
        p_saf_val = preferences.safety_priority if (preferences and preferences.safety_priority is not None) else 40.0
        if "safety" in p_order:
            rank = p_order.index("safety")
            p_saf_val = max(p_saf_val, 90.0 - (rank * 15.0))

        # 8. Goal Specific Attributes
        is_girl = False
        if citizen:
            if getattr(citizen, "has_girl_child", False):
                g_age = (
                    getattr(citizen, "girl_child_age_years", None)
                    or getattr(citizen, "girl_child_age", None)
                    or getattr(citizen, "child_age_years", None)
                )
                if g_age is not None and g_age <= 10:
                    is_girl = True
                elif getattr(citizen, "girl_children_ages", None):
                    if any(a <= 10 for a in citizen.girl_children_ages if isinstance(a, int)):
                        is_girl = True
            elif getattr(citizen, "investor_type", None) in ("child", "daughter") and getattr(citizen, "age_years", 0) <= 10:
                is_girl = True

        is_senior = bool(citizen and citizen.age_years is not None and citizen.age_years >= 60)

        # Normalized weights sum
        sum_weights = p_ret_val + p_tax_val + p_liq_val + p_inc_val + p_saf_val + 40.0
        if sum_weights <= 0.0:
            sum_weights = 1.0

        return cls(
            deployable_capital=total_capital,
            required_horizon_years=max_h,
            has_liquidity_requirement=has_liq,
            liquidity_level=req_liq,
            target_liquidity_ratio=target_liq_ratio,
            liquidity_priority_weight=p_liq_val / sum_weights,
            has_tax_priority=has_tax,
            tax_priority_weight=p_tax_val / sum_weights,
            target_80c_amount=target_80c,
            known_existing_80c_utilization=known_80c,
            desires_eee_exemption=desires_eee,
            has_income_requirement=has_inc,
            income_priority_weight=p_inc_val / sum_weights,
            has_growth_priority=has_growth,
            growth_priority_weight=p_ret_val / sum_weights,
            has_safety_priority=has_safety,
            safety_priority_weight=p_saf_val / sum_weights,
            primary_goal_category=goal.primary_goal if goal else None,
            is_girl_child_goal=is_girl,
            is_senior_citizen=is_senior,
            goal_alignment_priority_weight=40.0 / sum_weights,
            raw_ret_priority=p_ret_val,
            raw_tax_priority=p_tax_val,
            raw_liq_priority=p_liq_val,
            raw_inc_priority=p_inc_val,
            raw_saf_priority=p_saf_val,
            raw_needs=all_needs,
        )
