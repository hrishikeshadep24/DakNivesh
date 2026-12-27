"""
DakNivesh - Multi-Scheme Allocation Models (Phase 2.5)

Defines domain models for allocating a citizen's available financial capacity
across multiple postal schemes while strictly respecting:
- Product heterogeneity (lump-sum vs monthly vs annual vs insurance vs pension)
- Statutory headroom from Phase 2.4
- Total capital conservation (Sum(allocated) <= available)
- Partial allocations and explicit remaining unallocated capital
- Zero-inference preservation (UNKNOWN is preserved, never converted to ₹0)

STRICT BOUNDARY: Contains NO MCDM/TOPSIS/AHP ranking, NO suitability scoring,
and NO subjective preference weights.
"""

from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from src.dak_nivesh.citizen_domain.financial_model import (
    ContributionMode,
    ProductFamily,
    ProductType,
)


class AllocationStatus(str, Enum):
    """
    Status of an allocation attempt for a specific scheme.
    - FEASIBLE: Target allocation fully satisfied within statutory limits and available capital.
    - PARTIALLY_FEASIBLE: Product received a partial allocation up to its headroom or available funds.
    - INFEASIBLE: Cannot allocate funds (e.g. minimum deposit not met, headroom exhausted, or capital depleted).
    - UNKNOWN: Missing critical citizen or scheme data prevents determining allocatable amount safely.
    - NOT_MODELED: Product mechanics (e.g. actuarial life premium schedule or APY age matrix) are unmodeled.
    """
    FEASIBLE = "FEASIBLE"
    PARTIALLY_FEASIBLE = "PARTIALLY_FEASIBLE"
    INFEASIBLE = "INFEASIBLE"
    UNKNOWN = "UNKNOWN"
    NOT_MODELED = "NOT_MODELED"


class AllocationCapacitySource(str, Enum):
    """
    Classification of citizen capacity dimension funding the scheme.
    Prevents erroneous cross-contamination between distinct financial pools.
    """
    LUMP_SUM = "LUMP_SUM"
    MONTHLY_RECURRING = "MONTHLY_RECURRING"
    ANNUAL_RECURRING = "ANNUAL_RECURRING"
    INSURANCE_PREMIUM = "INSURANCE_PREMIUM"
    PENSION_CONTRIBUTION = "PENSION_CONTRIBUTION"


class SchemeAllocationItem(BaseModel):
    """
    Detailed allocation result for an individual postal scheme.
    Exposes allocated capital, remaining statutory headroom, capacity source, and audit trail.
    """
    scheme_id: str = Field(..., description="Canonical scheme identifier (e.g. 'PO_SCSS')")
    maximum_allocatable_amount_inr: Optional[float] = Field(
        None,
        description="Maximum amount this scheme COULD safely receive given citizen capital and statutory headroom"
    )
    allocated_amount_inr: Optional[float] = Field(
        None,
        description="Amount allocated in INR when an explicit target is supplied. None in CAPACITY mode, UNKNOWN, or NOT_MODELED; 0.0 if INFEASIBLE."
    )
    allocation_status: AllocationStatus = Field(..., description="Status of the allocation attempt")
    source_capacity: AllocationCapacitySource = Field(..., description="Capacity source funding this scheme")
    contribution_mode: Optional[ContributionMode] = Field(None, description="Lump sum vs recurring frequency")
    product_family: Optional[ProductFamily] = None
    product_type: Optional[ProductType] = None
    remaining_headroom_inr: Optional[float] = Field(
        None,
        description="Scheme's statutory headroom prior to this allocation"
    )
    headroom_after_allocation_inr: Optional[float] = Field(
        None,
        description="Scheme's statutory headroom remaining after this allocation"
    )
    min_required_amount_inr: Optional[float] = Field(
        None,
        description="Statutory minimum contribution required for participation"
    )
    max_statutory_amount_inr: Optional[float] = Field(
        None,
        description="Statutory maximum limit or ceiling applicable to this scheme"
    )
    reason: str = Field(..., description="Audit explanation describing the allocation outcome")


class MultiSchemeAllocationResult(BaseModel):
    """
    Consolidated allocation report across all evaluated postal schemes.
    Exposes segregated capacity dimensions, total allocated capital,
    explicit remaining unallocated capital, and capital conservation verification.
    """
    is_capacity_mode: bool = Field(
        default=True,
        description="True if operating in CAPACITY mode (no actual portfolio chosen; reports allocatable capacity)"
    )

    # Lump-Sum Capital Dimension
    total_available_lump_sum_inr: Optional[float] = Field(
        None,
        description="Total available lump-sum capital (None = UNKNOWN, 0.0 = explicitly ₹0)"
    )
    total_allocated_lump_sum_inr: float = Field(
        default=0.0,
        description="Sum of all allocations made from lump-sum capital (0.0 in pure CAPACITY mode)"
    )
    remaining_unallocated_lump_sum_inr: Optional[float] = Field(
        None,
        description="Available lump sum minus total allocated lump sum (explicit, never silently absorbed)"
    )

    # Monthly Surplus Dimension
    monthly_capacity_inr: Optional[float] = Field(
        None,
        description="Recurring monthly surplus in INR (None = UNKNOWN)"
    )
    total_allocated_monthly_inr: float = Field(
        default=0.0,
        description="Total monthly commitments across recurring schemes (e.g. PO_RD)"
    )
    remaining_unallocated_monthly_inr: Optional[float] = Field(
        None,
        description="Monthly surplus minus total allocated monthly commitments"
    )

    # Annual Surplus Dimension
    annual_capacity_inr: Optional[float] = Field(
        None,
        description="Recurring annual surplus in INR (None = UNKNOWN)"
    )
    total_allocated_annual_inr: float = Field(
        default=0.0,
        description="Total annual commitments across provident schemes (e.g. PO_PPF, PO_SSA)"
    )
    remaining_unallocated_annual_inr: Optional[float] = Field(
        None,
        description="Annual surplus minus total allocated annual commitments"
    )

    # Segregated Collections
    allocations: Dict[str, SchemeAllocationItem] = Field(
        default_factory=dict,
        description="Lookup map of scheme_id to SchemeAllocationItem"
    )
    lump_sum_allocations: List[SchemeAllocationItem] = Field(
        default_factory=list,
        description="List of schemes funded from lump-sum capital"
    )
    monthly_allocations: List[SchemeAllocationItem] = Field(
        default_factory=list,
        description="List of schemes funded from monthly recurring capacity (e.g. PO_RD)"
    )
    annual_allocations: List[SchemeAllocationItem] = Field(
        default_factory=list,
        description="List of schemes funded from annual capacity (e.g. PO_PPF, PO_SSA)"
    )
    insurance_allocations: List[SchemeAllocationItem] = Field(
        default_factory=list,
        description="Insurance coverage items (premiums segregated from deposit capital)"
    )
    pension_allocations: List[SchemeAllocationItem] = Field(
        default_factory=list,
        description="Pension scheme items (contributions segregated from deposit capital)"
    )

    is_capital_conserved: bool = Field(
        default=True,
        description="True if total_allocated_lump_sum <= total_available_lump_sum"
    )
    notes: Optional[str] = None

    def get_allocation(self, scheme_id: str) -> Optional[SchemeAllocationItem]:
        """Retrieves allocation result for a specific scheme."""
        return self.allocations.get(scheme_id)

    def get_total_allocated_for_source(self, source: AllocationCapacitySource) -> float:
        """Calculates total allocated amount for a given capacity source."""
        if source == AllocationCapacitySource.LUMP_SUM:
            return self.total_allocated_lump_sum_inr
        elif source == AllocationCapacitySource.MONTHLY_RECURRING:
            return self.total_allocated_monthly_inr
        elif source == AllocationCapacitySource.ANNUAL_RECURRING:
            return self.total_allocated_annual_inr
        total = 0.0
        for item in self.allocations.values():
            if item.source_capacity == source and item.allocated_amount_inr is not None:
                total += item.allocated_amount_inr
        return total
