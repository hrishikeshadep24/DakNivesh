from __future__ import annotations
"""
5-Year Recurring Deposit (PO_RD) Calculator.
Statutory mechanics:
- Tenure: 60 months (5 years).
- Contribution: Monthly recurring deposit installment.
- Compounding: Quarterly compounding per National Savings Recurring Deposit Rules, 2019.
- Formula: Each monthly installment M earns interest compounded quarterly for (61 - m) / 3 quarters.
"""
from datetime import date
from typing import Optional, TYPE_CHECKING
from src.dak_nivesh.financial_engine.models import (
    SchemeFinancialOutcome,
    RateMetadata,
    PayoutFrequency,
    ValueClassification,
    YearlyProjectionPoint,
    FinancialCalculationStatus,
    ProductBehaviorClass,
)
if TYPE_CHECKING:
    from src.dak_nivesh.recommendation_contract.result_models import SchemeAllocation
from src.dak_nivesh.financial_engine.calculators.base import BaseSchemeCalculator, add_calendar_years


class RDCalculator(BaseSchemeCalculator):
    def calculate(self, *args, **kwargs) -> SchemeFinancialOutcome:
        scheme_id, scheme_name, P, role, inv_date, rate_info = self._resolve_inputs(
            "PO_RD", *args, **kwargs
        )
        r = rate_info.rate_pct / 100.0
        tenure_years = 5
        maturity_date = add_calendar_years(inv_date, tenure_years)

        if P == 0.0:
            return SchemeFinancialOutcome(
                scheme_id=scheme_id,
                scheme_name=scheme_name or "National Savings Recurring Deposit Account",
                role_in_plan=role,
                allocated_amount_inr=0.0,
                investment_date=inv_date,
                maturity_date=maturity_date,
                tenure_months=60,
                tenure_years=5.0,
                lock_in_years=3.0,
                rate_info=rate_info,
                payout_frequency=PayoutFrequency.AT_MATURITY,
                invested_principal_inr=0.0,
                active_balance_inr=0.0,
                total_payout_received_inr=0.0,
                maturity_principal_returned_inr=0.0,
                maturity_proceeds_inr=0.0,
                total_economic_value_inr=0.0,
                calculation_status=FinancialCalculationStatus.CALCULATED,
                product_behavior_class=ProductBehaviorClass.RECURRING_CONTRIBUTION,
                total_principal_inr=0.0,
                projected_interest_earned_inr=0.0,
                total_outcome_value_inr=0.0,
                maturity_value_classification=ValueClassification.SCHEME_DEFINED,
                calculation_method="RECURRING_MONTHLY_DEPOSIT_QUARTERLY_COMPOUNDING",
                tax_treatment="Taxable at slab rate; no Section 80C deduction",
            )

        # Distinguish monthly installment M from lump-sum capital envelope
        user_ctx = kwargs.get("user_context") or {}
        is_monthly_param = kwargs.get("is_monthly_installment", False)
        source_capacity = user_ctx.get("source_capacity")

        if is_monthly_param or source_capacity == "MONTHLY_RECURRING" or P < 6000.0:
            # P represents monthly installment M
            M = P
            total_principal = round(M * 60.0, 2)
        else:
            # P represents total 5-year capital envelope allocated to RD
            M = round(P / 60.0, 2)
            total_principal = P

        # Quarterly compounding rate factor
        quarterly_rate = r / 4.0

        timeline = []
        cum_interest = 0.0
        prev_closing = 0.0

        for y in range(1, tenure_years + 1):
            months_elapsed = y * 12
            annual_deposit = round(M * 12.0, 2)
            beg_bal = prev_closing

            # Calculate accrued balance at end of year y:
            # Sum of all deposits from month 1 to months_elapsed, compounded up to months_elapsed
            y_balance = 0.0
            for m in range(1, months_elapsed + 1):
                quarters = (months_elapsed + 1 - m) / 3.0
                y_balance += M * ((1.0 + quarterly_rate) ** quarters)
            y_balance = round(y_balance, 2)

            interest_y = round(y_balance - beg_bal - annual_deposit, 2)
            cum_interest = round(cum_interest + interest_y, 2)
            prev_closing = y_balance
            cal_yr = inv_date.year + y

            timeline.append(YearlyProjectionPoint(
                year_index=y,
                calendar_year=cal_yr,
                beginning_balance_inr=beg_bal,
                contribution_inr=annual_deposit,
                interest_earned_inr=interest_y,
                cumulative_interest_inr=cum_interest,
                closing_balance_inr=y_balance,
                payout_received_inr=0.0,
                cumulative_payouts_inr=0.0,
                total_economic_value_inr=y_balance,
                classification=ValueClassification.SCHEME_DEFINED,
            ))

        maturity_value = prev_closing
        total_interest = round(maturity_value - total_principal, 2)

        assumptions = [
            f"Statutory 5-year tenure under National Savings Recurring Deposit Scheme, 2019.",
            f"Monthly deposit installment of ₹{M:,.2f} over 60 months (total principal ₹{total_principal:,.2f}).",
            f"Notified interest rate of {rate_info.rate_pct:.2f}% p.a. compounded quarterly.",
            "Quarterly compounding applied strictly per statutory installment formula.",
        ]
        trade_offs = [
            "3-year lock-in period; premature closure before 3 years yields only savings bank interest rate.",
            "Interest is taxable at income tax slab rate.",
        ]

        return SchemeFinancialOutcome(
            scheme_id=scheme_id,
            scheme_name=scheme_name or "National Savings Recurring Deposit Account",
            role_in_plan=role,
            allocated_amount_inr=P,
            investment_date=inv_date,
            maturity_date=maturity_date,
            tenure_months=60,
            tenure_years=5.0,
            lock_in_years=3.0,
            rate_info=rate_info,
            payout_frequency=PayoutFrequency.AT_MATURITY,
            invested_principal_inr=total_principal,
            active_balance_inr=total_principal,
            total_payout_received_inr=0.0,
            maturity_principal_returned_inr=total_principal,
            maturity_proceeds_inr=maturity_value,
            total_economic_value_inr=maturity_value,
            calculation_status=FinancialCalculationStatus.CALCULATED,
            product_behavior_class=ProductBehaviorClass.RECURRING_CONTRIBUTION,
            total_principal_inr=total_principal,
            projected_interest_earned_inr=total_interest,
            total_outcome_value_inr=maturity_value,
            maturity_value_classification=ValueClassification.SCHEME_DEFINED,
            calculation_method="RECURRING_MONTHLY_DEPOSIT_QUARTERLY_COMPOUNDING",
            tax_treatment="Taxable at slab rate; no Section 80C deduction",
            key_assumptions=assumptions,
            trade_offs=trade_offs,
            yearly_projections=timeline,
        )
