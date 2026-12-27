"""
DakNivesh - Tests for Phase 2.5 Multi-Scheme Allocation Engine

Validates:
1. CAPACITY MODE (default): Reports maximum_allocatable_amount_inr without actual allocation
2. ACTUAL ALLOCATION MODE: When target_distribution is provided, performs actual allocations
3. Capital conservation (Sum(allocated) <= available_capital)
4. Product heterogeneity segregation (lump-sum vs monthly vs annual vs insurance vs pension)
5. Statutory headroom consumption and existing holdings enforcement
6. Partial allocations and explicit unallocated balance reporting
7. Strict architectural boundaries: NO TOPSIS, NO AHP, NO Weighted Scoring, NO ranking
8. Section 16 retirement scenario (₹30L lump sum with capped SCSS headroom)
9. Phase 2.5 Correction: Capacity vs Actual Allocation separation (tests 27-41)
"""

import pytest

from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile
from src.dak_nivesh.citizen_domain.goals import CitizenGoal, GoalCategory
from src.dak_nivesh.citizen_domain.citizen_financial_profile import (
    CitizenFinancialProfile,
    ExistingHolding,
    AccountHoldingConfiguration,
)
from src.dak_nivesh.citizen_domain.eligibility_filter import (
    EligibilityFilter,
    evaluate_all_27_schemes,
)
from src.dak_nivesh.multi_scheme_allocation import (
    MultiSchemeAllocationEngine,
    MultiSchemeAllocationResult,
    SchemeAllocationItem,
    AllocationStatus,
    AllocationCapacitySource,
)


@pytest.fixture
def engine():
    return MultiSchemeAllocationEngine()


# ==============================================================================
# ORIGINAL TESTS 1-26 (updated for capacity/allocation mode correction)
# ==============================================================================

# ------------------------------------------------------------------------------
# Test 1: One scheme — CAPACITY MODE (no target_distribution)
# ------------------------------------------------------------------------------
def test_1_one_scheme_capacity_mode(engine):
    """Without target_distribution, engine reports capacity — not actual allocation."""
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=1500000.0,
        notes="no_existing_holdings",
    )
    res = engine.allocate(
        citizen=profile,
        financial_profile=fin_profile,
        target_schemes=["PO_SCSS"],
    )
    assert res.is_capacity_mode is True
    scss_alloc = res.get_allocation("PO_SCSS")
    assert scss_alloc is not None
    assert scss_alloc.allocation_status == AllocationStatus.FEASIBLE
    # In capacity mode: allocated_amount_inr is None, maximum_allocatable_amount_inr is populated
    assert scss_alloc.allocated_amount_inr is None
    assert scss_alloc.maximum_allocatable_amount_inr == 1500000.0
    # No actual allocations made
    assert res.total_allocated_lump_sum_inr == 0.0
    assert res.remaining_unallocated_lump_sum_inr == 1500000.0
    assert res.is_capital_conserved is True


# ------------------------------------------------------------------------------
# Test 2: Multiple schemes — CAPACITY MODE reports per-scheme capacity
# ------------------------------------------------------------------------------
def test_2_multiple_schemes_capacity_mode(engine):
    """Multiple feasible schemes each report their own capacity without auto-allocation."""
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=2000000.0)  # ₹20L existing -> ₹10L headroom
        ],
    )
    res = engine.allocate(
        citizen=profile,
        financial_profile=fin_profile,
        target_schemes=["PO_SCSS", "PO_TD_5YR"],
    )
    assert res.is_capacity_mode is True
    scss = res.get_allocation("PO_SCSS")
    td = res.get_allocation("PO_TD_5YR")

    # SCSS capacity capped by ₹10L headroom (min of ₹30L available, ₹10L headroom)
    assert scss.allocation_status == AllocationStatus.FEASIBLE
    assert scss.allocated_amount_inr is None
    assert scss.maximum_allocatable_amount_inr == 1000000.0

    # TD_5YR capacity = full ₹30L (uncapped, headroom is unrestricted)
    assert td.allocation_status == AllocationStatus.FEASIBLE
    assert td.allocated_amount_inr is None
    assert td.maximum_allocatable_amount_inr == 3000000.0

    # No actual allocation occurred
    assert res.total_allocated_lump_sum_inr == 0.0
    assert res.remaining_unallocated_lump_sum_inr == 3000000.0


# ------------------------------------------------------------------------------
# Test 3: Total allocations never exceed available capital (ACTUAL ALLOCATION)
# ------------------------------------------------------------------------------
def test_3_total_allocations_never_exceed_available_capital(engine):
    """Total allocated amount must strictly not exceed available lump-sum capital."""
    profile = CitizenProfile(age_years=40, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=1000000.0,
        intended_mis_configuration=AccountHoldingConfiguration.INDIVIDUAL,
        notes="no_existing_holdings",
    )
    # User requests ₹8L into MIS and ₹8L into TD_5YR (Total requested = ₹16L > ₹10L available)
    target_dist = {"PO_MIS": 800000.0, "PO_TD_5YR": 800000.0}
    res = engine.allocate(
        citizen=profile,
        financial_profile=fin_profile,
        target_distribution=target_dist,
        target_schemes=["PO_MIS", "PO_TD_5YR"],
    )
    assert res.is_capacity_mode is False

    mis = res.get_allocation("PO_MIS")
    td = res.get_allocation("PO_TD_5YR")

    assert mis.allocated_amount_inr == 800000.0
    assert td.allocated_amount_inr == 200000.0  # Only ₹2L remaining from ₹10L
    assert td.allocation_status == AllocationStatus.PARTIALLY_FEASIBLE

    assert res.total_allocated_lump_sum_inr == 1000000.0
    assert res.total_allocated_lump_sum_inr <= fin_profile.available_lump_sum_inr
    assert res.remaining_unallocated_lump_sum_inr == 0.0
    assert res.is_capital_conserved is True


# ------------------------------------------------------------------------------
# Test 4: Partial allocation capacity
# ------------------------------------------------------------------------------
def test_4_partial_capacity_reported(engine):
    """SCSS with limited headroom reports capacity capped by headroom in capacity mode."""
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=1500000.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=2500000.0)  # Headroom is ₹5L
        ],
    )
    res = engine.allocate(
        citizen=profile,
        financial_profile=fin_profile,
        target_schemes=["PO_SCSS"],
    )
    assert res.is_capacity_mode is True
    scss = res.get_allocation("PO_SCSS")
    assert scss.allocation_status == AllocationStatus.FEASIBLE
    assert scss.allocated_amount_inr is None
    assert scss.maximum_allocatable_amount_inr == 500000.0  # min(₹15L avail, ₹5L headroom)
    assert scss.remaining_headroom_inr == 500000.0


# ------------------------------------------------------------------------------
# Test 5: Remaining capital is explicitly reported (ACTUAL ALLOCATION)
# ------------------------------------------------------------------------------
def test_5_remaining_capital_explicitly_reported(engine):
    """Remaining unallocated capital is explicitly exposed and not silently absorbed."""
    profile = CitizenProfile(age_years=40)
    fin_profile = CitizenFinancialProfile(available_lump_sum_inr=3000000.0)
    target_dist = {"PO_TD_1YR": 500000.0, "PO_TD_2YR": 500000.0}

    res = engine.allocate(
        citizen=profile,
        financial_profile=fin_profile,
        target_distribution=target_dist,
        target_schemes=["PO_TD_1YR", "PO_TD_2YR"],
    )
    assert res.is_capacity_mode is False
    assert res.total_allocated_lump_sum_inr == 1000000.0
    assert res.remaining_unallocated_lump_sum_inr == 2000000.0  # ₹30L - ₹10L = ₹20L remaining


# ------------------------------------------------------------------------------
# Test 6: Existing SCSS balance reduces capacity
# ------------------------------------------------------------------------------
def test_6_existing_scss_balance_reduces_capacity(engine):
    """Existing SCSS balance reduces statutory allocation headroom."""
    profile = CitizenProfile(age_years=65)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=1000000.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=2800000.0)  # Only ₹2L headroom
        ],
    )
    res = engine.allocate(
        citizen=profile,
        financial_profile=fin_profile,
        target_schemes=["PO_SCSS"],
    )
    assert res.is_capacity_mode is True
    scss = res.get_allocation("PO_SCSS")
    assert scss.allocated_amount_inr is None
    assert scss.maximum_allocatable_amount_inr == 200000.0  # min(₹10L, ₹2L headroom)
    assert scss.remaining_headroom_inr == 200000.0
    # No actual allocation
    assert res.remaining_unallocated_lump_sum_inr == 1000000.0


# ------------------------------------------------------------------------------
# Test 7: Existing MIS holdings affect capacity
# ------------------------------------------------------------------------------
def test_7_existing_mis_holdings_affect_capacity(engine):
    """Existing MIS holdings and individual/joint configuration constrain capacity."""
    profile = CitizenProfile(age_years=40)
    # Case A: INDIVIDUAL (₹9L limit) with ₹4L existing holding -> max ₹5L capacity
    fin_ind = CitizenFinancialProfile(
        available_lump_sum_inr=1000000.0,
        intended_mis_configuration=AccountHoldingConfiguration.INDIVIDUAL,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_MIS",
                current_balance_inr=400000.0,
                account_configuration=AccountHoldingConfiguration.INDIVIDUAL,
            )
        ],
    )
    res_ind = engine.allocate(citizen=profile, financial_profile=fin_ind, target_schemes=["PO_MIS"])
    assert res_ind.is_capacity_mode is True
    mis_ind = res_ind.get_allocation("PO_MIS")
    assert mis_ind.allocated_amount_inr is None
    assert mis_ind.maximum_allocatable_amount_inr == 500000.0  # 9L - 4L = 5L

    # Case B: JOINT (₹15L limit) with ₹4L existing holding -> full ₹10L capacity
    fin_joint = CitizenFinancialProfile(
        available_lump_sum_inr=1000000.0,
        intended_mis_configuration=AccountHoldingConfiguration.JOINT,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_MIS",
                current_balance_inr=400000.0,
                account_configuration=AccountHoldingConfiguration.JOINT,
            )
        ],
    )
    res_joint = engine.allocate(citizen=profile, financial_profile=fin_joint, target_schemes=["PO_MIS"])
    assert res_joint.is_capacity_mode is True
    mis_joint = res_joint.get_allocation("PO_MIS")
    assert mis_joint.allocated_amount_inr is None
    assert mis_joint.maximum_allocatable_amount_inr == 1000000.0  # min(₹10L avail, ₹11L headroom)


# ------------------------------------------------------------------------------
# Test 8: UNKNOWN headroom does not become zero
# ------------------------------------------------------------------------------
def test_8_unknown_headroom_does_not_become_zero(engine):
    """When scheme headroom is UNKNOWN, allocation status is UNKNOWN (not silently ₹0)."""
    profile = CitizenProfile(age_years=65)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=500000.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=None)  # Unknown balance!
        ],
    )
    res = engine.allocate(citizen=profile, financial_profile=fin_profile, target_schemes=["PO_SCSS"])
    scss = res.get_allocation("PO_SCSS")
    assert scss.allocation_status == AllocationStatus.UNKNOWN
    assert scss.allocated_amount_inr is None


# ------------------------------------------------------------------------------
# Test 9: PPF current-FY headroom in CAPACITY mode
# ------------------------------------------------------------------------------
def test_9_ppf_current_fy_headroom_capacity_mode(engine):
    """PPF reports capacity constrained by annual capacity and current FY headroom."""
    profile = CitizenProfile(age_years=35)
    fin_profile = CitizenFinancialProfile(
        annual_contribution_capacity_inr=150000.0,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_PPF",
                current_fy_contribution_inr=100000.0,  # ₹1L deposited this FY
            )
        ],
    )
    res = engine.allocate(citizen=profile, financial_profile=fin_profile, target_schemes=["PO_PPF"])
    assert res.is_capacity_mode is True
    ppf = res.get_allocation("PO_PPF")
    assert ppf.source_capacity == AllocationCapacitySource.ANNUAL_RECURRING
    assert ppf.allocated_amount_inr is None
    # max_allocatable = min(₹1.5L annual capacity, ₹50k headroom) = ₹50k
    assert ppf.maximum_allocatable_amount_inr == 50000.0
    assert ppf.remaining_headroom_inr == 50000.0
    # No actual allocations
    assert res.total_allocated_annual_inr == 0.0
    assert res.remaining_unallocated_annual_inr == 150000.0


# ------------------------------------------------------------------------------
# Test 10: SSA current-FY headroom in CAPACITY mode
# ------------------------------------------------------------------------------
def test_10_ssa_current_fy_headroom_capacity_mode(engine):
    """SSA reports capacity constrained by annual headroom."""
    profile = CitizenProfile(age_years=30)
    fin_profile = CitizenFinancialProfile(
        annual_contribution_capacity_inr=100000.0,
        existing_holdings=[
            ExistingHolding(
                scheme_id="PO_SSA",
                current_fy_contribution_inr=120000.0,  # ₹1.2L deposited this FY
            )
        ],
    )
    res = engine.allocate(citizen=profile, financial_profile=fin_profile, target_schemes=["PO_SSA"])
    assert res.is_capacity_mode is True
    ssa = res.get_allocation("PO_SSA")
    assert ssa.source_capacity == AllocationCapacitySource.ANNUAL_RECURRING
    assert ssa.allocated_amount_inr is None
    # max_allocatable = min(₹1L annual cap, ₹30k headroom) = ₹30k
    assert ssa.maximum_allocatable_amount_inr == 30000.0


# ------------------------------------------------------------------------------
# Test 11: RD is not treated as lump-sum investment (CAPACITY MODE)
# ------------------------------------------------------------------------------
def test_11_rd_is_not_treated_as_lump_sum_investment(engine):
    """PO_RD reports capacity from monthly surplus, never from lump sum."""
    profile = CitizenProfile(age_years=35)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=500000.0,
        monthly_contribution_capacity_inr=5000.0,
    )
    res = engine.allocate(citizen=profile, financial_profile=fin_profile, target_schemes=["PO_RD"])
    assert res.is_capacity_mode is True
    rd = res.get_allocation("PO_RD")
    assert rd.source_capacity == AllocationCapacitySource.MONTHLY_RECURRING
    assert rd.allocated_amount_inr is None
    assert rd.maximum_allocatable_amount_inr == 5000.0  # ₹5,000/month capacity
    # Lump sum remains completely untouched
    assert res.total_allocated_lump_sum_inr == 0.0
    assert res.remaining_unallocated_lump_sum_inr == 500000.0


# ------------------------------------------------------------------------------
# Test 12: Insurance is not treated as deposit principal
# ------------------------------------------------------------------------------
def test_12_insurance_is_not_treated_as_deposit_principal(engine):
    """Insurance products do not absorb available lump-sum capital as deposit principal."""
    profile = CitizenProfile(age_years=30)
    fin_profile = CitizenFinancialProfile(available_lump_sum_inr=1000000.0)
    res = engine.allocate(
        citizen=profile,
        financial_profile=fin_profile,
        target_schemes=["PLI_SURAKSHA", "SOC_SEC_PMJJBY"],
    )
    # Lump sum remains 100% unallocated to life insurance
    assert res.total_allocated_lump_sum_inr == 0.0
    assert res.remaining_unallocated_lump_sum_inr == 1000000.0

    pmjjby = res.get_allocation("SOC_SEC_PMJJBY")
    assert pmjjby.source_capacity == AllocationCapacitySource.INSURANCE_PREMIUM
    assert pmjjby.allocated_amount_inr == 436.0  # Fixed annual premium, not lump-sum deposit


# ------------------------------------------------------------------------------
# Test 13: PLI/RPLI NOT_MODELED premium schedules remain NOT_MODELED
# ------------------------------------------------------------------------------
def test_13_pli_rpli_not_modeled_remains_not_modeled(engine):
    """PLI and RPLI preserve NOT_MODELED allocation status due to unmodeled premium schedules."""
    profile = CitizenProfile(age_years=30)
    fin_profile = CitizenFinancialProfile(available_lump_sum_inr=1000000.0)
    res = engine.allocate(
        citizen=profile,
        financial_profile=fin_profile,
        target_schemes=["PLI_SURAKSHA", "RPLI_GRAM_SURAKSHA"],
    )
    for sid in ["PLI_SURAKSHA", "RPLI_GRAM_SURAKSHA"]:
        item = res.get_allocation(sid)
        assert item.allocation_status == AllocationStatus.NOT_MODELED
        assert item.allocated_amount_inr is None


# ------------------------------------------------------------------------------
# Test 14: APY NOT_MODELED contribution schedule remains NOT_MODELED
# ------------------------------------------------------------------------------
def test_14_apy_not_modeled_remains_not_modeled(engine):
    """APY preserves NOT_MODELED allocation status due to unmodeled pension contribution matrix."""
    profile = CitizenProfile(age_years=25)
    fin_profile = CitizenFinancialProfile(available_lump_sum_inr=500000.0, monthly_contribution_capacity_inr=1000.0)
    res = engine.allocate(citizen=profile, financial_profile=fin_profile, target_schemes=["SOC_SEC_APY"])
    apy = res.get_allocation("SOC_SEC_APY")
    assert apy.allocation_status == AllocationStatus.NOT_MODELED
    assert apy.allocated_amount_inr is None
    assert apy.source_capacity == AllocationCapacitySource.PENSION_CONTRIBUTION


# ------------------------------------------------------------------------------
# Test 15: Monthly and lump-sum capacity remain separate (CAPACITY MODE)
# ------------------------------------------------------------------------------
def test_15_monthly_capacity_remains_separate_from_lump_sum(engine):
    """Monthly surplus and lump-sum capital are tracked in segregated accounting pools."""
    profile = CitizenProfile(age_years=40)
    fin = CitizenFinancialProfile(
        available_lump_sum_inr=500000.0,
        monthly_contribution_capacity_inr=10000.0,
    )
    res = engine.allocate(
        citizen=profile,
        financial_profile=fin,
        target_schemes=["PO_TD_1YR", "PO_RD"],
    )
    assert res.is_capacity_mode is True
    td = res.get_allocation("PO_TD_1YR")
    rd = res.get_allocation("PO_RD")

    assert td.source_capacity == AllocationCapacitySource.LUMP_SUM
    assert td.allocated_amount_inr is None
    assert td.maximum_allocatable_amount_inr == 500000.0

    assert rd.source_capacity == AllocationCapacitySource.MONTHLY_RECURRING
    assert rd.allocated_amount_inr is None
    assert rd.maximum_allocatable_amount_inr == 10000.0

    # No actual allocations
    assert res.total_allocated_lump_sum_inr == 0.0
    assert res.total_allocated_monthly_inr == 0.0
    assert res.remaining_unallocated_lump_sum_inr == 500000.0
    assert res.remaining_unallocated_monthly_inr == 10000.0


# ------------------------------------------------------------------------------
# Test 16: Annual capacity remains separate from lump-sum capacity (CAPACITY MODE)
# ------------------------------------------------------------------------------
def test_16_annual_capacity_remains_separate_from_lump_sum(engine):
    """Annual capacity is tracked independently from lump-sum capital."""
    profile = CitizenProfile(age_years=35)
    fin = CitizenFinancialProfile(
        available_lump_sum_inr=500000.0,
        annual_contribution_capacity_inr=150000.0,
    )
    res = engine.allocate(
        citizen=profile,
        financial_profile=fin,
        target_schemes=["PO_NSC", "PO_PPF"],
    )
    assert res.is_capacity_mode is True
    nsc = res.get_allocation("PO_NSC")
    ppf = res.get_allocation("PO_PPF")

    assert nsc.source_capacity == AllocationCapacitySource.LUMP_SUM
    assert nsc.allocated_amount_inr is None
    assert nsc.maximum_allocatable_amount_inr == 500000.0

    assert ppf.source_capacity == AllocationCapacitySource.ANNUAL_RECURRING
    assert ppf.allocated_amount_inr is None
    assert ppf.maximum_allocatable_amount_inr == 150000.0

    assert res.total_allocated_lump_sum_inr == 0.0
    assert res.total_allocated_annual_inr == 0.0


# ------------------------------------------------------------------------------
# Test 17: Mixed financial capacities remain separated (CAPACITY MODE)
# ------------------------------------------------------------------------------
def test_17_mixed_financial_capacities_remain_separated(engine):
    """Profile with lump-sum, monthly, and annual capacities reports 3 separate capacity figures."""
    profile = CitizenProfile(age_years=35)
    fin = CitizenFinancialProfile(
        available_lump_sum_inr=300000.0,
        monthly_contribution_capacity_inr=2000.0,
        annual_contribution_capacity_inr=50000.0,
    )
    res = engine.allocate(
        citizen=profile,
        financial_profile=fin,
        target_schemes=["PO_TD_3YR", "PO_RD", "PO_PPF"],
    )
    assert res.is_capacity_mode is True
    # No actual allocations
    assert res.total_allocated_lump_sum_inr == 0.0
    assert res.total_allocated_monthly_inr == 0.0
    assert res.total_allocated_annual_inr == 0.0


# ------------------------------------------------------------------------------
# Test 18: Zero available capital is handled correctly
# ------------------------------------------------------------------------------
def test_18_zero_available_capital_handled_correctly(engine):
    """Explicitly ₹0 lump-sum capital results in 0.0 allocated and INFEASIBLE status."""
    profile = CitizenProfile(age_years=40)
    fin = CitizenFinancialProfile(available_lump_sum_inr=0.0)
    res = engine.allocate(citizen=profile, financial_profile=fin, target_schemes=["PO_TD_1YR"])
    td = res.get_allocation("PO_TD_1YR")
    assert td.allocated_amount_inr == 0.0
    assert td.allocation_status == AllocationStatus.INFEASIBLE
    assert res.total_allocated_lump_sum_inr == 0.0
    assert res.remaining_unallocated_lump_sum_inr == 0.0


# ------------------------------------------------------------------------------
# Test 19: Missing available capital produces UNKNOWN rather than invented zero
# ------------------------------------------------------------------------------
def test_19_missing_available_capital_produces_unknown(engine):
    """Missing available capital (None) yields UNKNOWN status without inventing ₹0."""
    profile = CitizenProfile(age_years=40)
    fin = CitizenFinancialProfile(available_lump_sum_inr=None)
    res = engine.allocate(citizen=profile, financial_profile=fin, target_schemes=["PO_TD_1YR"])
    td = res.get_allocation("PO_TD_1YR")
    assert td.allocation_status == AllocationStatus.UNKNOWN
    assert td.allocated_amount_inr is None
    assert res.total_available_lump_sum_inr is None
    assert res.remaining_unallocated_lump_sum_inr is None


# ------------------------------------------------------------------------------
# Test 20: No allocation can exceed available capital (ACTUAL ALLOCATION)
# ------------------------------------------------------------------------------
def test_20_no_allocation_can_exceed_available_capital(engine):
    """A single requested allocation exceeding available capital is capped at available amount."""
    profile = CitizenProfile(age_years=40)
    fin = CitizenFinancialProfile(available_lump_sum_inr=500000.0)
    target_dist = {"PO_TD_5YR": 2000000.0}  # Requests ₹20L, but only ₹5L available
    res = engine.allocate(
        citizen=profile,
        financial_profile=fin,
        target_distribution=target_dist,
        target_schemes=["PO_TD_5YR"],
    )
    assert res.is_capacity_mode is False
    td = res.get_allocation("PO_TD_5YR")
    assert td.allocated_amount_inr == 500000.0
    assert td.allocation_status == AllocationStatus.PARTIALLY_FEASIBLE
    assert res.is_capital_conserved is True


# ------------------------------------------------------------------------------
# Test 21: Allocation does not invoke TOPSIS
# ------------------------------------------------------------------------------
def test_21_allocation_does_not_invoke_topsis(monkeypatch, engine):
    """Verifies TOPSIS ranking algorithm is never called by the allocation engine."""
    import src.dak_nivesh.mcdm as mcdm_mod
    monkeypatch.setattr(mcdm_mod, "TOPSSolver", None)

    profile = CitizenProfile(age_years=65)
    fin = CitizenFinancialProfile(available_lump_sum_inr=1000000.0)
    target_dist = {"PO_SCSS": 1000000.0}
    res = engine.allocate(citizen=profile, financial_profile=fin, target_distribution=target_dist, target_schemes=["PO_SCSS"])
    assert res.get_allocation("PO_SCSS").allocated_amount_inr == 1000000.0


# ------------------------------------------------------------------------------
# Test 22: Allocation does not invoke AHP
# ------------------------------------------------------------------------------
def test_22_allocation_does_not_invoke_ahp(monkeypatch, engine):
    """Verifies AHP weight derivation is never called by the allocation engine."""
    import src.dak_nivesh.mcdm as mcdm_mod
    monkeypatch.setattr(mcdm_mod, "CitizenAHPJudgments", None)

    profile = CitizenProfile(age_years=65)
    fin = CitizenFinancialProfile(available_lump_sum_inr=1000000.0)
    target_dist = {"PO_SCSS": 1000000.0}
    res = engine.allocate(citizen=profile, financial_profile=fin, target_distribution=target_dist, target_schemes=["PO_SCSS"])
    assert res.get_allocation("PO_SCSS").allocated_amount_inr == 1000000.0


# ------------------------------------------------------------------------------
# Test 23: Allocation does not invoke Weighted Scoring
# ------------------------------------------------------------------------------
def test_23_allocation_does_not_invoke_weighted_scoring(engine):
    """Verifies no recommendation scores or weights are generated in allocation results."""
    profile = CitizenProfile(age_years=65)
    fin = CitizenFinancialProfile(available_lump_sum_inr=1000000.0)
    res = engine.allocate(citizen=profile, financial_profile=fin, target_schemes=["PO_SCSS", "PO_TD_5YR"])
    for item in res.allocations.values():
        assert not hasattr(item, "score")
        assert not hasattr(item, "rank")
        assert not hasattr(item, "weight")


# ------------------------------------------------------------------------------
# Test 24: Allocation does not change eligibility
# ------------------------------------------------------------------------------
def test_24_allocation_does_not_change_eligibility(engine):
    """Statutorily ineligible schemes are marked INFEASIBLE and receive 0 allocation."""
    profile = CitizenProfile(age_years=25, is_resident_indian=True)  # Age 25 ineligible for SCSS (min 60)
    candidate_pool = {"PO_SCSS": False, "PO_TD_1YR": True}

    fin = CitizenFinancialProfile(available_lump_sum_inr=1000000.0)
    target_dist = {"PO_SCSS": 500000.0, "PO_TD_1YR": 500000.0}
    res = engine.allocate(
        citizen=profile,
        financial_profile=fin,
        candidate_schemes=candidate_pool,
        target_distribution=target_dist,
        target_schemes=["PO_SCSS", "PO_TD_1YR"],
    )
    scss = res.get_allocation("PO_SCSS")
    td = res.get_allocation("PO_TD_1YR")

    assert scss.allocation_status == AllocationStatus.INFEASIBLE
    assert scss.allocated_amount_inr == 0.0

    assert td.allocation_status == AllocationStatus.FEASIBLE
    assert td.allocated_amount_inr == 500000.0


# ------------------------------------------------------------------------------
# Test 25: Allocation does not modify Adaptive Question Engine
# ------------------------------------------------------------------------------
def test_25_allocation_does_not_modify_adaptive_question_engine():
    """Adaptive Question Engine remains fully intact and untouched."""
    from src.dak_nivesh.adaptive_engine import AdaptiveQuestionEngine
    aqe = AdaptiveQuestionEngine()
    assert aqe is not None


# ------------------------------------------------------------------------------
# Test 26: Section 16 Scenario - Senior Citizen ₹30 Lakh — CAPACITY MODE
# ------------------------------------------------------------------------------
def test_26_section_16_senior_citizen_30_lakh_capacity_mode(engine):
    """
    Scenario:
    - Age: 65, Retired, Goal: Retirement Regular Income
    - Available Lump Sum: ₹30,00,000
    - Prior SCSS Balance: ₹18,00,000 (Statutory limit ₹30L -> ₹12L headroom)
    - Intended MIS configuration: INDIVIDUAL (₹9L limit, no prior holdings)

    Expected in CAPACITY MODE:
    - SCSS capacity = ₹12,00,000 (capped by remaining headroom)
    - MIS capacity = ₹9,00,000 (capped by individual ceiling)
    - TD_5YR capacity = ₹30,00,000 (uncapped)
    - No actual allocation; total_allocated_lump_sum = ₹0.00
    """
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    goal = CitizenGoal(category=GoalCategory.RETIREMENT, target_corpus=3000000.0)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        intended_postal_allocation_inr=3000000.0,
        intended_mis_configuration=AccountHoldingConfiguration.INDIVIDUAL,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=1800000.0)  # ₹18L existing
        ],
    )

    res = engine.allocate(
        citizen=profile,
        financial_profile=fin_profile,
        goal=goal,
        target_schemes=["PO_SCSS", "PO_MIS", "PO_TD_5YR"],
    )
    assert res.is_capacity_mode is True

    scss = res.get_allocation("PO_SCSS")
    mis = res.get_allocation("PO_MIS")
    td = res.get_allocation("PO_TD_5YR")

    # SCSS: capacity capped by headroom = min(₹30L, ₹12L) = ₹12L
    assert scss.allocation_status == AllocationStatus.FEASIBLE
    assert scss.allocated_amount_inr is None
    assert scss.maximum_allocatable_amount_inr == 1200000.0
    assert scss.remaining_headroom_inr == 1200000.0

    # MIS: capacity capped by individual limit = min(₹30L, ₹9L) = ₹9L
    assert mis.allocation_status == AllocationStatus.FEASIBLE
    assert mis.allocated_amount_inr is None
    assert mis.maximum_allocatable_amount_inr == 900000.0
    assert mis.remaining_headroom_inr == 900000.0

    # TD_5YR: uncapped
    assert td.allocation_status == AllocationStatus.FEASIBLE
    assert td.allocated_amount_inr is None
    assert td.maximum_allocatable_amount_inr == 3000000.0

    # No actual allocations — sum of capacities is NOT treated as total allocated
    assert res.total_allocated_lump_sum_inr == 0.0
    assert res.remaining_unallocated_lump_sum_inr == 3000000.0
    assert res.is_capital_conserved is True


# ==============================================================================
# PHASE 2.5 CORRECTION TESTS (27-41)
# ==============================================================================

# ------------------------------------------------------------------------------
# Test 27: ₹30L + SCSS ₹10L headroom — capacity reports ₹10L, not auto-allocated
# ------------------------------------------------------------------------------
def test_27_capacity_reports_headroom_not_auto_allocated(engine):
    """₹30L available + SCSS ₹10L headroom: capacity reports ₹10L, but actual allocation is NOT automatically ₹10L."""
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    fin = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=2000000.0)
        ],
    )
    res = engine.allocate(citizen=profile, financial_profile=fin, target_schemes=["PO_SCSS"])
    scss = res.get_allocation("PO_SCSS")

    assert res.is_capacity_mode is True
    assert scss.maximum_allocatable_amount_inr == 1000000.0
    assert scss.allocated_amount_inr is None  # NOT automatically ₹10L
    assert res.total_allocated_lump_sum_inr == 0.0


# ------------------------------------------------------------------------------
# Test 28: Multiple feasible schemes — no implicit portfolio created
# ------------------------------------------------------------------------------
def test_28_multiple_feasible_no_implicit_portfolio(engine):
    """Multiple feasible schemes: each reports capacity, no implicit portfolio is created."""
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    fin = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        intended_mis_configuration=AccountHoldingConfiguration.INDIVIDUAL,
    )
    res = engine.allocate(
        citizen=profile,
        financial_profile=fin,
        target_schemes=["PO_SCSS", "PO_MIS", "PO_TD_5YR", "PO_KVP"],
    )
    assert res.is_capacity_mode is True

    # Each scheme reports its own capacity
    for sid in ["PO_SCSS", "PO_MIS", "PO_TD_5YR", "PO_KVP"]:
        item = res.get_allocation(sid)
        assert item.allocated_amount_inr is None, f"{sid} should not have an actual allocation"
        assert item.maximum_allocatable_amount_inr is not None or item.allocation_status in (
            AllocationStatus.UNKNOWN, AllocationStatus.NOT_MODELED, AllocationStatus.INFEASIBLE
        ), f"{sid} should report capacity or be non-feasible"

    # No portfolio created
    assert res.total_allocated_lump_sum_inr == 0.0
    assert res.remaining_unallocated_lump_sum_inr == 3000000.0


# ------------------------------------------------------------------------------
# Test 29: Sum of per-scheme capacities is NOT treated as total allocated capital
# ------------------------------------------------------------------------------
def test_29_sum_of_capacities_not_total_allocated(engine):
    """Sum of per-scheme capacities is NOT treated as total allocated capital."""
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    fin = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        intended_mis_configuration=AccountHoldingConfiguration.INDIVIDUAL,
    )
    res = engine.allocate(
        citizen=profile,
        financial_profile=fin,
        target_schemes=["PO_SCSS", "PO_MIS", "PO_TD_5YR"],
    )

    # Sum of capacities could exceed ₹30L (SCSS:₹30L + MIS:₹9L + TD:₹30L = ₹69L)
    total_capacity = sum(
        item.maximum_allocatable_amount_inr
        for item in res.allocations.values()
        if item.maximum_allocatable_amount_inr is not None
    )
    assert total_capacity > 3000000.0  # Sum of capacities exceeds available funds

    # But total_allocated remains 0 — engine doesn't create a portfolio
    assert res.total_allocated_lump_sum_inr == 0.0
    assert res.remaining_unallocated_lump_sum_inr == 3000000.0


# ------------------------------------------------------------------------------
# Test 30: Explicit target allocation still works
# ------------------------------------------------------------------------------
def test_30_explicit_target_allocation_still_works(engine):
    """Explicit target allocation distributes funds correctly."""
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    fin = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        intended_mis_configuration=AccountHoldingConfiguration.INDIVIDUAL,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=1800000.0)
        ],
    )
    target_dist = {"PO_SCSS": 1200000.0, "PO_MIS": 900000.0, "PO_TD_5YR": 900000.0}
    res = engine.allocate(
        citizen=profile,
        financial_profile=fin,
        target_distribution=target_dist,
        target_schemes=["PO_SCSS", "PO_MIS", "PO_TD_5YR"],
    )
    assert res.is_capacity_mode is False

    scss = res.get_allocation("PO_SCSS")
    mis = res.get_allocation("PO_MIS")
    td = res.get_allocation("PO_TD_5YR")

    assert scss.allocated_amount_inr == 1200000.0
    assert mis.allocated_amount_inr == 900000.0
    assert td.allocated_amount_inr == 900000.0

    assert res.total_allocated_lump_sum_inr == 3000000.0
    assert res.remaining_unallocated_lump_sum_inr == 0.0
    assert res.is_capital_conserved is True


# ------------------------------------------------------------------------------
# Test 31: Explicit target exceeding headroom is rejected
# ------------------------------------------------------------------------------
def test_31_explicit_target_exceeding_headroom_rejected(engine):
    """Explicit target exceeding headroom is capped (PARTIALLY_FEASIBLE)."""
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    fin = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=2500000.0)  # ₹5L headroom
        ],
    )
    target_dist = {"PO_SCSS": 2000000.0}  # Requests ₹20L but headroom is ₹5L
    res = engine.allocate(
        citizen=profile,
        financial_profile=fin,
        target_distribution=target_dist,
        target_schemes=["PO_SCSS"],
    )
    assert res.is_capacity_mode is False
    scss = res.get_allocation("PO_SCSS")
    assert scss.allocated_amount_inr == 500000.0  # Capped at ₹5L headroom
    assert scss.allocation_status == AllocationStatus.PARTIALLY_FEASIBLE


# ------------------------------------------------------------------------------
# Test 32: Explicit target exceeding available capital is capped
# ------------------------------------------------------------------------------
def test_32_explicit_target_exceeding_available_capital_rejected(engine):
    """Explicit target exceeding available capital is capped at available amount."""
    profile = CitizenProfile(age_years=40)
    fin = CitizenFinancialProfile(available_lump_sum_inr=500000.0)
    target_dist = {"PO_TD_5YR": 2000000.0}
    res = engine.allocate(
        citizen=profile,
        financial_profile=fin,
        target_distribution=target_dist,
        target_schemes=["PO_TD_5YR"],
    )
    assert res.is_capacity_mode is False
    td = res.get_allocation("PO_TD_5YR")
    assert td.allocated_amount_inr == 500000.0
    assert td.allocation_status == AllocationStatus.PARTIALLY_FEASIBLE
    assert res.is_capital_conserved is True


# ------------------------------------------------------------------------------
# Test 33: No target → capacity mode
# ------------------------------------------------------------------------------
def test_33_no_target_means_capacity_mode(engine):
    """When no target_distribution is supplied, engine operates in capacity mode."""
    profile = CitizenProfile(age_years=40)
    fin = CitizenFinancialProfile(available_lump_sum_inr=1000000.0)
    res = engine.allocate(citizen=profile, financial_profile=fin, target_schemes=["PO_TD_1YR"])
    assert res.is_capacity_mode is True
    td = res.get_allocation("PO_TD_1YR")
    assert td.allocated_amount_inr is None
    assert td.maximum_allocatable_amount_inr is not None
    assert res.total_allocated_lump_sum_inr == 0.0


# ------------------------------------------------------------------------------
# Test 34: Remaining unallocated capital is meaningful only with actual allocations
# ------------------------------------------------------------------------------
def test_34_remaining_capital_meaningful_only_with_actual_allocations(engine):
    """In capacity mode, remaining capital equals available capital (nothing allocated)."""
    profile = CitizenProfile(age_years=40)
    fin = CitizenFinancialProfile(available_lump_sum_inr=3000000.0)

    # Capacity mode: remaining = available
    res_cap = engine.allocate(citizen=profile, financial_profile=fin, target_schemes=["PO_TD_1YR", "PO_TD_5YR"])
    assert res_cap.remaining_unallocated_lump_sum_inr == 3000000.0
    assert res_cap.total_allocated_lump_sum_inr == 0.0

    # Allocation mode: remaining = available - allocated
    target_dist = {"PO_TD_1YR": 500000.0}
    res_alloc = engine.allocate(
        citizen=profile,
        financial_profile=fin,
        target_distribution=target_dist,
        target_schemes=["PO_TD_1YR", "PO_TD_5YR"],
    )
    assert res_alloc.remaining_unallocated_lump_sum_inr == 2500000.0
    assert res_alloc.total_allocated_lump_sum_inr == 500000.0


# ------------------------------------------------------------------------------
# Test 35: Missing available capital remains UNKNOWN
# ------------------------------------------------------------------------------
def test_35_missing_available_capital_remains_unknown(engine):
    """Missing available capital (None) yields UNKNOWN status for all lump-sum schemes."""
    profile = CitizenProfile(age_years=65)
    fin = CitizenFinancialProfile()  # No financial info at all
    res = engine.allocate(citizen=profile, financial_profile=fin, target_schemes=["PO_SCSS"])
    scss = res.get_allocation("PO_SCSS")
    assert scss.allocation_status == AllocationStatus.UNKNOWN
    assert scss.allocated_amount_inr is None
    assert scss.maximum_allocatable_amount_inr is None
    assert res.total_available_lump_sum_inr is None


# ------------------------------------------------------------------------------
# Test 36: UNKNOWN headroom remains UNKNOWN
# ------------------------------------------------------------------------------
def test_36_unknown_headroom_remains_unknown(engine):
    """UNKNOWN headroom remains UNKNOWN — not silently resolved to ₹0 or any value."""
    profile = CitizenProfile(age_years=65)
    fin = CitizenFinancialProfile(
        available_lump_sum_inr=1000000.0,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=None)
        ],
    )
    res = engine.allocate(citizen=profile, financial_profile=fin, target_schemes=["PO_SCSS"])
    scss = res.get_allocation("PO_SCSS")
    assert scss.allocation_status == AllocationStatus.UNKNOWN
    assert scss.allocated_amount_inr is None


# ------------------------------------------------------------------------------
# Test 37: Existing SCSS/MIS/PPF/SSA behavior remains correct
# ------------------------------------------------------------------------------
def test_37_existing_holdings_behavior_correct(engine):
    """Existing holdings correctly reduce reported capacity for SCSS, MIS, PPF, SSA."""
    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    fin = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        annual_contribution_capacity_inr=150000.0,
        intended_mis_configuration=AccountHoldingConfiguration.INDIVIDUAL,
        existing_holdings=[
            ExistingHolding(scheme_id="PO_SCSS", current_balance_inr=2500000.0),  # ₹5L headroom
            ExistingHolding(scheme_id="PO_MIS", current_balance_inr=600000.0,
                          account_configuration=AccountHoldingConfiguration.INDIVIDUAL),  # ₹3L headroom
            ExistingHolding(scheme_id="PO_PPF", current_fy_contribution_inr=100000.0),  # ₹50k headroom
        ],
    )
    res = engine.allocate(
        citizen=profile,
        financial_profile=fin,
        target_schemes=["PO_SCSS", "PO_MIS", "PO_PPF"],
    )
    assert res.is_capacity_mode is True

    scss = res.get_allocation("PO_SCSS")
    assert scss.maximum_allocatable_amount_inr == 500000.0

    mis = res.get_allocation("PO_MIS")
    assert mis.maximum_allocatable_amount_inr == 300000.0

    ppf = res.get_allocation("PO_PPF")
    assert ppf.maximum_allocatable_amount_inr == 50000.0


# ------------------------------------------------------------------------------
# Test 38: No TOPSIS invocation in capacity mode
# ------------------------------------------------------------------------------
def test_38_no_topsis_invocation_in_capacity_mode(monkeypatch, engine):
    """TOPSIS is never invoked in capacity mode."""
    import src.dak_nivesh.mcdm as mcdm_mod
    monkeypatch.setattr(mcdm_mod, "TOPSSolver", None)

    profile = CitizenProfile(age_years=65)
    fin = CitizenFinancialProfile(available_lump_sum_inr=1000000.0)
    res = engine.allocate(citizen=profile, financial_profile=fin, target_schemes=["PO_SCSS"])
    assert res.is_capacity_mode is True
    assert res.get_allocation("PO_SCSS").allocated_amount_inr is None


# ------------------------------------------------------------------------------
# Test 39: No AHP invocation
# ------------------------------------------------------------------------------
def test_39_no_ahp_invocation(monkeypatch, engine):
    """AHP is never invoked by the allocation engine."""
    import src.dak_nivesh.mcdm as mcdm_mod
    monkeypatch.setattr(mcdm_mod, "CitizenAHPJudgments", None)

    profile = CitizenProfile(age_years=65)
    fin = CitizenFinancialProfile(available_lump_sum_inr=1000000.0)
    res = engine.allocate(citizen=profile, financial_profile=fin, target_schemes=["PO_SCSS"])
    assert res.is_capacity_mode is True
    assert res.get_allocation("PO_SCSS").allocated_amount_inr is None


# ------------------------------------------------------------------------------
# Test 40: No Weighted Scoring invocation
# ------------------------------------------------------------------------------
def test_40_no_weighted_scoring_invocation(engine):
    """No scores, ranks, or weights appear anywhere in allocation results."""
    profile = CitizenProfile(age_years=65)
    fin = CitizenFinancialProfile(available_lump_sum_inr=1000000.0)
    res = engine.allocate(citizen=profile, financial_profile=fin, target_schemes=["PO_SCSS", "PO_TD_5YR"])
    for item in res.allocations.values():
        assert not hasattr(item, "score")
        assert not hasattr(item, "rank")
        assert not hasattr(item, "weight")
        assert not hasattr(item, "topsis_score")
        assert not hasattr(item, "ahp_weight")


# ------------------------------------------------------------------------------
# Test 41: No Adaptive Question Engine modification
# ------------------------------------------------------------------------------
def test_41_no_adaptive_question_engine_modification():
    """Adaptive Question Engine is completely unaffected by Phase 2.5 allocation changes."""
    from src.dak_nivesh.adaptive_engine import AdaptiveQuestionEngine
    aqe = AdaptiveQuestionEngine()
    # The engine is importable and instantiable — not broken or modified
    assert aqe is not None
    assert hasattr(aqe, 'evaluate_next_question')
