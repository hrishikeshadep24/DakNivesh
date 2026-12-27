"""
Tests for the New User Profile, Investment Profile, and Priorities Input Model.
Validates:
1. CASE 1: 35yo, Private, Girl child=yes (age 8), ₹10,00,000, May need some money, 10+ yrs,
   Priorities: returns > safety > long-term growth > liquidity.
2. CASE 2: User without a girl child (hasGirlChild=False).
3. CASE 3: User who is investing only for themselves (investorType=myself).
4. CASE 4: Very small investment amount.
5. Strict validation:
   - Age sensible (10 <= age <= 120)
   - Total amount is positive (> 0)
   - girlChildAge required only when hasGirlChild = true
   - priorityOrder contains only valid priorities
   - No duplicate priorities in priorityOrder
   - Required fields are present
6. Important logic:
   - investorType = child does NOT force Sukanya
   - purpose / general savings does NOT directly determine recommendation
   - priorityOrder strictly preserves relative weights: returns > safety > long-term growth > liquidity
   - camelCase and snake_case interchangeable support
   - Backward compatibility: legacy profile/goal still supported
"""
import json
import pytest
from pathlib import Path
from pydantic import ValidationError

from src.dak_nivesh.api import (
    DakNiveshAPI,
    UserProfileInput,
    InvestmentProfileInput,
    PreferencesInput,
    RecommendationRequest,
    VALID_PRIORITY_KEYS,
)
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.recommendation_contract import RecommendationEngine
from src.dak_nivesh.service import CustomerRecommendationService


@pytest.fixture(scope="module")
def api_instance():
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
    return api


# =====================================================================
# REQUIRED CORE CASES FROM USER SPECIFICATION
# =====================================================================

def test_case_1_parent_with_girl_child_ten_lakhs(api_instance: DakNiveshAPI):
    """
    CASE 1:
    35-year-old
    Private
    Girl child = yes
    Girl child age = 8
    ₹10,00,000
    May need some money but not all
    10+ years
    Priorities: returns > safety > long-term growth > liquidity
    """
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
            "accessRequirement": "May need some money but not all",
            "investmentHorizon": "10+ years",
        },
        "preferences": {
            "selectedNeeds": ["higher_returns", "safety", "long_term_growth", "liquidity"],
            "priorityOrder": ["higher_returns", "safety", "long_term_growth", "liquidity"],
        },
    }

    # Verify Pydantic parsing and validation
    req = RecommendationRequest(**payload)
    assert req.user_profile is not None
    assert req.user_profile.age == 35
    assert req.user_profile.employment_sector == "PRIVATE"
    assert req.user_profile.investor_type == "CHILD"
    assert req.user_profile.has_girl_child is True
    assert req.user_profile.girl_child_age == 8

    assert req.investment_profile is not None
    assert req.investment_profile.total_amount == 1000000.0

    domain_prefs = req.get_domain_preferences()
    assert domain_prefs is not None
    # Verify strict priority ordering: returns > safety > long-term growth > liquidity
    assert domain_prefs.return_priority > domain_prefs.safety_priority
    assert domain_prefs.safety_priority > domain_prefs.duration_priority
    assert domain_prefs.duration_priority > domain_prefs.liquidity_priority

    # Verify API invocation returns 200 OK
    status, headers, body = api_instance.handle_request(
        "POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8")
    )
    assert status == 200
    res = json.loads(body)
    assert res["status"] == "RECOMMEND"
    assert res["primary_recommendation"] is not None


def test_case_2_user_without_girl_child(api_instance: DakNiveshAPI):
    """
    CASE 2:
    User without a girl child.
    hasGirlChild = false, girlChildAge = None.
    """
    payload = {
        "userProfile": {
            "age": 42,
            "employmentSector": "Government",
            "investorType": "Myself",
            "hasGirlChild": False,
            "girlChildAge": None,
        },
        "investmentProfile": {
            "totalAmount": 500000.0,
            "accessRequirement": "I don't expect to need this money soon",
            "investmentHorizon": "5–10 years",
        },
        "preferences": {
            "priorityOrder": ["safety", "higher_returns"],
        },
    }

    req = RecommendationRequest(**payload)
    assert req.user_profile.has_girl_child is False
    assert req.user_profile.girl_child_age is None

    # Sukanya Samriddhi must NOT be eligible since no girl child exists
    domain_prof = req.get_domain_profile()
    assert domain_prof.girl_child_age_years is None

    status, headers, body = api_instance.handle_request(
        "POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8")
    )
    assert status == 200
    res = json.loads(body)
    assert res["status"] == "RECOMMEND"
    # Primary recommendation cannot be Sukanya
    assert res["primary_recommendation"]["scheme_id"] != "PO_SSA"


def test_case_3_user_investing_only_for_themselves(api_instance: DakNiveshAPI):
    """
    CASE 3:
    User who is investing only for themselves.
    investorType = "Myself".
    Context must be preserved without hard-filtering.
    """
    payload = {
        "userProfile": {
            "age": 28,
            "employmentSector": "Professional",
            "investorType": "Myself",
        },
        "investmentProfile": {
            "totalAmount": 150000.0,
            "accessRequirement": "I may need some of it, but I can keep the rest invested longer",
            "investmentHorizon": "3–5 years",
        },
        "preferences": {
            "priorityOrder": ["tax_benefits", "higher_returns", "safety"],
        },
    }

    req = RecommendationRequest(**payload)
    domain_prof = req.get_domain_profile()
    assert domain_prof.investor_type == "MYSELF"
    assert domain_prof.user_context["investor_type"] == "MYSELF"

    status, headers, body = api_instance.handle_request(
        "POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8")
    )
    assert status == 200
    res = json.loads(body)
    assert res["status"] == "RECOMMEND"


def test_case_4_very_small_investment_amount(api_instance: DakNiveshAPI):
    """
    CASE 4:
    Very small investment amount (e.g. ₹500).
    Validates total amount is positive.
    """
    payload = {
        "userProfile": {
            "age": 22,
            "employmentSector": "Student",
            "investorType": "General savings",
        },
        "investmentProfile": {
            "totalAmount": 500.0,
            "accessRequirement": "I may need most of it soon",
            "investmentHorizon": "1–3 years",
        },
        "preferences": {
            "priorityOrder": ["easy_access", "safety"],
        },
    }

    req = RecommendationRequest(**payload)
    assert req.investment_profile.total_amount == 500.0

    status, headers, body = api_instance.handle_request(
        "POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8")
    )
    assert status == 200
    res = json.loads(body)
    assert res["status"] in ("RECOMMEND", "NO_MATCH", "NEED_MORE_INFO")


# =====================================================================
# VALIDATION RULES TESTS
# =====================================================================

def test_validation_age_sensible():
    """Age must be an integer between 10 and 120."""
    # Under 10
    with pytest.raises(ValueError, match="Age must be a sensible value between 10 and 120"):
        UserProfileInput(age=9)

    # Over 120
    with pytest.raises(ValueError, match="Age must be a sensible value between 10 and 120"):
        UserProfileInput(age=121)

    # None
    with pytest.raises(ValueError):
        UserProfileInput(age=None)

    # Valid ages
    u1 = UserProfileInput(age=10)
    assert u1.age == 10
    u2 = UserProfileInput(age=60)
    assert u2.age == 60
    u3 = UserProfileInput(age=120)
    assert u3.age == 120


def test_validation_total_amount_positive():
    """Total amount must be positive (> 0)."""
    with pytest.raises(ValueError, match="total amount is positive"):
        InvestmentProfileInput(totalAmount=0.0)

    with pytest.raises(ValueError, match="total amount is positive"):
        InvestmentProfileInput(totalAmount=-100.0)

    with pytest.raises(ValueError):
        InvestmentProfileInput(totalAmount=None)

    # Positive amount passes
    inv = InvestmentProfileInput(totalAmount=1.0)
    assert inv.total_amount == 1.0


def test_validation_girl_child_age_dependency():
    """girlChildAge is required only when hasGirlChild = true."""
    # When hasGirlChild is true, girlChildAge cannot be None
    with pytest.raises(ValueError, match="girlChildAge is required when hasGirlChild is true"):
        UserProfileInput(age=30, hasGirlChild=True, girlChildAge=None)

    # When hasGirlChild is false, girlChildAge can be None
    u_no = UserProfileInput(age=30, hasGirlChild=False, girlChildAge=None)
    assert u_no.has_girl_child is False
    assert u_no.girl_child_age is None

    # When hasGirlChild is true and girlChildAge is provided, passes
    u_yes = UserProfileInput(age=30, hasGirlChild=True, girlChildAge=5)
    assert u_yes.has_girl_child is True
    assert u_yes.girl_child_age == 5


def test_validation_priority_order_valid_priorities():
    """priorityOrder contains only valid priorities."""
    # Invalid priority name
    with pytest.raises(ValueError, match="Invalid priority 'crypto_yield'"):
        PreferencesInput(priorityOrder=["higher_returns", "crypto_yield"])

    with pytest.raises(ValueError, match="Invalid priority 'real_estate'"):
        PreferencesInput(priorityOrder=["real_estate"])

    # All canonical keys are valid
    for pk in VALID_PRIORITY_KEYS:
        p = PreferencesInput(priorityOrder=[pk])
        assert len(p.priority_order) == 1


def test_validation_no_duplicate_priorities():
    """priorityOrder must not contain duplicate priorities."""
    with pytest.raises(ValueError, match="duplicate priority"):
        PreferencesInput(priorityOrder=["higher_returns", "safety", "higher_returns"])

    # Aliases mapping to same canonical key must also be detected as duplicates
    with pytest.raises(ValueError, match="duplicate priority"):
        PreferencesInput(priorityOrder=["higher_returns", "returns"])


def test_validation_required_fields_present(api_instance: DakNiveshAPI):
    """At least userProfile or profile must be present in request."""
    # Empty request
    payload = {}
    status, headers, body = api_instance.handle_request(
        "POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8")
    )
    assert status == 400
    res = json.loads(body)
    assert res["error_code"] == "INVALID_REQUEST"


# =====================================================================
# LOGIC TESTS: CONTEXT & WEIGHT PRESERVATION
# =====================================================================

def test_investor_type_child_does_not_force_sukanya(api_instance: DakNiveshAPI):
    """
    The backend must NOT interpret:
    investorType = child
    as:
    recommend Sukanya.
    Sukanya must not be chosen if another scheme matches the criteria better.
    """
    # User investing for child, but has NO girl child (e.g. boy child education)
    payload = {
        "userProfile": {
            "age": 35,
            "employmentSector": "Private",
            "investorType": "child",
            "hasGirlChild": False,
        },
        "investmentProfile": {
            "totalAmount": 150000.0,
            "investmentHorizon": "10+ years",
        },
        "preferences": {
            "priorityOrder": ["tax_benefits", "higher_returns"],
        },
    }
    status, headers, body = api_instance.handle_request(
        "POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8")
    )
    assert status == 200
    res = json.loads(body)
    # Sukanya is completely ineligible and not recommended
    assert res["primary_recommendation"]["scheme_id"] != "PO_SSA"


def test_priority_order_strictly_preserves_ranking():
    """
    priorityOrder must strictly preserve user's actual ordering:
    Rank 0 weight > Rank 1 weight > Rank 2 weight > Rank 3 weight.
    """
    pref = PreferencesInput(
        priorityOrder=["higher_returns", "safety", "long_term_growth", "easy_access"]
    )
    dp = pref.to_domain_preferences()

    assert dp.return_priority > dp.safety_priority
    assert dp.safety_priority > dp.duration_priority
    assert dp.duration_priority > dp.liquidity_priority

    # Unmentioned priorities receive 0.0 weight
    assert dp.tax_benefit_priority == 0.0
    assert dp.payout_priority == 0.0
    assert dp.goal_alignment_priority == 0.0
    assert dp.flexibility_priority == 0.0


def test_camel_case_and_snake_case_interchangeable():
    """Both camelCase and snake_case request models parse identically."""
    camel = {
        "userProfile": {
            "age": 40,
            "employmentSector": "Private",
            "investorType": "Myself",
            "hasGirlChild": True,
            "girlChildAge": 7,
        },
        "investmentProfile": {
            "totalAmount": 200000.0,
            "accessRequirement": "low",
            "investmentHorizon": "5_to_10_years",
        },
        "preferences": {
            "selectedNeeds": ["higher_returns", "safety"],
            "priorityOrder": ["higher_returns", "safety"],
        },
    }

    snake = {
        "user_profile": {
            "age": 40,
            "employment_sector": "Private",
            "investor_type": "Myself",
            "has_girl_child": True,
            "girl_child_age": 7,
        },
        "investment_profile": {
            "total_amount": 200000.0,
            "access_requirement": "low",
            "investment_horizon": "5_to_10_years",
        },
        "preferences": {
            "selected_needs": ["higher_returns", "safety"],
            "priority_order": ["higher_returns", "safety"],
        },
    }

    req_camel = RecommendationRequest(**camel)
    req_snake = RecommendationRequest(**snake)

    assert req_camel.user_profile.age == req_snake.user_profile.age
    assert req_camel.user_profile.girl_child_age == req_snake.user_profile.girl_child_age
    assert req_camel.investment_profile.total_amount == req_snake.investment_profile.total_amount
    assert req_camel.preferences.priority_order == req_snake.preferences.priority_order


def test_backward_compatibility_legacy_profile_still_works(api_instance: DakNiveshAPI):
    """Legacy profile & goal format continues to be handled with 100% backward compatibility."""
    legacy_payload = {
        "profile": {
            "age_years": 62,
            "is_resident_indian": True,
        },
        "goal": {
            "primary_goal": "REGULAR_INCOME",
            "approximate_investment_amount": 1000000.0,
            "target_horizon": "MEDIUM_TERM",
        },
        "preferences": {
            "payout_priority": 95.0,
            "safety_priority": 90.0,
        },
    }

    status, headers, body = api_instance.handle_request(
        "POST", "/api/recommend", body_bytes=json.dumps(legacy_payload).encode("utf-8")
    )
    assert status == 200
    res = json.loads(body)
    assert res["status"] == "RECOMMEND"
    assert res["primary_recommendation"]["scheme_id"] in ("PO_SCSS", "PO_MIS")
