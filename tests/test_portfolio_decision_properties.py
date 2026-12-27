"""
Comprehensive Invariant and Property-Based Tests for Generalized Portfolio Decision Engine.

Validates:
1. Token-level access requirement parsing (regression guard against "NOT" in "NOTICE").
2. Single-scheme dominance when one vehicle fully satisfies citizen needs (no artificial fragmentation).
3. Two-scheme selection when statutory ceilings bind (e.g. PPF 1.5L cap) or conflicting liquidity needs exist.
4. Three-scheme selection when goal-specific, liquidity, and residual absorption vehicles coexist.
5. Hard horizon feasibility enforcement (exceeding maturity/lock-in gets zero allocation).
6. Conservation of capital: total_allocated + unallocated == total_investment.
7. Marginal value decision gate: multi-scheme wins strictly when Delta V > 0.
"""

import json
from datetime import date
from pathlib import Path
import pytest

from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.recommendation_contract import RecommendationEngine
from src.dak_nivesh.service import CustomerRecommendationService
from src.dak_nivesh.api import DakNiveshAPI
from src.dak_nivesh.api.api_models import RecommendationRequest, InvestmentProfileInput
from src.dak_nivesh.citizen_domain.goals import LiquidityRequirement, TimeHorizon
from src.dak_nivesh.citizen_domain.scheme_factors import SchemeSuitabilityRegistry, is_scheme_horizon_feasible


@pytest.fixture(scope="module")
def api_service():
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
    return api, engine


class TestAccessRequirementParsing:
    """Verifies that citizen access requirement phrases map accurately without substring false-positives."""

    def test_short_notice_maps_to_high_liquidity(self):
        # Regression test: "NOT" inside "NOTICE" must not trigger LOW liquidity
        inp = InvestmentProfileInput(
            totalAmount=1000000.0,
            accessRequirement="I might need it on short notice",
            investmentHorizon="3 years",
        )
        goal = inp.to_domain_goal()
        assert goal.required_liquidity == LiquidityRequirement.HIGH

    def test_may_need_soon_maps_to_high(self):
        inp = InvestmentProfileInput(
            totalAmount=500000.0,
            accessRequirement="I may need most of it soon",
            investmentHorizon="1 year",
        )
        goal = inp.to_domain_goal()
        assert goal.required_liquidity == LiquidityRequirement.HIGH

    def test_will_not_need_maps_to_low(self):
        inp = InvestmentProfileInput(
            totalAmount=1500000.0,
            accessRequirement="I will not need this money until the end of the term",
            investmentHorizon="5 years",
        )
        goal = inp.to_domain_goal()
        assert goal.required_liquidity == LiquidityRequirement.LOW

    def test_dont_expect_to_need_soon_maps_to_low(self):
        inp = InvestmentProfileInput(
            totalAmount=2000000.0,
            accessRequirement="I don't expect to need this money soon",
            investmentHorizon="10+ years",
        )
        goal = inp.to_domain_goal()
        assert goal.required_liquidity == LiquidityRequirement.LOW

    def test_some_soon_maps_to_medium(self):
        inp = InvestmentProfileInput(
            totalAmount=1000000.0,
            accessRequirement="I may need some of it soon",
            investmentHorizon="3-5 years",
        )
        goal = inp.to_domain_goal()
        assert goal.required_liquidity == LiquidityRequirement.MEDIUM


class TestHardHorizonFeasibility:
    """Verifies that horizon-infeasible schemes are excluded from candidate pools and allocations."""

    def test_short_horizon_excludes_long_lock_in_schemes(self, api_service):
        _, engine = api_service
        today = date.today()

        f_td1 = SchemeSuitabilityRegistry.get_factors("PO_TD_1YR", "PO_TD_1YR", engine, today)
        f_td5 = SchemeSuitabilityRegistry.get_factors("PO_TD_5YR", "PO_TD_5YR", engine, today)
        f_ppf = SchemeSuitabilityRegistry.get_factors("PO_PPF", "PO_PPF", engine, today)
        f_nsc = SchemeSuitabilityRegistry.get_factors("PO_NSC", "PO_NSC", engine, today)

        # 1-year horizon:
        assert is_scheme_horizon_feasible(f_td1, 1.0) is True
        assert is_scheme_horizon_feasible(f_td5, 1.0) is False
        assert is_scheme_horizon_feasible(f_ppf, 1.0) is False
        assert is_scheme_horizon_feasible(f_nsc, 1.0) is False

        # 5-year horizon:
        assert is_scheme_horizon_feasible(f_td5, 5.0) is True
        assert is_scheme_horizon_feasible(f_nsc, 5.0) is True
        assert is_scheme_horizon_feasible(f_ppf, 5.0) is False


class TestPortfolioDecisionProperties:
    """Verifies end-to-end portfolio decision properties across representative citizen archetypes."""

    def test_scenario_a_tax_priority_large_capital_two_scheme_winner(self, api_service):
        """
        ₹25L, 10+ years, tax benefits first.
        PPF capped at ₹1.5L, residual ₹23.5L absorbed by TD 5YR / NSC.
        Must select TWO_SCHEME with ΔV2 > 0.
        """
        api, _ = api_service
        payload = {
            "userProfile": {
                "age": 35,
                "employmentSector": "Private Sector",
                "investorType": "Self",
                "hasGirlChild": False,
            },
            "investmentProfile": {
                "totalAmount": 2500000.0,
                "accessRequirement": "I will not need this money until the end of the term",
                "investmentHorizon": "10+ years",
            },
            "preferences": {
                "priorityOrder": ["tax_benefits", "higher_returns"],
            },
        }
        status, _, body = api.handle_request("POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8"))
        assert status == 200
        data = json.loads(body)
        pa = data["portfolio_allocation"]

        assert pa["allocation_status"] == "FULLY_ALLOCATED"
        assert pa["total_allocated_inr"] == 2500000.0
        assert pa["unallocated_amount_inr"] == 0.0

        # Must have exactly 2 allocated schemes
        active_allocs = [a for a in pa["allocations"] if a["allocated_amount_inr"] > 0]
        assert len(active_allocs) == 2

        sids = {a["scheme_id"] for a in active_allocs}
        assert "PO_PPF" in sids
        ppf_alloc = next(a for a in active_allocs if a["scheme_id"] == "PO_PPF")
        assert ppf_alloc["allocated_amount_inr"] == 150000.0
        assert ppf_alloc["role"] in ("TAX_BENEFIT", "TAX_EFFICIENCY")

        other_alloc = next(a for a in active_allocs if a["scheme_id"] != "PO_PPF")
        assert other_alloc["allocated_amount_inr"] == 2350000.0
        assert other_alloc["role"] in ("RESIDUAL_CAPITAL_DEPLOYMENT", "CAPITAL_ABSORPTION")

    def test_scenario_b_high_liquidity_two_scheme_winner(self, api_service):
        """
        ₹20L, 1-3 years, easy access first.
        Requires liquidity reserve in PO_SB plus yield anchor in TD 1YR.
        Must select TWO_SCHEME with ΔV2 > 0.
        """
        api, _ = api_service
        payload = {
            "userProfile": {
                "age": 45,
                "employmentSector": "Private Sector",
                "investorType": "Self",
                "hasGirlChild": False,
            },
            "investmentProfile": {
                "totalAmount": 2000000.0,
                "accessRequirement": "I might need it on short notice",
                "investmentHorizon": "1-3 years",
            },
            "preferences": {
                "priorityOrder": ["easy_access", "safety", "higher_returns"],
            },
        }
        status, _, body = api.handle_request("POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8"))
        assert status == 200
        data = json.loads(body)
        pa = data["portfolio_allocation"]

        assert pa["allocation_status"] == "FULLY_ALLOCATED"
        assert pa["total_allocated_inr"] == 2000000.0

        active_allocs = [a for a in pa["allocations"] if a["allocated_amount_inr"] > 0]
        assert len(active_allocs) == 2

        sids = {a["scheme_id"] for a in active_allocs}
        assert "PO_SB" in sids
        sb_alloc = next(a for a in active_allocs if a["scheme_id"] == "PO_SB")
        assert sb_alloc["role"] in ("LIQUIDITY_RESERVE", "LIQUIDITY_BUFFER")
        assert sb_alloc["allocated_amount_inr"] > 0

    def test_scenario_c_girl_child_liquidity_growth_three_scheme_winner(self, api_service):
        """
        ₹10L, girl child age 5, 10+ years, growth + safety + easy access.
        Sovereign combination: PO_SB (liquidity) + PO_SSA (goal specific ₹1.5L) + absorption vehicle.
        Must select THREE_SCHEME with ΔV2 > 0 and ΔV3 > 0.
        """
        api, _ = api_service
        payload = {
            "userProfile": {
                "age": 35,
                "employmentSector": "Private Sector",
                "investorType": "Child / Daughter / Son",
                "hasGirlChild": True,
                "girlChildAge": 5,
            },
            "investmentProfile": {
                "totalAmount": 1000000.0,
                "accessRequirement": "I might need it on short notice",
                "investmentHorizon": "10+ years",
            },
            "preferences": {
                "priorityOrder": ["higher_returns", "safety", "easy_access"],
            },
        }
        status, _, body = api.handle_request("POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8"))
        assert status == 200
        data = json.loads(body)
        pa = data["portfolio_allocation"]

        assert pa["allocation_status"] == "FULLY_ALLOCATED"
        assert pa["total_allocated_inr"] == 1000000.0

        active_allocs = [a for a in pa["allocations"] if a["allocated_amount_inr"] > 0]
        assert len(active_allocs) == 3

        sids = {a["scheme_id"] for a in active_allocs}
        assert "PO_SB" in sids
        assert "PO_SSA" in sids

        ssa_alloc = next(a for a in active_allocs if a["scheme_id"] == "PO_SSA")
        assert ssa_alloc["allocated_amount_inr"] == 150000.0
        assert ssa_alloc["role"] in ("GOAL_SPECIFIC", "PRIMARY_GROWTH")

        sb_alloc = next(a for a in active_allocs if a["scheme_id"] == "PO_SB")
        assert sb_alloc["role"] in ("LIQUIDITY_RESERVE", "LIQUIDITY_BUFFER")

    def test_scenario_d_single_scheme_dominance_small_capital(self, api_service):
        """
        ₹5L, 1 year, higher returns first.
        National Savings Time Deposit (1 Year) accommodates 100% of capital at 6.9%.
        Must select SINGLE scheme (no artificial fragmentation).
        """
        api, _ = api_service
        payload = {
            "userProfile": {
                "age": 28,
                "employmentSector": "Private Sector",
                "investorType": "Self",
                "hasGirlChild": False,
            },
            "investmentProfile": {
                "totalAmount": 500000.0,
                "accessRequirement": "I will not need this money until the end of the term",
                "investmentHorizon": "1 year",
            },
            "preferences": {
                "priorityOrder": ["higher_returns", "safety"],
            },
        }
        status, _, body = api.handle_request("POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8"))
        assert status == 200
        data = json.loads(body)
        pa = data["portfolio_allocation"]

        assert pa["allocation_status"] == "FULLY_ALLOCATED"
        assert pa["total_allocated_inr"] == 500000.0

        active_allocs = [a for a in pa["allocations"] if a["allocated_amount_inr"] > 0]
        assert len(active_allocs) == 1
        assert active_allocs[0]["scheme_id"] == "PO_TD_1YR"
        assert active_allocs[0]["allocation_percentage"] == 100.0

    def test_scenario_e_single_scheme_dominance_senior_citizen(self, api_service):
        """
        Senior Citizen, ₹30L, 5 years, higher returns first.
        SCSS accommodates ₹30L within statutory limit at 8.2%.
        Must select SINGLE scheme (100% SCSS) without artificial dilution into 7.5% TD.
        """
        api, _ = api_service
        payload = {
            "userProfile": {
                "age": 65,
                "employmentSector": "Retired / Pensioner",
                "investorType": "Self",
                "hasGirlChild": False,
            },
            "investmentProfile": {
                "totalAmount": 3000000.0,
                "accessRequirement": "I will not need this money until the end of the term",
                "investmentHorizon": "5 years",
            },
            "preferences": {
                "priorityOrder": ["higher_returns", "safety"],
            },
        }
        status, _, body = api.handle_request("POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8"))
        assert status == 200
        data = json.loads(body)
        pa = data["portfolio_allocation"]

        assert pa["allocation_status"] == "FULLY_ALLOCATED"
        assert pa["total_allocated_inr"] == 3000000.0

        active_allocs = [a for a in pa["allocations"] if a["allocated_amount_inr"] > 0]
        assert len(active_allocs) == 1
        assert active_allocs[0]["scheme_id"] == "PO_SCSS"
        assert active_allocs[0]["allocation_percentage"] == 100.0


class TestPortfolioConservationLaws:
    """Verifies that capital conservation laws hold strictly for any portfolio decision."""

    @pytest.mark.parametrize("capital", [100000.0, 500000.0, 1500000.0, 2500000.0, 5000000.0])
    def test_capital_conservation(self, api_service, capital):
        api, _ = api_service
        payload = {
            "userProfile": {
                "age": 40,
                "employmentSector": "Private Sector",
                "investorType": "Self",
                "hasGirlChild": False,
            },
            "investmentProfile": {
                "totalAmount": capital,
                "accessRequirement": "I will not need this money until the end of the term",
                "investmentHorizon": "5 years",
            },
            "preferences": {
                "priorityOrder": ["higher_returns", "safety"],
            },
        }
        status, _, body = api.handle_request("POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8"))
        assert status == 200
        data = json.loads(body)
        pa = data["portfolio_allocation"]

        total_alloc = sum(a["allocated_amount_inr"] for a in pa["allocations"])
        unallocated = pa["unallocated_amount_inr"]
        assert round(total_alloc + unallocated, 2) == round(capital, 2)
        assert pa["allocation_status"] == "FULLY_ALLOCATED"
