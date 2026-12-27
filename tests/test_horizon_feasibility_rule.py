"""
Dak Nivesh - Hard Horizon Feasibility Rule & Verification Tests.

Strictly verifies the semantic rule:
Investment Horizon represents the user's required time before they need/access the money.
The recommended portfolio MUST NOT contain a product whose mandatory maturity, lock-in,
or required investment duration exceeds the user's maximum required horizon.

Test Matrix:
1. 1–3 Year User:
   - Fixed-tenure schemes with maturity > 3.0y (PO_NSC, PO_TD_5YR, PO_MIS, PO_SCSS, PO_RD, PO_KVP, PO_PPF, PO_SSA)
     are strictly HARD-INFEASIBLE for portfolio construction.
   - Even with Tax Benefits (80C) priority, NSC/TD-5Y CANNOT receive capital allocation or appear in candidates.
   - Only horizon-feasible products (PO_TD_1YR, PO_TD_2YR, PO_TD_3YR, PO_SB) can be recommended.
2. 3–5 Year User:
   - 5-year schemes (PO_TD_5YR, PO_NSC, PO_MIS, PO_SCSS, PO_RD) are horizon-feasible.
   - Longer schemes (PO_KVP [9.58y], PO_PPF [15y], PO_SSA [21y]) remain strictly HARD-INFEASIBLE.
   - With Tax priority, PO_NSC CAN be recommended and receive 100% allocation.
3. 5+ Year User:
   - Long-term compounding schemes (PO_KVP, PO_PPF, PO_SSA) become eligible and can receive allocations.
4. Generalization across different preferences with the same horizon:
   - 1–3y with Liquidity priority -> selects PO_SB / PO_TD_1YR.
   - 1–3y with Higher Returns -> selects PO_TD_3YR.
   - 3–5y with Regular Monthly Income -> selects PO_MIS.
   - 3–5y with Tax Benefits -> selects PO_NSC.
"""

import json
from pathlib import Path
import pytest

from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.recommendation_contract import RecommendationEngine
from src.dak_nivesh.service import CustomerRecommendationService
from src.dak_nivesh.api import DakNiveshAPI
from src.dak_nivesh.citizen_domain.scheme_factors import (
    CANONICAL_SCHEME_FACTORS,
    SchemeSuitabilityRegistry,
    is_scheme_horizon_feasible,
)


@pytest.fixture(scope="module")
def api_client():
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo,
    )
    engine = TemporalPolicyEngine(repo)
    rec_engine = RecommendationEngine(engine=engine)
    service = CustomerRecommendationService(recommendation_engine=rec_engine)
    return DakNiveshAPI(service=service), engine


def _post(api, payload: dict) -> dict:
    body_bytes = json.dumps(payload).encode("utf-8")
    status_code, _, body_str = api.handle_request("POST", "/api/recommend", body_bytes=body_bytes)
    assert status_code == 200, f"API failed with {status_code}: {body_str}"
    return json.loads(body_str)


# =====================================================================
# UNIT TESTS: is_scheme_horizon_feasible across all 27 canonical schemes
# =====================================================================

def test_scheme_horizon_feasibility_rule_unit(api_client):
    """
    Directly tests is_scheme_horizon_feasible across representative schemes
    for 1y, 3y, 5y, and 10+y horizons.
    """
    _, engine = api_client
    from datetime import date
    as_of = date.today()
    factors = {
        s_id: SchemeSuitabilityRegistry.get_factors(s_id, s_id, engine, as_of)
        for s_id in CANONICAL_SCHEME_FACTORS.keys()
    }

    # 1. Horizon H_max = 1.0 year
    assert is_scheme_horizon_feasible(factors["PO_TD_1YR"], 1.0) is True
    assert is_scheme_horizon_feasible(factors["PO_SB"], 1.0) is True
    assert is_scheme_horizon_feasible(factors["PO_TD_2YR"], 1.0) is False
    assert is_scheme_horizon_feasible(factors["PO_TD_3YR"], 1.0) is False
    assert is_scheme_horizon_feasible(factors["PO_TD_5YR"], 1.0) is False
    assert is_scheme_horizon_feasible(factors["PO_NSC"], 1.0) is False
    assert is_scheme_horizon_feasible(factors["PO_MIS"], 1.0) is False
    assert is_scheme_horizon_feasible(factors["PO_KVP"], 1.0) is False
    assert is_scheme_horizon_feasible(factors["PO_PPF"], 1.0) is False

    # 2. Horizon H_max = 3.0 years (1-3 years)
    assert is_scheme_horizon_feasible(factors["PO_TD_1YR"], 3.0) is True
    assert is_scheme_horizon_feasible(factors["PO_TD_2YR"], 3.0) is True
    assert is_scheme_horizon_feasible(factors["PO_TD_3YR"], 3.0) is True
    assert is_scheme_horizon_feasible(factors["PO_SB"], 3.0) is True
    # 5-year schemes MUST BE INFEASIBLE
    assert is_scheme_horizon_feasible(factors["PO_TD_5YR"], 3.0) is False
    assert is_scheme_horizon_feasible(factors["PO_NSC"], 3.0) is False
    assert is_scheme_horizon_feasible(factors["PO_SCSS"], 3.0) is False
    assert is_scheme_horizon_feasible(factors["PO_MIS"], 3.0) is False
    assert is_scheme_horizon_feasible(factors["PO_RD"], 3.0) is False
    assert is_scheme_horizon_feasible(factors["PO_KVP"], 3.0) is False
    assert is_scheme_horizon_feasible(factors["PO_PPF"], 3.0) is False
    assert is_scheme_horizon_feasible(factors["PO_SSA"], 3.0) is False

    # 3. Horizon H_max = 5.0 years (3-5 years)
    assert is_scheme_horizon_feasible(factors["PO_TD_1YR"], 5.0) is True
    assert is_scheme_horizon_feasible(factors["PO_TD_3YR"], 5.0) is True
    assert is_scheme_horizon_feasible(factors["PO_TD_5YR"], 5.0) is True
    assert is_scheme_horizon_feasible(factors["PO_NSC"], 5.0) is True
    assert is_scheme_horizon_feasible(factors["PO_SCSS"], 5.0) is True
    assert is_scheme_horizon_feasible(factors["PO_MIS"], 5.0) is True
    assert is_scheme_horizon_feasible(factors["PO_RD"], 5.0) is True
    # >5-year schemes MUST BE INFEASIBLE
    assert is_scheme_horizon_feasible(factors["PO_KVP"], 5.0) is False
    assert is_scheme_horizon_feasible(factors["PO_PPF"], 5.0) is False
    assert is_scheme_horizon_feasible(factors["PO_SSA"], 5.0) is False

    # 4. Long-term open-ended (None)
    assert is_scheme_horizon_feasible(factors["PO_KVP"], None) is True
    assert is_scheme_horizon_feasible(factors["PO_PPF"], None) is True
    assert is_scheme_horizon_feasible(factors["PO_SSA"], None) is True


# =====================================================================
# INTEGRATION TESTS: 1–3 Year User Scenarios
# =====================================================================

def test_1_to_3_year_user_with_tax_priority(api_client):
    """
    User selects 1–3 years horizon with Tax Benefits priority.
    MANDATORY RULE:
    - No 5-year scheme in actual recommended portfolio
    - No 5-year NSC allocation
    - No 5-year TD allocation
    - Selected portfolio consists ONLY of horizon-feasible products
    - Tax preference CANNOT override hard required-horizon constraint.
    """
    api, _ = api_client
    payload = {
        "userProfile": {
            "age": 45,
            "employmentSector": "Private",
            "investorType": "Myself",
        },
        "investmentProfile": {
            "totalAmount": 500000.0,
            "investmentHorizon": "1-3 years",
        },
        "preferences": {
            "priorityOrder": ["tax_benefits", "higher_returns"],
        },
    }
    data = _post(api, payload)

    # 1. Candidates must NOT contain any 5-year scheme
    candidate_ids = [c["scheme_id"] for c in data.get("candidates", [])]
    assert "PO_NSC" not in candidate_ids
    assert "PO_TD_5YR" not in candidate_ids
    assert "PO_PPF" not in candidate_ids
    assert "PO_SCSS" not in candidate_ids

    # 2. Portfolio allocation must have ZERO allocation to 5-year schemes
    pa = data.get("portfolio_allocation", {})
    active_allocs = [a for a in pa.get("allocations", []) if a["allocated_amount_inr"] > 0]
    for alloc in active_allocs:
        assert alloc["scheme_id"] not in ("PO_NSC", "PO_TD_5YR", "PO_PPF", "PO_MIS", "PO_SCSS")
        assert alloc["scheme_id"] in ("PO_TD_1YR", "PO_TD_2YR", "PO_TD_3YR", "PO_SB")

    # 3. PO_TD_3YR is the primary recommended scheme (100% allocation of ₹5,00,000)
    assert pa["total_allocated_inr"] == 500000.0
    assert active_allocs[0]["scheme_id"] == "PO_TD_3YR"
    assert active_allocs[0]["allocated_amount_inr"] == 500000.0

    # 4. Trade-off note explains why Section 80C was not included
    to_notes = data["primary_recommendation"]["trade_offs_to_consider"]
    assert any("80C" in to or "tax" in to.lower() for to in to_notes)


def test_1_to_3_year_user_with_liquidity_priority(api_client):
    """
    User selects 1–3 years with High Liquidity priority.
    System recommends on-demand liquid savings or short-term buffer,
    strictly respecting horizon.
    """
    api, _ = api_client
    payload = {
        "userProfile": {
            "age": 30,
            "employmentSector": "Private",
            "investorType": "Myself",
        },
        "investmentProfile": {
            "totalAmount": 200000.0,
            "accessRequirement": "I may need most of it soon",
            "investmentHorizon": "1-3 years",
        },
        "preferences": {
            "priorityOrder": ["easy_access", "safety"],
        },
    }
    data = _post(api, payload)

    candidate_ids = [c["scheme_id"] for c in data.get("candidates", [])]
    # No 5-year scheme allowed
    assert all(sid not in ("PO_NSC", "PO_TD_5YR", "PO_PPF") for sid in candidate_ids)

    pa = data.get("portfolio_allocation", {})
    for a in pa.get("allocations", []):
        assert a["scheme_id"] in ("PO_SB", "PO_TD_1YR", "PO_TD_2YR", "PO_TD_3YR")


# =====================================================================
# INTEGRATION TESTS: 3–5 Year User Scenarios
# =====================================================================

def test_3_to_5_year_user_with_tax_priority(api_client):
    """
    User selects 3–5 years horizon with Tax Benefits priority.
    Here, 5-year schemes (PO_NSC, PO_TD_5YR) ARE horizon-feasible (5.0 <= 5.0).
    Therefore, PO_NSC CAN be recommended and allocated.
    However, >5-year schemes (PPF 15y, KVP 9.58y) MUST NOT be in candidates.
    """
    api, _ = api_client
    payload = {
        "userProfile": {
            "age": 42,
            "employmentSector": "Private",
            "investorType": "Myself",
        },
        "investmentProfile": {
            "totalAmount": 500000.0,
            "investmentHorizon": "3-5 years",
        },
        "preferences": {
            "priorityOrder": ["tax_benefits", "higher_returns"],
        },
    }
    data = _post(api, payload)

    candidate_ids = [c["scheme_id"] for c in data.get("candidates", [])]
    # NSC is 5 years -> eligible for 3-5y horizon
    assert "PO_NSC" in candidate_ids
    # >5-year schemes must NOT be present
    assert "PO_PPF" not in candidate_ids
    assert "PO_KVP" not in candidate_ids

    # NSC receives 100% allocation
    pa = data.get("portfolio_allocation", {})
    active_allocs = [a for a in pa.get("allocations", []) if a["allocated_amount_inr"] > 0]
    assert active_allocs[0]["scheme_id"] == "PO_NSC"
    assert active_allocs[0]["allocated_amount_inr"] == 500000.0


def test_3_to_5_year_user_with_regular_income(api_client):
    """
    User selects 3–5 years horizon with Regular Monthly Income priority.
    PO_MIS (5y, monthly interest) is horizon-feasible and recommended.
    """
    api, _ = api_client
    payload = {
        "userProfile": {
            "age": 48,
            "employmentSector": "Self-Employed",
            "investorType": "Myself",
        },
        "investmentProfile": {
            "totalAmount": 600000.0,
            "investmentHorizon": "3-5 years",
        },
        "preferences": {
            "priorityOrder": ["regular_income", "safety"],
        },
    }
    data = _post(api, payload)

    candidate_ids = [c["scheme_id"] for c in data.get("candidates", [])]
    assert "PO_MIS" in candidate_ids
    # No >5y schemes
    assert "PO_PPF" not in candidate_ids
    assert "PO_KVP" not in candidate_ids

    pa = data.get("portfolio_allocation", {})
    active_allocs = [a for a in pa.get("allocations", []) if a["allocated_amount_inr"] > 0]
    assert active_allocs[0]["scheme_id"] == "PO_MIS"


# =====================================================================
# INTEGRATION TESTS: 5+ Year User Scenarios
# =====================================================================

def test_5_plus_year_user_with_long_term_growth(api_client):
    """
    User selects 10+ years with Long-Term Growth / Retirement goal.
    Long-compounding schemes (PPF 15y, KVP 9.58y) are eligible.
    """
    api, _ = api_client
    payload = {
        "userProfile": {
            "age": 35,
            "employmentSector": "Private",
            "investorType": "Myself",
        },
        "investmentProfile": {
            "totalAmount": 150000.0,
            "investmentHorizon": "10+ years",
        },
        "preferences": {
            "priorityOrder": ["long_term_growth", "tax_benefits", "safety"],
        },
    }
    data = _post(api, payload)

    candidate_ids = [c["scheme_id"] for c in data.get("candidates", [])]
    # Long-term schemes like PPF are now eligible
    assert "PO_PPF" in candidate_ids

    pa = data.get("portfolio_allocation", {})
    assert pa["total_allocated_inr"] == 150000.0
    active_allocs = [a for a in pa.get("allocations", []) if a["allocated_amount_inr"] > 0]
    assert active_allocs[0]["scheme_id"] == "PO_PPF"
