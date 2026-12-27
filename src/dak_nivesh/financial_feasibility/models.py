"""
DakNivesh - Financial Feasibility Models (Phase 2.4)

Defines contract-grade models for financial feasibility and headroom evaluation:
- FinancialFeasibilityStatus: FEASIBLE, INFEASIBLE, UNKNOWN, NOT_MODELED
- FeasibilityReasonCode: Standardized, audit-grade diagnostic reason codes
- SchemeFinancialFeasibility: Detailed result for a single postal scheme
- FeasibilityEvaluationReport: Consolidated report across candidate schemes
"""

from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from src.dak_nivesh.citizen_domain.financial_model import ContributionMode, LimitScope


class FinancialFeasibilityStatus(str, Enum):
    """
    Feasibility evaluation status for a scheme given a citizen's financial profile.
    Explicitly distinguishes between:
    - FEASIBLE: Financial parameters conform to statutory limits.
    - INFEASIBLE: Financial parameters violate statutory minimums, maximums, or aggregate caps.
    - UNKNOWN: Missing critical inputs prevent conclusive determination.
    - NOT_MODELED: Product mechanics (e.g. actuarial premium or pension schedules) are unmodeled.
    """
    FEASIBLE = "FEASIBLE"
    INFEASIBLE = "INFEASIBLE"
    UNKNOWN = "UNKNOWN"
    NOT_MODELED = "NOT_MODELED"


class FeasibilityReasonCode(str, Enum):
    """
    Standardized, structured diagnostic reason codes for financial feasibility decisions.
    """
    # Infeasible reasons
    MINIMUM_AMOUNT_NOT_MET = "MINIMUM_AMOUNT_NOT_MET"
    MAXIMUM_AMOUNT_EXCEEDED = "MAXIMUM_AMOUNT_EXCEEDED"
    AGGREGATE_LIMIT_EXCEEDED = "AGGREGATE_LIMIT_EXCEEDED"
    ANNUAL_LIMIT_EXCEEDED = "ANNUAL_LIMIT_EXCEEDED"
    MONTHLY_CAPACITY_INSUFFICIENT = "MONTHLY_CAPACITY_INSUFFICIENT"
    ANNUAL_CAPACITY_INSUFFICIENT = "ANNUAL_CAPACITY_INSUFFICIENT"
    STATUTORILY_INELIGIBLE = "STATUTORILY_INELIGIBLE"

    # Headroom & Holdings
    EXISTING_HOLDING_REDUCES_HEADROOM = "EXISTING_HOLDING_REDUCES_HEADROOM"

    # Unknown reasons
    USER_AMOUNT_UNKNOWN = "USER_AMOUNT_UNKNOWN"
    MONTHLY_CAPACITY_UNKNOWN = "MONTHLY_CAPACITY_UNKNOWN"
    ANNUAL_CAPACITY_UNKNOWN = "ANNUAL_CAPACITY_UNKNOWN"
    EXISTING_HOLDING_UNKNOWN = "EXISTING_HOLDING_UNKNOWN"
    CONTRIBUTION_REQUIREMENT_UNKNOWN = "CONTRIBUTION_REQUIREMENT_UNKNOWN"
    ACCOUNT_CONFIGURATION_UNKNOWN = "ACCOUNT_CONFIGURATION_UNKNOWN"

    # Not Modeled reasons
    PREMIUM_SCHEDULE_NOT_MODELED = "PREMIUM_SCHEDULE_NOT_MODELED"
    PENSION_CONTRIBUTION_NOT_MODELED = "PENSION_CONTRIBUTION_NOT_MODELED"

    # Feasible reasons
    NO_FINANCIAL_CONSTRAINT = "NO_FINANCIAL_CONSTRAINT"
    FINANCIAL_DATA_SUFFICIENT = "FINANCIAL_DATA_SUFFICIENT"


class SchemeFinancialFeasibility(BaseModel):
    """
    Scheme-specific financial feasibility and headroom result.
    Never exposes raw boolean-only output; provides complete diagnostic trace.
    """
    scheme_id: str = Field(..., description="Canonical scheme identifier (e.g. 'PO_SCSS')")
    status: FinancialFeasibilityStatus = Field(..., description="FEASIBLE, INFEASIBLE, UNKNOWN, NOT_MODELED")
    reason_codes: List[FeasibilityReasonCode] = Field(default_factory=list, description="Diagnostic reason codes")
    human_readable_reason: str = Field(..., description="Concise, citizen-friendly explanation")
    required_amount: Optional[float] = Field(None, description="Statutory minimum/required contribution amount if known")
    available_amount: Optional[float] = Field(None, description="Citizen's available capital or capacity considered")
    remaining_headroom: Optional[float] = Field(None, description="Maximum additional deposit headroom before allocation")
    headroom_after_allocation: Optional[float] = Field(None, description="Headroom remaining if intended amount is allocated")
    limit_scope: Optional[LimitScope] = Field(None, description="Applicable statutory limit scope")
    contribution_mode: Optional[ContributionMode] = Field(None, description="Scheme contribution mechanism")
    is_statutorily_eligible: bool = Field(True, description="True if scheme passed statutory eligibility")


class FeasibilityEvaluationReport(BaseModel):
    """
    Consolidated financial feasibility report across a candidate pool of schemes.
    """
    results: Dict[str, SchemeFinancialFeasibility] = Field(
        default_factory=dict, description="Map of scheme_id to feasibility result"
    )
    evaluated_schemes_count: int = Field(default=0, description="Total schemes evaluated")
    feasible_count: int = Field(default=0, description="Count of FEASIBLE schemes")
    infeasible_count: int = Field(default=0, description="Count of INFEASIBLE schemes")
    unknown_count: int = Field(default=0, description="Count of UNKNOWN schemes")
    not_modeled_count: int = Field(default=0, description="Count of NOT_MODELED schemes")

    def get(self, scheme_id: str) -> Optional[SchemeFinancialFeasibility]:
        """Retrieve feasibility result for a specific scheme."""
        return self.results.get(scheme_id)

    def get_feasible_schemes(self) -> List[SchemeFinancialFeasibility]:
        """Return all schemes with FEASIBLE status."""
        return [r for r in self.results.values() if r.status == FinancialFeasibilityStatus.FEASIBLE]

    def get_infeasible_schemes(self) -> List[SchemeFinancialFeasibility]:
        """Return all schemes with INFEASIBLE status."""
        return [r for r in self.results.values() if r.status == FinancialFeasibilityStatus.INFEASIBLE]

    def get_unknown_schemes(self) -> List[SchemeFinancialFeasibility]:
        """Return all schemes with UNKNOWN status."""
        return [r for r in self.results.values() if r.status == FinancialFeasibilityStatus.UNKNOWN]

    def get_not_modeled_schemes(self) -> List[SchemeFinancialFeasibility]:
        """Return all schemes with NOT_MODELED status."""
        return [r for r in self.results.values() if r.status == FinancialFeasibilityStatus.NOT_MODELED]
