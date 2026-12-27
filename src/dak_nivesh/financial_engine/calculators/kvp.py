from __future__ import annotations
from datetime import date, timedelta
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


class KVPCalculator(BaseSchemeCalculator):
    def calculate(self, *args, **kwargs) -> SchemeFinancialOutcome:
        scheme_id, scheme_name, P, role, inv_date, rate = self._resolve_inputs("PO_KVP", *args, **kwargs)
        tenure_months = 115
        tenure_years = round(115 / 12.0, 2)
        total_days = int(115 * 30.4375)
        maturity_date = inv_date + timedelta(days=total_days)

        if P == 0.0:
            return SchemeFinancialOutcome(
                scheme_id=scheme_id,
                scheme_name=scheme_name or "Kisan Vikas Patra",
                role_in_plan=role,
                allocated_amount_inr=0.0,
                investment_date=inv_date,
                maturity_date=maturity_date,
                tenure_months=115,
                tenure_years=tenure_years,
                lock_in_years=2.5,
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
                calculation_method="Statutory doubling certificate rule (Maturity = 2 * Principal at 115 months)",
                tax_treatment="Interest taxable per slab; no Section 80C deduction; no TDS deducted at source",
                guarantee_status="SOVEREIGN_STATUTORY_FIXED_RATE",
            )

        maturity_value = round(P * 2.0, 2)
        total_interest = round(P, 2)
        annual_growth_rate = ((2.0) ** (1.0 / (115.0 / 12.0))) - 1.0

        timeline = []
        balance = P
        cum_interest = 0.0
        for y in range(1, 10):
            beg_bal = balance
            if y == 9:
                interest = round(maturity_value - beg_bal, 2)
                balance = maturity_value
            else:
                interest = round(beg_bal * annual_growth_rate, 2)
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

        return SchemeFinancialOutcome(
            scheme_id=scheme_id,
            scheme_name=scheme_name or "Kisan Vikas Patra",
            role_in_plan=role,
            allocated_amount_inr=P,
            investment_date=inv_date,
            maturity_date=maturity_date,
            tenure_months=115,
            tenure_years=tenure_years,
            lock_in_years=2.5,
            rate_info=rate,
            payout_frequency=PayoutFrequency.AT_MATURITY,
            invested_principal_inr=P,
            active_balance_inr=P,
            total_payout_received_inr=0.0,
            maturity_principal_returned_inr=P,
            maturity_proceeds_inr=maturity_value,
            total_economic_value_inr=maturity_value,
            calculation_status=FinancialCalculationStatus.CALCULATED,
            product_behavior_class=ProductBehaviorClass.LUMP_SUM_ACCUMULATION,
            total_principal_inr=P,
            projected_interest_earned_inr=total_interest,
            total_outcome_value_inr=maturity_value,
            maturity_value_classification=ValueClassification.SCHEME_DEFINED,
            calculation_method="Statutory doubling certificate rule (Maturity = 2 * Principal at 115 months)",
            tax_treatment="Interest taxable per slab; no Section 80C deduction; no TDS deducted at source",
            guarantee_status="SOVEREIGN_STATUTORY_FIXED_RATE",
            key_assumptions=[
                f"Statutory doubling guaranteed by Government of India at 115 months (9 years 7 months) for gazette rate {rate.rate_pct}%.",
                "Premature encashment permissible after 2 years and 6 months (lock-in).",
            ],
            trade_offs=[
                "No Section 80C tax deduction; returns are fully taxable on accrual/receipt.",
            ],
            yearly_projections=timeline,
        )
