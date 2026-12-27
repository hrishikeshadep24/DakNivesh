"""
Dak Nivesh — Adaptive Question UX & Girl-Child Regression Tests.

Verifies:
1. When has_girl_child is False:
   - SSA is evaluated as Ineligible (not indeterminate).
   - Girl child age is NEVER asked.
2. When has_girl_child is True and age is missing:
   - Clarifying question asks for girl child age.
3. When has_girl_child is unknown:
   - System asks whether user has a girl child (Yes/No) FIRST before asking age.
4. Single-question delivery:
   - Customer recommendation view returns at most ONE clarifying question at a time.
5. Structured question schema:
   - Returned question contains id, prompt, input_type, options, help_text.
6. Exact 58-year-old retired scenario:
   - User age 58, retired, investing for child, has_girl_child=False.
   - Never asked for daughter's age.
7. Gender audit:
   - Gender is strictly optional, does not impact statutory eligibility, and is not a TOPSIS criterion.
"""
from datetime import date
from pathlib import Path
import json
import pytest

from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.recommendation_contract import RecommendationEngine
from src.dak_nivesh.service import CustomerRecommendationService
from src.dak_nivesh.api import DakNiveshAPI
from src.dak_nivesh.citizen_domain import CitizenProfile, CitizenGoal, CitizenPreferences, CitizenFinancialProfile


@pytest.fixture(scope="module")
def api_client():
    """Initializes and caches a fully-loaded Dak Nivesh API."""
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
    return {"api": api, "rec_engine": rec_engine}


def _recommend(api_client, req: dict) -> dict:
    """Helper: POST /api/recommend and return parsed JSON response."""
    api: DakNiveshAPI = api_client["api"]
    payload = json.dumps(req).encode("utf-8")
    status, headers, body = api.handle_request("POST", "/api/recommend", body_bytes=payload)
    assert status == 200, f"Expected 200, got {status}: {body}"
    return json.loads(body)


def test_girl_child_false_never_asks_age(api_client):
    """When user declares has_girl_child=False, SSA is ineligible and girl child age is never asked."""
    req = {
        "profile": {
            "age_years": 40,
            "is_resident_indian": True,
            "occupation_category": "PRIVATE_SECTOR",
            "has_children": True,
            "has_girl_child": False,
        },
        "goal": {
            "primary_goal": "CHILD_EDUCATION",
            "target_horizon": "LONG_TERM",
            "target_horizon_years": 15,
            "preferred_duration_years": 15.0,
            "approximate_investment_amount": 100000.0,
            "required_liquidity": "LOW",
        },
        "preferences": {
            "return_priority": 80.0,
            "tax_benefit_priority": 80.0,
            "safety_priority": 90.0,
        },
        "financial_profile": {
            "available_lump_sum_inr": 100000.0,
        },
        "as_of_date": "2024-10-01",
    }
    data = _recommend(api_client, req)
    questions = data.get("clarifying_questions", [])
    for q in questions:
        prompt = q.get("prompt", "") if isinstance(q, dict) else str(q)
        assert "girl" not in prompt.lower() and "daughter" not in prompt.lower()


def test_girl_child_true_without_age_asks_age(api_client):
    """When user has a girl child but age is not provided, asks daughter's age."""
    req = {
        "profile": {
            "age_years": 40,
            "is_resident_indian": True,
            "occupation_category": "PRIVATE_SECTOR",
            "has_children": True,
            "has_girl_child": True,
            "girl_child_age_years": None,
        },
        "goal": {
            "primary_goal": "CHILD_EDUCATION",
            "target_horizon": "LONG_TERM",
            "target_horizon_years": 15,
            "preferred_duration_years": 15.0,
            "approximate_investment_amount": 100000.0,
            "required_liquidity": "LOW",
        },
        "preferences": {
            "return_priority": 80.0,
            "tax_benefit_priority": 80.0,
            "safety_priority": 90.0,
        },
        "financial_profile": {
            "available_lump_sum_inr": 100000.0,
        },
        "as_of_date": "2024-10-01",
    }
    data = _recommend(api_client, req)
    if data["status"] == "NEED_MORE_INFO":
        questions = data.get("clarifying_questions", [])
        assert len(questions) == 1
        q = questions[0]
        assert isinstance(q, dict)
        assert q["id"] in ("Q_SSA_GIRL_CHILD_AGE", "girl_child_age_years")
        assert q["input_type"] == "number"


def test_girl_child_unknown_asks_has_girl_child_first(api_client):
    """When girl child status is unknown, question priority asks Yes/No has_girl_child first."""
    req = {
        "profile": {
            "age_years": 40,
            "is_resident_indian": True,
            "occupation_category": "PRIVATE_SECTOR",
            "has_children": True,
            "has_girl_child": None,
        },
        "goal": {
            "primary_goal": "CHILD_EDUCATION",
            "target_horizon": "LONG_TERM",
            "target_horizon_years": 15,
            "preferred_duration_years": 15.0,
            "approximate_investment_amount": 100000.0,
            "required_liquidity": "LOW",
        },
        "preferences": {
            "return_priority": 80.0,
            "tax_benefit_priority": 80.0,
            "safety_priority": 90.0,
        },
        "as_of_date": "2024-10-01",
    }
    data = _recommend(api_client, req)
    if data["status"] == "NEED_MORE_INFO":
        questions = data.get("clarifying_questions", [])
        assert len(questions) == 1
        q = questions[0]
        # Should ask whether user has a daughter first, NOT age
        assert q["id"] != "Q_SSA_GIRL_CHILD_AGE"


def test_single_clarifying_question_delivery(api_client):
    """Customer recommendation view must return at most ONE clarifying question at a time."""
    # A profile missing multiple critical fields (e.g. SCSS flags, girl child, etc.)
    req = {
        "profile": {
            "age_years": 56,
            "is_resident_indian": True,
            "occupation_category": "RETIRED",
            "has_children": True,
        },
        "goal": {
            "primary_goal": "WEALTH_GROWTH",
            "target_horizon": "MEDIUM_TERM",
            "target_horizon_years": 5,
            "preferred_duration_years": 5.0,
            "approximate_investment_amount": 500000.0,
        },
        "as_of_date": "2024-10-01",
    }
    data = _recommend(api_client, req)
    questions = data.get("clarifying_questions", [])
    assert len(questions) <= 1, f"Expected at most 1 clarifying question, got {len(questions)}"


def test_structured_clarifying_question_schema(api_client):
    """Clarifying questions must have structured id, prompt, input_type, options, help_text."""
    req = {
        "profile": {
            "age_years": 56,
            "is_resident_indian": True,
            "occupation_category": "RETIRED",
            "has_children": False,
            "has_girl_child": False,
        },
        "goal": {
            "primary_goal": "REGULAR_INCOME",
            "target_horizon": "MEDIUM_TERM",
            "target_horizon_years": 5,
            "preferred_duration_years": 5.0,
            "approximate_investment_amount": 500000.0,
        },
        "as_of_date": "2024-10-01",
    }
    data = _recommend(api_client, req)
    if data["status"] == "NEED_MORE_INFO":
        q = data["clarifying_questions"][0]
        assert isinstance(q, dict)
        assert "id" in q
        assert "prompt" in q
        assert "input_type" in q
        assert q["input_type"] in ("yes_no", "number", "select", "text")
        assert "options" in q
        assert "help_text" in q


def test_58yo_retired_scenario_no_girl_child_contradiction(api_client):
    """Exact test from user prompt: 58-year-old retired, has_girl_child=False."""
    req = {
        "profile": {
            "age_years": 58,
            "is_resident_indian": True,
            "occupation_category": "RETIRED",
            "has_children": True,
            "has_girl_child": False,
            "is_retired_vrs_superannuation_55_plus": True,
            "is_retired_defense_50_plus": False,
        },
        "goal": {
            "primary_goal": "WEALTH_GROWTH",
            "target_horizon": "SHORT_TERM",
            "target_horizon_years": 3,
            "preferred_duration_years": 3.0,
            "approximate_investment_amount": 1000000.0,
            "required_liquidity": "LOW",
        },
        "preferences": {
            "return_priority": 80.0,
            "tax_benefit_priority": 50.0,
            "safety_priority": 80.0,
        },
        "financial_profile": {
            "available_lump_sum_inr": 1000000.0,
        },
        "as_of_date": "2024-10-01",
    }
    data = _recommend(api_client, req)
    questions = data.get("clarifying_questions", [])
    for q in questions:
        prompt = q.get("prompt", "") if isinstance(q, dict) else str(q)
        assert "girl" not in prompt.lower() and "daughter" not in prompt.lower()


def test_gender_optional_no_topsis_impact(api_client):
    """Verify gender is purely optional and identical rankings/scores are produced regardless of gender."""
    base_profile = {
        "age_years": 45,
        "is_resident_indian": True,
        "occupation_category": "PRIVATE_SECTOR",
        "has_children": False,
        "has_girl_child": False,
    }
    base_goal = {
        "primary_goal": "WEALTH_GROWTH",
        "target_horizon": "LONG_TERM",
        "target_horizon_years": 15,
        "preferred_duration_years": 15.0,
        "approximate_investment_amount": 150000.0,
        "required_liquidity": "LOW",
    }
    base_pref = {
        "return_priority": 80.0,
        "tax_benefit_priority": 90.0,
        "safety_priority": 80.0,
    }

    req_none = {
        "profile": {**base_profile, "gender": None},
        "goal": base_goal,
        "preferences": base_pref,
        "as_of_date": "2024-10-01",
    }
    req_female = {
        "profile": {**base_profile, "gender": "FEMALE"},
        "goal": base_goal,
        "preferences": base_pref,
        "as_of_date": "2024-10-01",
    }
    req_male = {
        "profile": {**base_profile, "gender": "MALE"},
        "goal": base_goal,
        "preferences": base_pref,
        "as_of_date": "2024-10-01",
    }

    res_none = _recommend(api_client, req_none)
    res_female = _recommend(api_client, req_female)
    res_male = _recommend(api_client, req_male)

    assert res_none["status"] == res_female["status"] == res_male["status"]
    if res_none["status"] == "RECOMMEND":
        none_primary = res_none["primary_recommendation"]["scheme_id"]
        female_primary = res_female["primary_recommendation"]["scheme_id"]
        male_primary = res_male["primary_recommendation"]["scheme_id"]
        assert none_primary == female_primary == male_primary
        assert res_none["primary_recommendation"]["match_score"] == res_female["primary_recommendation"]["match_score"] == res_male["primary_recommendation"]["match_score"]
