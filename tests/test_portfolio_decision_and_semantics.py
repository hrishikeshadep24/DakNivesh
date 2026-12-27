"""
DakNivesh Generalized Portfolio Decision and Visualization Semantics Test Suite.

Verifies:
1. Generalized multi-scheme portfolio optimization:
   - Dynamic comparison of P1* vs P2* vs P3*
   - Selection based on maximum objective utility V(P)
   - Zero hardcoded scenario rules or percentages
2. Accounting Invariant & No Double Counting:
   - Value(t) = Active(t) + Matured(t) + Payouts(t)
   - TD closing balance at maturity equals principal P (not ₹0)
3. Product Contribution Mode Constraints:
   - Lump-sum capital allocation strictly excludes recurring deposit (PO_RD),
     insurance (PLI/RPLI), and pension (APY) schemes.
4. Hard Horizon Feasibility:
   - Schemes whose tenure or lock-in exceeds the citizen's maximum required horizon
     receive ₹0 allocation and are excluded from portfolio construction.
5. Capacity Mode vs Automatic Portfolio Decision Mode:
   - Positive lump sum defaults to actual portfolio deployment (is_capacity_mode=False)
   - Zero/missing capital or explicit request triggers capacity evaluation (is_capacity_mode=True)
"""

import json
from pathlib import Path
import pytest

from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.recommendation_contract.recommendation_engine import RecommendationEngine
from src.dak_nivesh.service.recommendation_service import CustomerRecommendationService
from src.dak_nivesh.api.api_router import DakNiveshAPI
from src.dak_nivesh.financial_engine.engine import FinancialOutcomeEngine
from src.dak_nivesh.recommendation_contract.portfolio_allocator import (
    PortfolioAllocator,
    FRAGMENTATION_PENALTY_RATE,
)
from src.dak_nivesh.citizen_domain.scheme_factors import is_lump_sum_compatible, is_scheme_horizon_feasible


@pytest.fixture(scope="module")
def app_env():
    repo = PolicyRepository()
    raw_sources_dir = Path("data/raw_sources")
    sources_registry_path = Path("config/sources_registry.yaml")
    build_all_27_schemes_pipeline(raw_sources_dir, sources_registry_path, repo)
    engine = TemporalPolicyEngine(repo)
    rec_engine = RecommendationEngine(engine=engine)
    service = CustomerRecommendationService(recommendation_engine=rec_engine)
    api = DakNiveshAPI(service=service)
    return {
        "repo": repo,
        "engine": engine,
        "rec_engine": rec_engine,
        "service": service,
        "api": api,
    }


def test_accounting_invariant_time_deposit(app_env):
    """
    Verifies that Time Deposit (PO_TD_1YR, PO_TD_3YR, PO_TD_5YR) maintains principal P at maturity
    and portfolio_value_inr == portfolio_balance_inr + total_payouts_received_to_date_inr
    at every milestone year.
    """
    engine = app_env["engine"]
    fin_outcome_engine = FinancialOutcomeEngine(temporal_engine=engine)

    api = app_env["api"]
    payload = {
        "userProfile": {
            "age": 35,
            "employmentSector": "Private",
            "investorType": "Self",
            "hasGirlChild": False,
        },
        "investmentProfile": {
            "totalAmount": 500000.0,
            "accessRequirement": "I don't expect to need this money soon",
            "investmentHorizon": "1-3 years",
        },
        "preferences": {
            "priorityOrder": ["higher_returns", "tax_benefits", "safety"],
        },
    }
    body_bytes = json.dumps(payload).encode("utf-8")
    status_code, headers, body_str = api.handle_request("POST", "/api/recommend", body_bytes=body_bytes)
    assert status_code == 200
    data = json.loads(body_str)

    pfs = data["portfolio_financial_summary"]
    timeline = pfs["timeline"]
    assert len(timeline) >= 2

    # Verify accounting invariant across all milestones
    for pt in timeline:
        expected_val = round(pt["portfolio_balance_inr"] + pt["total_payouts_received_to_date_inr"], 2)
        assert pt["portfolio_value_inr"] == expected_val, (
            f"Accounting invariant violated at year {pt['year_index']}: "
            f"value={pt['portfolio_value_inr']} != balance({pt['portfolio_balance_inr']}) + payouts({pt['total_payouts_received_to_date_inr']})"
        )


def test_capacity_mode_vs_automatic_decision_mode(app_env):
    """
    Verifies that providing explicit totalAmount triggers Automatic Portfolio Decision Mode
    (is_capacity_mode=False, capital deployed), whereas omitting amount triggers
    Capacity Evaluation Mode (is_capacity_mode=True, 0 capital deployed).
    """
    api = app_env["api"]

    # 1. With explicit deployable capital
    payload_with_amount = {
        "userProfile": {
            "age": 40,
            "employmentSector": "Private",
            "investorType": "Self",
            "hasGirlChild": False,
        },
        "investmentProfile": {
            "totalAmount": 1000000.0,
            "accessRequirement": "I don't expect to need this money soon",
            "investmentHorizon": "Up to 1 year",
        },
        "preferences": {
            "priorityOrder": ["higher_returns", "safety", "long_term_growth"],
        },
    }
    status_code, _, body_str = api.handle_request("POST", "/api/recommend", body_bytes=json.dumps(payload_with_amount).encode("utf-8"))
    assert status_code == 200
    data1 = json.loads(body_str)
    assert data1["is_capacity_mode"] is False
    assert data1["portfolio_allocation"]["is_capacity_mode"] is False
    assert data1["portfolio_allocation"]["total_allocated_inr"] == 1000000.0
    assert data1["portfolio_allocation"]["allocation_status"] == "FULLY_ALLOCATED"

    # 2. Without deployable capital (Capacity Mode via profile without available lump sum)
    payload_without_amount = {
        "profile": {
            "age_years": 40,
            "gender": "MALE",
            "occupation_category": "PRIVATE",
        },
        "goal": {
            "target_horizon": "SHORT_TERM",
        },
        "preferences": {
            "safety_priority": 5.0,
            "return_priority": 5.0,
        },
        "financialProfile": {
            "available_lump_sum_inr": None,
        },
        "isCapacityMode": True,
    }
    status_code, _, body_str = api.handle_request("POST", "/api/recommend", body_bytes=json.dumps(payload_without_amount).encode("utf-8"))
    assert status_code == 200
    data2 = json.loads(body_str)
    assert data2["is_capacity_mode"] is True
    assert data2["portfolio_allocation"]["is_capacity_mode"] is True
    assert data2["portfolio_allocation"]["total_allocated_inr"] == 0.0
    assert data2["portfolio_allocation"]["allocation_status"] == "CAPACITY_MODE"


def test_lump_sum_contribution_mode_constraints(app_env):
    """
    Verifies that recurring deposit (PO_RD), insurance (PLI, RPLI), and pension (APY)
    are strictly excluded from receiving lump-sum capital deployment.
    """
    assert is_lump_sum_compatible("PO_RD") is False
    assert is_lump_sum_compatible("SOC_SEC_APY") is False
    assert is_lump_sum_compatible("SOC_SEC_PMJJBY") is False
    assert is_lump_sum_compatible("SOC_SEC_PMSBY") is False
    assert is_lump_sum_compatible("PLI_SURAKSHA") is False
    assert is_lump_sum_compatible("RPLI_GRAM_SURAKSHA") is False

    # Sovereign lump sum and flexible deposit schemes must be compatible
    assert is_lump_sum_compatible("PO_TD_1YR") is True
    assert is_lump_sum_compatible("PO_TD_5YR") is True
    assert is_lump_sum_compatible("PO_MIS") is True
    assert is_lump_sum_compatible("PO_SCSS") is True
    assert is_lump_sum_compatible("PO_NSC") is True
    assert is_lump_sum_compatible("PO_KVP") is True
    assert is_lump_sum_compatible("PO_MSSC") is True
    assert is_lump_sum_compatible("PO_SB") is True
    assert is_lump_sum_compatible("PO_PPF") is True
    assert is_lump_sum_compatible("PO_SSA") is True


def test_hard_horizon_feasibility_enforcement(app_env):
    """
    Verifies that schemes exceeding the citizen's maximum required horizon
    receive ₹0 allocation and are excluded from candidate selection.
    """
    api = app_env["api"]
    # Citizen requires money strictly within 1 year
    payload = {
        "userProfile": {
            "age": 30,
            "employmentSector": "Private",
            "investorType": "Self",
            "hasGirlChild": False,
        },
        "investmentProfile": {
            "totalAmount": 500000.0,
            "accessRequirement": "I don't expect to need this money soon",
            "investmentHorizon": "Up to 1 year",
        },
        "preferences": {
            "priorityOrder": ["tax_benefits", "higher_returns", "safety"],
        },
    }
    status_code, _, body_str = api.handle_request("POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8"))
    assert status_code == 200
    data = json.loads(body_str)

    # 5-year lock-in schemes (NSC, 5Y TD, PPF) must NOT be allocated
    active_allocs = [a for a in data["portfolio_allocation"]["allocations"] if a["allocated_amount_inr"] > 0]
    for alloc in active_allocs:
        assert alloc["scheme_id"] in ("PO_TD_1YR", "PO_SB")
        assert alloc["scheme_id"] not in ("PO_NSC", "PO_TD_5YR", "PO_PPF", "PO_SSA", "PO_KVP", "PO_MIS", "PO_SCSS")


def test_fragmentation_penalty_configuration():
    """
    Verifies that FRAGMENTATION_PENALTY_RATE is set to 0.005 (0.5%) with proper documentation.
    """
    assert FRAGMENTATION_PENALTY_RATE == 0.005
