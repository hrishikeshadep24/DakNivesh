"""
DakNivesh - Financial Recommendation Adapter (Phase 2.6)

Thin integration and adapter layer connecting Phase 2.4 (Financial Feasibility & Headroom)
and Phase 2.5 (Multi-Scheme Allocation / Capacity) to the Recommendation Architecture.

STRICT ARCHITECTURAL BOUNDARIES:
- TOPSIS ranks candidates. TOPSIS does NOT calculate financial feasibility, limits, or headroom.
- A definitively INFEASIBLE scheme must NOT be passed to TOPSIS as a financially available candidate.
- UNKNOWN is preserved and never silently converted to INFEASIBLE.
- NOT_MODELED (e.g. PLI/RPLI premium schedules, APY contribution matrix) is preserved and never converted to FEASIBLE.
- Capacity Mode reports "How much could this scheme receive?" without creating an implicit portfolio.
- Suitability explanations ("Ranked highly because it aligns with your goal/preferences.") are strictly
  separated from financial explanations ("Up to ₹X may be accommodated based on the applicable limit/headroom.").
- No portfolio optimizer, no allocation percentages derived from TOPSIS scores.
"""

from typing import Dict, List, Optional, Union, Any, Tuple
from pydantic import BaseModel, Field

from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile
from src.dak_nivesh.citizen_domain.goals import CitizenGoal
from src.dak_nivesh.citizen_domain.citizen_financial_profile import CitizenFinancialProfile
from src.dak_nivesh.citizen_domain.financial_model import (
    CANONICAL_FINANCIAL_PROFILES,
    SchemeFinancialProfile,
    ProductFamily,
    ProductType,
    ContributionMode,
)
from src.dak_nivesh.citizen_domain.eligibility_filter import (
    SchemeEligibilityResult,
    EligibilityStatus,
)
from src.dak_nivesh.financial_feasibility import (
    FinancialFeasibilityEngine,
    FinancialFeasibilityStatus,
    FeasibilityReasonCode,
    SchemeFinancialFeasibility,
)
from src.dak_nivesh.multi_scheme_allocation import (
    MultiSchemeAllocationEngine,
    MultiSchemeAllocationResult,
    SchemeAllocationItem,
    AllocationStatus,
    AllocationCapacitySource,
)
from src.dak_nivesh.scoring.scoring_models import ScoredSchemeRecommendation


class SchemeFinancialContext(BaseModel):
    """
    Financial intelligence context for an individual postal scheme.
    Preserves statutory headroom, allocatable capacity, product heterogeneity,
    and grounded financial explanations alongside recommendation candidates.
    """
    scheme_id: str = Field(..., description="Canonical scheme identifier")
    scheme_name: str = Field(..., description="Human-readable scheme name")
    feasibility_status: FinancialFeasibilityStatus = Field(
        ...,
        description="FEASIBLE, INFEASIBLE, UNKNOWN, or NOT_MODELED"
    )
    maximum_allocatable_amount_inr: Optional[float] = Field(
        None,
        description="Maximum amount this scheme COULD safely receive given statutory limits and available capital"
    )
    remaining_headroom_inr: Optional[float] = Field(
        None,
        description="Statutory headroom remaining prior to allocation"
    )
    allocated_amount_inr: Optional[float] = Field(
        None,
        description="Actual allocated amount if explicit target distribution was supplied; None in CAPACITY mode"
    )
    contribution_mode: Optional[ContributionMode] = None
    product_family: Optional[ProductFamily] = None
    product_type: Optional[ProductType] = None
    source_capacity: Optional[AllocationCapacitySource] = None
    min_required_amount_inr: Optional[float] = None
    max_statutory_amount_inr: Optional[float] = None
    reason: str = Field(..., description="Domain rationale from financial feasibility / allocation engine")
    financial_explanation: str = Field(..., description="Citizen-facing statement of financial limit or capacity")
    is_financially_available: bool = Field(
        ...,
        description="True if scheme is financially available (FEASIBLE, UNKNOWN, or NOT_MODELED); False if definitively INFEASIBLE"
    )


class FinancialGateResult(BaseModel):
    """
    Output of the Financial Feasibility Gate.
    Partitions statutorily eligible schemes into financially available candidates
    (which may proceed to TOPSIS ranking) versus definitively infeasible schemes.
    """
    financially_available_candidates: List[SchemeEligibilityResult] = Field(
        default_factory=list,
        description="Eligible schemes that are NOT definitively infeasible (FEASIBLE, UNKNOWN, NOT_MODELED)"
    )
    financially_infeasible_schemes: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Eligible schemes that are definitively INFEASIBLE (e.g. headroom exhausted, min deposit not met)"
    )
    financial_contexts: Dict[str, SchemeFinancialContext] = Field(
        default_factory=dict,
        description="Map of scheme_id to SchemeFinancialContext"
    )
    allocation_result: Optional[MultiSchemeAllocationResult] = Field(
        None,
        description="Full MultiSchemeAllocationResult from Phase 2.5"
    )
    is_capacity_mode: bool = Field(
        default=True,
        description="True if evaluated in CAPACITY mode (no explicit targets); False if actual allocation"
    )


class FinancialRecommendationAdapter:
    """
    Thin integration adapter between financial domain engines (Phases 2.4, 2.5)
    and recommendation ranking (RecommendationEngine, TOPSIS).
    """

    def __init__(
        self,
        feasibility_engine: Optional[FinancialFeasibilityEngine] = None,
        allocation_engine: Optional[MultiSchemeAllocationEngine] = None,
        profiles: Optional[Dict[str, SchemeFinancialProfile]] = None,
    ):
        self._profiles = profiles or CANONICAL_FINANCIAL_PROFILES
        self._feasibility_engine = feasibility_engine or FinancialFeasibilityEngine(self._profiles)
        self._allocation_engine = allocation_engine or MultiSchemeAllocationEngine(
            feasibility_engine=self._feasibility_engine,
            profiles=self._profiles,
        )

    def evaluate_financial_gate(
        self,
        citizen: CitizenProfile,
        financial_profile: Optional[CitizenFinancialProfile] = None,
        goal: Optional[CitizenGoal] = None,
        eligible_schemes: Optional[List[SchemeEligibilityResult]] = None,
        target_distribution: Optional[Dict[str, float]] = None,
    ) -> FinancialGateResult:
        """
        Executes the Financial Feasibility Gate downstream of hard statutory eligibility.

        Rules:
        1. INFEASIBLE schemes are excluded from financially_available_candidates.
        2. UNKNOWN schemes are NOT converted to INFEASIBLE; they remain available candidates.
        3. NOT_MODELED schemes are NOT converted to FEASIBLE; their state is preserved.
        4. In CAPACITY mode (no target_distribution), maximum capacity is calculated per scheme
           without making an actual allocation or creating an implicit portfolio.
        5. In ACTUAL ALLOCATION mode, explicit target validations are preserved.
        """
        eligible_list = eligible_schemes or []
        eligible_sids = [er.scheme_id for er in eligible_list]
        er_by_id = {er.scheme_id: er for er in eligible_list}

        # Execute MultiSchemeAllocationEngine across the eligible candidate set
        allocation_res = self._allocation_engine.allocate(
            citizen=citizen,
            financial_profile=financial_profile,
            goal=goal,
            candidate_schemes=eligible_sids,
            target_distribution=target_distribution,
        )

        available_candidates: List[SchemeEligibilityResult] = []
        infeasible_items: List[Dict[str, Any]] = []
        contexts: Dict[str, SchemeFinancialContext] = {}

        for er in eligible_list:
            sid = er.scheme_id
            alloc_item = allocation_res.get_allocation(sid)

            if alloc_item is None:
                continue

            status_val = alloc_item.allocation_status.value
            # Map AllocationStatus to FinancialFeasibilityStatus
            if alloc_item.allocation_status in (AllocationStatus.FEASIBLE, AllocationStatus.PARTIALLY_FEASIBLE):
                feas_status = FinancialFeasibilityStatus.FEASIBLE
            elif alloc_item.allocation_status == AllocationStatus.INFEASIBLE:
                feas_status = FinancialFeasibilityStatus.INFEASIBLE
            elif alloc_item.allocation_status == AllocationStatus.NOT_MODELED:
                feas_status = FinancialFeasibilityStatus.NOT_MODELED
            else:
                feas_status = FinancialFeasibilityStatus.UNKNOWN

            # Generate grounded financial explanation
            fin_explanation = self._build_financial_explanation(sid, alloc_item, feas_status)

            is_available = (feas_status != FinancialFeasibilityStatus.INFEASIBLE)

            ctx = SchemeFinancialContext(
                scheme_id=sid,
                scheme_name=er.scheme_name,
                feasibility_status=feas_status,
                maximum_allocatable_amount_inr=alloc_item.maximum_allocatable_amount_inr,
                remaining_headroom_inr=alloc_item.remaining_headroom_inr,
                allocated_amount_inr=alloc_item.allocated_amount_inr,
                contribution_mode=alloc_item.contribution_mode,
                product_family=alloc_item.product_family,
                product_type=alloc_item.product_type,
                source_capacity=alloc_item.source_capacity,
                min_required_amount_inr=alloc_item.min_required_amount_inr,
                max_statutory_amount_inr=alloc_item.max_statutory_amount_inr,
                reason=alloc_item.reason,
                financial_explanation=fin_explanation,
                is_financially_available=is_available,
            )
            contexts[sid] = ctx

            if is_available:
                available_candidates.append(er)
            else:
                infeasible_items.append({
                    "scheme_id": sid,
                    "scheme_name": er.scheme_name,
                    "feasibility_status": FinancialFeasibilityStatus.INFEASIBLE.value,
                    "reason": alloc_item.reason,
                    "remaining_headroom_inr": alloc_item.remaining_headroom_inr,
                    "min_required_amount_inr": alloc_item.min_required_amount_inr,
                    "max_statutory_amount_inr": alloc_item.max_statutory_amount_inr,
                    "source_capacity": alloc_item.source_capacity.value if alloc_item.source_capacity else None,
                })

        return FinancialGateResult(
            financially_available_candidates=available_candidates,
            financially_infeasible_schemes=infeasible_items,
            financial_contexts=contexts,
            allocation_result=allocation_res,
            is_capacity_mode=allocation_res.is_capacity_mode,
        )

    def attach_financial_context(
        self,
        scored_candidates: List[ScoredSchemeRecommendation],
        financial_contexts: Dict[str, SchemeFinancialContext],
    ) -> None:
        """
        Enriches ScoredSchemeRecommendation objects with financial context and explanations.
        Maintains strict separation between suitability explanations and financial explanations.
        """
        for rec in scored_candidates:
            if rec.scheme_id in financial_contexts:
                ctx = financial_contexts[rec.scheme_id]
                rec.financial_feasibility_status = ctx.feasibility_status.value
                rec.maximum_allocatable_amount_inr = ctx.maximum_allocatable_amount_inr
                rec.remaining_headroom_inr = ctx.remaining_headroom_inr
                rec.contribution_mode = ctx.contribution_mode.value if ctx.contribution_mode else None
                rec.product_family = ctx.product_family.value if ctx.product_family else None
                rec.product_type = ctx.product_type.value if ctx.product_type else None
                rec.source_capacity = ctx.source_capacity.value if ctx.source_capacity else None
                rec.financial_explanation = ctx.financial_explanation

    def _build_financial_explanation(
        self,
        scheme_id: str,
        item: SchemeAllocationItem,
        status: FinancialFeasibilityStatus,
    ) -> str:
        """
        Builds clear, separated financial explanations grounded in statutory headroom and limits.
        Strict rule: Never asserts TOPSIS selected or ranked the scheme because of limits.
        """
        if status == FinancialFeasibilityStatus.INFEASIBLE:
            return f"Financially unavailable: {item.reason}"

        if status == FinancialFeasibilityStatus.NOT_MODELED:
            if item.source_capacity == AllocationCapacitySource.INSURANCE_PREMIUM:
                return "Postal Life Insurance premium schedule is subject to actuarial entry age tables; deposit principal not applicable."
            elif item.source_capacity == AllocationCapacitySource.PENSION_CONTRIBUTION:
                return "Atal Pension Yojana contribution is determined by age-pension matrix; deposit principal not applicable."
            return "Financial contribution schedule is not modeled."

        if status == FinancialFeasibilityStatus.UNKNOWN:
            return "Financial capacity or holding details not fully specified; statutory headroom cannot be determined."

        # Status is FEASIBLE
        max_cap = item.maximum_allocatable_amount_inr
        headroom = item.remaining_headroom_inr

        if item.source_capacity == AllocationCapacitySource.INSURANCE_PREMIUM:
            premium = item.min_required_amount_inr or 436.0
            return f"Fixed statutory premium of ₹{premium:,.2f}/year applies via auto-debit; not a deposit principal product."

        if item.source_capacity == AllocationCapacitySource.MONTHLY_RECURRING:
            if max_cap is not None:
                return f"Up to ₹{max_cap:,.2f}/month may be accommodated from recurring monthly surplus."
            return "Statutorily eligible for monthly recurring deposits."

        if item.source_capacity == AllocationCapacitySource.ANNUAL_RECURRING:
            if max_cap is not None:
                headroom_text = f" (current financial year headroom: ₹{headroom:,.2f})" if headroom is not None else ""
                return f"Up to ₹{max_cap:,.2f}/year may be accommodated{headroom_text}."
            return "Statutorily eligible for annual provident fund contributions."

        # LUMP_SUM
        if max_cap is not None:
            if headroom is not None:
                return f"Up to ₹{max_cap:,.2f} may be accommodated based on the applicable financial limit/headroom (₹{headroom:,.2f})."
            return f"Statutory deposit ceiling is unrestricted; up to ₹{max_cap:,.2f} may be accommodated based on available capital."

        return "Statutorily eligible and financially available."
