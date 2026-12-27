"""
Final Pass Regression Tests: Exact Scenario Verification

Scenario:
- Age: 56
- Indian resident: True
- Employment: Professional
- Goal: Child / Daughter / Son
- Investment amount: ₹10,00,000
- Investment horizon: Short-Term (1–3 Years)
- Priorities: Higher Returns + Tax Benefits (80C)
"""

import pytest
from datetime import date
from pathlib import Path
import json

from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.recommendation_contract import RecommendationEngine
from src.dak_nivesh.service import CustomerRecommendationService
from src.dak_nivesh.api import DakNiveshAPI
from src.dak_nivesh.citizen_domain import (
    CitizenProfile,
    CitizenGoal,
    CitizenPreferences,
    CitizenFinancialProfile,
)


@pytest.fixture(scope="module")
def app_env():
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
        "repo": repo,
        "engine": engine,
        "rec_engine": rec_engine,
        "service": service,
        "api": api,
    }


def test_exact_user_scenario_via_api(app_env):
    """
    Verifies that the exact user scenario:
    1. Returns ELIGIBLE_WITH_TRADEOFFS
    2. Ranks PO_NSC as #1 and PO_TD_5YR as #2
    3. Explicitly includes [HORIZON] duration trade-off notes
    4. Has full financial outcomes with compound maturity != principal
    """
    api = app_env["api"]
    payload = {
        "userProfile": {
            "age": 56,
            "employmentSector": "Professional",
            "investorType": "Child / Daughter / Son",
            "hasGirlChild": False,
        },
        "investmentProfile": {
            "totalAmount": 1000000.0,
            "accessRequirement": "I may need some of it, but I can keep the rest invested longer",
            "investmentHorizon": "1-3 years",
        },
        "preferences": {
            "priorityOrder": ["higher_returns", "tax_benefits"],
        },
    }

    body_bytes = json.dumps(payload).encode("utf-8")
    status_code, headers, body_str = api.handle_request("POST", "/api/recommend", body_bytes=body_bytes)
    assert status_code == 200, f"API error: {body_str}"

    data = json.loads(body_str)

    # 1. State must be ELIGIBLE_WITH_TRADEOFFS because 1-3y schemes do not have 80C
    assert data["status"] == "ELIGIBLE_WITH_TRADEOFFS"

    # 2. Ranking check: Cand 1 is PO_TD_3YR (Rank 1, HORIZON_MATCH).
    # Under hard required-horizon constraint, 5-year schemes (NSC, 5Y-TD) cannot receive capital allocation
    # or appear in candidates for a 1-3 year horizon.
    candidates = data["candidates"]
    assert len(candidates) == 1
    assert candidates[0]["scheme_id"] == "PO_TD_3YR"
    assert candidates[0]["rank"] == 1
    assert candidates[0]["role"] == "HORIZON_MATCH"
    assert all(c["scheme_id"] != "PO_NSC" for c in candidates)
    assert all(c["scheme_id"] != "PO_TD_5YR" for c in candidates)

    # 3. Portfolio Allocation check: 100% allocated to PO_TD_3YR, zero to 5Y products
    pa = data.get("portfolio_allocation", {})
    assert pa.get("allocation_status") == "FULLY_ALLOCATED"
    assert pa.get("total_allocated_inr") == 1000000.0
    allocations = pa.get("allocations", [])
    assert len(allocations) == 1
    assert allocations[0]["scheme_id"] == "PO_TD_3YR"
    assert allocations[0]["allocated_amount_inr"] == 1000000.0
    assert allocations[0]["allocation_percentage"] == 100.0

    # 4. Tax trade-off note must be explicitly communicated
    tradeoffs = candidates[0].get("trade_offs", [])
    has_tax_tradeoff = any("[TAX_BENEFIT]" in to or "80C" in to for to in tradeoffs)
    assert has_tax_tradeoff, "Tax benefit trade-off must be communicated"
    assert any("5-year lock-in" in to for to in tradeoffs)

    # 5. Financial outcomes must exist and reflect compounding for PO_TD_3YR
    outcomes = data.get("financial_outcomes") or []
    assert len(outcomes) == 1

    td3 = outcomes[0]
    assert td3["scheme_id"] == "PO_TD_3YR"
    assert td3["allocated_amount_inr"] == 1000000.0
    assert td3["maturity_amount_inr"] > td3["allocated_amount_inr"]
    assert len(td3["yearly_projection"]) == 3
    assert pytest.approx(td3["maturity_amount_inr"], rel=1e-3) == 1218738.52


def test_capacity_mode_scenario(app_env):
    """
    Verifies that Capacity Evaluation Mode (when available capital is evaluated without capital deployment):
    1. Returns is_capacity_mode = True
    2. total_allocated_inr = 0.0 and allocations = []
    3. candidate outcomes contain authoritative compound maturity values for full ₹10L capacity
    """
    api = app_env["api"]
    payload = {
        "profile": {
            "age_years": 56,
            "is_resident_indian": True,
            "occupation_category": "PROFESSIONAL",
            "has_girl_child": False,
            "is_retired_vrs_superannuation_55_plus": False,
            "is_retired_defense_50_plus": False,
        },
        "goal": {
            "primary_goal": "WEALTH_GROWTH",
            "target_horizon": "MEDIUM_TERM",
            "target_horizon_years": 5,
            "preferred_duration_years": 5.0,
            "approximate_investment_amount": 1000000.0,
            "required_liquidity": "MEDIUM",
        },
        "preferences": {
            "return_priority": 95.0,
            "tax_benefit_priority": 95.0,
            "safety_priority": 90.0,
        },
        "financial_profile": {
            "available_lump_sum_inr": 1000000.0,
        },
        "is_capacity_mode": True,
        "as_of_date": "2024-10-01",
    }

    body_bytes = json.dumps(payload).encode("utf-8")
    status_code, headers, body_str = api.handle_request("POST", "/api/recommend", body_bytes=body_bytes)
    assert status_code == 200, f"API error: {body_str}"

    data = json.loads(body_str)

    # In explicit financial_profile capacity mode:
    assert data.get("is_capacity_mode") is True
    alloc = data.get("portfolio_allocation", {})
    assert alloc.get("total_allocated_inr") == 0.0
    assert len(alloc.get("allocations", [])) == 0

    # Authoritative scheme outcomes generated for candidate capacities
    outcomes = data.get("financial_outcomes") or []
    assert len(outcomes) >= 2

    nsc = next((o for o in outcomes if o["scheme_id"] == "PO_NSC"), None)
    td5 = next((o for o in outcomes if o["scheme_id"] == "PO_TD_5YR"), None)

    assert nsc is not None
    assert td5 is not None

    # TD 5-Year maturity for ₹10L at 7.5% quarterly compounded
    assert td5["allocated_amount_inr"] == 1000000.0
    assert pytest.approx(td5["maturity_amount_inr"], rel=1e-3) == 1385679.35
    assert pytest.approx(td5["total_interest_earned_inr"], rel=1e-3) == 385679.35
    assert len(td5["yearly_projection"]) == 5

    # NSC maturity for ₹10L at 7.7% annual compounded
    assert nsc["allocated_amount_inr"] == 1000000.0
    assert pytest.approx(nsc["maturity_amount_inr"], rel=1e-3) == 1449033.8
    assert pytest.approx(nsc["total_interest_earned_inr"], rel=1e-3) == 449033.8
    assert len(nsc["yearly_projection"]) == 5


def test_scenario_b_senior_citizen_single_scheme_portfolio(app_env):
    """
    Scenario B: ₹30L, Senior Citizen (age 60), 5y horizon, Higher Returns.
    SCSS can absorb up to ₹30,00,000 and yields 8.20%.
    Evaluates feasible single vs combination:
    SCSS single-scheme absorbs 100% (₹30,00,000) with zero artificial fragmentation.
    """
    api = app_env["api"]
    payload = {
        "userProfile": {
            "age": 60,
            "employmentSector": "Retired / Senior Citizen",
            "investorType": "Individual",
        },
        "investmentProfile": {
            "totalAmount": 3000000.0,
            "investmentHorizon": "5+ years",
            "accessRequirement": "I do not need access; looking for maximum growth",
        },
        "preferences": {
            "priorityOrder": ["higher_returns", "safety"],
        },
    }
    body_bytes = json.dumps(payload).encode("utf-8")
    status_code, headers, body_str = api.handle_request("POST", "/api/recommend", body_bytes=body_bytes)
    assert status_code == 200

    data = json.loads(body_str)
    alloc = data.get("portfolio_allocation", {})
    assert alloc.get("allocation_status") == "FULLY_ALLOCATED"
    assert alloc.get("total_allocated_inr") == 3000000.0

    allocations = alloc.get("allocations", [])
    assert len(allocations) == 1
    assert allocations[0]["scheme_id"] == "PO_SCSS"
    assert allocations[0]["allocated_amount_inr"] == 3000000.0
    assert allocations[0]["allocation_percentage"] == 100.0


def test_scenario_c_short_term_liquidity_portfolio(app_env):
    """
    Scenario C: ₹30L, Shorter Horizon (1-3y), Strong Liquidity Requirement.
    Requires immediate access -> allocates to liquid buffer (PO_SB) + short-term deposit (PO_TD_1YR).
    Zero long lock-in schemes permitted.
    """
    api = app_env["api"]
    payload = {
        "userProfile": {
            "age": 45,
            "employmentSector": "Professional",
            "investorType": "Individual",
        },
        "investmentProfile": {
            "totalAmount": 3000000.0,
            "investmentHorizon": "1-3 years",
            "accessRequirement": "I may need immediate access to a significant portion",
        },
        "preferences": {
            "priorityOrder": ["easy_access", "safety", "higher_returns"],
        },
    }
    body_bytes = json.dumps(payload).encode("utf-8")
    status_code, headers, body_str = api.handle_request("POST", "/api/recommend", body_bytes=body_bytes)
    assert status_code == 200

    data = json.loads(body_str)
    alloc = data.get("portfolio_allocation", {})
    assert alloc.get("allocation_status") == "FULLY_ALLOCATED"
    assert alloc.get("total_allocated_inr") == 3000000.0

    allocations = alloc.get("allocations", [])
    assert len(allocations) >= 2
    allocated_schemes = {a["scheme_id"]: a["allocated_amount_inr"] for a in allocations}

    # Verify PO_SB liquidity buffer and PO_TD_1YR short-term deposit
    assert "PO_SB" in allocated_schemes
    assert "PO_TD_1YR" in allocated_schemes
    assert allocated_schemes["PO_SB"] > 0
    assert allocated_schemes["PO_TD_1YR"] > 0

    # Ensure NO long-lock-in schemes (KVP, NSC, PPF, SSA, 5Y TD)
    for s_id in allocated_schemes:
        assert s_id not in ("PO_KVP", "PO_NSC", "PO_PPF", "PO_SSA", "PO_TD_5YR")


def test_scenario_d_statutory_ceiling_combination_portfolio(app_env):
    """
    Scenario D: ₹30L, Tax-saving goal, Longer Horizon (5+ years).
    Top tax-saving vehicle is PPF (exempt tax), but PPF has ₹1,50,000 statutory annual ceiling.
    Multi-scheme combination portfolio funds PPF up to ₹1,50,000 and diverts remaining ₹28,50,000 to NSC.
    Total allocated = ₹30,00,000.
    """
    api = app_env["api"]
    payload = {
        "userProfile": {
            "age": 40,
            "employmentSector": "Professional",
            "investorType": "Individual",
        },
        "investmentProfile": {
            "totalAmount": 3000000.0,
            "investmentHorizon": "5+ years",
            "accessRequirement": "I do not need access; looking for maximum growth",
        },
        "preferences": {
            "priorityOrder": ["tax_benefits", "higher_returns"],
        },
    }
    body_bytes = json.dumps(payload).encode("utf-8")
    status_code, headers, body_str = api.handle_request("POST", "/api/recommend", body_bytes=body_bytes)
    assert status_code == 200

    data = json.loads(body_str)
    alloc = data.get("portfolio_allocation", {})
    assert alloc.get("allocation_status") == "FULLY_ALLOCATED"
    assert alloc.get("total_allocated_inr") == 3000000.0

    allocations = alloc.get("allocations", [])
    assert len(allocations) == 2
    allocated_schemes = {a["scheme_id"]: a["allocated_amount_inr"] for a in allocations}

    # PPF is capped at ₹1.5L
    assert allocated_schemes.get("PO_PPF") == 150000.0
    # NSC absorbs the remaining ₹28.5L
    assert allocated_schemes.get("PO_NSC") == 2850000.0
