from __future__ import annotations
from datetime import date
from typing import Optional, Any, TYPE_CHECKING
from src.dak_nivesh.financial_engine.models import (
    SchemeFinancialOutcome,
    RateMetadata,
    PayoutFrequency,
    ValueClassification,
    YearlyProjectionPoint,
    FinancialCalculationStatus,
    ProductBehaviorClass,
)
from src.dak_nivesh.financial_engine.calculators.base import BaseSchemeCalculator

if TYPE_CHECKING:
    from src.dak_nivesh.recommendation_contract.result_models import SchemeAllocation


class SavingsAccountCalculator(BaseSchemeCalculator):
    def calculate(self, *args, **kwargs) -> SchemeFinancialOutcome:
        scheme_id, scheme_name, P, role, inv_date, rate = self._resolve_inputs("PO_SB", *args, **kwargs)
        r = rate.rate_pct / 100.0

        # Determine projection horizon: from kwargs target_horizon_years, or user_context, or default 1
        horizon_years = kwargs.get("target_horizon_years") or kwargs.get("horizon_years")
        if not horizon_years and kwargs.get("user_context"):
            horizon_years = kwargs["user_context"].get("target_horizon_years")
        horizon = max(1, int(horizon_years or 1))

        if P == 0.0:
            return SchemeFinancialOutcome(
                scheme_id=scheme_id,
                scheme_name=scheme_name or "Post Office Savings Account",
                role_in_plan=role,
                allocated_amount_inr=0.0,
                investment_date=inv_date,
                maturity_date=None,
                tenure_months=None,
                tenure_years=None,
                lock_in_years=0.0,
                rate_info=rate,
                payout_frequency=PayoutFrequency.ON_DEMAND,
                invested_principal_inr=0.0,
                active_balance_inr=0.0,
                total_payout_received_inr=0.0,
                maturity_principal_returned_inr=None,
                maturity_proceeds_inr=None,
                total_economic_value_inr=0.0,
                calculation_status=FinancialCalculationStatus.CALCULATED,
                product_behavior_class=ProductBehaviorClass.FLEXIBLE_ON_DEMAND,
                total_principal_inr=0.0,
                projected_interest_earned_inr=0.0,
                total_outcome_value_inr=0.0,
                maturity_value_classification=ValueClassification.SCHEME_DEFINED,
                calculation_method="Annual interest credited based on minimum balance between 10th and month end",
                guarantee_status="SOVEREIGN_ON_DEMAND_SAVINGS",
                tax_treatment="Interest exempt up to ₹10,000 per financial year under Section 80TTA",
            )

        timeline = []
        balance = P
        cum_interest = 0.0
        for y in range(1, horizon + 1):
            beg_bal = balance
            interest = round(beg_bal * r, 2)
            balance = round(beg_bal + interest, 2)
            cum_interest = round(cum_interest + interest, 2)
            cal_yr = inv_date.year + y
            timeline.append(YearlyProjectionPoint(
                year_index=y,
                calendar_year=cal_yr,
                beginning_balance_inr=beg_bal,
                contribution_inr=0.0,
                interest_earned_inr=interest,
                cumulative_interest_inr=cum_interest,
                closing_balance_inr=balance,
                payout_received_inr=0.0,
                cumulative_payouts_inr=0.0,
                total_economic_value_inr=balance,
                classification=ValueClassification.SCHEME_DEFINED,
            ))

        total_interest = round(balance - P, 2)

        return SchemeFinancialOutcome(
            scheme_id=scheme_id,
            scheme_name=scheme_name or "Post Office Savings Account",
            role_in_plan=role,
            allocated_amount_inr=P,
            investment_date=inv_date,
            maturity_date=None,
            tenure_months=None,
            tenure_years=None,
            lock_in_years=0.0,
            rate_info=rate,
            payout_frequency=PayoutFrequency.ON_DEMAND,
            periodic_payout_amount_inr=None,
            invested_principal_inr=P,
            active_balance_inr=balance,
            total_payout_received_inr=0.0,
            maturity_principal_returned_inr=None,
            maturity_proceeds_inr=None,
            total_economic_value_inr=balance,
            calculation_status=FinancialCalculationStatus.CALCULATED,
            product_behavior_class=ProductBehaviorClass.FLEXIBLE_ON_DEMAND,
            total_principal_inr=P,
            projected_interest_earned_inr=total_interest,
            total_outcome_value_inr=balance,
            maturity_value_classification=ValueClassification.SCHEME_DEFINED,
            calculation_method="Annual interest credited based on minimum balance between 10th and month end",
            guarantee_status="SOVEREIGN_ON_DEMAND_SAVINGS",
            tax_treatment="Interest exempt up to ₹10,000 per financial year under Section 80TTA",
            key_assumptions=[
                "High liquidity buffer available on demand at any post office branch or ATM.",
                f"Statutory interest rate of {rate.rate_pct}% p.a. credited annually at end of financial year.",
                f"Projected over {horizon}-year portfolio horizon with zero lock-in penalty.",
            ],
            trade_offs=[
                "Lowest yield in the postal savings basket; primarily serving liquidity protection rather than aggressive compounding.",
            ],
            yearly_projections=timeline,
        )
