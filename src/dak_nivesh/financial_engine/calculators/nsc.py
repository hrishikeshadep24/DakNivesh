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
from src.dak_nivesh.financial_engine.calculators.base import BaseSchemeCalculator, add_calendar_years

if TYPE_CHECKING:
    from src.dak_nivesh.recommendation_contract.result_models import SchemeAllocation


class NSCCalculator(BaseSchemeCalculator):
    def calculate(self, *args, **kwargs) -> SchemeFinancialOutcome:
        scheme_id, scheme_name, P, role, inv_date, rate = self._resolve_inputs("PO_NSC", *args, **kwargs)
        r = rate.rate_pct / 100.0
        tenure_years = 5
        maturity_date = add_calendar_years(inv_date, tenure_years)

        if P == 0.0:
            return SchemeFinancialOutcome(
                scheme_id=scheme_id,
                scheme_name=scheme_name or "National Savings Certificate (VIII Issue)",
                role_in_plan=role,
                allocated_amount_inr=0.0,
                investment_date=inv_date,
                maturity_date=maturity_date,
                tenure_months=60,
                tenure_years=5.0,
                lock_in_years=5.0,
                rate_info=rate,
                payout_frequency=PayoutFrequency.AT_MATURITY,
                invested_principal_inr=0.0,
                active_balance_inr=0.0,
                total_payout_received_inr=0.0,
                maturity_principal_returned_inr=0.0,
                maturity_proceeds_inr=0.0,
                total_economic_value_inr=0.0,
                calculation_status=FinancialCalculationStatus.CALCULATED,
                product_behavior_class=ProductBehaviorClass.LUMP_SUM_ACCUMULATION,
                total_principal_inr=0.0,
                projected_interest_earned_inr=0.0,
                total_outcome_value_inr=0.0,
                maturity_value_classification=ValueClassification.SCHEME_DEFINED,
                calculation_method="Annual compounding deemed reinvested until maturity",
                tax_treatment="Section 80C deduction on principal and reinvested interest (years 1-4). Final year interest taxable.",
                guarantee_status="SOVEREIGN_STATUTORY_FIXED_RATE",
            )

        balance = P
        cum_interest = 0.0
        timeline = []
        for y in range(1, tenure_years + 1):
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
            scheme_name=scheme_name or "National Savings Certificate (VIII Issue)",
            role_in_plan=role,
            allocated_amount_inr=P,
            investment_date=inv_date,
            maturity_date=maturity_date,
            tenure_months=60,
            tenure_years=5.0,
            lock_in_years=5.0,
            rate_info=rate,
            payout_frequency=PayoutFrequency.AT_MATURITY,
            invested_principal_inr=P,
            active_balance_inr=P,
            total_payout_received_inr=0.0,
            maturity_principal_returned_inr=P,
            maturity_proceeds_inr=balance,
            total_economic_value_inr=balance,
            calculation_status=FinancialCalculationStatus.CALCULATED,
            product_behavior_class=ProductBehaviorClass.LUMP_SUM_ACCUMULATION,
            total_principal_inr=P,
            projected_interest_earned_inr=total_interest,
            total_outcome_value_inr=balance,
            maturity_value_classification=ValueClassification.SCHEME_DEFINED,
            calculation_method="Annual compounding deemed reinvested until maturity",
            tax_treatment="Section 80C deduction on principal and reinvested interest (years 1-4). Final year interest taxable.",
            guarantee_status="SOVEREIGN_STATUTORY_FIXED_RATE",
            key_assumptions=[
                f"Statutory 5-year fixed maturity certificate at gazette rate {rate.rate_pct}%.",
                "Interest is compounded annually and deemed reinvested under Section 80C for the first 4 years.",
                "Full maturity proceeds (Principal + Interest) paid at end of 5 years.",
            ],
            trade_offs=[
                "Strict 5-year lock-in with premature withdrawal allowed only under extraordinary statutory conditions (gazette order/court decree/death).",
            ],
            yearly_projections=timeline,
        )
