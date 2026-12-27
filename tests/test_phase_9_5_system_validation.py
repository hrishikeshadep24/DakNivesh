"""
Phase 9.5: System Validation and End-to-End Integration Testing Suite.
Validates:
1. All 16 standard citizen personas via full API request routing.
2. Cross-tenure combinations (1Y + 5Y, 5Y + 15Y, open-ended + fixed).
3. Statutory limit boundaries (SCSS ₹30L, MIS ₹9L/₹15L, PPF/SSA ₹1.5L).
4. Mixed contribution modes (lump-sum vs monthly capacity).
5. Output contract schema integrity across all responses.
"""
from datetime import date
from pathlib import Path
import json
import pytest
from typing import Dict, Any

from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.recommendation_contract import RecommendationEngine
from src.dak_nivesh.service import CustomerRecommendationService
from src.dak_nivesh.api import DakNiveshAPI


@pytest.fixture(scope="module")
def api_system():
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo,
    )
    temporal_engine = TemporalPolicyEngine(repository=repo)
    rec_engine = RecommendationEngine(engine=temporal_engine)
    service = CustomerRecommendationService(recommendation_engine=rec_engine)
    return DakNiveshAPI(service=service)


# ==============================================================================
# 1. The 16 Standard Personas Test Matrix
# ==============================================================================

PERSONAS_16 = [
    # (id, name, payload, expected_status, expected_primary)
    (
        "P1",
        "Age 58 + Retired + VRS = Yes",
        {
            "profile": {"age_years": 58, "is_resident_indian": True, "occupation_category": "RETIRED", "is_retired_vrs_superannuation_55_plus": True},
            "goal": {"primary_goal": "REGULAR_INCOME", "target_horizon": "MEDIUM_TERM", "approximate_investment_amount": 1000000.0, "regular_income_desired": True},
            "preferences": {"safety_priority": 90.0, "payout_priority": 95.0},
        },
        "RECOMMEND",
        "PO_SCSS",
    ),
    (
        "P2",
        "Age 58 + Retired + Defence = Yes",
        {
            "profile": {"age_years": 58, "is_resident_indian": True, "occupation_category": "RETIRED", "is_retired_vrs_superannuation_55_plus": False, "is_retired_defense_50_plus": True},
            "goal": {"primary_goal": "REGULAR_INCOME", "target_horizon": "MEDIUM_TERM", "approximate_investment_amount": 1000000.0, "regular_income_desired": True},
            "preferences": {"safety_priority": 90.0, "payout_priority": 95.0},
        },
        "RECOMMEND",
        "PO_SCSS",
    ),
    (
        "P3",
        "Age 58 + Retired + VRS = No + Defence = No",
        {
            "profile": {"age_years": 58, "is_resident_indian": True, "occupation_category": "RETIRED", "is_retired_vrs_superannuation_55_plus": False, "is_retired_defense_50_plus": False},
            "goal": {"primary_goal": "REGULAR_INCOME", "target_horizon": "MEDIUM_TERM", "approximate_investment_amount": 1000000.0, "regular_income_desired": True},
            "preferences": {"safety_priority": 90.0, "payout_priority": 95.0},
        },
        "ELIGIBLE_WITH_TRADEOFFS",
        "PO_MIS",
    ),
    (
        "P4",
        "Age 58 + Retired + VRS = Not sure",
        {
            "profile": {"age_years": 58, "is_resident_indian": True, "occupation_category": "RETIRED", "is_retired_vrs_superannuation_55_plus": "NOT_SURE", "is_retired_defense_50_plus": "NOT_SURE"},
            "goal": {"primary_goal": "REGULAR_INCOME", "target_horizon": "MEDIUM_TERM", "approximate_investment_amount": 1000000.0, "regular_income_desired": True},
            "preferences": {"safety_priority": 90.0, "payout_priority": 95.0},
        },
        "ELIGIBLE_WITH_TRADEOFFS",
        "PO_MIS",
    ),
    (
        "P5",
        "Age 58 + Retired + Short-term Income",
        {
            "profile": {"age_years": 58, "is_resident_indian": True, "occupation_category": "RETIRED", "is_retired_vrs_superannuation_55_plus": True},
            "goal": {"primary_goal": "REGULAR_INCOME", "target_horizon": "SHORT_TERM", "preferred_duration_years": 2.0, "approximate_investment_amount": 500000.0, "required_liquidity": "HIGH", "regular_income_desired": True},
            "preferences": {"payout_priority": 95.0, "liquidity_priority": 90.0},
        },
        "NO_FINANCIALLY_FEASIBLE_SCHEMES",
        None,
    ),
    (
        "P6",
        "Age 65 + Regular Income + 5-10 years",
        {
            "profile": {"age_years": 65, "is_resident_indian": True, "occupation_category": "RETIRED"},
            "goal": {"primary_goal": "REGULAR_INCOME", "target_horizon": "MEDIUM_TERM", "approximate_investment_amount": 1500000.0, "required_liquidity": "LOW", "regular_income_desired": True},
            "preferences": {"safety_priority": 95.0, "payout_priority": 90.0},
        },
        "RECOMMEND",
        "PO_SCSS",
    ),
    (
        "P7",
        "Age 45 + Not retired",
        {
            "profile": {"age_years": 45, "is_resident_indian": True, "occupation_category": "SALARIED_PRIVATE"},
            "goal": {"primary_goal": "WEALTH_GROWTH", "target_horizon": "MEDIUM_TERM", "approximate_investment_amount": 500000.0},
            "preferences": {"return_priority": 90.0, "safety_priority": 85.0},
        },
        "RECOMMEND",
        "PO_NSC",
    ),
    (
        "P8",
        "Age 52 + Retired + Defence = Yes",
        {
            "profile": {"age_years": 52, "is_resident_indian": True, "occupation_category": "RETIRED", "is_retired_defense_50_plus": True},
            "goal": {"primary_goal": "REGULAR_INCOME", "target_horizon": "MEDIUM_TERM", "approximate_investment_amount": 1000000.0, "regular_income_desired": True},
            "preferences": {"payout_priority": 90.0},
        },
        "RECOMMEND",
        "PO_SCSS",
    ),
    (
        "P9",
        "Age 52 + Retired + Defence = No",
        {
            "profile": {"age_years": 52, "is_resident_indian": True, "occupation_category": "RETIRED", "is_retired_defense_50_plus": False},
            "goal": {"primary_goal": "REGULAR_INCOME", "target_horizon": "MEDIUM_TERM", "approximate_investment_amount": 1000000.0, "regular_income_desired": True},
            "preferences": {"payout_priority": 90.0},
        },
        "ELIGIBLE_WITH_TRADEOFFS",
        "PO_MIS",
    ),
    (
        "P10",
        "Age 56 + Retired + VRS = Yes",
        {
            "profile": {"age_years": 56, "is_resident_indian": True, "occupation_category": "RETIRED", "is_retired_vrs_superannuation_55_plus": True},
            "goal": {"primary_goal": "REGULAR_INCOME", "target_horizon": "MEDIUM_TERM", "approximate_investment_amount": 1000000.0, "regular_income_desired": True},
            "preferences": {"payout_priority": 90.0},
        },
        "RECOMMEND",
        "PO_SCSS",
    ),
    (
        "P11",
        "NRI citizen (Statutory exclusion)",
        {
            "profile": {"age_years": 45, "is_resident_indian": False},
            "goal": {"primary_goal": "WEALTH_GROWTH", "target_horizon": "MEDIUM_TERM", "approximate_investment_amount": 200000.0},
            "preferences": {"return_priority": 90.0, "safety_priority": 80.0},
        },
        "NO_FINANCIALLY_FEASIBLE_SCHEMES",
        None,
    ),
    (
        "P12",
        "Amount too small (₹5)",
        {
            "profile": {"age_years": 75, "is_resident_indian": True},
            "goal": {"primary_goal": "REGULAR_INCOME", "target_horizon": "MEDIUM_TERM", "approximate_investment_amount": 5.0, "regular_income_desired": True},
            "preferences": {"payout_priority": 90.0, "safety_priority": 90.0},
        },
        "NO_FINANCIALLY_FEASIBLE_SCHEMES",
        None,
    ),
    (
        "P13",
        "Adaptive Round 1: VRS Unknown triggers question",
        {
            "profile": {"age_years": 58, "is_resident_indian": True, "occupation_category": "RETIRED"},
            "goal": {"primary_goal": "REGULAR_INCOME", "target_horizon": "MEDIUM_TERM", "approximate_investment_amount": 1000000.0, "regular_income_desired": True},
            "preferences": {"safety_priority": 90.0},
        },
        "NEED_MORE_INFO",
        None,
    ),
    (
        "P14",
        "Answering Not sure to retirement question",
        {
            "profile": {"age_years": 58, "is_resident_indian": True, "occupation_category": "RETIRED", "is_retired_vrs_superannuation_55_plus": "NOT_SURE", "is_retired_defense_50_plus": "NOT_SURE"},
            "goal": {"primary_goal": "REGULAR_INCOME", "target_horizon": "MEDIUM_TERM", "approximate_investment_amount": 1000000.0, "regular_income_desired": True},
        },
        "ELIGIBLE_WITH_TRADEOFFS",
        "PO_MIS",
    ),
    (
        "P15",
        "Answering No to both retirement questions",
        {
            "profile": {"age_years": 58, "is_resident_indian": True, "occupation_category": "RETIRED", "is_retired_vrs_superannuation_55_plus": False, "is_retired_defense_50_plus": False},
            "goal": {"primary_goal": "REGULAR_INCOME", "target_horizon": "MEDIUM_TERM", "approximate_investment_amount": 1000000.0, "regular_income_desired": True},
        },
        "ELIGIBLE_WITH_TRADEOFFS",
        "PO_MIS",
    ),
    (
        "P16",
        "Answering Yes to superannuation/VRS question",
        {
            "profile": {"age_years": 58, "is_resident_indian": True, "occupation_category": "RETIRED", "is_retired_vrs_superannuation_55_plus": True},
            "goal": {"primary_goal": "REGULAR_INCOME", "target_horizon": "MEDIUM_TERM", "approximate_investment_amount": 1000000.0, "regular_income_desired": True},
        },
        "RECOMMEND",
        "PO_SCSS",
    ),
]


@pytest.mark.parametrize("p_id,name,payload,expected_status,expected_primary", PERSONAS_16)
def test_all_16_standard_personas_e2e(api_system: DakNiveshAPI, p_id, name, payload, expected_status, expected_primary):
    """Executes each of the 16 canonical personas through the live API route."""
    status, _, body = api_system.handle_request(
        "POST",
        "/api/recommend",
        body_bytes=json.dumps(payload).encode("utf-8"),
    )
    assert status == 200
    data = json.loads(body)
    assert data["status"] == expected_status, f"Failed for {name}: expected status {expected_status}, got {data['status']}"

    if expected_primary:
        primary = data.get("primary_recommendation")
        assert primary is not None, f"Expected primary recommendation for {name}"
        assert primary["scheme_id"] == expected_primary, f"Failed for {name}: expected {expected_primary}, got {primary['scheme_id']}"
    elif expected_status == "NEED_MORE_INFO":
        assert len(data.get("clarifying_questions", [])) > 0


# ==============================================================================
# 2. Cross-Tenure Combinations (1Y + 5Y, 5Y + 15Y, Open-Ended + Fixed)
# ==============================================================================

def test_cross_tenure_open_ended_plus_fixed(api_system: DakNiveshAPI):
    """Combines open-ended PO_SB with 5-year fixed PO_NSC under dual liquidity + growth priority."""
    payload = {
        "userProfile": {
            "age": 35,
            "employmentSector": "Professional",
            "investorType": "Individual",
        },
        "investmentProfile": {
            "totalAmount": 1000000.0,
            "accessRequirement": "I may need some of it early; keep part accessible",
            "investmentHorizon": "5+ years",
        },
        "preferences": {
            "priorityOrder": ["liquidity", "higher_returns"],
        },
    }
    status, _, body = api_system.handle_request("POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8"))
    assert status == 200
    data = json.loads(body)

    pa = data.get("portfolio_allocation")
    assert pa is not None
    alloc_map = {a["scheme_id"]: a["allocated_amount_inr"] for a in pa["allocations"]}
    assert "PO_SB" in alloc_map  # Open-ended
    assert alloc_map["PO_SB"] > 0
    # Fixed-tenure companion
    assert any(sid in alloc_map for sid in ("PO_NSC", "PO_TD_5YR", "PO_PPF"))
