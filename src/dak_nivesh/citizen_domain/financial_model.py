"""
DakNivesh - Citizen Domain Financial / Product Model (Phase 2.1)

Provides technically correct financial and product representations for all 27
canonical postal schemes, explicitly distinguishing between:
- Cash deposit limits (DepositFinancialProfile)
- Life / accident insurance coverage and premium modes (InsuranceFinancialProfile)
- Pension contribution and annuity targets (PensionFinancialProfile)
- Aggregate vs per-account statutory ceilings (LimitScope)
"""

from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field, ConfigDict


class ProductFamily(str, Enum):
    """Broad product classification within India Post / MoF offerings."""
    SMALL_SAVINGS = "SMALL_SAVINGS"
    POSTAL_LIFE_INSURANCE = "POSTAL_LIFE_INSURANCE"
    RURAL_POSTAL_LIFE_INSURANCE = "RURAL_POSTAL_LIFE_INSURANCE"
    SOCIAL_SECURITY = "SOCIAL_SECURITY"


class ProductType(str, Enum):
    """Specific technical financial instrument type."""
    SAVINGS_DEPOSIT = "SAVINGS_DEPOSIT"
    TERM_DEPOSIT = "TERM_DEPOSIT"
    RECURRING_DEPOSIT = "RECURRING_DEPOSIT"
    PROVIDENT_FUND = "PROVIDENT_FUND"
    SAVINGS_CERTIFICATE = "SAVINGS_CERTIFICATE"
    PENSION = "PENSION"
    LIFE_INSURANCE = "LIFE_INSURANCE"
    ACCIDENT_INSURANCE = "ACCIDENT_INSURANCE"
    SOCIAL_SECURITY_INSURANCE = "SOCIAL_SECURITY_INSURANCE"


class ContributionMode(str, Enum):
    """How funds enter the product."""
    LUMP_SUM = "LUMP_SUM"
    RECURRING_MONTHLY = "RECURRING_MONTHLY"
    RECURRING_ANNUAL = "RECURRING_ANNUAL"
    FLEXIBLE_ANNUAL = "FLEXIBLE_ANNUAL"
    FLEXIBLE_ON_DEMAND = "FLEXIBLE_ON_DEMAND"
    INSURANCE_PREMIUM = "INSURANCE_PREMIUM"
    PENSION_CONTRIBUTION = "PENSION_CONTRIBUTION"


class ContributionFrequency(str, Enum):
    """Statutory or typical frequency of contributions."""
    ONE_TIME = "ONE_TIME"
    MONTHLY = "MONTHLY"
    ANNUAL = "ANNUAL"
    FLEXIBLE = "FLEXIBLE"
    AGE_GRADED_PERIODIC = "AGE_GRADED_PERIODIC"
    UNKNOWN = "UNKNOWN"


class LimitScope(str, Enum):
    """Boundary scope of statutory investment / deposit / coverage caps."""
    PER_TRANSACTION = "PER_TRANSACTION"
    PER_ACCOUNT = "PER_ACCOUNT"
    PER_FINANCIAL_YEAR = "PER_FINANCIAL_YEAR"
    AGGREGATE_ACROSS_ACCOUNTS = "AGGREGATE_ACROSS_ACCOUNTS"
    SUM_ASSURED = "SUM_ASSURED"
    PREMIUM_FIXED = "PREMIUM_FIXED"
    NONE = "NONE"
    UNKNOWN = "UNKNOWN"


class DepositFinancialProfile(BaseModel):
    """Financial parameters for cash deposit, certificate, and provident fund schemes."""
    min_deposit: Optional[float] = None
    max_deposit: Optional[float] = None
    deposit_multiples: Optional[float] = None
    deposit_limit_scope: LimitScope = LimitScope.PER_ACCOUNT
    tenure_months: Optional[int] = None
    lock_in_years: Optional[float] = None
    annual_interest_rate_pct: Optional[float] = None
    compounding_frequency: Optional[str] = None
    interest_payout: Optional[str] = None
    is_tax_deductible_80c: bool = False
    is_tax_free_interest: bool = False
    notes: Optional[str] = None


class InsuranceFinancialProfile(BaseModel):
    """Financial parameters for insurance policies (PLI, RPLI, PMSBY, PMJJBY)."""
    min_sum_assured: Optional[float] = None
    max_sum_assured: Optional[float] = None
    premium_frequency: List[str] = Field(
        default_factory=lambda: ["MONTHLY", "HALF_YEARLY", "ANNUAL"]
    )
    has_modeled_premium_table: bool = False
    premium_schedule_status: str = "UNKNOWN_NOT_MODELED"
    fixed_annual_premium: Optional[float] = None
    annual_bonus_per_thousand: Optional[float] = None
    is_life_cover: bool = True
    is_accident_cover: bool = False
    notes: Optional[str] = None


class PensionFinancialProfile(BaseModel):
    """Financial parameters for pension programs (APY)."""
    min_monthly_pension: Optional[float] = None
    max_monthly_pension: Optional[float] = None
    pension_options: List[float] = Field(
        default_factory=lambda: [1000.0, 2000.0, 3000.0, 4000.0, 5000.0]
    )
    vesting_age: int = 60
    has_modeled_contribution_table: bool = False
    contribution_schedule_status: str = "UNKNOWN_NOT_MODELED"
    notes: Optional[str] = None


class SchemeFinancialProfile(BaseModel):
    """Composite canonical financial and product definition for a scheme."""
    scheme_id: str
    scheme_name: str
    family: ProductFamily
    product_type: ProductType
    contribution_mode: ContributionMode
    contribution_frequency: ContributionFrequency
    limit_scope: LimitScope
    deposit_profile: Optional[DepositFinancialProfile] = None
    insurance_profile: Optional[InsuranceFinancialProfile] = None
    pension_profile: Optional[PensionFinancialProfile] = None
    is_market_linked: bool = False
    sovereign_guarantee: bool = True

    model_config = ConfigDict(frozen=False)


# ==============================================================================
# CANONICAL FINANCIAL PROFILES FOR ALL 27 SCHEMES
# ==============================================================================

CANONICAL_FINANCIAL_PROFILES: Dict[str, SchemeFinancialProfile] = {
    # --------------------------------------------------------------------------
    # 1. Post Office Savings Account (PO_SB)
    # --------------------------------------------------------------------------
    "PO_SB": SchemeFinancialProfile(
        scheme_id="PO_SB",
        scheme_name="Post Office Savings Account",
        family=ProductFamily.SMALL_SAVINGS,
        product_type=ProductType.SAVINGS_DEPOSIT,
        contribution_mode=ContributionMode.FLEXIBLE_ON_DEMAND,
        contribution_frequency=ContributionFrequency.FLEXIBLE,
        limit_scope=LimitScope.NONE,
        deposit_profile=DepositFinancialProfile(
            min_deposit=500.0,
            max_deposit=None,
            deposit_multiples=None,
            deposit_limit_scope=LimitScope.NONE,
            tenure_months=None,
            lock_in_years=0.0,
            annual_interest_rate_pct=4.0,
            compounding_frequency="ANNUAL",
            interest_payout="ANNUAL",
            is_tax_deductible_80c=False,
            is_tax_free_interest=True,
            notes="No statutory upper ceiling. Section 80TTA exemption up to ₹10,000/yr on interest."
        )
    ),

    # --------------------------------------------------------------------------
    # 2. 1-Year Time Deposit (PO_TD_1YR)
    # --------------------------------------------------------------------------
    "PO_TD_1YR": SchemeFinancialProfile(
        scheme_id="PO_TD_1YR",
        scheme_name="1-Year Post Office Time Deposit",
        family=ProductFamily.SMALL_SAVINGS,
        product_type=ProductType.TERM_DEPOSIT,
        contribution_mode=ContributionMode.LUMP_SUM,
        contribution_frequency=ContributionFrequency.ONE_TIME,
        limit_scope=LimitScope.NONE,
        deposit_profile=DepositFinancialProfile(
            min_deposit=1000.0,
            max_deposit=None,
            deposit_multiples=100.0,
            deposit_limit_scope=LimitScope.NONE,
            tenure_months=12,
            lock_in_years=0.5,
            annual_interest_rate_pct=6.9,
            compounding_frequency="QUARTERLY",
            interest_payout="ANNUAL",
            is_tax_deductible_80c=False,
            is_tax_free_interest=False,
            notes="No upper limit. Multiples of ₹100. Premature withdrawal allowed after 6 months."
        )
    ),

    # --------------------------------------------------------------------------
    # 3. 2-Year Time Deposit (PO_TD_2YR)
    # --------------------------------------------------------------------------
    "PO_TD_2YR": SchemeFinancialProfile(
        scheme_id="PO_TD_2YR",
        scheme_name="2-Year Post Office Time Deposit",
        family=ProductFamily.SMALL_SAVINGS,
        product_type=ProductType.TERM_DEPOSIT,
        contribution_mode=ContributionMode.LUMP_SUM,
        contribution_frequency=ContributionFrequency.ONE_TIME,
        limit_scope=LimitScope.NONE,
        deposit_profile=DepositFinancialProfile(
            min_deposit=1000.0,
            max_deposit=None,
            deposit_multiples=100.0,
            deposit_limit_scope=LimitScope.NONE,
            tenure_months=24,
            lock_in_years=0.5,
            annual_interest_rate_pct=7.0,
            compounding_frequency="QUARTERLY",
            interest_payout="ANNUAL",
            is_tax_deductible_80c=False,
            is_tax_free_interest=False,
            notes="No upper limit. Multiples of ₹100. Premature withdrawal allowed after 6 months."
        )
    ),

    # --------------------------------------------------------------------------
    # 4. 3-Year Time Deposit (PO_TD_3YR)
    # --------------------------------------------------------------------------
    "PO_TD_3YR": SchemeFinancialProfile(
        scheme_id="PO_TD_3YR",
        scheme_name="3-Year Post Office Time Deposit",
        family=ProductFamily.SMALL_SAVINGS,
        product_type=ProductType.TERM_DEPOSIT,
        contribution_mode=ContributionMode.LUMP_SUM,
        contribution_frequency=ContributionFrequency.ONE_TIME,
        limit_scope=LimitScope.NONE,
        deposit_profile=DepositFinancialProfile(
            min_deposit=1000.0,
            max_deposit=None,
            deposit_multiples=100.0,
            deposit_limit_scope=LimitScope.NONE,
            tenure_months=36,
            lock_in_years=0.5,
            annual_interest_rate_pct=7.1,
            compounding_frequency="QUARTERLY",
            interest_payout="ANNUAL",
            is_tax_deductible_80c=False,
            is_tax_free_interest=False,
            notes="No upper limit. Multiples of ₹100. Premature withdrawal allowed after 6 months."
        )
    ),

    # --------------------------------------------------------------------------
    # 5. 5-Year Time Deposit (PO_TD_5YR)
    # --------------------------------------------------------------------------
    "PO_TD_5YR": SchemeFinancialProfile(
        scheme_id="PO_TD_5YR",
        scheme_name="5-Year Post Office Time Deposit",
        family=ProductFamily.SMALL_SAVINGS,
        product_type=ProductType.TERM_DEPOSIT,
        contribution_mode=ContributionMode.LUMP_SUM,
        contribution_frequency=ContributionFrequency.ONE_TIME,
        limit_scope=LimitScope.NONE,
        deposit_profile=DepositFinancialProfile(
            min_deposit=1000.0,
            max_deposit=None,
            deposit_multiples=100.0,
            deposit_limit_scope=LimitScope.NONE,
            tenure_months=60,
            lock_in_years=5.0,
            annual_interest_rate_pct=7.5,
            compounding_frequency="QUARTERLY",
            interest_payout="ANNUAL",
            is_tax_deductible_80c=True,
            is_tax_free_interest=False,
            notes="No upper limit. Qualifies for Section 80C tax deduction up to ₹1.5L."
        )
    ),

    # --------------------------------------------------------------------------
    # 6. 5-Year Recurring Deposit (PO_RD)
    # --------------------------------------------------------------------------
    "PO_RD": SchemeFinancialProfile(
        scheme_id="PO_RD",
        scheme_name="5-Year National Savings Recurring Deposit Account",
        family=ProductFamily.SMALL_SAVINGS,
        product_type=ProductType.RECURRING_DEPOSIT,
        contribution_mode=ContributionMode.RECURRING_MONTHLY,
        contribution_frequency=ContributionFrequency.MONTHLY,
        limit_scope=LimitScope.NONE,
        deposit_profile=DepositFinancialProfile(
            min_deposit=100.0,
            max_deposit=None,
            deposit_multiples=10.0,
            deposit_limit_scope=LimitScope.NONE,
            tenure_months=60,
            lock_in_years=3.0,
            annual_interest_rate_pct=6.7,
            compounding_frequency="QUARTERLY",
            interest_payout="MATURITY",
            is_tax_deductible_80c=False,
            is_tax_free_interest=False,
            notes="Monthly minimum ₹100, multiples of ₹10. No maximum limit. Loan up to 50% after 1 year."
        )
    ),

    # --------------------------------------------------------------------------
    # 7. Monthly Income Scheme (PO_MIS)
    # --------------------------------------------------------------------------
    "PO_MIS": SchemeFinancialProfile(
        scheme_id="PO_MIS",
        scheme_name="Post Office Monthly Income Scheme",
        family=ProductFamily.SMALL_SAVINGS,
        product_type=ProductType.SAVINGS_DEPOSIT,
        contribution_mode=ContributionMode.LUMP_SUM,
        contribution_frequency=ContributionFrequency.ONE_TIME,
        limit_scope=LimitScope.AGGREGATE_ACROSS_ACCOUNTS,
        deposit_profile=DepositFinancialProfile(
            min_deposit=1000.0,
            max_deposit=900000.0,
            deposit_multiples=1000.0,
            deposit_limit_scope=LimitScope.AGGREGATE_ACROSS_ACCOUNTS,
            tenure_months=60,
            lock_in_years=1.0,
            annual_interest_rate_pct=7.4,
            compounding_frequency="MONTHLY_SIMPLE",
            interest_payout="MONTHLY",
            is_tax_deductible_80c=False,
            is_tax_free_interest=False,
            notes="Statutory ceiling: ₹9,00,000 for single account, ₹15,00,000 for joint account across all accounts."
        )
    ),

    # --------------------------------------------------------------------------
    # 8. Senior Citizens' Savings Scheme (PO_SCSS)
    # --------------------------------------------------------------------------
    "PO_SCSS": SchemeFinancialProfile(
        scheme_id="PO_SCSS",
        scheme_name="Senior Citizens' Savings Scheme",
        family=ProductFamily.SMALL_SAVINGS,
        product_type=ProductType.SAVINGS_DEPOSIT,
        contribution_mode=ContributionMode.LUMP_SUM,
        contribution_frequency=ContributionFrequency.ONE_TIME,
        limit_scope=LimitScope.AGGREGATE_ACROSS_ACCOUNTS,
        deposit_profile=DepositFinancialProfile(
            min_deposit=1000.0,
            max_deposit=3000000.0,
            deposit_multiples=1000.0,
            deposit_limit_scope=LimitScope.AGGREGATE_ACROSS_ACCOUNTS,
            tenure_months=60,
            lock_in_years=1.0,
            annual_interest_rate_pct=8.2,
            compounding_frequency="QUARTERLY_SIMPLE",
            interest_payout="QUARTERLY",
            is_tax_deductible_80c=True,
            is_tax_free_interest=False,
            notes="Aggregate statutory ceiling ₹30 Lakh across all accounts per citizen. 80C eligible."
        )
    ),

    # --------------------------------------------------------------------------
    # 9. Public Provident Fund (PO_PPF)
    # --------------------------------------------------------------------------
    "PO_PPF": SchemeFinancialProfile(
        scheme_id="PO_PPF",
        scheme_name="Public Provident Fund",
        family=ProductFamily.SMALL_SAVINGS,
        product_type=ProductType.PROVIDENT_FUND,
        contribution_mode=ContributionMode.FLEXIBLE_ANNUAL,
        contribution_frequency=ContributionFrequency.ANNUAL,
        limit_scope=LimitScope.PER_FINANCIAL_YEAR,
        deposit_profile=DepositFinancialProfile(
            min_deposit=500.0,
            max_deposit=150000.0,
            deposit_multiples=50.0,
            deposit_limit_scope=LimitScope.PER_FINANCIAL_YEAR,
            tenure_months=180,
            lock_in_years=15.0,
            annual_interest_rate_pct=7.1,
            compounding_frequency="ANNUAL",
            interest_payout="MATURITY",
            is_tax_deductible_80c=True,
            is_tax_free_interest=True,
            notes="Statutory ceiling ₹1,50,000 per financial year across all accounts including minor. EEE tax status."
        )
    ),

    # --------------------------------------------------------------------------
    # 10. Sukanya Samriddhi Account (PO_SSA)
    # --------------------------------------------------------------------------
    "PO_SSA": SchemeFinancialProfile(
        scheme_id="PO_SSA",
        scheme_name="Sukanya Samriddhi Account",
        family=ProductFamily.SMALL_SAVINGS,
        product_type=ProductType.PROVIDENT_FUND,
        contribution_mode=ContributionMode.FLEXIBLE_ANNUAL,
        contribution_frequency=ContributionFrequency.ANNUAL,
        limit_scope=LimitScope.PER_FINANCIAL_YEAR,
        deposit_profile=DepositFinancialProfile(
            min_deposit=250.0,
            max_deposit=150000.0,
            deposit_multiples=50.0,
            deposit_limit_scope=LimitScope.PER_FINANCIAL_YEAR,
            tenure_months=252,
            lock_in_years=21.0,
            annual_interest_rate_pct=8.2,
            compounding_frequency="ANNUAL",
            interest_payout="MATURITY",
            is_tax_deductible_80c=True,
            is_tax_free_interest=True,
            notes="Statutory ceiling ₹1,50,000 per financial year per girl child account. EEE tax status."
        )
    ),

    # --------------------------------------------------------------------------
    # 11. National Savings Certificate (PO_NSC)
    # --------------------------------------------------------------------------
    "PO_NSC": SchemeFinancialProfile(
        scheme_id="PO_NSC",
        scheme_name="National Savings Certificate (VIII Issue)",
        family=ProductFamily.SMALL_SAVINGS,
        product_type=ProductType.SAVINGS_CERTIFICATE,
        contribution_mode=ContributionMode.LUMP_SUM,
        contribution_frequency=ContributionFrequency.ONE_TIME,
        limit_scope=LimitScope.NONE,
        deposit_profile=DepositFinancialProfile(
            min_deposit=1000.0,
            max_deposit=None,
            deposit_multiples=100.0,
            deposit_limit_scope=LimitScope.NONE,
            tenure_months=60,
            lock_in_years=5.0,
            annual_interest_rate_pct=7.7,
            compounding_frequency="ANNUAL",
            interest_payout="MATURITY",
            is_tax_deductible_80c=True,
            is_tax_free_interest=False,
            notes="No upper deposit limit. Reinvested interest qualifies for Section 80C deduction."
        )
    ),

    # --------------------------------------------------------------------------
    # 12. Kisan Vikas Patra (PO_KVP)
    # --------------------------------------------------------------------------
    "PO_KVP": SchemeFinancialProfile(
        scheme_id="PO_KVP",
        scheme_name="Kisan Vikas Patra",
        family=ProductFamily.SMALL_SAVINGS,
        product_type=ProductType.SAVINGS_CERTIFICATE,
        contribution_mode=ContributionMode.LUMP_SUM,
        contribution_frequency=ContributionFrequency.ONE_TIME,
        limit_scope=LimitScope.NONE,
        deposit_profile=DepositFinancialProfile(
            min_deposit=1000.0,
            max_deposit=None,
            deposit_multiples=100.0,
            deposit_limit_scope=LimitScope.NONE,
            tenure_months=115,
            lock_in_years=2.5,
            annual_interest_rate_pct=7.5,
            compounding_frequency="ANNUAL",
            interest_payout="MATURITY",
            is_tax_deductible_80c=False,
            is_tax_free_interest=False,
            notes="Doubles principal in 115 months (9.58 years). No maximum limit. Premature encashment after 2.5 years."
        )
    ),

    # --------------------------------------------------------------------------
    # 13. PLI - Suraksha (Whole Life Assurance)
    # --------------------------------------------------------------------------
    "PLI_SURAKSHA": SchemeFinancialProfile(
        scheme_id="PLI_SURAKSHA",
        scheme_name="Whole Life Assurance (Suraksha)",
        family=ProductFamily.POSTAL_LIFE_INSURANCE,
        product_type=ProductType.LIFE_INSURANCE,
        contribution_mode=ContributionMode.INSURANCE_PREMIUM,
        contribution_frequency=ContributionFrequency.MONTHLY,
        limit_scope=LimitScope.SUM_ASSURED,
        insurance_profile=InsuranceFinancialProfile(
            min_sum_assured=20000.0,
            max_sum_assured=5000000.0,
            has_modeled_premium_table=False,
            premium_schedule_status="UNKNOWN_NOT_MODELED",
            annual_bonus_per_thousand=76.0,
            is_life_cover=True,
            is_accident_cover=False,
            notes="Statutory limits apply to Sum Assured (₹20k to ₹50L). Periodic premiums are actuarial age-graded."
        )
    ),

    # --------------------------------------------------------------------------
    # 14. PLI - Suvidha (Convertible Whole Life Assurance)
    # --------------------------------------------------------------------------
    "PLI_SUVIDHA": SchemeFinancialProfile(
        scheme_id="PLI_SUVIDHA",
        scheme_name="Convertible Whole Life Assurance (Suvidha)",
        family=ProductFamily.POSTAL_LIFE_INSURANCE,
        product_type=ProductType.LIFE_INSURANCE,
        contribution_mode=ContributionMode.INSURANCE_PREMIUM,
        contribution_frequency=ContributionFrequency.MONTHLY,
        limit_scope=LimitScope.SUM_ASSURED,
        insurance_profile=InsuranceFinancialProfile(
            min_sum_assured=20000.0,
            max_sum_assured=5000000.0,
            has_modeled_premium_table=False,
            premium_schedule_status="UNKNOWN_NOT_MODELED",
            annual_bonus_per_thousand=76.0,
            is_life_cover=True,
            is_accident_cover=False,
            notes="Sum Assured ₹20k to ₹50L. Option to convert to Endowment Assurance at end of 5 years."
        )
    ),

    # --------------------------------------------------------------------------
    # 15. PLI - Santosh (Endowment Assurance)
    # --------------------------------------------------------------------------
    "PLI_SANTOSH": SchemeFinancialProfile(
        scheme_id="PLI_SANTOSH",
        scheme_name="Endowment Assurance (Santosh)",
        family=ProductFamily.POSTAL_LIFE_INSURANCE,
        product_type=ProductType.LIFE_INSURANCE,
        contribution_mode=ContributionMode.INSURANCE_PREMIUM,
        contribution_frequency=ContributionFrequency.MONTHLY,
        limit_scope=LimitScope.SUM_ASSURED,
        insurance_profile=InsuranceFinancialProfile(
            min_sum_assured=20000.0,
            max_sum_assured=5000000.0,
            has_modeled_premium_table=False,
            premium_schedule_status="UNKNOWN_NOT_MODELED",
            annual_bonus_per_thousand=52.0,
            is_life_cover=True,
            is_accident_cover=False,
            notes="Sum Assured ₹20k to ₹50L. Maturity age options: 35, 40, 45, 50, 55, 58, 60."
        )
    ),

    # --------------------------------------------------------------------------
    # 16. PLI - Sumangal (Anticipated Endowment Assurance)
    # --------------------------------------------------------------------------
    "PLI_SUMANGAL": SchemeFinancialProfile(
        scheme_id="PLI_SUMANGAL",
        scheme_name="Anticipated Endowment Assurance (Sumangal)",
        family=ProductFamily.POSTAL_LIFE_INSURANCE,
        product_type=ProductType.LIFE_INSURANCE,
        contribution_mode=ContributionMode.INSURANCE_PREMIUM,
        contribution_frequency=ContributionFrequency.MONTHLY,
        limit_scope=LimitScope.SUM_ASSURED,
        insurance_profile=InsuranceFinancialProfile(
            min_sum_assured=20000.0,
            max_sum_assured=5000000.0,
            has_modeled_premium_table=False,
            premium_schedule_status="UNKNOWN_NOT_MODELED",
            annual_bonus_per_thousand=48.0,
            is_life_cover=True,
            is_accident_cover=False,
            notes="Money back policy for 15 or 20 years term with periodic survival payouts."
        )
    ),

    # --------------------------------------------------------------------------
    # 17. PLI - Yugal Suraksha (Joint Life Assurance)
    # --------------------------------------------------------------------------
    "PLI_YUGAL_SURAKSHA": SchemeFinancialProfile(
        scheme_id="PLI_YUGAL_SURAKSHA",
        scheme_name="Joint Life Assurance (Yugal Suraksha)",
        family=ProductFamily.POSTAL_LIFE_INSURANCE,
        product_type=ProductType.LIFE_INSURANCE,
        contribution_mode=ContributionMode.INSURANCE_PREMIUM,
        contribution_frequency=ContributionFrequency.MONTHLY,
        limit_scope=LimitScope.SUM_ASSURED,
        insurance_profile=InsuranceFinancialProfile(
            min_sum_assured=20000.0,
            max_sum_assured=5000000.0,
            has_modeled_premium_table=False,
            premium_schedule_status="UNKNOWN_NOT_MODELED",
            annual_bonus_per_thousand=52.0,
            is_life_cover=True,
            is_accident_cover=False,
            notes="Joint life cover for couple where at least one spouse is eligible for PLI."
        )
    ),

    # --------------------------------------------------------------------------
    # 18. PLI - Bal Jeevan Bima (Children Policy)
    # --------------------------------------------------------------------------
    "PLI_BAL_JEEVAN_BIMA": SchemeFinancialProfile(
        scheme_id="PLI_BAL_JEEVAN_BIMA",
        scheme_name="Children Policy (Bal Jeevan Bima)",
        family=ProductFamily.POSTAL_LIFE_INSURANCE,
        product_type=ProductType.LIFE_INSURANCE,
        contribution_mode=ContributionMode.INSURANCE_PREMIUM,
        contribution_frequency=ContributionFrequency.MONTHLY,
        limit_scope=LimitScope.SUM_ASSURED,
        insurance_profile=InsuranceFinancialProfile(
            min_sum_assured=20000.0,
            max_sum_assured=300000.0,
            has_modeled_premium_table=False,
            premium_schedule_status="UNKNOWN_NOT_MODELED",
            annual_bonus_per_thousand=52.0,
            is_life_cover=True,
            is_accident_cover=False,
            notes="Sum Assured ₹20k to ₹3L on child life; main policyholder parent must hold PLI cover."
        )
    ),

    # --------------------------------------------------------------------------
    # 19. RPLI - Gram Suraksha (Whole Life Assurance)
    # --------------------------------------------------------------------------
    "RPLI_GRAM_SURAKSHA": SchemeFinancialProfile(
        scheme_id="RPLI_GRAM_SURAKSHA",
        scheme_name="Rural Whole Life Assurance (Gram Suraksha)",
        family=ProductFamily.RURAL_POSTAL_LIFE_INSURANCE,
        product_type=ProductType.LIFE_INSURANCE,
        contribution_mode=ContributionMode.INSURANCE_PREMIUM,
        contribution_frequency=ContributionFrequency.MONTHLY,
        limit_scope=LimitScope.SUM_ASSURED,
        insurance_profile=InsuranceFinancialProfile(
            min_sum_assured=10000.0,
            max_sum_assured=1000000.0,
            has_modeled_premium_table=False,
            premium_schedule_status="UNKNOWN_NOT_MODELED",
            annual_bonus_per_thousand=60.0,
            is_life_cover=True,
            is_accident_cover=False,
            notes="Rural whole life cover. Sum Assured ₹10k to ₹10L."
        )
    ),

    # --------------------------------------------------------------------------
    # 20. RPLI - Gram Suvidha (Convertible Whole Life Assurance)
    # --------------------------------------------------------------------------
    "RPLI_GRAM_SUVIDHA": SchemeFinancialProfile(
        scheme_id="RPLI_GRAM_SUVIDHA",
        scheme_name="Rural Convertible Whole Life Assurance (Gram Suvidha)",
        family=ProductFamily.RURAL_POSTAL_LIFE_INSURANCE,
        product_type=ProductType.LIFE_INSURANCE,
        contribution_mode=ContributionMode.INSURANCE_PREMIUM,
        contribution_frequency=ContributionFrequency.MONTHLY,
        limit_scope=LimitScope.SUM_ASSURED,
        insurance_profile=InsuranceFinancialProfile(
            min_sum_assured=10000.0,
            max_sum_assured=1000000.0,
            has_modeled_premium_table=False,
            premium_schedule_status="UNKNOWN_NOT_MODELED",
            annual_bonus_per_thousand=60.0,
            is_life_cover=True,
            is_accident_cover=False,
            notes="Sum Assured ₹10k to ₹10L. Option to convert to Endowment Assurance at 5 years."
        )
    ),

    # --------------------------------------------------------------------------
    # 21. RPLI - Gram Santosh (Endowment Assurance)
    # --------------------------------------------------------------------------
    "RPLI_GRAM_SANTOSH": SchemeFinancialProfile(
        scheme_id="RPLI_GRAM_SANTOSH",
        scheme_name="Rural Endowment Assurance (Gram Santosh)",
        family=ProductFamily.RURAL_POSTAL_LIFE_INSURANCE,
        product_type=ProductType.LIFE_INSURANCE,
        contribution_mode=ContributionMode.INSURANCE_PREMIUM,
        contribution_frequency=ContributionFrequency.MONTHLY,
        limit_scope=LimitScope.SUM_ASSURED,
        insurance_profile=InsuranceFinancialProfile(
            min_sum_assured=10000.0,
            max_sum_assured=1000000.0,
            has_modeled_premium_table=False,
            premium_schedule_status="UNKNOWN_NOT_MODELED",
            annual_bonus_per_thousand=48.0,
            is_life_cover=True,
            is_accident_cover=False,
            notes="Sum Assured ₹10k to ₹10L. Maturity ages 35, 40, 45, 50, 55, 58, 60."
        )
    ),

    # --------------------------------------------------------------------------
    # 22. RPLI - Gram Sumangal (Anticipated Endowment Assurance)
    # --------------------------------------------------------------------------
    "RPLI_GRAM_SUMANGAL": SchemeFinancialProfile(
        scheme_id="RPLI_GRAM_SUMANGAL",
        scheme_name="Rural Anticipated Endowment Assurance (Gram Sumangal)",
        family=ProductFamily.RURAL_POSTAL_LIFE_INSURANCE,
        product_type=ProductType.LIFE_INSURANCE,
        contribution_mode=ContributionMode.INSURANCE_PREMIUM,
        contribution_frequency=ContributionFrequency.MONTHLY,
        limit_scope=LimitScope.SUM_ASSURED,
        insurance_profile=InsuranceFinancialProfile(
            min_sum_assured=10000.0,
            max_sum_assured=1000000.0,
            has_modeled_premium_table=False,
            premium_schedule_status="UNKNOWN_NOT_MODELED",
            annual_bonus_per_thousand=45.0,
            is_life_cover=True,
            is_accident_cover=False,
            notes="Rural money-back policy for 15 or 20 year terms with periodic survival payments."
        )
    ),

    # --------------------------------------------------------------------------
    # 23. RPLI - Gram Priya (10-Year Rural PLI)
    # --------------------------------------------------------------------------
    "RPLI_GRAM_PRIYA": SchemeFinancialProfile(
        scheme_id="RPLI_GRAM_PRIYA",
        scheme_name="10-Year Rural PLI (Gram Priya)",
        family=ProductFamily.RURAL_POSTAL_LIFE_INSURANCE,
        product_type=ProductType.LIFE_INSURANCE,
        contribution_mode=ContributionMode.INSURANCE_PREMIUM,
        contribution_frequency=ContributionFrequency.MONTHLY,
        limit_scope=LimitScope.SUM_ASSURED,
        insurance_profile=InsuranceFinancialProfile(
            min_sum_assured=10000.0,
            max_sum_assured=1000000.0,
            has_modeled_premium_table=False,
            premium_schedule_status="UNKNOWN_NOT_MODELED",
            annual_bonus_per_thousand=45.0,
            is_life_cover=True,
            is_accident_cover=False,
            notes="10-year term short-term money back policy with survival benefits at 4, 7, and 10 years."
        )
    ),

    # --------------------------------------------------------------------------
    # 24. RPLI - Bal Jeevan Bima (Rural Children Policy)
    # --------------------------------------------------------------------------
    "RPLI_BAL_JEEVAN_BIMA": SchemeFinancialProfile(
        scheme_id="RPLI_BAL_JEEVAN_BIMA",
        scheme_name="Rural Children Policy (Bal Jeevan Bima)",
        family=ProductFamily.RURAL_POSTAL_LIFE_INSURANCE,
        product_type=ProductType.LIFE_INSURANCE,
        contribution_mode=ContributionMode.INSURANCE_PREMIUM,
        contribution_frequency=ContributionFrequency.MONTHLY,
        limit_scope=LimitScope.SUM_ASSURED,
        insurance_profile=InsuranceFinancialProfile(
            min_sum_assured=10000.0,
            max_sum_assured=100000.0,
            has_modeled_premium_table=False,
            premium_schedule_status="UNKNOWN_NOT_MODELED",
            annual_bonus_per_thousand=48.0,
            is_life_cover=True,
            is_accident_cover=False,
            notes="Sum Assured ₹10k to ₹1L on child life for rural parents holding RPLI."
        )
    ),

    # --------------------------------------------------------------------------
    # 25. Atal Pension Yojana (SOC_SEC_APY)
    # --------------------------------------------------------------------------
    "SOC_SEC_APY": SchemeFinancialProfile(
        scheme_id="SOC_SEC_APY",
        scheme_name="Atal Pension Yojana",
        family=ProductFamily.SOCIAL_SECURITY,
        product_type=ProductType.PENSION,
        contribution_mode=ContributionMode.PENSION_CONTRIBUTION,
        contribution_frequency=ContributionFrequency.AGE_GRADED_PERIODIC,
        limit_scope=LimitScope.UNKNOWN,
        pension_profile=PensionFinancialProfile(
            min_monthly_pension=1000.0,
            max_monthly_pension=5000.0,
            pension_options=[1000.0, 2000.0, 3000.0, 4000.0, 5000.0],
            vesting_age=60,
            has_modeled_contribution_table=False,
            contribution_schedule_status="UNKNOWN_NOT_MODELED",
            notes="Guaranteed monthly pension ₹1,000 to ₹5,000 post 60. Monthly contribution depends on entry age."
        )
    ),

    # --------------------------------------------------------------------------
    # 26. Pradhan Mantri Jeevan Jyoti Bima Yojana (SOC_SEC_PMJJBY)
    # --------------------------------------------------------------------------
    "SOC_SEC_PMJJBY": SchemeFinancialProfile(
        scheme_id="SOC_SEC_PMJJBY",
        scheme_name="Pradhan Mantri Jeevan Jyoti Bima Yojana",
        family=ProductFamily.SOCIAL_SECURITY,
        product_type=ProductType.SOCIAL_SECURITY_INSURANCE,
        contribution_mode=ContributionMode.INSURANCE_PREMIUM,
        contribution_frequency=ContributionFrequency.ANNUAL,
        limit_scope=LimitScope.PREMIUM_FIXED,
        insurance_profile=InsuranceFinancialProfile(
            min_sum_assured=200000.0,
            max_sum_assured=200000.0,
            fixed_annual_premium=436.0,
            has_modeled_premium_table=True,
            premium_schedule_status="FIXED_STATUTORY",
            annual_bonus_per_thousand=0.0,
            is_life_cover=True,
            is_accident_cover=False,
            notes="Renewable 1-year term life cover of ₹2,00,000 for statutory annual auto-debit of ₹436."
        )
    ),

    # --------------------------------------------------------------------------
    # 27. Pradhan Mantri Suraksha Bima Yojana (SOC_SEC_PMSBY)
    # --------------------------------------------------------------------------
    "SOC_SEC_PMSBY": SchemeFinancialProfile(
        scheme_id="SOC_SEC_PMSBY",
        scheme_name="Pradhan Mantri Suraksha Bima Yojana",
        family=ProductFamily.SOCIAL_SECURITY,
        product_type=ProductType.ACCIDENT_INSURANCE,
        contribution_mode=ContributionMode.INSURANCE_PREMIUM,
        contribution_frequency=ContributionFrequency.ANNUAL,
        limit_scope=LimitScope.PREMIUM_FIXED,
        insurance_profile=InsuranceFinancialProfile(
            min_sum_assured=200000.0,
            max_sum_assured=200000.0,
            fixed_annual_premium=20.0,
            has_modeled_premium_table=True,
            premium_schedule_status="FIXED_STATUTORY",
            annual_bonus_per_thousand=0.0,
            is_life_cover=False,
            is_accident_cover=True,
            notes="Renewable 1-year accidental death/disability cover up to ₹2,00,000 for statutory annual auto-debit of ₹20."
        )
    ),
}
