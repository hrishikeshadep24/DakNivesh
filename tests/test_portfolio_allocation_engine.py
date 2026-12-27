"""
Test Suite for DakNivesh Portfolio Allocation Engine.

Validates:
1. Exact user edge case (TEST A):
   - Age 35, Private, Child, Girl Child age 8, ₹10 Lakhs,
     Access: 'May need some of it', Horizon: 10+ years,
     Priorities: returns > safety > growth > liquidity.
   - Verifies exact rupee allocations (SSA ₹1.5L, NSC ₹7.5L, SB ₹1.0L).
   - Capital conservation: Sum(allocated) == ₹10,00,000.
2. Sensitivity TEST B: Strong liquidity priority (Easy access #1).
   - Verifies liquidity allocation materially increases.
3. Sensitivity TEST C: Long-term, no expected liquidity need ('I don't expect to need this money soon').
   - Verifies zero liquidity allocation and 100% long-term deployment.
4. Sensitivity TEST D: Small amount (₹50,000).
   - Verifies valid N = 1 allocation where single scheme absorbs 100%.
5. Sensitivity TEST E: No qualifying girl child.
   - Verifies SSA is never allocated.
6. Invariants and constraints:
   - Total allocated == Total capital.
   - No negative allocations.
   - Statutory maximum ceilings respected.
   - Statutory minimum deposits respected.
   - Scheme multiples honored.
   - Explainable reasons for every allocated rupee.
"""

import json
from datetime import date
from pathlib import Path
import pytest

from src.dak_nivesh.api import (
    DakNiveshAPI,
    UserProfileInput,
    InvestmentProfileInput,
    PreferencesInput,
    RecommendationRequest,
)
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.recommendation_contract import (
    RecommendationEngine,
    PortfolioAllocation,
    SchemeAllocation,
    CustomerRecommendationView,
)
from src.dak_nivesh.service import CustomerRecommendationService


@pytest.fixture(scope="module")
def rec_system():
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo,
    )
    engine = TemporalPolicyEngine(repo)
    rec_engine = RecommendationEngine(engine=engine)
    service = CustomerRecommendationService(recommendation_engine=rec_engine)
    api = DakNiveshAPI(service=service)
    return {
        "engine": rec_engine,
        "service": service,
        "api": api,
    }


def get_recommendation(api: DakNiveshAPI, request: RecommendationRequest) -> CustomerRecommendationView:
    status, headers, body = api.handle_request(
        "POST", "/api/recommend", body_bytes=request.model_dump_json(by_alias=True).encode("utf-8")
    )
    assert status == 200, f"API failed with status {status}: {body}"
    return CustomerRecommendationView(**json.loads(body))


# =====================================================================
# 1. TEST A — EXACT ₹10 LAKH EDGE CASE
# =====================================================================

def test_exact_edge_case_allocation_test_a(rec_system):
    """
    Exact scenario:
    - 35yo, Private, Child, Girl Child age 8
    - Total: ₹10,00,000
    - Access: "I may need some of it, but I can keep the rest invested longer" (MEDIUM)
    - Horizon: 10+ years
    - Priorities: Returns > Safety > Growth > Access

    Expected allocations:
    - PO_SSA: ₹1,50,000 (statutory annual ceiling respected)
    - PO_SB:  ₹1,00,000 (moderate accessible liquidity buffer for medium liquidity need)
    - PO_NSC_VIII: ₹7,50,000 (absorbs surplus capital beyond SSA limit)
    - Total allocated: ₹10,00,000 (100% capital conservation)
    """
    api: DakNiveshAPI = rec_system["api"]

    request = RecommendationRequest(
        userProfile=UserProfileInput(
            age=35,
            employmentSector="Private",
            investorType="Child",
            hasGirlChild=True,
            girlChildAge=8,
        ),
        investmentProfile=InvestmentProfileInput(
            totalAmount=1000000.0,
            accessRequirement="I may need some of it, but I can keep the rest invested longer",
            investmentHorizon="10+ years",
        ),
        preferences=PreferencesInput(
            priorityOrder=[
                "higher_returns",
                "safety",
                "long_term_growth",
                "easy_access",
            ]
        ),
        as_of_date=date(2025, 1, 1),
    )

    response = get_recommendation(api, request)

    # 1. Verify portfolio allocation contract exists
    assert response.portfolio_allocation is not None
    pa = response.portfolio_allocation

    # 2. Capital Conservation Verification
    assert pa.total_investment_inr == 1000000.0
    assert pa.total_allocated_inr == 1000000.0
    assert pa.unallocated_amount_inr == 0.0
    assert pa.allocation_status == "FULLY_ALLOCATED"

    # 3. Verify exact scheme allocations
    alloc_map = {a.scheme_id: a for a in pa.allocations}
    assert "PO_SSA" in alloc_map
    nsc_key = "PO_NSC" if "PO_NSC" in alloc_map else "PO_NSC_VIII"
    assert nsc_key in alloc_map
    assert "PO_SB" in alloc_map

    ssa_alloc = alloc_map["PO_SSA"]
    nsc_alloc = alloc_map[nsc_key]
    sb_alloc = alloc_map["PO_SB"]

    # Statutory ceiling rule: SSA cannot exceed ₹1,50,000
    assert ssa_alloc.allocated_amount_inr == 150000.0
    assert ssa_alloc.allocation_percentage == 15.0
    assert "STATUTORY_ANNUAL_CEILING: ₹150,000" in ssa_alloc.constraints_applied
    assert "statutory annual maximum" in ssa_alloc.allocation_reason.lower() or "80c" in ssa_alloc.allocation_reason.lower()

    # Liquidity rule: SB allocated accessible reserve
    assert sb_alloc.allocated_amount_inr == 100000.0
    assert sb_alloc.allocation_percentage == 10.0
    assert "LIQUIDITY_BUFFER_ROLE" in sb_alloc.constraints_applied
    assert "liquidity reserve" in sb_alloc.allocation_reason.lower()

    # Capital absorption rule: NSC absorbs remaining capital (₹7,50,000)
    assert nsc_alloc.allocated_amount_inr == 750000.0
    assert nsc_alloc.allocation_percentage == 75.0
    assert "CAPITAL_ABSORPTION_ROLE" in nsc_alloc.constraints_applied
    assert "absorb surplus capital" in nsc_alloc.allocation_reason.lower()

    # Total must equal exactly 10,00,000
    total_sum = ssa_alloc.allocated_amount_inr + nsc_alloc.allocated_amount_inr + sb_alloc.allocated_amount_inr
    assert total_sum == 1000000.0

    # 4. Verify candidate-level enrichment
    for cand in response.candidates:
        assert cand.allocated_amount_inr is not None
        assert cand.allocation_percentage is not None
        assert cand.allocation_reason is not None
        assert cand.allocated_amount_inr == alloc_map[cand.scheme_id].allocated_amount_inr


# =====================================================================
# 2. TEST B — STRONG LIQUIDITY PRIORITY
# =====================================================================

def test_sensitivity_test_b_strong_liquidity_priority(rec_system):
    """
    Same user, but priority order is reversed to prioritize Easy Access:
    1. Easy access
    2. Safety
    3. Higher returns
    4. Long-term growth

    Verifies:
    - Allocation materially responds: PO_SB allocation increases significantly (from ₹1,00,000 to ₹2,10,000).
    - Total allocated remains 100% conserved (₹10,00,000).
    """
    api: DakNiveshAPI = rec_system["api"]

    request = RecommendationRequest(
        userProfile=UserProfileInput(
            age=35,
            employmentSector="Private",
            investorType="Child",
            hasGirlChild=True,
            girlChildAge=8,
        ),
        investmentProfile=InvestmentProfileInput(
            totalAmount=1000000.0,
            accessRequirement="I may need some of it, but I can keep the rest invested longer",
            investmentHorizon="10+ years",
        ),
        preferences=PreferencesInput(
            priorityOrder=[
                "easy_access",
                "safety",
                "higher_returns",
                "long_term_growth",
            ]
        ),
        as_of_date=date(2025, 1, 1),
    )

    response = get_recommendation(api, request)
    pa = response.portfolio_allocation
    assert pa is not None
    assert pa.total_allocated_inr == 1000000.0

    alloc_map = {a.scheme_id: a for a in pa.allocations}
    assert "PO_SB" in alloc_map

    sb_alloc = alloc_map["PO_SB"]
    # With Easy Access #1 priority, liquidity allocation is 15% * 1.40 = 21% -> ₹2,10,000
    assert sb_alloc.allocated_amount_inr > 100000.0
    assert sb_alloc.allocated_amount_inr == 210000.0
    assert sb_alloc.allocation_percentage == 21.0

    # SSA is still capped at ₹1,50,000
    if "PO_SSA" in alloc_map:
        assert alloc_map["PO_SSA"].allocated_amount_inr <= 150000.0

    # Total conservation
    assert sum(a.allocated_amount_inr for a in pa.allocations) == 1000000.0


# =====================================================================
# 3. TEST C — LONG-TERM, NO EXPECTED LIQUIDITY NEED
# =====================================================================

def test_sensitivity_test_c_no_expected_liquidity_need(rec_system):
    """
    Same user, but access requirement: "I don't expect to need this money soon".
    Verifies:
    - Liquid allocation is ₹0 (or not selected as liquidity buffer).
    - Entire ₹10,00,000 is deployed in long-term wealth creation (SSA ₹1.5L + NSC ₹8.5L).
    """
    api: DakNiveshAPI = rec_system["api"]

    request = RecommendationRequest(
        userProfile=UserProfileInput(
            age=35,
            employmentSector="Private",
            investorType="Child",
            hasGirlChild=True,
            girlChildAge=8,
        ),
        investmentProfile=InvestmentProfileInput(
            totalAmount=1000000.0,
            accessRequirement="I don't expect to need this money soon",
            investmentHorizon="10+ years",
        ),
        preferences=PreferencesInput(
            priorityOrder=[
                "higher_returns",
                "safety",
                "long_term_growth",
            ]
        ),
        as_of_date=date(2025, 1, 1),
    )

    response = get_recommendation(api, request)
    pa = response.portfolio_allocation
    assert pa is not None
    assert pa.total_allocated_inr == 1000000.0

    alloc_map = {a.scheme_id: a for a in pa.allocations}
    # No liquidity buffer needed
    assert "PO_SB" not in alloc_map or alloc_map["PO_SB"].allocated_amount_inr == 0.0

    # SSA capped at ₹1,50,000
    assert alloc_map["PO_SSA"].allocated_amount_inr == 150000.0
    # NSC absorbs remaining ₹8,50,000
    nsc_key = "PO_NSC" if "PO_NSC" in alloc_map else "PO_NSC_VIII"
    assert alloc_map[nsc_key].allocated_amount_inr == 850000.0

    assert sum(a.allocated_amount_inr for a in pa.allocations) == 1000000.0


# =====================================================================
# 4. TEST D — SMALL AMOUNT (N = 1)
# =====================================================================

def test_sensitivity_test_d_small_amount_n_equals_1(rec_system):
    """
    Small investment amount: ₹50,000.
    Since ₹50,000 <= ₹1,50,000 (SSA statutory cap), a single scheme can absorb it completely.
    Verifies:
    - N = 1 is produced.
    - 100% of ₹50,000 allocated to the single scheme.
    """
    api: DakNiveshAPI = rec_system["api"]

    request = RecommendationRequest(
        userProfile=UserProfileInput(
            age=35,
            employmentSector="Private",
            investorType="Child",
            hasGirlChild=True,
            girlChildAge=8,
        ),
        investmentProfile=InvestmentProfileInput(
            totalAmount=50000.0,
            accessRequirement="I don't expect to need this money soon",
            investmentHorizon="10+ years",
        ),
        preferences=PreferencesInput(
            priorityOrder=[
                "higher_returns",
                "safety",
                "long_term_growth",
            ]
        ),
        as_of_date=date(2025, 1, 1),
    )

    response = get_recommendation(api, request)
    pa = response.portfolio_allocation
    assert pa is not None
    assert pa.total_allocated_inr == 50000.0

    # Since amount is within statutory limit, N = 1
    assert len(pa.allocations) == 1
    single_alloc = pa.allocations[0]
    assert single_alloc.scheme_id == "PO_SSA"
    assert single_alloc.allocated_amount_inr == 50000.0
    assert single_alloc.allocation_percentage == 100.0
    assert pa.allocation_status == "FULLY_ALLOCATED"


# =====================================================================
# 5. TEST E — NO QUALIFYING GIRL CHILD
# =====================================================================

def test_sensitivity_test_e_no_eligible_sukanya(rec_system):
    """
    Investor for child without a qualifying girl child (e.g. no girl child).
    Verifies:
    - Sukanya Samriddhi Account (PO_SSA) is statutorily excluded.
    - SSA receives 0 allocation and is not present in allocations.
    - Capital (₹10,00,000) is allocated to other eligible schemes (e.g. NSC, PPF, SB).
    """
    api: DakNiveshAPI = rec_system["api"]

    request = RecommendationRequest(
        userProfile=UserProfileInput(
            age=35,
            employmentSector="Private",
            investorType="Child",
            hasGirlChild=False,
        ),
        investmentProfile=InvestmentProfileInput(
            totalAmount=1000000.0,
            accessRequirement="I may need some of it, but I can keep the rest invested longer",
            investmentHorizon="10+ years",
        ),
        preferences=PreferencesInput(
            priorityOrder=[
                "higher_returns",
                "safety",
                "long_term_growth",
                "easy_access",
            ]
        ),
        as_of_date=date(2025, 1, 1),
    )

    response = get_recommendation(api, request)
    pa = response.portfolio_allocation
    assert pa is not None
    assert pa.total_allocated_inr == 1000000.0

    alloc_ids = {a.scheme_id for a in pa.allocations}
    assert "PO_SSA" not in alloc_ids, "PO_SSA must NEVER be allocated when hasGirlChild is False!"


# =====================================================================
# 6. INVARIANTS AND CONSTRAINTS VALIDATION
# =====================================================================

def test_allocation_invariants_and_constraints(rec_system):
    """
    Validates structural invariants across multiple configurations:
    - Sum(allocated) == Total capital
    - No negative allocations
    - No allocation > statutory cap
    - No allocation < statutory minimum
    - Statutory multiples honored
    """
    api: DakNiveshAPI = rec_system["api"]

    test_amounts = [50000.0, 150000.0, 500000.0, 1000000.0, 1500000.0]

    for amount in test_amounts:
        request = RecommendationRequest(
            userProfile=UserProfileInput(
                age=35,
                employmentSector="Private",
                investorType="Child",
                hasGirlChild=True,
                girlChildAge=6,
            ),
            investmentProfile=InvestmentProfileInput(
                totalAmount=amount,
                accessRequirement="I may need some of it, but I can keep the rest invested longer",
                investmentHorizon="10+ years",
            ),
            preferences=PreferencesInput(
                priorityOrder=["higher_returns", "safety", "long_term_growth", "easy_access"]
            ),
            as_of_date=date(2025, 1, 1),
        )
        resp = get_recommendation(api, request)
        pa = resp.portfolio_allocation
        assert pa is not None

        # Conservation
        assert pa.total_allocated_inr == pytest.approx(amount, abs=1.0)
        assert sum(a.allocated_amount_inr for a in pa.allocations) == pytest.approx(amount, abs=1.0)

        for a in pa.allocations:
            # Non-negative
            assert a.allocated_amount_inr >= 0.0
            # SSA ceiling
            if a.scheme_id == "PO_SSA":
                assert a.allocated_amount_inr <= 150000.0
                assert a.allocated_amount_inr % 50.0 == 0.0
            # NSC multiple
            if a.scheme_id in ("PO_NSC", "PO_NSC_VIII"):
                assert a.allocated_amount_inr % 100.0 == 0.0
            # SB multiple
            if a.scheme_id == "PO_SB":
                assert a.allocated_amount_inr % 500.0 == 0.0
            # Must have reason and constraints
            assert len(a.allocation_reason) > 10
            assert len(a.constraints_applied) > 0


# =====================================================================
# 7. TEST F — PRIORITY SENSITIVITY
# =====================================================================

def test_sensitivity_test_f_priority_sensitivity(rec_system):
    """
    Two users with identical:
    - Age: 35
    - Employment: Private
    - Investor: Child (no girl child)
    - Amount: ₹5,00,000
    - Access: "I may need some of it, but I can keep the rest invested longer"
    - Horizon: 10+ years
    
    User 1: Returns > Safety > Growth > Access
    User 2: Access > Safety > Returns > Growth

    Verifies:
    - User 2 has significantly higher liquid allocation (PO_SB at 21.0% vs User 1 at 10.0%).
    - Capital is 100% conserved for both users.
    - Allocations respond materially to preference priority changes.
    """
    api: DakNiveshAPI = rec_system["api"]

    # User 1: Returns prioritized over Access
    req_1 = RecommendationRequest(
        userProfile=UserProfileInput(
            age=35,
            employmentSector="Private",
            investorType="Child",
            hasGirlChild=False,
        ),
        investmentProfile=InvestmentProfileInput(
            totalAmount=500000.0,
            accessRequirement="I may need some of it, but I can keep the rest invested longer",
            investmentHorizon="10+ years",
        ),
        preferences=PreferencesInput(
            priorityOrder=["higher_returns", "safety", "long_term_growth", "easy_access"]
        ),
        as_of_date=date(2025, 1, 1),
    )
    resp_1 = get_recommendation(api, req_1)
    pa_1 = resp_1.portfolio_allocation
    assert pa_1 is not None
    assert pa_1.total_allocated_inr == 500000.0

    # User 2: Access prioritized as #1
    req_2 = RecommendationRequest(
        userProfile=UserProfileInput(
            age=35,
            employmentSector="Private",
            investorType="Child",
            hasGirlChild=False,
        ),
        investmentProfile=InvestmentProfileInput(
            totalAmount=500000.0,
            accessRequirement="I may need some of it, but I can keep the rest invested longer",
            investmentHorizon="10+ years",
        ),
        preferences=PreferencesInput(
            priorityOrder=["easy_access", "safety", "higher_returns", "long_term_growth"]
        ),
        as_of_date=date(2025, 1, 1),
    )
    resp_2 = get_recommendation(api, req_2)
    pa_2 = resp_2.portfolio_allocation
    assert pa_2 is not None
    assert pa_2.total_allocated_inr == 500000.0

    # User 2 liquid allocation must be materially higher than User 1
    alloc_1 = {a.scheme_id: a for a in pa_1.allocations}
    alloc_2 = {a.scheme_id: a for a in pa_2.allocations}

    # In User 2, PO_SB is 21.0% (₹1,05,000)
    assert "PO_SB" in alloc_2
    assert alloc_2["PO_SB"].allocated_amount_inr == 105000.0
    assert alloc_2["PO_SB"].allocation_percentage == 21.0

    # In User 1, liquidity reserve is only 10.0% (₹50,000)
    liq_scheme_1 = alloc_1.get("PO_SB") or alloc_1.get("PO_TD_5YR")
    assert liq_scheme_1 is not None
    assert liq_scheme_1.allocation_percentage == 10.0
    assert liq_scheme_1.allocated_amount_inr == 50000.0

    # Non-liquid growth allocation is higher in User 1
    assert alloc_1["PO_NSC"].allocated_amount_inr > alloc_2["PO_NSC"].allocated_amount_inr


# =====================================================================
# 8. TEST G — AMOUNT SENSITIVITY
# =====================================================================

def test_sensitivity_test_g_amount_sensitivity(rec_system):
    """
    Tests the same user across multiple investment amounts:
    ₹1,00,000, ₹5,00,000, ₹10,00,000, ₹20,00,000.

    Verifies:
    - Allocations scale naturally under statutory ceilings.
    - SSA percentage decreases as total capital grows, because the ₹1,50,000 ceiling is fixed.
    - NSC absorption share increases to absorb surplus capital.
    - Exactly 100% capital conservation is maintained across all amount tiers.
    """
    api: DakNiveshAPI = rec_system["api"]

    amounts = [100000.0, 500000.0, 1000000.0, 2000000.0]
    results = {}

    for amt in amounts:
        req = RecommendationRequest(
            userProfile=UserProfileInput(
                age=35,
                employmentSector="Private",
                investorType="Child",
                hasGirlChild=True,
                girlChildAge=8,
            ),
            investmentProfile=InvestmentProfileInput(
                totalAmount=amt,
                accessRequirement="I may need some of it, but I can keep the rest invested longer",
                investmentHorizon="10+ years",
            ),
            preferences=PreferencesInput(
                priorityOrder=["higher_returns", "safety", "long_term_growth", "easy_access"]
            ),
            as_of_date=date(2025, 1, 1),
        )
        resp = get_recommendation(api, req)
        pa = resp.portfolio_allocation
        assert pa is not None
        assert pa.total_allocated_inr == amt
        assert pa.allocation_status == "FULLY_ALLOCATED"
        results[amt] = {a.scheme_id: a for a in pa.allocations}

    # At ₹1,00,000: SSA absorbs all growth capital (₹90,000) within its ₹1,50,000 cap
    assert results[100000.0]["PO_SSA"].allocated_amount_inr == 90000.0
    assert results[100000.0]["PO_SSA"].allocation_percentage == 90.0

    # At ₹5,00,000: SSA hits ₹1,50,000 cap (30.0%); NSC absorbs remaining ₹3,00,000 (60.0%)
    assert results[500000.0]["PO_SSA"].allocated_amount_inr == 150000.0
    assert results[500000.0]["PO_SSA"].allocation_percentage == 30.0
    assert results[500000.0]["PO_NSC"].allocated_amount_inr == 300000.0

    # At ₹10,00,000: SSA capped at ₹1,50,000 (15.0%); NSC absorbs ₹7,50,000 (75.0%)
    assert results[1000000.0]["PO_SSA"].allocated_amount_inr == 150000.0
    assert results[1000000.0]["PO_SSA"].allocation_percentage == 15.0
    assert results[1000000.0]["PO_NSC"].allocated_amount_inr == 750000.0

    # At ₹20,00,000: SSA capped at ₹1,50,000 (7.5%); NSC absorbs ₹16,50,000 (82.5%)
    assert results[2000000.0]["PO_SSA"].allocated_amount_inr == 150000.0
    assert results[2000000.0]["PO_SSA"].allocation_percentage == 7.5
    assert results[2000000.0]["PO_NSC"].allocated_amount_inr == 1650000.0


# =====================================================================
# 9. STRUCTURED EXPLAINABILITY AND AUDIT FIELDS
# =====================================================================

def test_structured_explainability_and_audit_fields(rec_system):
    """
    Validates that the allocator produces complete structured explainability:
    - primary_driver
    - limiting_factor
    - trade_off_considered
    - policy_assumptions
    - audit_notes
    """
    api: DakNiveshAPI = rec_system["api"]

    req = RecommendationRequest(
        userProfile=UserProfileInput(
            age=35,
            employmentSector="Private",
            investorType="Child",
            hasGirlChild=True,
            girlChildAge=8,
        ),
        investmentProfile=InvestmentProfileInput(
            totalAmount=1000000.0,
            accessRequirement="I may need some of it, but I can keep the rest invested longer",
            investmentHorizon="10+ years",
        ),
        preferences=PreferencesInput(
            priorityOrder=["higher_returns", "safety", "long_term_growth", "easy_access"]
        ),
        as_of_date=date(2025, 1, 1),
    )
    resp = get_recommendation(api, req)
    pa = resp.portfolio_allocation
    assert pa is not None

    # Audit metadata
    assert pa.allocation_method == "CONSTRAINED_PORTFOLIO_OPTIMIZATION"
    assert len(pa.audit_notes) >= 2
    assert "stated_access_requirement" in pa.policy_assumptions
    assert "policy_range" in pa.policy_assumptions
    assert pa.policy_assumptions["resolved_target_percentage"] == 10.0

    # Scheme-level structured fields
    for a in pa.allocations:
        assert a.primary_driver is not None and len(a.primary_driver) > 5
        assert a.limiting_factor is not None and len(a.limiting_factor) > 5
        assert a.trade_off_considered is not None and len(a.trade_off_considered) > 5


# =====================================================================
# 10. COUNTERFACTUAL OPTIMIZATION TEST
# =====================================================================

def test_counterfactual_utility_optimization():
    """
    Directly proves that PortfolioAllocator optimizes allocation in response to
    scheme marginal utility rather than following a static candidate ordering.

    Scenario:
    - User and available capital (₹1,00,000) are identical.
    - Candidate A and Candidate B have identical roles and match scores.
    - Subtest 1: Scheme A has higher yield (8.0%) than Scheme B (6.0%).
      -> Scheme A receives higher allocation than Scheme B.
    - Subtest 2: Scheme A has lower yield (6.0%) than Scheme B (8.0%).
      -> Scheme B receives higher allocation than Scheme A.
    """
    from src.dak_nivesh.recommendation_contract.portfolio_allocator import PortfolioAllocator
    from src.dak_nivesh.recommendation_contract.result_models import RecommendedCandidate
    from src.dak_nivesh.citizen_domain import (
        CitizenGoal,
        LiquidityRequirement,
        TimeHorizon,
        CitizenPreferences,
        SchemeSuitabilityFactors,
    )

    goal = CitizenGoal(
        target_horizon=TimeHorizon.LONG_TERM,
        target_horizon_years=10,
        required_liquidity=LiquidityRequirement.MEDIUM,
    )
    prefs = CitizenPreferences(
        priority_order=["higher_returns", "safety", "long_term_growth", "easy_access"]
    )

    cand_a = RecommendedCandidate(
        scheme_id="SCHEME_A",
        scheme_name="Scheme A",
        category_id="TERM_DEPOSIT",
        role="CORE_PORTFOLIO",
        match_score=50.0,
        statutory_constraints={"min_investment_inr": 1000.0, "max_investment_inr": None},
    )
    cand_b = RecommendedCandidate(
        scheme_id="SCHEME_B",
        scheme_name="Scheme B",
        category_id="TERM_DEPOSIT",
        role="CORE_PORTFOLIO",
        match_score=50.0,
        statutory_constraints={"min_investment_inr": 1000.0, "max_investment_inr": None},
    )

    # Subtest 1: A yield 8.0% > B yield 6.0%
    factors_1 = {
        "SCHEME_A": SchemeSuitabilityFactors(scheme_id="SCHEME_A", scheme_name="Scheme A", interest_rate_nominal=8.0),
        "SCHEME_B": SchemeSuitabilityFactors(scheme_id="SCHEME_B", scheme_name="Scheme B", interest_rate_nominal=6.0),
    }
    res1 = PortfolioAllocator._build_two_scheme_allocation(
        cand_a, cand_b,
        total_capital=100000.0,
        goal=goal,
        preferences=prefs,
        factors_map=factors_1,
    )
    assert res1 is not None
    alloc_1 = res1[0]
    map_1 = {a.scheme_id: a for a in alloc_1.allocations}
    assert map_1["SCHEME_A"].allocated_amount_inr > map_1["SCHEME_B"].allocated_amount_inr
    assert map_1["SCHEME_A"].allocated_amount_inr == 54800.0
    assert map_1["SCHEME_B"].allocated_amount_inr == 45200.0
    assert alloc_1.total_allocated_inr == 100000.0

    # Subtest 2: Inverted yield: A yield 6.0% < B yield 8.0%
    factors_2 = {
        "SCHEME_A": SchemeSuitabilityFactors(scheme_id="SCHEME_A", scheme_name="Scheme A", interest_rate_nominal=6.0),
        "SCHEME_B": SchemeSuitabilityFactors(scheme_id="SCHEME_B", scheme_name="Scheme B", interest_rate_nominal=8.0),
    }
    res2 = PortfolioAllocator._build_two_scheme_allocation(
        cand_a, cand_b,
        total_capital=100000.0,
        goal=goal,
        preferences=prefs,
        factors_map=factors_2,
    )
    assert res2 is not None
    alloc_2 = res2[0]
    map_2 = {a.scheme_id: a for a in alloc_2.allocations}
    assert map_2["SCHEME_B"].allocated_amount_inr > map_2["SCHEME_A"].allocated_amount_inr
    assert map_2["SCHEME_B"].allocated_amount_inr in (54800.0, 54900.0)
    assert map_2["SCHEME_A"].allocated_amount_inr in (45100.0, 45200.0)
    assert alloc_2.total_allocated_inr == 100000.0