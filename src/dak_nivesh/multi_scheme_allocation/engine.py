"""
DakNivesh - Multi-Scheme Allocation Engine (Phase 2.5)

Executes deterministic multi-scheme financial allocations across postal products.
Acts as the architectural bridge between Financial Feasibility (Phase 2.4)
and future Ranking/Recommendation (Phase 3+).

STRICT ARCHITECTURAL BOUNDARIES:
- Contains NO TOPSIS, NO AHP, NO Weighted Scoring, NO AHP-TOPSIS.
- Contains NO subjective preference weights and NO "best portfolio" assertions.
- Never conflates distinct financial dimensions (lump sum vs monthly vs annual vs insurance vs pension).
- Consumes Phase 2.4 feasibility and headroom results; does not duplicate statutory rules.
- Enforces strict capital conservation: Sum(allocated) <= available_capital.
- Fully supports partial allocations and explicitly reports remaining unallocated capital.
"""

from typing import Dict, List, Optional, Union, Set
from pydantic import BaseModel

from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile
from src.dak_nivesh.citizen_domain.goals import CitizenGoal
from src.dak_nivesh.citizen_domain.citizen_financial_profile import CitizenFinancialProfile
from src.dak_nivesh.citizen_domain.financial_model import (
    CANONICAL_FINANCIAL_PROFILES,
    SchemeFinancialProfile,
    ProductFamily,
    ProductType,
    ContributionMode,
    LimitScope,
)
from src.dak_nivesh.citizen_domain.eligibility_filter import CandidatePoolResult
from src.dak_nivesh.financial_feasibility import (
    FinancialFeasibilityEngine,
    FinancialFeasibilityStatus,
    FeasibilityReasonCode,
    SchemeFinancialFeasibility,
)
from src.dak_nivesh.multi_scheme_allocation.models import (
    AllocationStatus,
    AllocationCapacitySource,
    SchemeAllocationItem,
    MultiSchemeAllocationResult,
)


class MultiSchemeAllocationEngine:
    """
    Deterministic multi-scheme capital and contribution allocation engine.
    Distributes a citizen's available financial capacity across eligible postal products
    while strictly conserving capital and honoring statutory scheme limits.
    """

    def __init__(
        self,
        feasibility_engine: Optional[FinancialFeasibilityEngine] = None,
        profiles: Optional[Dict[str, SchemeFinancialProfile]] = None,
    ):
        self._profiles = profiles or CANONICAL_FINANCIAL_PROFILES
        self._feasibility_engine = feasibility_engine or FinancialFeasibilityEngine(self._profiles)

    def allocate(
        self,
        citizen: CitizenProfile,
        financial_profile: Optional[CitizenFinancialProfile] = None,
        goal: Optional[CitizenGoal] = None,
        candidate_schemes: Optional[Union[CandidatePoolResult, List[str], Dict[str, bool]]] = None,
        target_distribution: Optional[Dict[str, float]] = None,
        target_schemes: Optional[List[str]] = None,
    ) -> MultiSchemeAllocationResult:
        """
        Calculates deterministic allocations across postal schemes for a citizen.

        Operates in two modes:

        A. CAPACITY MODE (default, when target_distribution is None or empty):
           Reports maximum_allocatable_amount_inr per scheme — how much each scheme
           COULD safely receive — without making actual allocations. No implicit
           portfolio is created based on scheme ordering. allocated_amount_inr is
           None for all capacity-reported schemes.

        B. ACTUAL ALLOCATION MODE (when target_distribution is provided):
           Allocates specific amounts from citizen capacity pools, decrementing
           remaining capital and enforcing capital conservation. Only schemes
           with entries in target_distribution receive actual allocations.

        Parameters:
        - citizen: Core demographic and residency profile.
        - financial_profile: Lump-sum capital, recurring surplus, existing holdings, and configuration.
        - goal: Citizen investment goal and horizon.
        - candidate_schemes: Hard statutory eligibility filter result or list/dict of eligible schemes.
        - target_distribution: Optional target requested amounts per scheme (scheme_id -> target_inr).
          When provided, triggers ACTUAL ALLOCATION mode for listed schemes.
        - target_schemes: Optional prioritized sequence of schemes to consider.
          If None, uses the candidate pool ordered deterministically by canonical scheme ID.
        """
        # Determine operating mode
        has_explicit_targets = bool(target_distribution)

        # 1. Resolve eligible scheme set
        eligible_set: Set[str] = set()
        if candidate_schemes is None:
            eligible_set = set(self._profiles.keys())
        elif isinstance(candidate_schemes, CandidatePoolResult):
            eligible_set = {s.scheme_id for s in candidate_schemes.eligible_schemes}
            # Undetermined schemes are evaluated as candidates for feasibility & allocation
            eligible_set.update(s.scheme_id for s in candidate_schemes.unknown_schemes)
        elif isinstance(candidate_schemes, dict):
            eligible_set = {sid for sid, is_el in candidate_schemes.items() if is_el}
        elif isinstance(candidate_schemes, list):
            eligible_set = set(candidate_schemes)

        # 2. Extract citizen financial capacities
        avail_lump_sum: Optional[float] = None
        intended_postal: Optional[float] = None
        monthly_cap: Optional[float] = None
        annual_cap: Optional[float] = None

        if financial_profile:
            avail_lump_sum = financial_profile.available_lump_sum_inr
            intended_postal = financial_profile.intended_postal_allocation_inr
            monthly_cap = financial_profile.monthly_contribution_capacity_inr
            annual_cap = financial_profile.annual_contribution_capacity_inr

        # Available lump sum to deploy in postal schemes:
        # If intended_postal_allocation_inr is specified, it represents the specific deployment target.
        # Otherwise, available_lump_sum_inr is used.
        deployable_lump_sum: Optional[float] = intended_postal if intended_postal is not None else avail_lump_sum

        # 3. Initialize allocation result container
        result = MultiSchemeAllocationResult(
            is_capacity_mode=not has_explicit_targets,
            total_available_lump_sum_inr=deployable_lump_sum,
            remaining_unallocated_lump_sum_inr=deployable_lump_sum,
            monthly_capacity_inr=monthly_cap,
            remaining_unallocated_monthly_inr=monthly_cap,
            annual_capacity_inr=annual_cap,
            remaining_unallocated_annual_inr=annual_cap,
        )

        # Determine evaluation sequence (deterministic stable ordering by canonical scheme ID if not specified)
        if target_schemes:
            eval_sequence = [sid for sid in target_schemes if sid in self._profiles]
        else:
            eval_sequence = sorted(list(self._profiles.keys()))

        # 4. Evaluate all schemes through Phase 2.4 Financial Feasibility
        feasibility_reports: Dict[str, SchemeFinancialFeasibility] = {}
        for sid in eval_sequence:
            is_eligible = sid in eligible_set
            feasibility_reports[sid] = self._feasibility_engine.evaluate_scheme(
                scheme_id=sid,
                citizen=citizen,
                financial_profile=financial_profile,
                goal=goal,
                is_statutorily_eligible=is_eligible,
            )

        # 5. Execute Segregated Allocations by Capacity Source
        # Tracking remaining deployable funds
        remaining_lump_sum: Optional[float] = deployable_lump_sum
        remaining_monthly: Optional[float] = monthly_cap
        remaining_annual: Optional[float] = annual_cap

        for sid in eval_sequence:
            scheme = self._profiles[sid]
            feasibility = feasibility_reports[sid]

            # Does this scheme have an explicit target allocation?
            has_target_for_scheme = has_explicit_targets and sid in target_distribution

            # ------------------------------------------------------------------
            # Dimension A: Life Insurance (PLI, RPLI)
            # ------------------------------------------------------------------
            if scheme.product_type in (ProductType.LIFE_INSURANCE, ProductType.ACCIDENT_INSURANCE) and scheme.family in (
                ProductFamily.POSTAL_LIFE_INSURANCE,
                ProductFamily.RURAL_POSTAL_LIFE_INSURANCE,
            ):
                item = SchemeAllocationItem(
                    scheme_id=sid,
                    allocated_amount_inr=None,
                    allocation_status=AllocationStatus.NOT_MODELED,
                    source_capacity=AllocationCapacitySource.INSURANCE_PREMIUM,
                    contribution_mode=scheme.contribution_mode,
                    product_family=scheme.family,
                    product_type=scheme.product_type,
                    remaining_headroom_inr=None,
                    headroom_after_allocation_inr=None,
                    reason=feasibility.human_readable_reason or "Insurance premium schedule is not modeled.",
                )
                result.insurance_allocations.append(item)
                result.allocations[sid] = item
                continue

            # ------------------------------------------------------------------
            # Dimension B: Social Security Insurance (PMJJBY, PMSBY)
            # ------------------------------------------------------------------
            if scheme.product_type in (ProductType.SOCIAL_SECURITY_INSURANCE, ProductType.ACCIDENT_INSURANCE) and scheme.family == ProductFamily.SOCIAL_SECURITY:
                ins_prof = scheme.insurance_profile
                premium_amount = ins_prof.fixed_annual_premium if ins_prof else None
                status = AllocationStatus.FEASIBLE if feasibility.status == FinancialFeasibilityStatus.FEASIBLE else AllocationStatus(feasibility.status.value)
                item = SchemeAllocationItem(
                    scheme_id=sid,
                    allocated_amount_inr=premium_amount if status == AllocationStatus.FEASIBLE else 0.0,
                    allocation_status=status,
                    source_capacity=AllocationCapacitySource.INSURANCE_PREMIUM,
                    contribution_mode=scheme.contribution_mode,
                    product_family=scheme.family,
                    product_type=scheme.product_type,
                    remaining_headroom_inr=None,
                    headroom_after_allocation_inr=None,
                    min_required_amount_inr=premium_amount,
                    reason=feasibility.human_readable_reason,
                )
                result.insurance_allocations.append(item)
                result.allocations[sid] = item
                continue

            # ------------------------------------------------------------------
            # Dimension C: Pension Scheme (APY)
            # ------------------------------------------------------------------
            if scheme.product_type == ProductType.PENSION:
                item = SchemeAllocationItem(
                    scheme_id=sid,
                    allocated_amount_inr=None,
                    allocation_status=AllocationStatus.NOT_MODELED,
                    source_capacity=AllocationCapacitySource.PENSION_CONTRIBUTION,
                    contribution_mode=scheme.contribution_mode,
                    product_family=scheme.family,
                    product_type=scheme.product_type,
                    remaining_headroom_inr=None,
                    headroom_after_allocation_inr=None,
                    reason=feasibility.human_readable_reason or "Pension contribution matrix is not modeled.",
                )
                result.pension_allocations.append(item)
                result.allocations[sid] = item
                continue

            # ------------------------------------------------------------------
            # Dimension D: Recurring Deposit (PO_RD - Monthly Surplus)
            # ------------------------------------------------------------------
            if scheme.product_type == ProductType.RECURRING_DEPOSIT:
                min_dep = scheme.deposit_profile.min_deposit if scheme.deposit_profile else 100.0
                if not feasibility.is_statutorily_eligible:
                    item = SchemeAllocationItem(
                        scheme_id=sid,
                        allocated_amount_inr=0.0,
                        allocation_status=AllocationStatus.INFEASIBLE,
                        source_capacity=AllocationCapacitySource.MONTHLY_RECURRING,
                        contribution_mode=scheme.contribution_mode,
                        product_family=scheme.family,
                        product_type=scheme.product_type,
                        min_required_amount_inr=min_dep,
                        reason="Statutorily ineligible under postal rules.",
                    )
                elif monthly_cap is None:
                    item = SchemeAllocationItem(
                        scheme_id=sid,
                        allocated_amount_inr=None,
                        allocation_status=AllocationStatus.UNKNOWN,
                        source_capacity=AllocationCapacitySource.MONTHLY_RECURRING,
                        contribution_mode=scheme.contribution_mode,
                        product_family=scheme.family,
                        product_type=scheme.product_type,
                        min_required_amount_inr=min_dep,
                        reason="Monthly recurring contribution capacity is unknown.",
                    )
                elif remaining_monthly is not None and remaining_monthly < min_dep:
                    item = SchemeAllocationItem(
                        scheme_id=sid,
                        allocated_amount_inr=0.0,
                        allocation_status=AllocationStatus.INFEASIBLE,
                        source_capacity=AllocationCapacitySource.MONTHLY_RECURRING,
                        contribution_mode=scheme.contribution_mode,
                        product_family=scheme.family,
                        product_type=scheme.product_type,
                        min_required_amount_inr=min_dep,
                        reason=f"Monthly contribution capacity of ₹{remaining_monthly:,.2f} is below statutory minimum ₹{min_dep:,.2f}/month.",
                    )
                elif has_target_for_scheme:
                    # ACTUAL ALLOCATION MODE for this RD scheme
                    target_monthly = target_distribution[sid]
                    allocated_m = min(target_monthly, remaining_monthly)
                    status_m = AllocationStatus.FEASIBLE if allocated_m == target_monthly else AllocationStatus.PARTIALLY_FEASIBLE
                    remaining_monthly -= allocated_m
                    result.total_allocated_monthly_inr += allocated_m
                    item = SchemeAllocationItem(
                        scheme_id=sid,
                        allocated_amount_inr=allocated_m,
                        allocation_status=status_m,
                        source_capacity=AllocationCapacitySource.MONTHLY_RECURRING,
                        contribution_mode=scheme.contribution_mode,
                        product_family=scheme.family,
                        product_type=scheme.product_type,
                        min_required_amount_inr=min_dep,
                        reason=f"Allocated recurring monthly contribution of ₹{allocated_m:,.2f}/month.",
                    )
                else:
                    # CAPACITY MODE: report maximum allocatable but do NOT allocate
                    max_allocatable_m = remaining_monthly
                    item = SchemeAllocationItem(
                        scheme_id=sid,
                        maximum_allocatable_amount_inr=max_allocatable_m,
                        allocated_amount_inr=None,
                        allocation_status=AllocationStatus.FEASIBLE,
                        source_capacity=AllocationCapacitySource.MONTHLY_RECURRING,
                        contribution_mode=scheme.contribution_mode,
                        product_family=scheme.family,
                        product_type=scheme.product_type,
                        min_required_amount_inr=min_dep,
                        reason=f"CAPACITY: Could receive up to ₹{max_allocatable_m:,.2f}/month from monthly surplus.",
                    )
                result.monthly_allocations.append(item)
                result.allocations[sid] = item
                continue

            # ------------------------------------------------------------------
            # Dimension E: Provident Funds (PO_PPF, PO_SSA - Annual Capacity)
            # ------------------------------------------------------------------
            if scheme.product_type == ProductType.PROVIDENT_FUND:
                dep_prof = scheme.deposit_profile
                min_dep = dep_prof.min_deposit if dep_prof and dep_prof.min_deposit is not None else 500.0
                annual_headroom = feasibility.remaining_headroom

                if not feasibility.is_statutorily_eligible:
                    item = SchemeAllocationItem(
                        scheme_id=sid,
                        allocated_amount_inr=0.0,
                        allocation_status=AllocationStatus.INFEASIBLE,
                        source_capacity=AllocationCapacitySource.ANNUAL_RECURRING,
                        contribution_mode=scheme.contribution_mode,
                        product_family=scheme.family,
                        product_type=scheme.product_type,
                        min_required_amount_inr=min_dep,
                        remaining_headroom_inr=annual_headroom,
                        reason="Statutorily ineligible under postal rules.",
                    )
                elif feasibility.status == FinancialFeasibilityStatus.UNKNOWN:
                    item = SchemeAllocationItem(
                        scheme_id=sid,
                        allocated_amount_inr=None,
                        allocation_status=AllocationStatus.UNKNOWN,
                        source_capacity=AllocationCapacitySource.ANNUAL_RECURRING,
                        contribution_mode=scheme.contribution_mode,
                        product_family=scheme.family,
                        product_type=scheme.product_type,
                        min_required_amount_inr=min_dep,
                        remaining_headroom_inr=annual_headroom,
                        reason=feasibility.human_readable_reason,
                    )
                elif annual_cap is None:
                    item = SchemeAllocationItem(
                        scheme_id=sid,
                        allocated_amount_inr=None,
                        allocation_status=AllocationStatus.UNKNOWN,
                        source_capacity=AllocationCapacitySource.ANNUAL_RECURRING,
                        contribution_mode=scheme.contribution_mode,
                        product_family=scheme.family,
                        product_type=scheme.product_type,
                        min_required_amount_inr=min_dep,
                        remaining_headroom_inr=annual_headroom,
                        reason="Annual contribution capacity is unspecified.",
                    )
                elif annual_headroom is not None and annual_headroom < min_dep:
                    item = SchemeAllocationItem(
                        scheme_id=sid,
                        allocated_amount_inr=0.0,
                        allocation_status=AllocationStatus.INFEASIBLE,
                        source_capacity=AllocationCapacitySource.ANNUAL_RECURRING,
                        contribution_mode=scheme.contribution_mode,
                        product_family=scheme.family,
                        product_type=scheme.product_type,
                        min_required_amount_inr=min_dep,
                        remaining_headroom_inr=annual_headroom,
                        headroom_after_allocation_inr=annual_headroom,
                        reason=f"Current financial year annual headroom of ₹{annual_headroom:,.2f} is exhausted or below statutory minimum ₹{min_dep:,.2f}.",
                    )
                elif remaining_annual is not None and remaining_annual < min_dep:
                    item = SchemeAllocationItem(
                        scheme_id=sid,
                        allocated_amount_inr=0.0,
                        allocation_status=AllocationStatus.INFEASIBLE,
                        source_capacity=AllocationCapacitySource.ANNUAL_RECURRING,
                        contribution_mode=scheme.contribution_mode,
                        product_family=scheme.family,
                        product_type=scheme.product_type,
                        min_required_amount_inr=min_dep,
                        remaining_headroom_inr=annual_headroom,
                        headroom_after_allocation_inr=annual_headroom,
                        reason=f"Remaining annual contribution capacity of ₹{remaining_annual:,.2f} is below statutory minimum ₹{min_dep:,.2f}.",
                    )
                elif has_target_for_scheme:
                    # ACTUAL ALLOCATION MODE for this provident fund scheme
                    target_annual = target_distribution[sid]

                    # Cap by headroom and remaining capacity
                    cap_by_headroom = min(target_annual, annual_headroom) if annual_headroom is not None else target_annual
                    allocated_a = min(cap_by_headroom, remaining_annual)
                    status_a = AllocationStatus.FEASIBLE if allocated_a == target_annual else AllocationStatus.PARTIALLY_FEASIBLE
                    remaining_annual -= allocated_a
                    result.total_allocated_annual_inr += allocated_a
                    headroom_after_a = (annual_headroom - allocated_a) if annual_headroom is not None else None
                    item = SchemeAllocationItem(
                        scheme_id=sid,
                        allocated_amount_inr=allocated_a,
                        allocation_status=status_a,
                        source_capacity=AllocationCapacitySource.ANNUAL_RECURRING,
                        contribution_mode=scheme.contribution_mode,
                        product_family=scheme.family,
                        product_type=scheme.product_type,
                        min_required_amount_inr=min_dep,
                        remaining_headroom_inr=annual_headroom,
                        headroom_after_allocation_inr=headroom_after_a,
                        reason=f"Allocated annual contribution of ₹{allocated_a:,.2f} within current-FY headroom of ₹{annual_headroom:,.2f}.",
                    )
                else:
                    # CAPACITY MODE: report maximum allocatable but do NOT allocate
                    max_allocatable_a = remaining_annual
                    if annual_headroom is not None:
                        max_allocatable_a = min(remaining_annual, annual_headroom)
                    headroom_str = f"₹{annual_headroom:,.2f}" if annual_headroom is not None else "unrestricted"
                    item = SchemeAllocationItem(
                        scheme_id=sid,
                        maximum_allocatable_amount_inr=max_allocatable_a,
                        allocated_amount_inr=None,
                        allocation_status=AllocationStatus.FEASIBLE,
                        source_capacity=AllocationCapacitySource.ANNUAL_RECURRING,
                        contribution_mode=scheme.contribution_mode,
                        product_family=scheme.family,
                        product_type=scheme.product_type,
                        min_required_amount_inr=min_dep,
                        remaining_headroom_inr=annual_headroom,
                        reason=f"CAPACITY: Could receive up to ₹{max_allocatable_a:,.2f}/year (headroom {headroom_str}).",
                    )
                result.annual_allocations.append(item)
                result.allocations[sid] = item
                continue

            # ------------------------------------------------------------------
            # Dimension F: Lump-Sum Deposit Products
            # (PO_SB, PO_TD_1/2/3/5YR, PO_MIS, PO_SCSS, PO_NSC, PO_KVP)
            # ------------------------------------------------------------------
            dep_prof = scheme.deposit_profile
            min_dep = dep_prof.min_deposit if dep_prof and dep_prof.min_deposit is not None else 1000.0
            max_statutory = dep_prof.max_deposit if dep_prof else None
            scheme_headroom = feasibility.remaining_headroom

            if not feasibility.is_statutorily_eligible:
                item = SchemeAllocationItem(
                    scheme_id=sid,
                    allocated_amount_inr=0.0,
                    allocation_status=AllocationStatus.INFEASIBLE,
                    source_capacity=AllocationCapacitySource.LUMP_SUM,
                    contribution_mode=scheme.contribution_mode,
                    product_family=scheme.family,
                    product_type=scheme.product_type,
                    min_required_amount_inr=min_dep,
                    max_statutory_amount_inr=max_statutory,
                    reason="Statutorily ineligible under postal rules.",
                )
            elif deployable_lump_sum is None:
                # Missing available lump-sum capital produces UNKNOWN, never defaults to ₹0
                item = SchemeAllocationItem(
                    scheme_id=sid,
                    allocated_amount_inr=None,
                    allocation_status=AllocationStatus.UNKNOWN,
                    source_capacity=AllocationCapacitySource.LUMP_SUM,
                    contribution_mode=scheme.contribution_mode,
                    product_family=scheme.family,
                    product_type=scheme.product_type,
                    min_required_amount_inr=min_dep,
                    max_statutory_amount_inr=max_statutory,
                    remaining_headroom_inr=scheme_headroom,
                    reason="Citizen available lump-sum capital is unknown; cannot determine allocation.",
                )
            elif feasibility.status == FinancialFeasibilityStatus.UNKNOWN:
                item = SchemeAllocationItem(
                    scheme_id=sid,
                    allocated_amount_inr=None,
                    allocation_status=AllocationStatus.UNKNOWN,
                    source_capacity=AllocationCapacitySource.LUMP_SUM,
                    contribution_mode=scheme.contribution_mode,
                    product_family=scheme.family,
                    product_type=scheme.product_type,
                    min_required_amount_inr=min_dep,
                    max_statutory_amount_inr=max_statutory,
                    remaining_headroom_inr=scheme_headroom,
                    reason=feasibility.human_readable_reason,
                )
            elif deployable_lump_sum == 0.0:
                item = SchemeAllocationItem(
                    scheme_id=sid,
                    allocated_amount_inr=0.0,
                    allocation_status=AllocationStatus.INFEASIBLE,
                    source_capacity=AllocationCapacitySource.LUMP_SUM,
                    contribution_mode=scheme.contribution_mode,
                    product_family=scheme.family,
                    product_type=scheme.product_type,
                    min_required_amount_inr=min_dep,
                    max_statutory_amount_inr=max_statutory,
                    remaining_headroom_inr=scheme_headroom,
                    reason="Available lump-sum capital is explicitly ₹0.00.",
                )
            elif remaining_lump_sum is not None and remaining_lump_sum < min_dep:
                item = SchemeAllocationItem(
                    scheme_id=sid,
                    allocated_amount_inr=0.0,
                    allocation_status=AllocationStatus.INFEASIBLE,
                    source_capacity=AllocationCapacitySource.LUMP_SUM,
                    contribution_mode=scheme.contribution_mode,
                    product_family=scheme.family,
                    product_type=scheme.product_type,
                    min_required_amount_inr=min_dep,
                    max_statutory_amount_inr=max_statutory,
                    remaining_headroom_inr=scheme_headroom,
                    headroom_after_allocation_inr=scheme_headroom,
                    reason=f"Remaining unallocated capital (₹{remaining_lump_sum:,.2f}) is below the statutory minimum deposit of ₹{min_dep:,.2f}.",
                )
            elif scheme_headroom is not None and scheme_headroom < min_dep:
                item = SchemeAllocationItem(
                    scheme_id=sid,
                    allocated_amount_inr=0.0,
                    allocation_status=AllocationStatus.INFEASIBLE,
                    source_capacity=AllocationCapacitySource.LUMP_SUM,
                    contribution_mode=scheme.contribution_mode,
                    product_family=scheme.family,
                    product_type=scheme.product_type,
                    min_required_amount_inr=min_dep,
                    max_statutory_amount_inr=max_statutory,
                    remaining_headroom_inr=scheme_headroom,
                    headroom_after_allocation_inr=scheme_headroom,
                    reason=f"Remaining statutory headroom (₹{scheme_headroom:,.2f}) is exhausted or below minimum deposit ₹{min_dep:,.2f}.",
                )
            elif has_target_for_scheme:
                # ACTUAL ALLOCATION MODE for this lump-sum scheme
                desired_target = target_distribution[sid]

                # Constrain by statutory headroom and available capital
                max_by_headroom = min(desired_target, scheme_headroom) if scheme_headroom is not None else desired_target
                allocated_l = min(max_by_headroom, remaining_lump_sum)

                if allocated_l < min_dep:
                    item = SchemeAllocationItem(
                        scheme_id=sid,
                        allocated_amount_inr=0.0,
                        allocation_status=AllocationStatus.INFEASIBLE,
                        source_capacity=AllocationCapacitySource.LUMP_SUM,
                        contribution_mode=scheme.contribution_mode,
                        product_family=scheme.family,
                        product_type=scheme.product_type,
                        min_required_amount_inr=min_dep,
                        max_statutory_amount_inr=max_statutory,
                        remaining_headroom_inr=scheme_headroom,
                        headroom_after_allocation_inr=scheme_headroom,
                        reason=f"Allocatable amount of ₹{allocated_l:,.2f} is below minimum deposit of ₹{min_dep:,.2f}.",
                    )
                else:
                    remaining_lump_sum -= allocated_l
                    result.total_allocated_lump_sum_inr += allocated_l
                    headroom_after_l = (scheme_headroom - allocated_l) if scheme_headroom is not None else None

                    is_partial = allocated_l < desired_target
                    status_l = AllocationStatus.PARTIALLY_FEASIBLE if is_partial else AllocationStatus.FEASIBLE
                    headroom_str = f"₹{scheme_headroom:,.2f}" if scheme_headroom is not None else "unrestricted"
                    reason_desc = (
                        f"Partially allocated ₹{allocated_l:,.2f} (constrained by statutory headroom {headroom_str} or available capital)."
                        if is_partial
                        else f"Allocated ₹{allocated_l:,.2f} within available capital and statutory limits."
                    )

                    item = SchemeAllocationItem(
                        scheme_id=sid,
                        allocated_amount_inr=allocated_l,
                        allocation_status=status_l,
                        source_capacity=AllocationCapacitySource.LUMP_SUM,
                        contribution_mode=scheme.contribution_mode,
                        product_family=scheme.family,
                        product_type=scheme.product_type,
                        min_required_amount_inr=min_dep,
                        max_statutory_amount_inr=max_statutory,
                        remaining_headroom_inr=scheme_headroom,
                        headroom_after_allocation_inr=headroom_after_l,
                        reason=reason_desc,
                    )
            else:
                # CAPACITY MODE: report maximum allocatable but do NOT allocate
                max_allocatable_l = remaining_lump_sum
                if scheme_headroom is not None:
                    max_allocatable_l = min(remaining_lump_sum, scheme_headroom)
                headroom_str = f"₹{scheme_headroom:,.2f}" if scheme_headroom is not None else "unrestricted"
                item = SchemeAllocationItem(
                    scheme_id=sid,
                    maximum_allocatable_amount_inr=max_allocatable_l,
                    allocated_amount_inr=None,
                    allocation_status=AllocationStatus.FEASIBLE,
                    source_capacity=AllocationCapacitySource.LUMP_SUM,
                    contribution_mode=scheme.contribution_mode,
                    product_family=scheme.family,
                    product_type=scheme.product_type,
                    min_required_amount_inr=min_dep,
                    max_statutory_amount_inr=max_statutory,
                    remaining_headroom_inr=scheme_headroom,
                    reason=f"CAPACITY: Could receive up to ₹{max_allocatable_l:,.2f} (headroom {headroom_str}).",
                )
            result.lump_sum_allocations.append(item)
            result.allocations[sid] = item

        # 6. Final Conservation & Balance Calculations
        result.remaining_unallocated_lump_sum_inr = remaining_lump_sum
        result.remaining_unallocated_monthly_inr = remaining_monthly
        result.remaining_unallocated_annual_inr = remaining_annual

        if deployable_lump_sum is not None:
            # Strictly verify conservation: total allocated <= available lump sum
            result.is_capital_conserved = (result.total_allocated_lump_sum_inr <= deployable_lump_sum + 1e-5)
        else:
            result.is_capital_conserved = True

        return result
