from __future__ import annotations
"""
Dak Nivesh Financial Outcome Engine Orchestrator.
Coordinates scheme-specific calculations, rate resolution from TemporalPolicyEngine,
timeline synchronization, milestone valuations, and portfolio-level aggregation.
Strictly adheres to:
1. Deterministic closed-form arithmetic (zero LLM inference).
2. Explicit-date portfolio valuations (no blind cross-date summation).
3. Strict No Silent Reinvestment policy: matured proceeds remain liquid cash available.
4. Event-aware chronological timeline tracking inceptions, payouts, and maturities.
"""
from datetime import date
from typing import Optional, List, Dict, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from src.dak_nivesh.recommendation_contract.result_models import PortfolioAllocation
    from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine

from src.dak_nivesh.financial_engine.models import (
    SchemeFinancialOutcome,
    PortfolioFinancialSummary,
    PortfolioTimelinePoint,
    MilestoneValuation,
    TimelineEvent,
    TimelineEventType,
    ValueClassification,
    FinancialCalculationStatus,
    ProductBehaviorClass,
)
from src.dak_nivesh.financial_engine.parameters import resolve_scheme_rate
from src.dak_nivesh.financial_engine.calculators import CALCULATOR_REGISTRY, BaseSchemeCalculator
from src.dak_nivesh.financial_engine.calculators.base import add_calendar_years


class FinancialOutcomeEngine:
    """
    Deterministic Financial Outcome / Projection Engine.
    Takes the final Step 4 portfolio allocation and calculates scheme-by-scheme
    maturity, interest earnings, periodic income, timelines, milestone valuations,
    and portfolio aggregates.
    """

    def __init__(self, temporal_engine: Optional[TemporalPolicyEngine] = None):
        self.temporal_engine = temporal_engine

    def calculate_portfolio_outcome(
        self,
        portfolio_allocation: PortfolioAllocation,
        investment_date: Optional[date] = None,
        as_of_date: Optional[date] = None,
        user_context: Optional[dict] = None,
    ) -> PortfolioFinancialSummary:
        """
        Executes scheme-specific financial calculations for all allocations in the portfolio
        and produces a unified portfolio financial summary with milestone valuations,
        event-aware timeline, and explicit disclosures.
        """
        inv_date = investment_date or date.today()
        as_of = as_of_date or inv_date
        ctx = user_context or {}

        # 1. First pass: Determine maximum statutory horizon across fixed-tenure schemes
        preliminary_tenures: List[int] = []
        for alloc in portfolio_allocation.allocations:
            if alloc.allocated_amount_inr <= 0.0:
                continue
            if alloc.scheme_id == "PO_SSA":
                preliminary_tenures.append(21)
            elif alloc.scheme_id == "PO_PPF":
                preliminary_tenures.append(15)
            elif alloc.scheme_id == "PO_KVP":
                preliminary_tenures.append(10)
            elif alloc.scheme_id in ("PO_NSC", "PO_NSC_VIII", "PO_MIS", "PO_SCSS", "PO_TD_5Y", "PO_TD_5YR", "PO_RD"):
                preliminary_tenures.append(5)
            elif alloc.scheme_id in ("PO_TD_3Y", "PO_TD_3YR"):
                preliminary_tenures.append(3)
            elif alloc.scheme_id in ("PO_TD_2Y", "PO_TD_2YR"):
                preliminary_tenures.append(2)
            elif alloc.scheme_id in ("PO_TD_1Y", "PO_TD_1YR"):
                preliminary_tenures.append(1)

        if preliminary_tenures:
            portfolio_horizon = max(preliminary_tenures)
        else:
            # Only open-ended schemes or fallback
            horizon_ctx = ctx.get("target_horizon_years") or ctx.get("investment_horizon_years")
            portfolio_horizon = int(horizon_ctx or 5)

        # 2. Execute scheme-by-scheme calculations
        scheme_outcomes: List[SchemeFinancialOutcome] = []
        total_interest = 0.0
        total_outcome = 0.0
        monthly_income = 0.0
        quarterly_income = 0.0
        maturity_dates: List[date] = []

        for alloc in portfolio_allocation.allocations:
            if alloc.allocated_amount_inr <= 0.0:
                continue

            # Resolve rate metadata
            rate_info = resolve_scheme_rate(
                scheme_id=alloc.scheme_id,
                temporal_engine=self.temporal_engine,
                as_of_date=as_of,
            )

            # Lookup calculator
            calc: Optional[BaseSchemeCalculator] = CALCULATOR_REGISTRY.get(alloc.scheme_id)
            if not calc:
                outcome = SchemeFinancialOutcome(
                    scheme_id=alloc.scheme_id,
                    scheme_name=alloc.scheme_name,
                    role_in_plan=alloc.role,
                    allocated_amount_inr=alloc.allocated_amount_inr,
                    investment_date=inv_date,
                    rate_info=rate_info,
                    invested_principal_inr=alloc.allocated_amount_inr,
                    active_balance_inr=alloc.allocated_amount_inr,
                    total_payout_received_inr=0.0,
                    maturity_principal_returned_inr=alloc.allocated_amount_inr,
                    maturity_proceeds_inr=alloc.allocated_amount_inr,
                    total_economic_value_inr=alloc.allocated_amount_inr,
                    calculation_status=FinancialCalculationStatus.NOT_MODELED,
                    product_behavior_class=ProductBehaviorClass.LUMP_SUM_ACCUMULATION,
                    status_explanation=f"No authoritative financial calculation model registered for {alloc.scheme_id}. Fallback calculation strictly prohibited.",
                    total_principal_inr=alloc.allocated_amount_inr,
                    projected_interest_earned_inr=0.0,
                    total_outcome_value_inr=alloc.allocated_amount_inr,
                    maturity_value_classification=ValueClassification.SCHEME_DEFINED,
                    calculation_method="NOT_MODELED",
                    tax_treatment="Per applicable rules",
                )
            else:
                try:
                    outcome = calc.calculate(
                        allocation=alloc,
                        investment_date=inv_date,
                        rate_info=rate_info,
                        user_context=ctx,
                        target_horizon_years=portfolio_horizon,
                        allow_unconstrained_amounts=ctx.get("allow_unconstrained_amounts", False),
                    )
                except ValueError as e:
                    # Statutory minimum or ceiling violation — return INSUFFICIENT_DATA
                    # instead of crashing the entire recommendation pipeline.
                    outcome = SchemeFinancialOutcome(
                        scheme_id=alloc.scheme_id,
                        scheme_name=alloc.scheme_name,
                        role_in_plan=alloc.role,
                        allocated_amount_inr=alloc.allocated_amount_inr,
                        investment_date=inv_date,
                        rate_info=rate_info,
                        invested_principal_inr=alloc.allocated_amount_inr,
                        active_balance_inr=alloc.allocated_amount_inr,
                        total_payout_received_inr=0.0,
                        maturity_principal_returned_inr=alloc.allocated_amount_inr,
                        maturity_proceeds_inr=alloc.allocated_amount_inr,
                        total_economic_value_inr=alloc.allocated_amount_inr,
                        calculation_status=FinancialCalculationStatus.INSUFFICIENT_DATA,
                        product_behavior_class=ProductBehaviorClass.LUMP_SUM_ACCUMULATION,
                        status_explanation=f"Financial calculation error for {alloc.scheme_id}: {e}",
                        total_principal_inr=alloc.allocated_amount_inr,
                        projected_interest_earned_inr=0.0,
                        total_outcome_value_inr=alloc.allocated_amount_inr,
                        maturity_value_classification=ValueClassification.SCHEME_DEFINED,
                        calculation_method="INSUFFICIENT_DATA",
                        tax_treatment="Per applicable rules",
                    )
            scheme_outcomes.append(outcome)

            if outcome.calculation_status == FinancialCalculationStatus.CALCULATED:
                total_interest = round(total_interest + outcome.projected_interest_earned_inr, 2)
            total_outcome = round(total_outcome + outcome.total_economic_value_inr, 2)

            if outcome.payout_frequency.value == "MONTHLY" and outcome.periodic_payout_amount_inr:
                monthly_income = round(monthly_income + outcome.periodic_payout_amount_inr, 2)
            elif outcome.payout_frequency.value == "QUARTERLY" and outcome.periodic_payout_amount_inr:
                quarterly_income = round(quarterly_income + outcome.periodic_payout_amount_inr, 2)

            if outcome.maturity_date is not None:
                maturity_dates.append(outcome.maturity_date)

        # 3. Build Event-Aware Timeline and Milestone Valuations (enforcing No Silent Reinvestment)
        timeline, events, milestone_vals = self._build_portfolio_timeline_and_milestones(
            scheme_outcomes=scheme_outcomes,
            start_date=inv_date,
            portfolio_horizon=portfolio_horizon,
            total_allocated_capital=portfolio_allocation.total_allocated_inr,
        )

        # Key Portfolio Assumptions & Disclosures
        portfolio_assumptions = [
            f"All calculations evaluated from investment inception date {inv_date.strftime('%d-%b-%Y')}.",
            "Interest rates are verified from Government of India Gazette notifications in the policy repository.",
            "Schemes with floating quarterly rates (SSA, PPF, Savings Account) are projected at current active rates.",
            "Capital conservation invariant strictly preserved: sum of scheme principal equals total allocated capital.",
            "Strict No Silent Reinvestment policy: When a scheme reaches maturity, its proceeds become liquid cash available without assumed compounding.",
            "Portfolio values are tied to explicit milestone dates rather than summing incompatible terminal values across different years.",
        ]

        earliest_mat = min(maturity_dates) if maturity_dates else None
        latest_mat = max(maturity_dates) if maturity_dates else None

        return PortfolioFinancialSummary(
            total_investment_inr=portfolio_allocation.total_allocated_inr,
            total_projected_interest_inr=total_interest,
            total_outcome_value_inr=total_outcome,
            total_periodic_income_per_month_inr=monthly_income,
            total_periodic_income_per_quarter_inr=quarterly_income,
            earliest_maturity_date=earliest_mat,
            latest_maturity_date=latest_mat,
            schemes_count=len(scheme_outcomes),
            scheme_outcomes=scheme_outcomes,
            portfolio_timeline=timeline,
            milestone_valuations=milestone_vals,
            portfolio_events=events,
            key_portfolio_assumptions=portfolio_assumptions,
        )

    def _build_portfolio_timeline_and_milestones(
        self,
        scheme_outcomes: List[SchemeFinancialOutcome],
        start_date: date,
        portfolio_horizon: int,
        total_allocated_capital: float,
    ) -> tuple[List[PortfolioTimelinePoint], List[TimelineEvent], List[MilestoneValuation]]:
        """
        Constructs:
        1. Event-aware timeline points for each year y in [1..portfolio_horizon].
        2. Chronological TimelineEvent stream (inceptions, annual cashflows, maturities).
        3. Milestone valuations at each scheme maturity date with NO silent reinvestment.
        """
        if not scheme_outcomes:
            return [], [], []

        events: List[TimelineEvent] = []

        # 1. Inception Event
        events.append(TimelineEvent(
            event_date=start_date,
            calendar_year=start_date.year,
            year_index=0,
            event_type=TimelineEventType.INCEPTION,
            scheme_id="PORTFOLIO",
            scheme_name="DakNivesh Portfolio",
            amount_inr=total_allocated_capital,
            description=f"Initial capital of ₹{total_allocated_capital:,.2f} deployed across {len(scheme_outcomes)} schemes.",
            cash_released_inr=0.0,
        ))

        # 2. Scheme Maturity & Payout Events
        for s in scheme_outcomes:
            # Maturity event
            if s.maturity_date and s.tenure_years:
                m_year_idx = int(round(s.tenure_years))
                # For periodic payout schemes (MIS, SCSS, TD), maturity releases principal
                if s.product_behavior_class == ProductBehaviorClass.PERIODIC_PAYOUT:
                    proceeds = s.maturity_principal_returned_inr if s.maturity_principal_returned_inr is not None else s.allocated_amount_inr
                    desc = f"{s.scheme_name} reaches statutory tenure maturity. Principal of ₹{proceeds:,.2f} returned to investor."
                else:
                    proceeds = s.maturity_proceeds_inr if s.maturity_proceeds_inr is not None else s.total_outcome_value_inr
                    desc = f"{s.scheme_name} reaches statutory maturity. Maturity proceeds of ₹{proceeds:,.2f} unlocked."

                events.append(TimelineEvent(
                    event_date=s.maturity_date,
                    calendar_year=s.maturity_date.year,
                    year_index=m_year_idx,
                    event_type=TimelineEventType.SCHEME_MATURITY,
                    scheme_id=s.scheme_id,
                    scheme_name=s.scheme_name,
                    amount_inr=proceeds,
                    description=desc,
                    cash_released_inr=proceeds,
                ))

            # Periodic payout events
            if s.periodic_payout_amount_inr and s.tenure_years:
                annual_cash = (
                    round(s.periodic_payout_amount_inr * 12.0, 2)
                    if s.payout_frequency.value == "MONTHLY"
                    else round(s.periodic_payout_amount_inr * 4.0, 2)
                )
                for y in range(1, int(round(s.tenure_years)) + 1):
                    p_date = add_calendar_years(start_date, y)
                    events.append(TimelineEvent(
                        event_date=p_date,
                        calendar_year=p_date.year,
                        year_index=y,
                        event_type=TimelineEventType.PERIODIC_PAYOUT,
                        scheme_id=s.scheme_id,
                        scheme_name=s.scheme_name,
                        amount_inr=annual_cash,
                        description=f"Annual {s.payout_frequency.value.lower()} cash distribution from {s.scheme_name}: ₹{annual_cash:,.2f}",
                        cash_released_inr=annual_cash,
                    ))

        # Sort events chronologically
        events.sort(key=lambda e: (e.calendar_year, e.event_date, e.year_index))

        # 3. Year-by-Year Timeline with Strict No Silent Reinvestment
        timeline_points: List[PortfolioTimelinePoint] = []
        cumulative_payouts_all = 0.0

        for y in range(1, portfolio_horizon + 1):
            cal_yr = start_date.year + y
            active_value = 0.0
            matured_cash = 0.0
            annual_interest_y = 0.0
            annual_payout_y = 0.0
            scheme_balances: Dict[str, float] = {}

            for s in scheme_outcomes:
                is_open_ended = (s.maturity_date is None)
                s_tenure = int(round(s.tenure_years)) if s.tenure_years else portfolio_horizon

                if is_open_ended:
                    # Open-ended scheme (Savings Account): active at year y
                    pt = next((p for p in s.yearly_projections if p.year_index == y), None)
                    bal = pt.closing_balance_inr if pt else s.allocated_amount_inr
                    interest_y = pt.interest_earned_inr if pt else 0.0
                    active_value += bal
                    annual_interest_y += interest_y
                    scheme_balances[s.scheme_id] = bal

                elif y < s_tenure:
                    # Scheme is active and compounding or paying income
                    pt = next((p for p in s.yearly_projections if p.year_index == y), None)
                    bal = pt.closing_balance_inr if pt else s.allocated_amount_inr
                    interest_y = pt.interest_earned_inr if pt else 0.0
                    payout_y = pt.payout_received_inr if pt else 0.0
                    active_value += bal
                    annual_interest_y += interest_y
                    annual_payout_y += payout_y
                    scheme_balances[s.scheme_id] = bal

                elif y == s_tenure:
                    # Scheme matures in this exact year!
                    # Proceeds are unlocked and become matured cash
                    if s.product_behavior_class == ProductBehaviorClass.PERIODIC_PAYOUT:
                        proceeds = s.maturity_principal_returned_inr if s.maturity_principal_returned_inr is not None else s.allocated_amount_inr
                    else:
                        proceeds = s.maturity_proceeds_inr if s.maturity_proceeds_inr is not None else s.total_outcome_value_inr
                    pt = next((p for p in s.yearly_projections if p.year_index == y), None)
                    interest_y = pt.interest_earned_inr if pt else 0.0
                    payout_y = pt.payout_received_inr if pt else 0.0
                    annual_interest_y += interest_y
                    annual_payout_y += payout_y
                    matured_cash += proceeds
                    scheme_balances[s.scheme_id] = proceeds

                else:
                    # Scheme already matured in an earlier year (y > s_tenure)!
                    # STRICT NO SILENT REINVESTMENT:
                    # Proceeds remain held as liquid/matured capital. Zero further interest.
                    if s.product_behavior_class == ProductBehaviorClass.PERIODIC_PAYOUT:
                        proceeds = s.maturity_principal_returned_inr if s.maturity_principal_returned_inr is not None else s.allocated_amount_inr
                    else:
                        proceeds = s.maturity_proceeds_inr if s.maturity_proceeds_inr is not None else s.total_outcome_value_inr
                    matured_cash += proceeds
                    scheme_balances[s.scheme_id] = proceeds

            cumulative_payouts_all += annual_payout_y
            total_port_bal = round(active_value + matured_cash, 2)
            cum_earnings = round(total_port_bal - total_allocated_capital + cumulative_payouts_all, 2)

            year_events = [e for e in events if e.year_index == y]

            timeline_points.append(PortfolioTimelinePoint(
                year_index=y,
                calendar_year=cal_yr,
                portfolio_balance_inr=total_port_bal,
                total_cumulative_earnings_inr=max(0.0, cum_earnings),
                total_payouts_received_to_date_inr=round(cumulative_payouts_all, 2),
                scheme_balances=scheme_balances,
                matured_cash_available_inr=round(matured_cash, 2),
                active_schemes_value_inr=round(active_value, 2),
                annual_interest_inr=round(annual_interest_y, 2),
                annual_payout_inr=round(annual_payout_y, 2),
                events=year_events,
            ))

        # 4. Build Milestone Valuations for Each Unique Scheme Maturity Date
        milestone_vals: List[MilestoneValuation] = []
        unique_maturity_dates = sorted(list({s.maturity_date for s in scheme_outcomes if s.maturity_date}))

        for m_date in unique_maturity_dates:
            m_year_idx = max(1, m_date.year - start_date.year)
            # Find corresponding timeline point
            t_pt = next((pt for pt in timeline_points if pt.year_index == m_year_idx), None)
            if not t_pt and timeline_points:
                t_pt = timeline_points[-1]

            maturing_schemes = [s.scheme_name for s in scheme_outcomes if s.maturity_date == m_date]
            label = f"Year {m_year_idx} Milestone ({', '.join(maturing_schemes)})"
            has_proj = any(
                s.maturity_value_classification == ValueClassification.PROJECTED
                for s in scheme_outcomes
                if (s.tenure_years and s.tenure_years >= m_year_idx) or s.maturity_date is None
            )

            port_val = t_pt.portfolio_balance_inr if t_pt else total_allocated_capital
            matured_c = t_pt.matured_cash_available_inr if t_pt else 0.0
            active_v = t_pt.active_schemes_value_inr if t_pt else total_allocated_capital
            cum_p = t_pt.total_payouts_received_to_date_inr if t_pt else 0.0
            s_vals = t_pt.scheme_balances if t_pt else {}

            milestone_vals.append(MilestoneValuation(
                valuation_date=m_date,
                calendar_year=m_date.year,
                year_index=m_year_idx,
                milestone_label=label,
                total_portfolio_value_inr=port_val,
                matured_cash_available_inr=matured_c,
                active_schemes_value_inr=active_v,
                cumulative_payouts_received_inr=cum_p,
                scheme_values=s_vals,
                has_projected_components=has_proj,
                notes=[
                    f"Valuation explicitly computed as of statutory milestone date {m_date.strftime('%d-%b-%Y')}.",
                    "No silent reinvestment assumed for matured proceeds: matured amounts are held as available cash.",
                ],
            ))

        return timeline_points, events, milestone_vals
