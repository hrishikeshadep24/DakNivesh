"""
DakNivesh - Citizen Financial Profile Model (Phase 2.2)

Represents a citizen's financial capacity, recurring contribution surpluses,
portfolio holdings, liquidity requirements, and income needs with strict
zero-inference typing.

CRITICAL DESIGN PRINCIPLES:
1. Multi-dimensional: Available capital, monthly surplus, annual surplus, and
   existing holdings are distinct concepts and never collapsed into a single number.
2. Zero-Inference: UNKNOWN / NOT_PROVIDED (None) is strictly distinct from ₹0.
3. Decoupled Intent: Available capital is distinct from intended postal allocation.
4. Data Model & Validation Only: Contains NO allocation logic, NO adaptive questioning,
   and NO modification to TOPSIS criteria or weights.
"""

from enum import Enum
import math
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator, model_validator

from src.dak_nivesh.citizen_domain.financial_model import ProductFamily, ProductType
from src.dak_nivesh.citizen_domain.goals import LiquidityRequirement


class RegularIncomeRequirement(str, Enum):
    """Citizen requirement for regular periodic income or payout."""
    YES = "YES"
    NO = "NO"
    UNKNOWN = "UNKNOWN"


class ExistingHoldingSource(str, Enum):
    """Classification of institution holding the investment."""
    POSTAL = "POSTAL"
    NON_POSTAL = "NON_POSTAL"
    UNKNOWN = "UNKNOWN"


class AccountHoldingConfiguration(str, Enum):
    """
    Account holding configuration or structure (single vs joint).
    Crucial for schemes like Post Office Monthly Income Scheme (PO_MIS)
    which enforce distinct statutory ceilings (₹9 Lakh individual vs ₹15 Lakh joint).
    """
    INDIVIDUAL = "INDIVIDUAL"
    JOINT = "JOINT"
    UNKNOWN = "UNKNOWN"


def _validate_finite_amount(value: Any, field_name: str) -> Optional[float]:
    """Validates that a financial amount is None or a non-negative, finite number."""
    if value is None:
        return None
    if not isinstance(value, (int, float)):
        raise ValueError(f"{field_name} must be numeric, got {type(value).__name__}")
    fval = float(value)
    if not math.isfinite(fval):
        raise ValueError(f"{field_name} must be a finite number, got {fval}")
    if fval < 0.0:
        raise ValueError(f"{field_name} cannot be negative, got {fval}")
    return fval


class ExistingHolding(BaseModel):
    """
    Structured representation of an existing investment or account holding.
    Allows suitability and statutory rules to check against cumulative ceilings
    (e.g., SCSS ₹30L aggregate, PPF ₹1.5L/year) without assuming zero holdings.
    """
    scheme_id: Optional[str] = Field(
        None,
        description="Canonical scheme ID if a postal scheme (e.g., 'PO_SCSS', 'PO_PPF'), or custom identifier"
    )
    product_family: Optional[ProductFamily] = None
    product_type: Optional[ProductType] = None
    source: ExistingHoldingSource = ExistingHoldingSource.POSTAL
    account_configuration: AccountHoldingConfiguration = Field(
        default=AccountHoldingConfiguration.UNKNOWN,
        description="Account holding configuration (INDIVIDUAL, JOINT, UNKNOWN)"
    )
    current_balance_inr: Optional[float] = Field(
        None,
        description="Current accumulated principal or balance in INR (None = UNKNOWN, 0 = explicitly ₹0)"
    )
    current_fy_contribution_inr: Optional[float] = Field(
        None,
        description="Contributions deposited specifically in the CURRENT financial year in INR (None = UNKNOWN, 0 = explicitly ₹0)"
    )
    annual_contribution_inr: Optional[float] = Field(
        None,
        description="Annual recurring contribution in INR (None = UNKNOWN, 0 = explicitly ₹0)"
    )
    is_current_fy: Optional[bool] = Field(
        None,
        description="Whether annual_contribution_inr corresponds strictly to the current financial year. "
                    "None = unspecified/unknown, True = current FY, False = historical/past FY."
    )
    monthly_contribution_inr: Optional[float] = Field(
        None,
        description="Current monthly recurring contribution in INR (relevant for RD, APY, etc.)"
    )
    accounts_count: int = Field(default=1, ge=1, description="Number of active accounts held under this scheme")
    notes: Optional[str] = None

    @field_validator("account_configuration", mode="before")
    @classmethod
    def validate_account_config(cls, v: Any) -> AccountHoldingConfiguration:
        if v is None:
            return AccountHoldingConfiguration.UNKNOWN
        if isinstance(v, AccountHoldingConfiguration):
            return v
        if isinstance(v, str):
            clean = v.strip().upper()
            try:
                return AccountHoldingConfiguration(clean)
            except ValueError:
                raise ValueError(
                    f"Invalid account_configuration '{v}'. Allowed: {[a.value for a in AccountHoldingConfiguration]}"
                )
        raise ValueError(f"account_configuration must be a string or enum, got {type(v).__name__}")

    @field_validator("current_balance_inr", mode="before")
    @classmethod
    def validate_current_balance(cls, v: Any) -> Optional[float]:
        return _validate_finite_amount(v, "current_balance_inr")

    @field_validator("current_fy_contribution_inr", mode="before")
    @classmethod
    def validate_current_fy_contribution(cls, v: Any) -> Optional[float]:
        return _validate_finite_amount(v, "current_fy_contribution_inr")

    @field_validator("annual_contribution_inr", mode="before")
    @classmethod
    def validate_annual_contribution(cls, v: Any) -> Optional[float]:
        return _validate_finite_amount(v, "annual_contribution_inr")

    @field_validator("monthly_contribution_inr", mode="before")
    @classmethod
    def validate_monthly_contribution(cls, v: Any) -> Optional[float]:
        return _validate_finite_amount(v, "monthly_contribution_inr")


class CitizenFinancialProfile(BaseModel):
    """
    Strongly typed representation of a citizen's financial situation.
    Captures lump-sum capital, recurring contribution capacity, portfolio holdings,
    liquidity demands, and income requirements without conflating them into a single value.
    """
    available_lump_sum_inr: Optional[float] = Field(
        None,
        description="Capital currently available for potential deployment (None = UNKNOWN, 0 = explicitly ₹0)"
    )
    monthly_contribution_capacity_inr: Optional[float] = Field(
        None,
        description="Investable recurring monthly surplus in INR (None = UNKNOWN, 0 = explicitly ₹0)"
    )
    annual_contribution_capacity_inr: Optional[float] = Field(
        None,
        description="Investable recurring annual capacity in INR (None = UNKNOWN, 0 = explicitly ₹0)"
    )
    intended_postal_allocation_inr: Optional[float] = Field(
        None,
        description="Specific amount citizen intends to deploy in postal schemes (None = UNKNOWN / unrestricted)"
    )
    intended_mis_configuration: AccountHoldingConfiguration = Field(
        default=AccountHoldingConfiguration.UNKNOWN,
        description="Citizen's intended account holding configuration for MIS (INDIVIDUAL, JOINT, UNKNOWN)"
    )
    liquidity_requirement: LiquidityRequirement = Field(
        default=LiquidityRequirement.UNKNOWN,
        description="Citizen's liquidity requirement before maturity (HIGH, MEDIUM, LOW, UNKNOWN)"
    )
    regular_income_requirement: RegularIncomeRequirement = Field(
        default=RegularIncomeRequirement.UNKNOWN,
        description="Citizen's requirement for periodic regular income (YES, NO, UNKNOWN)"
    )
    existing_holdings: List[ExistingHolding] = Field(
        default_factory=list,
        description="Existing financial holdings across postal and non-postal instruments"
    )
    notes: Optional[str] = None

    @model_validator(mode="before")
    @classmethod
    def normalize_financial_profile(cls, data: Any) -> Any:
        if isinstance(data, dict):
            # Normalize lump_sum_amount / lumpSumAmount / available_lump_sum
            if "available_lump_sum_inr" not in data:
                for k in ("lump_sum_amount", "lumpSumAmount", "available_lump_sum", "lump_sum", "lumpSum"):
                    if k in data:
                        data["available_lump_sum_inr"] = data[k]
                        break
            
            # Normalize monthly_capacity / monthlyCapacity / monthly_contribution
            if "monthly_contribution_capacity_inr" not in data:
                for k in ("monthly_capacity", "monthlyCapacity", "monthly_contribution", "monthlyContribution", "monthly_surplus"):
                    if k in data:
                        data["monthly_contribution_capacity_inr"] = data[k]
                        break
            
            # Normalize annual_capacity
            if "annual_contribution_capacity_inr" not in data:
                for k in ("annual_capacity", "annualCapacity", "annual_contribution"):
                    if k in data:
                        data["annual_contribution_capacity_inr"] = data[k]
                        break

            # Normalize existing_scheme_holdings dict / existing_holdings dict to List[ExistingHolding]
            holdings_raw = data.get("existing_scheme_holdings") or data.get("existing_holdings")
            if isinstance(holdings_raw, dict):
                converted = []
                for s_id, amt in holdings_raw.items():
                    converted.append({
                        "scheme_id": s_id,
                        "current_balance_inr": float(amt) if amt is not None else None,
                    })
                data["existing_holdings"] = converted
        return data

    @field_validator("intended_mis_configuration", mode="before")
    @classmethod
    def validate_intended_mis_config(cls, v: Any) -> AccountHoldingConfiguration:
        if v is None:
            return AccountHoldingConfiguration.UNKNOWN
        if isinstance(v, AccountHoldingConfiguration):
            return v
        if isinstance(v, str):
            clean = v.strip().upper()
            try:
                return AccountHoldingConfiguration(clean)
            except ValueError:
                raise ValueError(
                    f"Invalid intended_mis_configuration '{v}'. Allowed: {[a.value for a in AccountHoldingConfiguration]}"
                )
        raise ValueError(f"intended_mis_configuration must be a string or enum, got {type(v).__name__}")

    @field_validator("available_lump_sum_inr", mode="before")
    @classmethod
    def validate_lump_sum(cls, v: Any) -> Optional[float]:
        return _validate_finite_amount(v, "available_lump_sum_inr")

    @field_validator("monthly_contribution_capacity_inr", mode="before")
    @classmethod
    def validate_monthly_capacity(cls, v: Any) -> Optional[float]:
        return _validate_finite_amount(v, "monthly_contribution_capacity_inr")

    @field_validator("annual_contribution_capacity_inr", mode="before")
    @classmethod
    def validate_annual_capacity(cls, v: Any) -> Optional[float]:
        return _validate_finite_amount(v, "annual_contribution_capacity_inr")

    @field_validator("intended_postal_allocation_inr", mode="before")
    @classmethod
    def validate_intended_allocation(cls, v: Any) -> Optional[float]:
        return _validate_finite_amount(v, "intended_postal_allocation_inr")

    @field_validator("regular_income_requirement", mode="before")
    @classmethod
    def validate_regular_income(cls, v: Any) -> RegularIncomeRequirement:
        if v is None:
            return RegularIncomeRequirement.UNKNOWN
        if isinstance(v, RegularIncomeRequirement):
            return v
        if isinstance(v, bool):
            return RegularIncomeRequirement.YES if v else RegularIncomeRequirement.NO
        if isinstance(v, str):
            clean = v.strip().upper()
            try:
                return RegularIncomeRequirement(clean)
            except ValueError:
                raise ValueError(
                    f"Invalid regular income requirement '{v}'. Allowed: {[r.value for r in RegularIncomeRequirement]}"
                )
        raise ValueError(f"regular_income_requirement must be a string, bool, or enum, got {type(v).__name__}")

    @field_validator("liquidity_requirement", mode="before")
    @classmethod
    def validate_liquidity(cls, v: Any) -> LiquidityRequirement:
        if v is None:
            return LiquidityRequirement.UNKNOWN
        if isinstance(v, LiquidityRequirement):
            return v
        if isinstance(v, str):
            clean = v.strip().upper()
            try:
                return LiquidityRequirement(clean)
            except ValueError:
                raise ValueError(
                    f"Invalid liquidity requirement '{v}'. Allowed: {[l.value for l in LiquidityRequirement]}"
                )
        raise ValueError(f"liquidity_requirement must be a string or LiquidityRequirement, got {type(v).__name__}")

    @model_validator(mode="after")
    def validate_allocation_against_lump_sum(self) -> "CitizenFinancialProfile":
        """Ensures intended postal allocation does not exceed available lump-sum capital when both are defined."""
        if self.intended_postal_allocation_inr is not None and self.available_lump_sum_inr is not None:
            if self.intended_postal_allocation_inr > self.available_lump_sum_inr:
                raise ValueError(
                    f"intended_postal_allocation_inr (INR {self.intended_postal_allocation_inr:,.2f}) "
                    f"cannot exceed available_lump_sum_inr (INR {self.available_lump_sum_inr:,.2f})."
                )
        return self

    # --------------------------------------------------------------------------
    # Helper Inspection Methods
    # --------------------------------------------------------------------------

    def has_lump_sum_capacity(self) -> bool:
        """True if available lump-sum capital is known and strictly greater than zero."""
        return self.available_lump_sum_inr is not None and self.available_lump_sum_inr > 0.0

    def has_monthly_capacity(self) -> bool:
        """True if monthly contribution capacity is known and strictly greater than zero."""
        return self.monthly_contribution_capacity_inr is not None and self.monthly_contribution_capacity_inr > 0.0

    def has_annual_capacity(self) -> bool:
        """True if annual contribution capacity is known and strictly greater than zero."""
        return self.annual_contribution_capacity_inr is not None and self.annual_contribution_capacity_inr > 0.0

    def get_existing_holding_by_scheme(self, scheme_id: str) -> Optional[ExistingHolding]:
        """Finds existing holding record matching a specific scheme ID, if present."""
        for holding in self.existing_holdings:
            if holding.scheme_id == scheme_id:
                return holding
        return None

    def get_total_existing_postal_balance(self) -> float:
        """Calculates sum of known balances across all existing postal holdings."""
        total = 0.0
        for holding in self.existing_holdings:
            if holding.source == ExistingHoldingSource.POSTAL and holding.current_balance_inr is not None:
                total += holding.current_balance_inr
        return total
