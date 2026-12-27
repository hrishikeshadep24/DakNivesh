from __future__ import annotations
"""
Informational Benefit Calculator for Insurance, Social Security, and Pension Schemes.
Handles:
- PLI (6 schemes): Suraksha, Suvidha, Santosh, Sumangal, Yugal Suraksha, Bal Jeevan Bima
- RPLI (6 schemes): Gram Suraksha, Gram Suvidha, Gram Santosh, Gram Sumangal, Gram Priya, Bal Jeevan Bima
- Social Security (3 schemes): PMJJBY, PMSBY, APY

Architectural Invariant:
Never fabricate compound deposit interest or speculative investment returns for pure insurance
indemnity or statutory pension instruments. Returns structured statutory policy benefits
with calculation_status = INFORMATIONAL.
"""
from datetime import date
from typing import Dict, Any, Optional, List
from src.dak_nivesh.financial_engine.models import (
    SchemeFinancialOutcome,
    RateMetadata,
    PayoutFrequency,
    ValueClassification,
    FinancialCalculationStatus,
    ProductBehaviorClass,
)
from src.dak_nivesh.financial_engine.calculators.base import BaseSchemeCalculator


INFORMATIONAL_SCHEME_METADATA: Dict[str, Dict[str, Any]] = {
    # --------------------------------------------------------------------------
    # Postal Life Insurance (PLI)
    # --------------------------------------------------------------------------
    "PLI_SURAKSHA": {
        "scheme_name": "Postal Life Insurance - Suraksha (Whole Life Assurance)",
        "behavior": ProductBehaviorClass.INSURANCE_INDEMNITY,
        "policy_benefits": {
            "policy_type": "Whole Life Assurance",
            "min_sum_assured_inr": 20000.0,
            "max_sum_assured_inr": 5000000.0,
            "maturity_age_years": 80,
            "last_declared_bonus_per_thousand": 76.0,
            "bonus_type": "Simple reversionary bonus per ₹1,000 sum assured per annum",
            "death_benefit": "Full Sum Assured + Accrued Bonus paid to nominee",
            "loan_facility_after_years": 4,
            "surrender_allowed_after_years": 3,
            "tax_benefits": "Deduction under Section 80C; maturity/death proceeds exempt under Section 10(10D)",
        },
        "tax_treatment": "Premium deductible under Section 80C; proceeds exempt under Section 10(10D)",
        "assumptions": [
            "Statutory life assurance scheme operated by Department of Posts, Government of India.",
            "Bonus rate is declared periodically by Directorate of Postal Life Insurance (currently ₹76/₹1,000 SA/year).",
            "Policy matures when life assured attains 80 years of age, or upon prior death.",
        ],
    },
    "PLI_SUVIDHA": {
        "scheme_name": "Postal Life Insurance - Suvidha (Convertible Whole Life Assurance)",
        "behavior": ProductBehaviorClass.INSURANCE_INDEMNITY,
        "policy_benefits": {
            "policy_type": "Convertible Whole Life Assurance",
            "min_sum_assured_inr": 20000.0,
            "max_sum_assured_inr": 5000000.0,
            "conversion_option": "Option to convert into Endowment Assurance (Santosh) after 5 years",
            "whole_life_bonus_per_thousand": 76.0,
            "endowment_bonus_per_thousand": 52.0,
            "death_benefit": "Full Sum Assured + Accrued Bonus",
            "tax_benefits": "Section 80C and Section 10(10D) applicable",
        },
        "tax_treatment": "Premium deductible under Section 80C; proceeds exempt under Section 10(10D)",
        "assumptions": [
            "Whole life cover convertible into Endowment Assurance at end of 5 years (up to age 55).",
            "If not converted, continues as Whole Life Assurance with Whole Life bonus rates.",
        ],
    },
    "PLI_SANTOSH": {
        "scheme_name": "Postal Life Insurance - Santosh (Endowment Assurance)",
        "behavior": ProductBehaviorClass.INSURANCE_INDEMNITY,
        "policy_benefits": {
            "policy_type": "Endowment Assurance",
            "min_sum_assured_inr": 20000.0,
            "max_sum_assured_inr": 5000000.0,
            "maturity_age_options": [35, 40, 45, 50, 55, 58, 60],
            "last_declared_bonus_per_thousand": 52.0,
            "bonus_type": "Simple reversionary bonus per ₹1,000 sum assured per annum",
            "maturity_benefit": "Full Sum Assured + Accrued Bonus paid at predetermined age",
            "death_benefit": "Full Sum Assured + Accrued Bonus paid to nominee",
            "tax_benefits": "Section 80C and Section 10(10D) eligible",
        },
        "tax_treatment": "Premium deductible under Section 80C; proceeds exempt under Section 10(10D)",
        "assumptions": [
            "Statutory endowment policy with maturity tied to predetermined age (e.g. 50, 55, 58, 60).",
            "Current statutory bonus rate: ₹52 per ₹1,000 Sum Assured per year.",
        ],
    },
    "PLI_SUMANGAL": {
        "scheme_name": "Postal Life Insurance - Sumangal (Anticipated Endowment Assurance)",
        "behavior": ProductBehaviorClass.INSURANCE_INDEMNITY,
        "policy_benefits": {
            "policy_type": "Anticipated Endowment (Money Back)",
            "min_sum_assured_inr": 20000.0,
            "max_sum_assured_inr": 5000000.0,
            "terms_available_years": [15, 20],
            "survival_benefits_15yr": "20% each at 6, 9, 12 years; 40% + accrued bonus at 15 years",
            "survival_benefits_20yr": "20% each at 8, 12, 16 years; 40% + accrued bonus at 20 years",
            "last_declared_bonus_per_thousand": 48.0,
            "death_benefit": "Full Sum Assured + Accrued Bonus paid without deduction of periodic survival payouts",
        },
        "tax_treatment": "Section 80C on premium; survival payouts exempt under Section 10(10D)",
        "assumptions": [
            "Money-back life insurance policy with periodic survival disbursements.",
            "Death benefit includes full sum assured irrespective of prior survival payouts made.",
        ],
    },
    "PLI_YUGAL_SURAKSHA": {
        "scheme_name": "Postal Life Insurance - Yugal Suraksha (Joint Life Assurance)",
        "behavior": ProductBehaviorClass.INSURANCE_INDEMNITY,
        "policy_benefits": {
            "policy_type": "Joint Life Endowment Assurance",
            "min_sum_assured_inr": 20000.0,
            "max_sum_assured_inr": 5000000.0,
            "coverage": "Both spouses covered under a single policy; one spouse must be PLI eligible",
            "last_declared_bonus_per_thousand": 52.0,
            "maturity_benefit": "Full Sum Assured + Accrued Bonus paid if both survive to maturity",
            "death_benefit": "Sum Assured + Bonus paid on first death of either spouse",
        },
        "tax_treatment": "Section 80C on premium; payouts exempt under Section 10(10D)",
        "assumptions": [
            "Joint life protection covering husband and wife simultaneously.",
        ],
    },
    "PLI_BAL_JEEVAN_BIMA": {
        "scheme_name": "Postal Life Insurance - Bal Jeevan Bima (Children Policy)",
        "behavior": ProductBehaviorClass.INSURANCE_INDEMNITY,
        "policy_benefits": {
            "policy_type": "Children Life Assurance",
            "max_sum_assured_inr": 300000.0,
            "child_age_limits": "5 to 20 years",
            "parent_age_limit": "Parent (PLI policyholder) must not be over 45 years",
            "premium_waiver": "In case of parent's death, no further premiums payable; full SA + bonus paid on child maturity",
            "last_declared_bonus_per_thousand": 52.0,
        },
        "tax_treatment": "Section 80C on premium; proceeds exempt under Section 10(10D)",
        "assumptions": [
            "Insurance protection for children of PLI policyholders with built-in premium waiver.",
        ],
    },

    # --------------------------------------------------------------------------
    # Rural Postal Life Insurance (RPLI)
    # --------------------------------------------------------------------------
    "RPLI_GRAM_SURAKSHA": {
        "scheme_name": "Rural Postal Life Insurance - Gram Suraksha (Whole Life Assurance)",
        "behavior": ProductBehaviorClass.INSURANCE_INDEMNITY,
        "policy_benefits": {
            "policy_type": "Rural Whole Life Assurance",
            "min_sum_assured_inr": 10000.0,
            "max_sum_assured_inr": 1000000.0,
            "maturity_age_years": 80,
            "last_declared_bonus_per_thousand": 60.0,
            "death_benefit": "Full Sum Assured + Accrued Bonus",
            "eligibility": "All residents of rural areas in India",
        },
        "tax_treatment": "Section 80C eligible; Section 10(10D) tax-exempt proceeds",
        "assumptions": [
            "Low-premium, government-backed life assurance for rural citizens.",
            "Bonus rate: ₹60 per ₹1,000 Sum Assured per year.",
        ],
    },
    "RPLI_GRAM_SUVIDHA": {
        "scheme_name": "Rural Postal Life Insurance - Gram Suvidha (Convertible Whole Life)",
        "behavior": ProductBehaviorClass.INSURANCE_INDEMNITY,
        "policy_benefits": {
            "policy_type": "Rural Convertible Whole Life Assurance",
            "min_sum_assured_inr": 10000.0,
            "max_sum_assured_inr": 1000000.0,
            "conversion_option": "Convertible to Gram Santosh (Endowment) at 5 years",
            "whole_life_bonus_per_thousand": 60.0,
            "endowment_bonus_per_thousand": 48.0,
        },
        "tax_treatment": "Section 80C eligible; Section 10(10D) tax-exempt proceeds",
        "assumptions": ["Convertible after 5 years into endowment assurance."],
    },
    "RPLI_GRAM_SANTOSH": {
        "scheme_name": "Rural Postal Life Insurance - Gram Santosh (Endowment Assurance)",
        "behavior": ProductBehaviorClass.INSURANCE_INDEMNITY,
        "policy_benefits": {
            "policy_type": "Rural Endowment Assurance",
            "min_sum_assured_inr": 10000.0,
            "max_sum_assured_inr": 1000000.0,
            "last_declared_bonus_per_thousand": 48.0,
            "maturity_age_options": [35, 40, 45, 50, 55, 58, 60],
        },
        "tax_treatment": "Section 80C eligible; Section 10(10D) tax-exempt proceeds",
        "assumptions": ["Statutory endowment protection for rural citizens."],
    },
    "RPLI_GRAM_SUMANGAL": {
        "scheme_name": "Rural Postal Life Insurance - Gram Sumangal (Money Back)",
        "behavior": ProductBehaviorClass.INSURANCE_INDEMNITY,
        "policy_benefits": {
            "policy_type": "Rural Anticipated Endowment (Money Back)",
            "min_sum_assured_inr": 10000.0,
            "max_sum_assured_inr": 1000000.0,
            "terms_available_years": [15, 20],
            "last_declared_bonus_per_thousand": 45.0,
        },
        "tax_treatment": "Section 80C eligible; Section 10(10D) tax-exempt proceeds",
        "assumptions": ["Periodic cashback survival disbursements throughout tenure."],
    },
    "RPLI_GRAM_PRIYA": {
        "scheme_name": "Rural Postal Life Insurance - Gram Priya (10-Year RPLI)",
        "behavior": ProductBehaviorClass.INSURANCE_INDEMNITY,
        "policy_benefits": {
            "policy_type": "10-Year Short-Term Rural Life Assurance",
            "min_sum_assured_inr": 10000.0,
            "max_sum_assured_inr": 1000000.0,
            "survival_benefits": "20% at 4 years, 20% at 7 years, 60% + accrued bonus at 10 years",
            "last_declared_bonus_per_thousand": 45.0,
        },
        "tax_treatment": "Section 80C eligible; Section 10(10D) tax-exempt proceeds",
        "assumptions": ["Short-term 10-year life protection with money-back features."],
    },
    "RPLI_BAL_JEEVAN_BIMA": {
        "scheme_name": "Rural Postal Life Insurance - Bal Jeevan Bima (Rural Children Policy)",
        "behavior": ProductBehaviorClass.INSURANCE_INDEMNITY,
        "policy_benefits": {
            "policy_type": "Rural Children Policy",
            "max_sum_assured_inr": 100000.0,
            "child_age_limits": "5 to 20 years",
            "last_declared_bonus_per_thousand": 48.0,
            "premium_waiver": "In case of policyholder parent's death, future premiums waived",
        },
        "tax_treatment": "Section 80C eligible; Section 10(10D) tax-exempt proceeds",
        "assumptions": ["Dedicated life insurance for children of rural policyholders."],
    },

    # --------------------------------------------------------------------------
    # Social Security Schemes
    # --------------------------------------------------------------------------
    "SOC_SEC_PMJJBY": {
        "scheme_name": "Pradhan Mantri Jeevan Jyoti Bima Yojana (PMJJBY)",
        "behavior": ProductBehaviorClass.INSURANCE_INDEMNITY,
        "policy_benefits": {
            "benefit_type": "Term Life Insurance",
            "sum_insured_inr": 200000.0,
            "coverage": "Life risk cover of ₹2,00,000 in case of death of insured due to any cause",
            "annual_premium_inr": 436.0,
            "age_eligibility_years": "18 to 50 years",
            "coverage_period": "1st June to 31st May (annual renewable term)",
            "payout_condition": "Death of the subscriber due to any cause",
        },
        "tax_treatment": "Premium deductible under Section 80C; death benefit exempt under Section 10(10D)",
        "assumptions": [
            "Pure term life insurance; zero maturity value upon survival.",
            "Subscribers must have a savings bank account with auto-debit consent.",
        ],
    },
    "SOC_SEC_PMSBY": {
        "scheme_name": "Pradhan Mantri Suraksha Bima Yojana (PMSBY)",
        "behavior": ProductBehaviorClass.INSURANCE_INDEMNITY,
        "policy_benefits": {
            "benefit_type": "Accidental Death & Disability Cover",
            "accidental_death_cover_inr": 200000.0,
            "permanent_total_disability_cover_inr": 200000.0,
            "permanent_partial_disability_cover_inr": 100000.0,
            "annual_premium_inr": 20.0,
            "age_eligibility_years": "18 to 70 years",
            "coverage_period": "1st June to 31st May (annual renewable)",
        },
        "tax_treatment": "Exempt claim proceeds; no Section 80C for general insurance",
        "assumptions": [
            "Pure accidental insurance; zero maturity or survival benefit.",
            "Covers accidental death, total irreversible loss of both eyes or hands/feet.",
        ],
    },
    "SOC_SEC_APY": {
        "scheme_name": "Atal Pension Yojana (APY)",
        "behavior": ProductBehaviorClass.PENSION_BENEFIT,
        "policy_benefits": {
            "benefit_type": "Guaranteed Monthly Pension",
            "monthly_pension_slabs_inr": [1000, 2000, 3000, 4000, 5000],
            "pension_commencement_age_years": 60,
            "entry_age_years": "18 to 40 years",
            "spouse_guarantee": "Same pension amount paid to spouse upon subscriber's death",
            "nominee_corpus_return": "Accumulated pension corpus returned to nominee upon death of both subscriber and spouse",
            "government_guarantee": "Co-contribution and guaranteed minimum pension backed by Government of India",
        },
        "tax_treatment": "Contributions eligible under Section 80CCD(1B) up to ₹50,000; pension taxable as salary/income",
        "assumptions": [
            "Statutory defined-benefit pension scheme administered by PFRDA.",
            "Monthly contribution is age-graded based on entry age and chosen pension slab (₹1,000 - ₹5,000/mo).",
            "Pension payments begin upon attaining age 60 and continue for life.",
        ],
    },
}


class InformationalBenefitCalculator(BaseSchemeCalculator):
    """
    Authoritative calculator for Insurance, Social Security, and Pension schemes.
    Does NOT fabricate compound deposit growth.
    Emits structured statutory disclosures with calculation_status = INFORMATIONAL.
    """

    def calculate(self, *args, **kwargs) -> SchemeFinancialOutcome:
        scheme_id, scheme_name, P, role, inv_date, rate_info = self._resolve_inputs(
            "INFORMATIONAL", *args, **kwargs
        )
        meta = INFORMATIONAL_SCHEME_METADATA.get(scheme_id, {})
        s_name = scheme_name or meta.get("scheme_name", scheme_id)
        behavior = meta.get("behavior", ProductBehaviorClass.INSURANCE_INDEMNITY)
        policy_bens = meta.get("policy_benefits", {})
        tax_desc = meta.get("tax_treatment", "Per applicable Income Tax provisions")
        assumptions = meta.get("assumptions", [
            "Statutory scheme with benefits governed by government rules rather than deposit interest compounding."
        ])

        return SchemeFinancialOutcome(
            scheme_id=scheme_id,
            scheme_name=s_name,
            role_in_plan=role or "Protection / Social Security",
            allocated_amount_inr=P,
            investment_date=inv_date,
            maturity_date=None,
            tenure_months=None,
            tenure_years=None,
            lock_in_years=None,
            rate_info=rate_info,
            payout_frequency=PayoutFrequency.ON_DEMAND if behavior == ProductBehaviorClass.PENSION_BENEFIT else PayoutFrequency.AT_MATURITY,
            periodic_payout_amount_inr=None,
            invested_principal_inr=P,
            active_balance_inr=P,
            total_payout_received_inr=0.0,
            maturity_principal_returned_inr=None,
            maturity_proceeds_inr=None,
            total_economic_value_inr=P,
            calculation_status=FinancialCalculationStatus.INFORMATIONAL,
            product_behavior_class=behavior,
            status_explanation=(
                f"Statutory policy benefits for {s_name}. Financial value derives from policy protection, "
                "bonus declarations, and risk indemnity, not compound interest."
            ),
            policy_benefits=policy_bens,
            total_principal_inr=P,
            projected_interest_earned_inr=0.0,
            total_outcome_value_inr=P,
            maturity_value_classification=ValueClassification.SCHEME_DEFINED,
            calculation_method="STATUTORY_BENEFIT_SCHEDULE",
            guarantee_status="SOVEREIGN_GOVERNMENT_BACKED",
            tax_treatment=tax_desc,
            key_assumptions=assumptions,
            trade_offs=[
                "Pure insurance / pension coverage. Not a wealth compounding deposit instrument."
            ],
            yearly_projections=[],
        )
