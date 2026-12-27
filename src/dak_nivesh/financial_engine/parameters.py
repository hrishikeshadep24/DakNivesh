"""
Dak Nivesh Financial Parameters Registry.
Defines static statutory parameters, compounding rules, and default rates
with support for point-in-time enrichment from TemporalPolicyEngine.
"""
from datetime import date
from typing import Optional, Dict, Any
from src.dak_nivesh.financial_engine.models import RateMetadata, PayoutFrequency


# Statutory Baseline Parameters for Supported Small Savings Schemes
STATUTORY_SCHEME_SPECS: Dict[str, Dict[str, Any]] = {
    "PO_SSA": {
        "scheme_name": "Sukanya Samriddhi Account",
        "tenure_years": 21.0,
        "lock_in_years": 21.0,
        "payout_frequency": PayoutFrequency.AT_MATURITY,
        "compounding_frequency": "ANNUAL",
        "default_rate": 8.20,
        "rate_type": "FLOATING_QUARTERLY",
        "min_deposit": 250.0,
        "max_deposit": 150000.0,
        "deposit_multiple": 50.0,
        "tax_treatment": "Exempt-Exempt-Exempt (EEE) under Section 80C & Section 10(11A)",
        "calculation_method": "ANNUAL_COMPOUNDING_STATUTORY_21Y",
        "default_doc": "Government Savings Promotion General Rules, 2019 / Sukanya Samriddhi Account Rules, 2019",
    },
    "PO_NSC": {
        "scheme_name": "National Savings Certificate (VIII Issue)",
        "tenure_years": 5.0,
        "lock_in_years": 5.0,
        "payout_frequency": PayoutFrequency.AT_MATURITY,
        "compounding_frequency": "ANNUAL",
        "default_rate": 7.70,
        "rate_type": "FIXED_SOVEREIGN",
        "min_deposit": 1000.0,
        "max_deposit": None,
        "deposit_multiple": 100.0,
        "tax_treatment": "Section 80C deduction on investment & deemed reinvested interest (years 1-4)",
        "calculation_method": "ANNUAL_COMPOUNDING_5Y",
        "default_doc": "National Savings Certificates (VIII Issue) Rules, 2019",
    },
    "PO_NSC_VIII": {
        "scheme_name": "National Savings Certificate (VIII Issue)",
        "tenure_years": 5.0,
        "lock_in_years": 5.0,
        "payout_frequency": PayoutFrequency.AT_MATURITY,
        "compounding_frequency": "ANNUAL",
        "default_rate": 7.70,
        "rate_type": "FIXED_SOVEREIGN",
        "min_deposit": 1000.0,
        "max_deposit": None,
        "deposit_multiple": 100.0,
        "tax_treatment": "Section 80C deduction on investment & deemed reinvested interest (years 1-4)",
        "calculation_method": "ANNUAL_COMPOUNDING_5Y",
        "default_doc": "National Savings Certificates (VIII Issue) Rules, 2019",
    },
    "PO_SB": {
        "scheme_name": "Post Office Savings Account",
        "tenure_years": None,
        "lock_in_years": 0.0,
        "payout_frequency": PayoutFrequency.ON_DEMAND,
        "compounding_frequency": "SIMPLE",
        "default_rate": 4.00,
        "rate_type": "FLOATING_QUARTERLY",
        "min_deposit": 500.0,
        "max_deposit": None,
        "deposit_multiple": 10.0,
        "tax_treatment": "Exempt up to ₹10,000 under Section 80TTA (₹50,000 under 80TTB for seniors)",
        "calculation_method": "ON_DEMAND_SIMPLE_INTEREST",
        "default_doc": "Post Office Savings Account Scheme, 2019",
    },
    "PO_PPF": {
        "scheme_name": "Public Provident Fund",
        "tenure_years": 15.0,
        "lock_in_years": 15.0,
        "payout_frequency": PayoutFrequency.AT_MATURITY,
        "compounding_frequency": "ANNUAL",
        "default_rate": 7.10,
        "rate_type": "FLOATING_QUARTERLY",
        "min_deposit": 500.0,
        "max_deposit": 150000.0,
        "deposit_multiple": 50.0,
        "tax_treatment": "Exempt-Exempt-Exempt (EEE) under Section 80C & Section 10(11)",
        "calculation_method": "ANNUAL_COMPOUNDING_15Y",
        "default_doc": "Public Provident Fund Scheme, 2019",
    },
    "PO_TD_1YR": {
        "scheme_name": "1-Year Time Deposit",
        "tenure_years": 1.0,
        "lock_in_years": 0.5,
        "payout_frequency": PayoutFrequency.AT_MATURITY,
        "compounding_frequency": "QUARTERLY",
        "default_rate": 6.90,
        "rate_type": "FIXED_SOVEREIGN",
        "min_deposit": 1000.0,
        "max_deposit": None,
        "deposit_multiple": 100.0,
        "tax_treatment": "Taxable at citizen income tax slab rate",
        "calculation_method": "QUARTERLY_COMPOUNDING_ANNUAL_PAYOUT",
        "default_doc": "National Savings Time Deposit Scheme, 2019",
    },
    "PO_TD_2YR": {
        "scheme_name": "2-Year Time Deposit",
        "tenure_years": 2.0,
        "lock_in_years": 0.5,
        "payout_frequency": PayoutFrequency.AT_MATURITY,
        "compounding_frequency": "QUARTERLY",
        "default_rate": 7.00,
        "rate_type": "FIXED_SOVEREIGN",
        "min_deposit": 1000.0,
        "max_deposit": None,
        "deposit_multiple": 100.0,
        "tax_treatment": "Taxable at citizen income tax slab rate",
        "calculation_method": "QUARTERLY_COMPOUNDING_ANNUAL_PAYOUT",
        "default_doc": "National Savings Time Deposit Scheme, 2019",
    },
    "PO_TD_3YR": {
        "scheme_name": "3-Year Time Deposit",
        "tenure_years": 3.0,
        "lock_in_years": 0.5,
        "payout_frequency": PayoutFrequency.AT_MATURITY,
        "compounding_frequency": "QUARTERLY",
        "default_rate": 7.10,
        "rate_type": "FIXED_SOVEREIGN",
        "min_deposit": 1000.0,
        "max_deposit": None,
        "deposit_multiple": 100.0,
        "tax_treatment": "Taxable at citizen income tax slab rate",
        "calculation_method": "QUARTERLY_COMPOUNDING_ANNUAL_PAYOUT",
        "default_doc": "National Savings Time Deposit Scheme, 2019",
    },
    "PO_TD_5YR": {
        "scheme_name": "5-Year Time Deposit",
        "tenure_years": 5.0,
        "lock_in_years": 5.0,
        "payout_frequency": PayoutFrequency.AT_MATURITY,
        "compounding_frequency": "QUARTERLY",
        "default_rate": 7.50,
        "rate_type": "FIXED_SOVEREIGN",
        "min_deposit": 1000.0,
        "max_deposit": None,
        "deposit_multiple": 100.0,
        "tax_treatment": "Section 80C deduction eligible; annual interest taxable",
        "calculation_method": "QUARTERLY_COMPOUNDING_ANNUAL_PAYOUT",
        "default_doc": "National Savings Time Deposit Scheme, 2019",
    },
    "PO_MIS": {
        "scheme_name": "Monthly Income Scheme",
        "tenure_years": 5.0,
        "lock_in_years": 1.0,
        "payout_frequency": PayoutFrequency.MONTHLY,
        "compounding_frequency": "SIMPLE",
        "default_rate": 7.40,
        "rate_type": "FIXED_SOVEREIGN",
        "min_deposit": 1000.0,
        "max_deposit": 900000.0,
        "deposit_multiple": 1000.0,
        "tax_treatment": "Monthly interest taxable at slab rate; no Section 80C deduction",
        "calculation_method": "PERIODIC_SIMPLE_MONTHLY_PAYOUT",
        "default_doc": "National Savings Monthly Income Account Scheme, 2019",
    },
    "PO_SCSS": {
        "scheme_name": "Senior Citizens Savings Scheme",
        "tenure_years": 5.0,
        "lock_in_years": 1.0,
        "payout_frequency": PayoutFrequency.QUARTERLY,
        "compounding_frequency": "SIMPLE",
        "default_rate": 8.20,
        "rate_type": "FIXED_SOVEREIGN",
        "min_deposit": 1000.0,
        "max_deposit": 3000000.0,
        "deposit_multiple": 1000.0,
        "tax_treatment": "Section 80C eligible; quarterly interest taxable (80TTB deduction up to ₹50,000)",
        "calculation_method": "PERIODIC_SIMPLE_QUARTERLY_PAYOUT",
        "default_doc": "Senior Citizens' Savings Scheme, 2019",
    },
    "PO_KVP": {
        "scheme_name": "Kisan Vikas Patra",
        "tenure_years": 9.58,  # 115 months
        "lock_in_years": 2.5,
        "payout_frequency": PayoutFrequency.AT_MATURITY,
        "compounding_frequency": "ANNUAL",
        "default_rate": 7.50,
        "rate_type": "FIXED_SOVEREIGN",
        "min_deposit": 1000.0,
        "max_deposit": None,
        "deposit_multiple": 100.0,
        "tax_treatment": "Taxable on maturity; no Section 80C deduction",
        "calculation_method": "STATUTORY_DOUBLING_MATURITY",
        "default_doc": "Kisan Vikas Patra Scheme, 2019",
    },
    "PO_RD": {
        "scheme_name": "5-Year Recurring Deposit",
        "tenure_years": 5.0,
        "lock_in_years": 3.0,
        "payout_frequency": PayoutFrequency.AT_MATURITY,
        "compounding_frequency": "QUARTERLY",
        "default_rate": 6.70,
        "rate_type": "FIXED_SOVEREIGN",
        "min_deposit": 100.0,
        "max_deposit": None,
        "deposit_multiple": 10.0,
        "tax_treatment": "Interest taxable at slab rate; no Section 80C deduction",
        "calculation_method": "RECURRING_MONTHLY_DEPOSIT_COMPOUNDING",
        "default_doc": "National Savings Recurring Deposit Scheme, 2019",
    },
}


def resolve_scheme_rate(
    scheme_id: str,
    temporal_engine: Optional[Any] = None,
    as_of_date: Optional[date] = None,
) -> RateMetadata:
    """
    Resolves authoritative rate metadata for a scheme.
    If TemporalPolicyEngine is provided, queries the point-in-time verified policy record.
    Otherwise falls back to statutory baseline specification.
    """
    canonical_id = "PO_NSC" if scheme_id == "PO_NSC_VIII" else scheme_id
    spec = STATUTORY_SCHEME_SPECS.get(canonical_id, STATUTORY_SCHEME_SPECS.get(scheme_id, {}))
    
    rate = spec.get("default_rate", 7.0)
    rate_type = spec.get("rate_type", "FIXED_SOVEREIGN")
    comp_freq = spec.get("compounding_frequency", "ANNUAL")
    eff_from = date(2024, 1, 1)
    eff_to = None
    doc = spec.get("default_doc", "Statutory Small Savings Notification")

    if temporal_engine and as_of_date:
        res = temporal_engine.get_parameter(canonical_id, "interest_rate_nominal", as_of_date)
        if res.state.value == "FOUND" and res.value is not None:
            rate = float(res.value)
            eff_from = res.effective_from or eff_from
            eff_to = res.effective_to
            if res.provenance:
                doc = res.provenance.document_title or doc

    raw_payout = spec.get("payout_frequency", PayoutFrequency.AT_MATURITY)
    payout_freq = raw_payout.value if hasattr(raw_payout, "value") else str(raw_payout)

    return RateMetadata(
        rate_pct=rate,
        rate_type=rate_type,
        compounding_frequency=comp_freq,
        payout_frequency=payout_freq,
        effective_from=eff_from,
        effective_to=eff_to,
        source_document=doc,
        is_current=(eff_to is None or (as_of_date and eff_to > as_of_date)),
    )
