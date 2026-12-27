"""
Dak Nivesh Scheme Suitability Factors.
Defines intrinsic suitability characteristics (liquidity, duration, payout, goal alignment)
for the 27 canonical postal savings schemes.
Authoritative financial parameters are enriched dynamically from PolicyRepository / TemporalPolicyEngine.
"""
from enum import Enum
from typing import Optional, List, Dict, Any
from datetime import date
from pydantic import BaseModel, Field

from src.dak_nivesh.citizen_domain.goals import GoalCategory, TimeHorizon
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.knowledge.policy_state import PolicyQueryState
from src.dak_nivesh.citizen_domain.financial_model import (
    SchemeFinancialProfile,
    CANONICAL_FINANCIAL_PROFILES,
    ProductFamily,
    ProductType,
    ContributionMode,
    LimitScope,
)


class PayoutNature(str, Enum):
    """How the scheme distributes financial returns."""
    REGULAR_MONTHLY = "REGULAR_MONTHLY"        # e.g. PO_MIS, SOC_SEC_APY
    REGULAR_QUARTERLY = "REGULAR_QUARTERLY"    # e.g. PO_SCSS
    LUMP_SUM_MATURITY = "LUMP_SUM_MATURITY"    # e.g. PO_PPF, PO_NSC, PO_KVP, PO_TD, PO_RD, PO_SSA, PLI
    ON_DEMAND = "ON_DEMAND"                    # e.g. PO_SB
    PERIODIC_SURVIVAL = "PERIODIC_SURVIVAL"    # e.g. PLI_SUMANGAL, RPLI_GRAM_SUMANGAL (money-back)
    UNKNOWN = "UNKNOWN"


class SchemeLiquidityLevel(str, Enum):
    """Premature accessibility of funds."""
    HIGH = "HIGH"      # Instant on-demand withdrawal without penalty (e.g. PO_SB)
    MEDIUM = "MEDIUM"  # Premature closure or loan facility after waiting period (e.g. PO_TD, PO_RD, PO_MIS)
    LOW = "LOW"        # Strict lock-in, severe exit penalties, or restricted partial withdrawal (e.g. PPF, SSA, NSC, SCSS)
    UNKNOWN = "UNKNOWN"


class SchemeSuitabilityFactors(BaseModel):
    """
    Suitability profile for a canonical scheme.
    Static statutory characteristics combined with dynamically queried temporal facts.
    """
    scheme_id: str
    scheme_name: str
    primary_goals: List[GoalCategory] = Field(default_factory=list)
    lock_in_years: Optional[float] = None
    statutory_tenure_years: Optional[float] = None
    liquidity_level: SchemeLiquidityLevel = SchemeLiquidityLevel.UNKNOWN
    payout_nature: PayoutNature = PayoutNature.UNKNOWN
    is_tax_saving_80c: Optional[bool] = None
    has_regular_income: bool = False
    safety_category: str = "SOVEREIGN_UNION_OF_INDIA"

    # Dynamic temporal facts from Policy Knowledge Base
    interest_rate_nominal: Optional[float] = None
    annual_bonus_per_thousand_sa: Optional[float] = None
    min_investment_inr: Optional[float] = None
    max_investment_inr: Optional[float] = None
    financial_profile: Optional[SchemeFinancialProfile] = None


# Static statutory mapping for canonical schemes
CANONICAL_SCHEME_FACTORS: Dict[str, Dict[str, Any]] = {
    # 1. Small Savings Bank
    "PO_SB": {
        "primary_goals": [GoalCategory.EMERGENCY_SAVINGS, GoalCategory.SAFE_CAPITAL_PRESERVATION],
        "lock_in_years": 0.0,
        "statutory_tenure_years": None,
        "liquidity_level": SchemeLiquidityLevel.HIGH,
        "payout_nature": PayoutNature.ON_DEMAND,
        "is_tax_saving_80c": False,
        "has_regular_income": False,
    },
    # 2. Time Deposits
    "PO_TD_1YR": {
        "primary_goals": [GoalCategory.SAFE_CAPITAL_PRESERVATION, GoalCategory.WEALTH_GROWTH],
        "lock_in_years": 0.5,
        "statutory_tenure_years": 1.0,
        "liquidity_level": SchemeLiquidityLevel.MEDIUM,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": False,
        "has_regular_income": False,
    },
    "PO_TD_2YR": {
        "primary_goals": [GoalCategory.SAFE_CAPITAL_PRESERVATION, GoalCategory.WEALTH_GROWTH],
        "lock_in_years": 0.5,
        "statutory_tenure_years": 2.0,
        "liquidity_level": SchemeLiquidityLevel.MEDIUM,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": False,
        "has_regular_income": False,
    },
    "PO_TD_3YR": {
        "primary_goals": [GoalCategory.SAFE_CAPITAL_PRESERVATION, GoalCategory.WEALTH_GROWTH],
        "lock_in_years": 0.5,
        "statutory_tenure_years": 3.0,
        "liquidity_level": SchemeLiquidityLevel.MEDIUM,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": False,
        "has_regular_income": False,
    },
    "PO_TD_5YR": {
        "primary_goals": [
            GoalCategory.SAFE_CAPITAL_PRESERVATION,
            GoalCategory.WEALTH_GROWTH,
            GoalCategory.TAX_SAVING,
            GoalCategory.CHILD_EDUCATION,
        ],
        "lock_in_years": 5.0,  # Lock-in applies if 80C claimed
        "statutory_tenure_years": 5.0,
        "liquidity_level": SchemeLiquidityLevel.MEDIUM,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": True,
        "has_regular_income": False,
    },
    # 3. Recurring Deposit
    "PO_RD": {
        "primary_goals": [GoalCategory.EMERGENCY_SAVINGS, GoalCategory.WEALTH_GROWTH],
        "lock_in_years": 3.0,
        "statutory_tenure_years": 5.0,
        "liquidity_level": SchemeLiquidityLevel.MEDIUM,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": False,
        "has_regular_income": False,
    },
    # 4. Monthly Income Scheme
    "PO_MIS": {
        "primary_goals": [GoalCategory.REGULAR_INCOME, GoalCategory.SAFE_CAPITAL_PRESERVATION],
        "lock_in_years": 1.0,
        "statutory_tenure_years": 5.0,
        "liquidity_level": SchemeLiquidityLevel.MEDIUM,
        "payout_nature": PayoutNature.REGULAR_MONTHLY,
        "is_tax_saving_80c": False,
        "has_regular_income": True,
    },
    # 5. Senior Citizens' Savings Scheme
    "PO_SCSS": {
        "primary_goals": [
            GoalCategory.REGULAR_INCOME, GoalCategory.RETIREMENT,
            GoalCategory.SAFE_CAPITAL_PRESERVATION, GoalCategory.TAX_SAVING, GoalCategory.PENSION
        ],
        "lock_in_years": 1.0,  # 1 yr exit penalty 1.5%, 2 yr exit penalty 1%
        "statutory_tenure_years": 5.0,
        "liquidity_level": SchemeLiquidityLevel.LOW,
        "payout_nature": PayoutNature.REGULAR_QUARTERLY,
        "is_tax_saving_80c": True,
        "has_regular_income": True,
    },
    # 6. Public Provident Fund
    "PO_PPF": {
        "primary_goals": [
            GoalCategory.RETIREMENT, GoalCategory.WEALTH_GROWTH,
            GoalCategory.TAX_SAVING, GoalCategory.SAFE_CAPITAL_PRESERVATION,
            GoalCategory.CHILD_EDUCATION,
        ],
        "lock_in_years": 15.0,
        "statutory_tenure_years": 15.0,
        "liquidity_level": SchemeLiquidityLevel.LOW,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": True,
        "has_regular_income": False,
    },
    # 7. Sukanya Samriddhi Account
    "PO_SSA": {
        "primary_goals": [
            GoalCategory.CHILD_EDUCATION, GoalCategory.CHILD_MARRIAGE,
            GoalCategory.WEALTH_GROWTH, GoalCategory.TAX_SAVING
        ],
        "lock_in_years": 21.0,
        "statutory_tenure_years": 21.0,
        "liquidity_level": SchemeLiquidityLevel.LOW,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": True,
        "has_regular_income": False,
    },
    # 8. National Savings Certificate
    "PO_NSC": {
        "primary_goals": [
            GoalCategory.TAX_SAVING, GoalCategory.WEALTH_GROWTH,
            GoalCategory.SAFE_CAPITAL_PRESERVATION, GoalCategory.CHILD_EDUCATION,
        ],
        "lock_in_years": 5.0,
        "statutory_tenure_years": 5.0,
        "liquidity_level": SchemeLiquidityLevel.LOW,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": True,
        "has_regular_income": False,
    },
    # 9. Kisan Vikas Patra
    "PO_KVP": {
        "primary_goals": [GoalCategory.WEALTH_GROWTH, GoalCategory.SAFE_CAPITAL_PRESERVATION],
        "lock_in_years": 2.5,
        "statutory_tenure_years": 9.58,  # 115 months
        "liquidity_level": SchemeLiquidityLevel.LOW,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": False,
        "has_regular_income": False,
    },
    # 10. Postal Life Insurance (6 schemes)
    "PLI_SURAKSHA": {
        "primary_goals": [GoalCategory.LIFE_INSURANCE, GoalCategory.RETIREMENT, GoalCategory.TAX_SAVING],
        "lock_in_years": 3.0,
        "statutory_tenure_years": 20.0,
        "liquidity_level": SchemeLiquidityLevel.LOW,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": True,
        "has_regular_income": False,
    },
    "PLI_SUVIDHA": {
        "primary_goals": [GoalCategory.LIFE_INSURANCE, GoalCategory.RETIREMENT, GoalCategory.TAX_SAVING],
        "lock_in_years": 3.0,
        "statutory_tenure_years": 15.0,
        "liquidity_level": SchemeLiquidityLevel.LOW,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": True,
        "has_regular_income": False,
    },
    "PLI_SANTOSH": {
        "primary_goals": [GoalCategory.LIFE_INSURANCE, GoalCategory.WEALTH_GROWTH, GoalCategory.TAX_SAVING],
        "lock_in_years": 3.0,
        "statutory_tenure_years": 15.0,
        "liquidity_level": SchemeLiquidityLevel.LOW,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": True,
        "has_regular_income": False,
    },
    "PLI_SUMANGAL": {
        "primary_goals": [GoalCategory.LIFE_INSURANCE, GoalCategory.REGULAR_INCOME, GoalCategory.TAX_SAVING],
        "lock_in_years": 3.0,
        "statutory_tenure_years": 15.0,
        "liquidity_level": SchemeLiquidityLevel.MEDIUM,
        "payout_nature": PayoutNature.PERIODIC_SURVIVAL,
        "is_tax_saving_80c": True,
        "has_regular_income": True,
    },
    "PLI_YUGAL_SURAKSHA": {
        "primary_goals": [GoalCategory.LIFE_INSURANCE, GoalCategory.RETIREMENT, GoalCategory.TAX_SAVING],
        "lock_in_years": 3.0,
        "statutory_tenure_years": 15.0,
        "liquidity_level": SchemeLiquidityLevel.LOW,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": True,
        "has_regular_income": False,
    },
    "PLI_BAL_JEEVAN_BIMA": {
        "primary_goals": [GoalCategory.LIFE_INSURANCE, GoalCategory.CHILD_EDUCATION],
        "lock_in_years": 3.0,
        "statutory_tenure_years": 10.0,
        "liquidity_level": SchemeLiquidityLevel.LOW,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": True,
        "has_regular_income": False,
    },
    # 11. Rural Postal Life Insurance (6 schemes)
    "RPLI_GRAM_SURAKSHA": {
        "primary_goals": [GoalCategory.LIFE_INSURANCE, GoalCategory.RETIREMENT, GoalCategory.TAX_SAVING],
        "lock_in_years": 3.0,
        "statutory_tenure_years": 20.0,
        "liquidity_level": SchemeLiquidityLevel.LOW,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": True,
        "has_regular_income": False,
    },
    "RPLI_GRAM_SUVIDHA": {
        "primary_goals": [GoalCategory.LIFE_INSURANCE, GoalCategory.RETIREMENT, GoalCategory.TAX_SAVING],
        "lock_in_years": 3.0,
        "statutory_tenure_years": 15.0,
        "liquidity_level": SchemeLiquidityLevel.LOW,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": True,
        "has_regular_income": False,
    },
    "RPLI_GRAM_SANTOSH": {
        "primary_goals": [GoalCategory.LIFE_INSURANCE, GoalCategory.WEALTH_GROWTH, GoalCategory.TAX_SAVING],
        "lock_in_years": 3.0,
        "statutory_tenure_years": 15.0,
        "liquidity_level": SchemeLiquidityLevel.LOW,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": True,
        "has_regular_income": False,
    },
    "RPLI_GRAM_SUMANGAL": {
        "primary_goals": [GoalCategory.LIFE_INSURANCE, GoalCategory.REGULAR_INCOME, GoalCategory.TAX_SAVING],
        "lock_in_years": 3.0,
        "statutory_tenure_years": 15.0,
        "liquidity_level": SchemeLiquidityLevel.MEDIUM,
        "payout_nature": PayoutNature.PERIODIC_SURVIVAL,
        "is_tax_saving_80c": True,
        "has_regular_income": True,
    },
    "RPLI_GRAM_PRIYA": {
        "primary_goals": [GoalCategory.LIFE_INSURANCE, GoalCategory.SAFE_CAPITAL_PRESERVATION, GoalCategory.TAX_SAVING],
        "lock_in_years": 3.0,
        "statutory_tenure_years": 10.0,
        "liquidity_level": SchemeLiquidityLevel.LOW,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": True,
        "has_regular_income": False,
    },
    "RPLI_BAL_JEEVAN_BIMA": {
        "primary_goals": [GoalCategory.LIFE_INSURANCE, GoalCategory.CHILD_EDUCATION],
        "lock_in_years": 3.0,
        "statutory_tenure_years": 10.0,
        "liquidity_level": SchemeLiquidityLevel.LOW,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": True,
        "has_regular_income": False,
    },
    # 12. Social Security Schemes
    "SOC_SEC_APY": {
        "primary_goals": [GoalCategory.PENSION, GoalCategory.RETIREMENT, GoalCategory.REGULAR_INCOME],
        "lock_in_years": 20.0,
        "statutory_tenure_years": 20.0,
        "liquidity_level": SchemeLiquidityLevel.LOW,
        "payout_nature": PayoutNature.REGULAR_MONTHLY,
        "is_tax_saving_80c": True,
        "has_regular_income": True,
    },
    "SOC_SEC_PMJJBY": {
        "primary_goals": [GoalCategory.LIFE_INSURANCE],
        "lock_in_years": 1.0,
        "statutory_tenure_years": 1.0,
        "liquidity_level": SchemeLiquidityLevel.LOW,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": False,
        "has_regular_income": False,
    },
    "SOC_SEC_PMSBY": {
        "primary_goals": [GoalCategory.LIFE_INSURANCE],
        "lock_in_years": 1.0,
        "statutory_tenure_years": 1.0,
        "liquidity_level": SchemeLiquidityLevel.LOW,
        "payout_nature": PayoutNature.LUMP_SUM_MATURITY,
        "is_tax_saving_80c": False,
        "has_regular_income": False,
    },
}


class SchemeSuitabilityRegistry:
    """
    Builds SchemeSuitabilityFactors by combining static statutory design
    with temporal facts fetched from the Policy Knowledge Base.
    """

    @classmethod
    def get_factors(
        cls,
        scheme_id: str,
        scheme_name: str,
        engine: TemporalPolicyEngine,
        as_of_date: date
    ) -> SchemeSuitabilityFactors:
        static_data = CANONICAL_SCHEME_FACTORS.get(scheme_id, {})

        # Fetch verified interest rate if present
        rate_res = engine.get_parameter(scheme_id, "interest_rate_nominal", as_of_date)
        interest_rate = float(rate_res.value) if rate_res.state == PolicyQueryState.FOUND and rate_res.value is not None else None

        # Fetch verified annual bonus rate if present (for PLI/RPLI)
        bonus_res = engine.get_parameter(scheme_id, "annual_bonus_per_thousand_sa", as_of_date)
        annual_bonus = float(bonus_res.value) if bonus_res.state == PolicyQueryState.FOUND and bonus_res.value is not None else None

        # Fetch verified min deposit
        min_dep = None
        for key in ["min_deposit_initial", "min_deposit_annual", "min_deposit_monthly", "min_deposit", "annual_premium_amount"]:
            res = engine.get_parameter(scheme_id, key, as_of_date)
            if res.state == PolicyQueryState.FOUND and res.value is not None:
                min_dep = float(res.value)
                break

        # Fetch verified max deposit (strictly deposit caps, NOT insurance sum assured)
        max_dep = None
        for key in ["max_deposit_limit", "max_deposit_single", "max_deposit_annual"]:
            res = engine.get_parameter(scheme_id, key, as_of_date)
            if res.state == PolicyQueryState.FOUND and res.value is not None:
                max_dep = float(res.value)
                break

        # Fetch verified tax deduction 80c
        tax_80c = static_data.get("is_tax_saving_80c")
        tax_res = engine.get_parameter(scheme_id, "tax_deduction_80c_eligible", as_of_date)
        if tax_res.state == PolicyQueryState.FOUND and tax_res.value is not None:
            tax_80c = bool(tax_res.value)

        # Attach canonical financial profile enriched with verified dynamic facts
        fin_profile = None
        if scheme_id in CANONICAL_FINANCIAL_PROFILES:
            fin_profile = CANONICAL_FINANCIAL_PROFILES[scheme_id].model_copy(deep=True)
            if fin_profile.deposit_profile:
                if interest_rate is not None:
                    fin_profile.deposit_profile.annual_interest_rate_pct = interest_rate
                if min_dep is not None:
                    fin_profile.deposit_profile.min_deposit = min_dep
                elif fin_profile.deposit_profile.min_deposit is not None:
                    min_dep = fin_profile.deposit_profile.min_deposit
                if max_dep is not None:
                    fin_profile.deposit_profile.max_deposit = max_dep
                elif fin_profile.deposit_profile.max_deposit is not None:
                    max_dep = fin_profile.deposit_profile.max_deposit
            if fin_profile.insurance_profile:
                if annual_bonus is not None:
                    fin_profile.insurance_profile.annual_bonus_per_thousand = annual_bonus

        return SchemeSuitabilityFactors(
            scheme_id=scheme_id,
            scheme_name=scheme_name,
            primary_goals=static_data.get("primary_goals", []),
            lock_in_years=static_data.get("lock_in_years"),
            statutory_tenure_years=static_data.get("statutory_tenure_years"),
            liquidity_level=static_data.get("liquidity_level", SchemeLiquidityLevel.UNKNOWN),
            payout_nature=static_data.get("payout_nature", PayoutNature.UNKNOWN),
            is_tax_saving_80c=tax_80c,
            has_regular_income=static_data.get("has_regular_income", False),
            interest_rate_nominal=interest_rate,
            annual_bonus_per_thousand_sa=annual_bonus,
            min_investment_inr=min_dep,
            max_investment_inr=max_dep,
            financial_profile=fin_profile,
        )


def is_scheme_horizon_feasible(
    factors: Optional[SchemeSuitabilityFactors],
    max_required_horizon_years: Optional[float],
) -> bool:
    """
    Evaluates hard Required Horizon / Need-by Date feasibility for a scheme.
    Uses each product's actual contractual maturity, lock-in, and applicable
    exit/liquidity rules from verified policy data.

    Invariants:
    1. For flexible on-demand deposit products (e.g. PO_SB):
       Evaluated according to their actual liquidity rules (on-demand, 0 fixed lock-in).
       Always horizon-feasible for positive horizons.
    2. For insurance products (PLI / RPLI / Social Security):
       Respects actual insurance/exit semantics:
       - SOC_SEC_PMJJBY / PMSBY: 1-year annual term policies.
       - SOC_SEC_APY: pension vesting at age 60; requires long-term accumulation (>= 15 years).
       - PLI / RPLI: multi-year policy terms and statutory surrender waiting period (minimum 3 years).
         Infeasible for short horizons (< 3 years) where surrender causes total forfeiture/loss.
    3. For ordinary fixed-tenure deposit and certificate products (TD, NSC, SCSS, MIS, RD, KVP, PPF, SSA):
       A contractual maturity or statutory lock-in exceeding the user's maximum required
       horizon makes the product HARD-INFEASIBLE for actual portfolio construction.
    """
    if factors is None or max_required_horizon_years is None:
        return True

    # 1. Flexible on-demand products (e.g. PO_SB: Savings Deposit)
    if factors.liquidity_level == SchemeLiquidityLevel.HIGH or factors.payout_nature == PayoutNature.ON_DEMAND:
        return True

    # 2. Insurance and Social Security Products
    if factors.scheme_id in ("SOC_SEC_PMJJBY", "SOC_SEC_PMSBY"):
        return max_required_horizon_years >= 1.0

    if factors.scheme_id == "SOC_SEC_APY":
        return max_required_horizon_years >= 15.0

    if factors.scheme_id.startswith("PLI_") or factors.scheme_id.startswith("RPLI_"):
        min_surrender = factors.lock_in_years or 3.0
        policy_tenure = factors.statutory_tenure_years or 10.0
        return max_required_horizon_years >= min_surrender and max_required_horizon_years >= policy_tenure

    # 3. Ordinary fixed-tenure deposit and certificate products
    maturity = factors.statutory_tenure_years
    lock_in = factors.lock_in_years

    if maturity is not None and maturity > max_required_horizon_years:
        return False

    if lock_in is not None and lock_in > max_required_horizon_years:
        return False

    return True


def is_lump_sum_compatible(scheme_id: str, factors: Optional[SchemeSuitabilityFactors] = None) -> bool:
    """
    Checks if a scheme can accept lump-sum capital deployment in portfolio construction.
    Compatible:
    - Pure lump-sum investment schemes (TD, MIS, SCSS, NSC, KVP, MSSC)
    - Flexible on-demand accounts (PO_SB)
    - Flexible annual deposit schemes up to statutory ceiling (PO_PPF, PO_SSA)
    Incompatible:
    - Recurring deposit schemes requiring fixed monthly installments (PO_RD)
    - Insurance schemes requiring regular premium payments / underwriting (PLI, RPLI, PMJJBY, PMSBY)
    - Pension schemes requiring monthly subscription schedules (APY)
    """
    if scheme_id in ("PO_RD", "SOC_SEC_APY", "SOC_SEC_PMJJBY", "SOC_SEC_PMSBY", "APY", "PMJJBY", "PMSBY"):
        return False
    if scheme_id.startswith("PLI_") or scheme_id.startswith("RPLI_"):
        return False
    return True

