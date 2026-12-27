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


class TimeDepositCalculator(BaseSchemeCalculator):
    def __init__(self, tenure_years: int = 5):
        self.tenure_years = tenure_years

    def calculate(self, *args, **kwargs) -> SchemeFinancialOutcome:
        scheme_id, scheme_name, P, role, inv_date, rate = self._resolve_inputs(
            f"PO_TD_{self.tenure_years}Y", *args, **kwargs
        )
        r = rate.rate_pct / 100.0
        tenure_years = self.tenure_years
        maturity_date = add_calendar_years(inv_date, tenure_years)

        # Statutory TD compounding: compounded quarterly, payable/credited annually
        effective_annual_rate = ((1.0 + r / 4.0) ** 4.0) - 1.0

        if P == 0.0:
            return SchemeFinancialOutcome(
                scheme_id=scheme_id,
                scheme_name=scheme_name or f"Post Office Time Deposit ({tenure_years} Year)",
                role_in_plan=role,
                allocated_amount_inr=0.0,
                investment_date=inv_date,
                maturity_date=maturity_date,
                tenure_months=tenure_years * 12,
                tenure_years=float(tenure_years),
                lock_in_years=float(tenure_years),
                rate_info=rate,
                payout_frequency=PayoutFrequency.ANNUAL,
                invested_principal_inr=0.0,
                active_balance_inr=0.0,
                total_payout_received_inr=0.0,
                maturity_principal_returned_inr=0.0,
                maturity_proceeds_inr=0.0,
                total_economic_value_inr=0.0,
                calculation_status=FinancialCalculationStatus.CALCULATED,
                product_behavior_class=ProductBehaviorClass.PERIODIC_PAYOUT,
                total_principal_inr=0.0,
                projected_interest_earned_inr=0.0,
                total_outcome_value_inr=0.0,
                maturity_value_classification=ValueClassification.SCHEME_DEFINED,
                calculation_method="Quarterly compounding with annual interest credit",
                tax_treatment="5-year TD qualifies for Section 80C. 1Y, 2Y, 3Y do not.",
            )

        annual_interest = round(P * effective_annual_rate, 2)
        total_interest = round(annual_interest * tenure_years, 2)
        total_outcome = round(P + total_interest, 2)

        cum_interest = 0.0
        timeline = []
        for y in range(1, tenure_years + 1):
            cum_interest = round(cum_interest + annual_interest, 2)
            cal_yr = inv_date.year + y
            closing = P
            timeline.append(YearlyProjectionPoint(
                year_index=y,
                calendar_year=cal_yr,
                beginning_balance_inr=P,
                contribution_inr=0.0,
                interest_earned_inr=annual_interest,
                cumulative_interest_inr=cum_interest,
                closing_balance_inr=closing,
                payout_received_inr=annual_interest,
                cumulative_payouts_inr=cum_interest,
                total_economic_value_inr=round(P + cum_interest, 2),
                classification=ValueClassification.SCHEME_DEFINED,
            ))

        return SchemeFinancialOutcome(
            scheme_id=scheme_id,
            scheme_name=scheme_name or f"Post Office Time Deposit ({tenure_years} Year)",
            role_in_plan=role,
            allocated_amount_inr=P,
            investment_date=inv_date,
            maturity_date=maturity_date,
            tenure_months=tenure_years * 12,
            tenure_years=float(tenure_years),
            lock_in_years=float(tenure_years),
            rate_info=rate,
            payout_frequency=PayoutFrequency.ANNUAL,
            periodic_payout_amount_inr=annual_interest,
            invested_principal_inr=P,
            active_balance_inr=P,
            total_payout_received_inr=total_interest,
            maturity_principal_returned_inr=P,
            maturity_proceeds_inr=total_outcome,
            total_economic_value_inr=total_outcome,
            calculation_status=FinancialCalculationStatus.CALCULATED,
            product_behavior_class=ProductBehaviorClass.PERIODIC_PAYOUT,
            total_principal_inr=P,
            projected_interest_earned_inr=total_interest,
            total_outcome_value_inr=total_outcome,
            maturity_value_classification=ValueClassification.SCHEME_DEFINED,
            calculation_method="Quarterly compounding with annual interest disbursement",
            tax_treatment="5-year TD qualifies for Section 80C. 1Y, 2Y, 3Y do not qualify.",
            guarantee_status="SOVEREIGN_STATUTORY_FIXED_RATE",
            key_assumptions=[
                f"Statutory {tenure_years}-year fixed term deposit at gazette rate {rate.rate_pct}% p.a.",
                f"Interest compounded quarterly and paid/credited annually (effective annual yield {round(effective_annual_rate * 100, 2)}%).",
                "Principal returned in full at maturity.",
            ],
            trade_offs=[
                "Premature withdrawal before 6 months prohibited; post 6 months penalized with savings account interest rate.",
            ],
            yearly_projections=timeline,
        )
