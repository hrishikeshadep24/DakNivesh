"""
DakNivesh - Multi-Scheme Allocation Package (Phase 2.5)

Exports the MultiSchemeAllocationEngine, domain models, capacity classifications,
and allocation result structures.
"""

from src.dak_nivesh.multi_scheme_allocation.models import (
    AllocationStatus,
    AllocationCapacitySource,
    SchemeAllocationItem,
    MultiSchemeAllocationResult,
)
from src.dak_nivesh.multi_scheme_allocation.engine import (
    MultiSchemeAllocationEngine,
)

__all__ = [
    "AllocationStatus",
    "AllocationCapacitySource",
    "SchemeAllocationItem",
    "MultiSchemeAllocationResult",
    "MultiSchemeAllocationEngine",
]
