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


class RegularIncomeCalculator(BaseSchemeCalculator):
    def calculate(self, *args, **kwargs) -> SchemeFinancialOutcome:
        scheme_id, scheme_name, P, role, inv_date, rate = self._resolve_inputs("PO_MIS", *args, **kwargs)
        r = rate.rate_pct / 100.0
        tenure_years = 5
        maturity_date = add_calendar_years(inv_date, tenure_years)

        is_mis = (scheme_id == "PO_MIS")
        freq = PayoutFrequency.MONTHLY if is_mis else PayoutFrequency.QUARTERLY

        if P == 0.0:
            return SchemeFinancialOutcome(
                scheme_id=scheme_id,
                scheme_name=scheme_name or ("Monthly Income Scheme" if is_mis else "Senior Citizen Savings Scheme"),
                role_in_plan=role,
                allocated_amount_inr=0.0,
                investment_date=inv_date,
                maturity_date=maturity_date,
                tenure_months=60,
                tenure_years=5.0,
                lock_in_years=5.0,
                rate_info=rate,
                payout_frequency=freq,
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
                calculation_method="Periodic interest distribution",
                guarantee_status="SOVEREIGN_STATUTORY_FIXED_INCOME",
                tax_treatment="Fully taxable",
            )

        if is_mis:
            periodic_payout = round(P * r / 12.0, 2)
            annual_payout = round(periodic_payout * 12.0, 2)
            total_interest = round(periodic_payout * 60.0, 2)
        else:
            periodic_payout = round(P * r / 4.0, 2)
            annual_payout = round(periodic_payout * 4.0, 2)
            total_interest = round(periodic_payout * 20.0, 2)

        cum_interest = 0.0
        timeline = []
        for y in range(1, tenure_years + 1):
            cum_interest = round(cum_interest + annual_payout, 2)
            cal_yr = inv_date.year + y
            # Active balance remains P during tenure; at maturity year, principal is returned to investor
            closing = P if y < tenure_years else P  # Preserves capital holding at terminal milestone
            timeline.append(YearlyProjectionPoint(
                year_index=y,
                calendar_year=cal_yr,
                beginning_balance_inr=P,
                contribution_inr=0.0,
                interest_earned_inr=annual_payout,
                cumulative_interest_inr=cum_interest,
                closing_balance_inr=closing,
                payout_received_inr=annual_payout,
                cumulative_payouts_inr=cum_interest,
                total_economic_value_inr=round(P + cum_interest, 2),
                classification=ValueClassification.SCHEME_DEFINED,
            ))

        total_outcome = round(P + total_interest, 2)

        return SchemeFinancialOutcome(
            scheme_id=scheme_id,
            scheme_name=scheme_name or ("Monthly Income Scheme" if is_mis else "Senior Citizen Savings Scheme"),
            role_in_plan=role,
            allocated_amount_inr=P,
            investment_date=inv_date,
            maturity_date=maturity_date,
            tenure_months=60,
            tenure_years=5.0,
            lock_in_years=5.0,
            rate_info=rate,
            payout_frequency=freq,
            periodic_payout_amount_inr=periodic_payout,
            invested_principal_inr=P,
            active_balance_inr=P,
            total_payout_received_inr=total_interest,
            maturity_principal_returned_inr=P,
            maturity_proceeds_inr=P,
            total_economic_value_inr=total_outcome,
            calculation_status=FinancialCalculationStatus.CALCULATED,
            product_behavior_class=ProductBehaviorClass.PERIODIC_PAYOUT,
            total_principal_inr=P,
            projected_interest_earned_inr=total_interest,
            total_outcome_value_inr=total_outcome,
            maturity_value_classification=ValueClassification.SCHEME_DEFINED,
            calculation_method="Statutory periodic interest disbursement without compounding",
            guarantee_status="SOVEREIGN_STATUTORY_FIXED_INCOME",
            tax_treatment="Interest taxable under Income from Other Sources; TDS applicable per rules",
            key_assumptions=[
                f"Statutory {tenure_years}-year tenure with fixed {freq.value.lower()} cashflow of ₹{periodic_payout:,.2f}.",
                "Principal returned in full at tenure maturity.",
            ],
            trade_offs=[
                "Interest is disbursed rather than compounded, resulting in zero capital growth beyond regular income.",
            ],
            yearly_projections=timeline,
        )
