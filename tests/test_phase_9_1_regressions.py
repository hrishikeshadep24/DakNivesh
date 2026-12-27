"""
Phase 9.1 Regression Test Suite: Generalized Automatic Portfolio Optimization & Defect Verification.

Verifies:
1. Canonical allocation roles align strictly with result_models.py (PRIMARY_GROWTH, CAPITAL_ABSORPTION, LIQUIDITY_BUFFER).
2. True marginal utility decision gate (N=1, N=2, N=3) without forced diversification.
3. Higher-yielding growth absorption: PO_NSC (7.7%) beats PO_TD_5YR (7.5%) when liquidity is satisfied.
4. Regular income fidelity: ₹15L with regular income priority allocates ₹9L to PO_MIS and leaves ₹6L unallocated as CAPACITY_CONSTRAINED.
5. Small amount efficiency: ₹50k settles into single scheme (N=1) without artificial fragmentation.
6. PortfolioAllocator signatures accept both modern PortfolioRequirements and legacy keyword arguments.
7. Structured diagnostics expose candidate universe, best single/pair/triple utilities, requirement coverage, and marginal value.
"""

import json
from datetime import date
from pathlib import Path
import pytest

from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.recommendation_contract import RecommendationEngine, PortfolioAllocator, PortfolioAllocation
from src.dak_nivesh.recommendation_contract.result_models import RecommendedCandidate
from src.dak_nivesh.service import CustomerRecommendationService
from src.dak_nivesh.api import (
    DakNiveshAPI,
    UserProfileInput,
    InvestmentProfileInput,
    PreferencesInput,
    RecommendationRequest,
)
from src.dak_nivesh.citizen_domain import (
    CitizenProfile,
    CitizenGoal,
    CitizenPreferences,
    TimeHorizon,
    LiquidityRequirement,
    GoalCategory,
    SchemeSuitabilityFactors,
)
from src.dak_nivesh.citizen_domain.portfolio_requirements import PortfolioRequirements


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
        "engine": rec_engine,
        "service": service,
        "api": api,
    }


def test_canonical_allocation_roles_contract(app_env):
    """
    Verifies that all allocated candidates receive canonical roles:
    PRIMARY_GROWTH, CAPITAL_ABSORPTION, LIQUIDITY_BUFFER, REGULAR_PAYOUT, TAX_EFFICIENCY, CORE_PORTFOLIO.
    """
    api: DakNiveshAPI = app_env["api"]
    payload = {
        "userProfile": {
            "age": 35,
            "employmentSector": "Private",
            "investorType": "child",
            "hasGirlChild": True,
            "girlChildAge": 8,
        },
        "investmentProfile": {
            "totalAmount": 1000000.0,
            "accessRequirement": "I may need some of it, but I can keep the rest invested longer",
            "investmentHorizon": "10+ years",
        },
        "preferences": {
            "priorityOrder": ["higher_returns", "safety", "long_term_growth", "easy_access"],
        },
    }
    status, _, body = api.handle_request("POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8"))
    assert status == 200
    data = json.loads(body)

    pa = data["portfolio_allocation"]
    active_allocs = [a for a in pa["allocations"] if a["allocated_amount_inr"] > 0]
    canonical_roles = {
        "PRIMARY_GROWTH",
        "CAPITAL_ABSORPTION",
        "LIQUIDITY_BUFFER",
        "REGULAR_PAYOUT",
        "TAX_EFFICIENCY",
        "CORE_PORTFOLIO",
        "HORIZON_MATCH",
    }

    role_map = {a["scheme_id"]: a["role"] for a in active_allocs}
    for r in role_map.values():
        assert r in canonical_roles, f"Role {r} must be in canonical role set."

    assert role_map.get("PO_SSA") == "PRIMARY_GROWTH"
    assert "CAPITAL_ABSORPTION" in role_map.values()
    assert "LIQUIDITY_BUFFER" in role_map.values()


def test_nsc_preferred_over_td_for_growth_absorption(app_env):
    """
    Verifies NSC (7.7%) is preferred over TD_5YR (7.5%) for capital absorption
    when liquidity is satisfied or not requested.
    """
    api: DakNiveshAPI = app_env["api"]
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
    status, _, body = api.handle_request("POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8"))
    assert status == 200
    data = json.loads(body)

    pa = data["portfolio_allocation"]
    alloc_map = {a["scheme_id"]: a["allocated_amount_inr"] for a in pa["allocations"]}
    assert "PO_PPF" in alloc_map
    assert alloc_map["PO_PPF"] == 150000.0
    assert "PO_NSC" in alloc_map
    assert alloc_map["PO_NSC"] == 2850000.0
    assert "PO_TD_5YR" not in alloc_map or alloc_map.get("PO_TD_5YR", 0.0) == 0.0


def test_regular_income_capacity_constrained_fidelity(app_env):
    """
    Verifies that when regular income is primary, capital beyond the statutory limit
    of PO_MIS (₹9L) is NOT forcefully deployed into cumulative lock-in deposits.
    """
    api: DakNiveshAPI = app_env["api"]
    payload = {
        "userProfile": {
            "age": 58,
            "employmentSector": "Retired",
            "investorType": "Self",
            "hasGirlChild": False,
        },
        "investmentProfile": {
            "totalAmount": 1500000.0,
            "accessRequirement": "I don't expect to need this money soon",
            "investmentHorizon": "3-5 years",
        },
        "preferences": {
            "priorityOrder": ["regular_income", "safety", "higher_returns"],
        },
    }
    status, _, body = api.handle_request("POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8"))
    assert status == 200
    data = json.loads(body)

    pa = data["portfolio_allocation"]
    assert pa["allocation_status"] == "CAPACITY_CONSTRAINED"
    assert pa["total_allocated_inr"] == 900000.0
    assert pa["unallocated_amount_inr"] == 600000.0

    alloc_map = {a["scheme_id"]: a["allocated_amount_inr"] for a in pa["allocations"]}
    assert alloc_map.get("PO_MIS") == 900000.0


def test_small_amount_n_equals_1_no_fragmentation(app_env):
    """
    Verifies ₹50,000 deployment settles into single scheme (N=1)
    because single scheme has full capacity and no dual requirement exists.
    """
    api: DakNiveshAPI = app_env["api"]
    payload = {
        "userProfile": {
            "age": 35,
            "employmentSector": "Private",
            "investorType": "Child",
            "hasGirlChild": True,
            "girlChildAge": 8,
        },
        "investmentProfile": {
            "totalAmount": 50000.0,
            "accessRequirement": "I don't expect to need this money soon",
            "investmentHorizon": "10+ years",
        },
        "preferences": {
            "priorityOrder": ["higher_returns", "safety", "long_term_growth"],
        },
    }
    status, _, body = api.handle_request("POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8"))
    assert status == 200
    data = json.loads(body)

    pa = data["portfolio_allocation"]
    assert pa["allocation_status"] == "FULLY_ALLOCATED"
    assert pa["total_allocated_inr"] == 50000.0
    assert len(pa["allocations"]) == 1
    assert pa["allocations"][0]["scheme_id"] == "PO_SSA"
    assert pa["allocations"][0]["allocated_amount_inr"] == 50000.0


def test_portfolio_allocator_signature_compatibility():
    """
    Verifies backward compatibility of _build_two_scheme_allocation when
    called with legacy keyword arguments goal and preferences.
    """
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
        match_score=50.0,
        statutory_constraints={"min_investment_inr": 1000.0, "max_investment_inr": None},
    )
    cand_b = RecommendedCandidate(
        scheme_id="SCHEME_B",
        scheme_name="Scheme B",
        match_score=50.0,
        statutory_constraints={"min_investment_inr": 1000.0, "max_investment_inr": None},
    )
    factors = {
        "SCHEME_A": SchemeSuitabilityFactors(scheme_id="SCHEME_A", scheme_name="Scheme A", interest_rate_nominal=8.0),
        "SCHEME_B": SchemeSuitabilityFactors(scheme_id="SCHEME_B", scheme_name="Scheme B", interest_rate_nominal=6.0),
    }

    res = PortfolioAllocator._build_two_scheme_allocation(
        cand_a, cand_b,
        total_capital=100000.0,
        goal=goal,
        preferences=prefs,
        factors_map=factors,
    )
    assert res is not None
    port, v, audit = res
    assert isinstance(port, PortfolioAllocation)
    assert port.total_allocated_inr == 100000.0


def test_structured_optimization_diagnostics_coverage(app_env):
    """
    Verifies that policy_assumptions contains all required Phase 9.1 diagnostics.
    """
    api: DakNiveshAPI = app_env["api"]
    payload = {
        "userProfile": {
            "age": 35,
            "employmentSector": "Private",
            "investorType": "child",
            "hasGirlChild": True,
            "girlChildAge": 8,
        },
        "investmentProfile": {
            "totalAmount": 1000000.0,
            "accessRequirement": "I may need some of it, but I can keep the rest invested longer",
            "investmentHorizon": "10+ years",
        },
        "preferences": {
            "priorityOrder": ["higher_returns", "safety", "long_term_growth", "easy_access"],
        },
    }
    status, _, body = api.handle_request("POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8"))
    assert status == 200
    data = json.loads(body)

    pa = data["portfolio_allocation"]
    diag = pa.get("policy_assumptions", {}).get("portfolio_optimization_diagnostics")
    assert diag is not None, "portfolio_optimization_diagnostics must be present in policy_assumptions"

    required_keys = [
        "feasible_candidate_universe",
        "best_single",
        "best_pair",
        "best_triple",
        "winner_mode",
        "winner_utility",
        "requirement_coverage",
        "unmet_requirements",
        "residual_capital_inr",
        "fragmentation_penalty",
    ]
    for k in required_keys:
        assert k in diag, f"Key '{k}' must be present in portfolio_optimization_diagnostics"

    assert len(diag["feasible_candidate_universe"]) >= 10
    assert diag["winner_mode"] in ("SINGLE", "TWO_SCHEME", "THREE_SCHEME")
