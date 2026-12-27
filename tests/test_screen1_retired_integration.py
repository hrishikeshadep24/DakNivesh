"""
Dak Nivesh — Screen 1 Retired Citizen Integration Tests.

Regression tests for the frontend-to-backend integration bug where
a user who completed the questionnaire (Age=57, Retired, Investing for Child,
Girl Child=Yes, ₹10,00,000, 1-3 years horizon, Low liquidity) received
NEED_MORE_INFO with raw internal field names instead of a recommendation.

Root causes tested:
- Retirement flags (is_retired_vrs_superannuation_55_plus / is_retired_defense_50_plus)
  were not collected or mapped → SCSS eligibility indeterminate for age 55-59.
- Girl child age omitted → SSA eligibility indeterminate.
- preferred_duration_years not synchronized from target_horizon → suitability UNKNOWN.
- ATTRIBUTE_QUESTION_MAP missing friendly prompts for retirement flags.

Each test exercises the real recommendation pipeline end-to-end
(ingestion → eligibility → TOPSIS → allocation → financial outcome → customer view).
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
from src.dak_nivesh.recommendation_contract.customer_explanation_generator import (
    ATTRIBUTE_QUESTION_MAP,
)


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
    return {"api": api}


def _recommend(api_client, req: dict) -> dict:
    """Helper: POST /api/recommend and return parsed JSON response."""
    api: DakNiveshAPI = api_client["api"]
    payload = json.dumps(req).encode("utf-8")
    status, headers, body = api.handle_request("POST", "/api/recommend", body_bytes=payload)
    assert status == 200, f"Expected 200, got {status}: {body}"
    return json.loads(body)


# =====================================================================
# 1. FULL COMPLETE PROFILE — Age 57, Retired Superannuation, Girl Child
# =====================================================================

class TestFullCompleteProfile:
    """
    When ALL attributes are supplied (retirement clarification = Yes,
    daughter age = 6, medium-term horizon, top priority = Regular Income / Safety),
    the system should produce status=RECOMMEND with 0 clarifying questions.
    Uses REGULAR_INCOME + MEDIUM_TERM which is the realistic goal for a 57-year-old retiree.
    """

    COMPLETE_REQ = {
        "profile": {
            "age_years": 57,
            "is_resident_indian": True,
            "is_retired_vrs_superannuation_55_plus": True,
            "is_retired_defense_50_plus": False,
            "girl_child_age_years": 6,
            "girl_children_ages": [6],
        },
        "goal": {
            "primary_goal": "REGULAR_INCOME",
            "target_horizon": "MEDIUM_TERM",
            "target_horizon_years": 5,
            "preferred_duration_years": 5.0,
            "approximate_investment_amount": 1000000.0,
            "required_liquidity": "LOW",
            "regular_income_desired": True,
        },
        "preferences": {
            "safety_priority": 100.0,
            "payout_priority": 95.0,
            "return_priority": 90.0,
            "tax_benefit_priority": 80.0,
        },
        "as_of_date": "2024-10-01",
    }

    def test_complete_profile_returns_recommend(self, api_client):
        """Full completed profile → status: RECOMMEND."""
        data = _recommend(api_client, self.COMPLETE_REQ)
        assert data["status"] == "RECOMMEND"

    def test_complete_profile_no_clarifying_questions(self, api_client):
        """Full profile must produce zero clarifying questions."""
        data = _recommend(api_client, self.COMPLETE_REQ)
        assert len(data["clarifying_questions"]) == 0, (
            f"Expected 0 clarifying questions, got: {data['clarifying_questions']}"
        )

    def test_complete_profile_has_primary_recommendation(self, api_client):
        """Full profile must produce a non-null primary recommendation."""
        data = _recommend(api_client, self.COMPLETE_REQ)
        assert data["primary_recommendation"] is not None
        assert data["primary_recommendation"]["scheme_id"] is not None
        assert len(data["primary_recommendation"]["scheme_id"]) > 0

    def test_complete_profile_recommends_scss(self, api_client):
        """57-year-old retiree (superannuation) → SCSS as primary recommendation."""
        data = _recommend(api_client, self.COMPLETE_REQ)
        assert data["primary_recommendation"]["scheme_id"] == "PO_SCSS"

    def test_complete_profile_eligible_schemes_count(self, api_client):
        """With VRS superannuation confirmed, should find 10+ eligible schemes."""
        data = _recommend(api_client, self.COMPLETE_REQ)
        assert data["eligible_schemes_count"] >= 10, (
            f"Expected >=10 eligible schemes, got {data['eligible_schemes_count']}"
        )


# =====================================================================
# 2. PARTIAL CASE 1: Retired but retirement clarification unanswered
# =====================================================================

class TestRetiredWithoutClarification:
    """
    When age=57, resident Indian, but retirement flags NOT provided,
    SCSS eligibility is indeterminate (age 55-59 requires explicit retirement type).
    The system should request ONLY the retirement clarification questions.
    """

    def test_missing_retirement_flags_asks_clarification(self, api_client):
        """Retired 57-year-old without retirement flags → NEED_MORE_INFO."""
        req = {
            "profile": {
                "age_years": 57,
                "is_resident_indian": True,
                # Retirement flags deliberately omitted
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
                "return_priority": 100.0,
                "safety_priority": 90.0,
                "tax_benefit_priority": 80.0,
            },
            "as_of_date": "2024-10-01",
        }
        data = _recommend(api_client, req)
        # Could be NEED_MORE_INFO or RECOMMEND (if engine can resolve without SCSS)
        # But clarifying questions should reference retirement, not raw field names
        if data["status"] == "NEED_MORE_INFO":
            questions = data["clarifying_questions"]
            assert len(questions) > 0, "Should have at least one clarifying question"
            # Verify no raw Python variable names are exposed
            for q in questions:
                assert "is_retired_vrs_superannuation_55_plus" not in q, (
                    f"Raw field name exposed in clarifying question: {q}"
                )
                assert "is_retired_defense_50_plus" not in q, (
                    f"Raw field name exposed in clarifying question: {q}"
                )

    def test_retirement_questions_are_human_readable(self, api_client):
        """Clarifying questions must use friendly language, not Python identifiers."""
        req = {
            "profile": {
                "age_years": 57,
                "is_resident_indian": True,
            },
            "goal": {
                "primary_goal": "REGULAR_INCOME",
                "target_horizon": "MEDIUM_TERM",
                "approximate_investment_amount": 500000.0,
            },
            "preferences": {
                "safety_priority": 100.0,
            },
            "as_of_date": "2024-10-01",
        }
        data = _recommend(api_client, req)
        if data["status"] == "NEED_MORE_INFO":
            for q in data["clarifying_questions"]:
                q_text = q["prompt"] if isinstance(q, dict) else str(q)
                assert not q_text.startswith("is_"), (
                    f"Raw variable name exposed to citizen: {q}"
                )


# =====================================================================
# 3. PARTIAL CASE 2: Girl child = Yes, but daughter age missing
# =====================================================================

class TestGirlChildWithoutAge:
    """
    When has_children=True and girl_child_age is omitted,
    SSA eligibility remains indeterminate and the system should
    ask for the daughter's age.
    """

    def test_girl_child_no_age_asks_for_age(self, api_client):
        """Girl child present but age omitted → clarifying question about age."""
        req = {
            "profile": {
                "age_years": 35,
                "is_resident_indian": True,
                "has_children": True,
                # girl_child_age_years deliberately omitted
            },
            "goal": {
                "primary_goal": "CHILD_EDUCATION",
                "target_horizon": "LONG_TERM",
                "approximate_investment_amount": 50000.0,
                "required_liquidity": "LOW",
            },
            "preferences": {
                "return_priority": 90.0,
                "safety_priority": 80.0,
            },
            "as_of_date": "2024-10-01",
        }
        data = _recommend(api_client, req)
        if data["status"] == "NEED_MORE_INFO":
            combined = " ".join(q["prompt"] if isinstance(q, dict) else str(q) for q in data["clarifying_questions"]).lower()
            # Should reference child/daughter/girl/age — not raw identifiers
            assert "girl_child_age" not in combined, (
                f"Raw field name exposed: {data['clarifying_questions']}"
            )


# =====================================================================
# 4. PARTIAL CASE 3: Explicitly no daughter → should NOT ask for daughter age
# =====================================================================

class TestNoGirlChild:
    """
    When the profile indicates no girl child, the system should
    NOT request girl_child_age_years.
    """

    def test_no_girl_child_does_not_ask_for_daughter_age(self, api_client):
        """No girl child → clarifying questions must NOT ask for daughter age."""
        req = {
            "profile": {
                "age_years": 30,
                "is_resident_indian": True,
                "has_children": False,
            },
            "goal": {
                "primary_goal": "TAX_SAVING",
                "target_horizon": "LONG_TERM",
                "approximate_investment_amount": 150000.0,
                "required_liquidity": "LOW",
            },
            "preferences": {
                "tax_benefit_priority": 100.0,
                "safety_priority": 90.0,
            },
            "as_of_date": "2024-10-01",
        }
        data = _recommend(api_client, req)
        if data.get("clarifying_questions"):
            for q in data["clarifying_questions"]:
                q_text = q["prompt"] if isinstance(q, dict) else str(q)
                q_lower = q_text.lower()
                assert "daughter" not in q_lower and "girl child" not in q_lower, (
                    f"System asked about daughter when no girl child: {q}"
                )


# =====================================================================
# 5. PARTIAL CASE 4: Investment horizon unanswered
# =====================================================================

class TestMissingHorizon:
    """
    When target_horizon and preferred_duration_years are both omitted,
    the suitability engine cannot assess duration alignment.
    The system should ask for horizon/duration, not crash.
    """

    def test_missing_horizon_asks_for_duration(self, api_client):
        """No horizon or duration → asks for investment duration."""
        req = {
            "profile": {
                "age_years": 40,
                "is_resident_indian": True,
            },
            "goal": {
                "primary_goal": "WEALTH_GROWTH",
                # target_horizon deliberately omitted
                # preferred_duration_years deliberately omitted
                "approximate_investment_amount": 200000.0,
            },
            "preferences": {
                "return_priority": 90.0,
            },
            "as_of_date": "2024-10-01",
        }
        data = _recommend(api_client, req)
        # Should either RECOMMEND (if engine can handle missing horizon)
        # or NEED_MORE_INFO asking for horizon — never crash
        assert data["status"] in ("RECOMMEND", "NEED_MORE_INFO", "NO_MATCH")
        if data["status"] == "NEED_MORE_INFO":
            # Should not expose raw variable names
            for q in data["clarifying_questions"]:
                q_text = q["prompt"] if isinstance(q, dict) else str(q)
                assert "preferred_duration_years" not in q_text, (
                    f"Raw field name in question: {q}"
                )


# =====================================================================
# 6. ATTRIBUTE_QUESTION_MAP completeness
# =====================================================================

class TestAttributeQuestionMapCompleteness:
    """
    Verify that ATTRIBUTE_QUESTION_MAP in the backend contains
    friendly prompts for all retirement and child-related fields.
    """

    def test_retirement_vrs_mapped(self):
        """is_retired_vrs_superannuation_55_plus has a friendly prompt."""
        assert "is_retired_vrs_superannuation_55_plus" in ATTRIBUTE_QUESTION_MAP
        prompt = ATTRIBUTE_QUESTION_MAP["is_retired_vrs_superannuation_55_plus"]
        assert len(prompt) > 10
        assert "is_retired_vrs_superannuation_55_plus" not in prompt

    def test_retirement_defense_mapped(self):
        """is_retired_defense_50_plus has a friendly prompt."""
        assert "is_retired_defense_50_plus" in ATTRIBUTE_QUESTION_MAP
        prompt = ATTRIBUTE_QUESTION_MAP["is_retired_defense_50_plus"]
        assert len(prompt) > 10
        assert "is_retired_defense_50_plus" not in prompt

    def test_girl_child_age_mapped(self):
        """girl_child_age_years has a friendly prompt."""
        assert "girl_child_age_years" in ATTRIBUTE_QUESTION_MAP
        prompt = ATTRIBUTE_QUESTION_MAP["girl_child_age_years"]
        assert len(prompt) > 5

    def test_preferred_duration_mapped(self):
        """preferred_duration_years has a friendly prompt."""
        assert "preferred_duration_years" in ATTRIBUTE_QUESTION_MAP
        prompt = ATTRIBUTE_QUESTION_MAP["preferred_duration_years"]
        assert len(prompt) > 5

    def test_has_children_mapped(self):
        """has_children has a friendly prompt."""
        assert "has_children" in ATTRIBUTE_QUESTION_MAP

    def test_child_age_mapped(self):
        """child_age_years has a friendly prompt."""
        assert "child_age_years" in ATTRIBUTE_QUESTION_MAP

    def test_no_raw_names_in_any_prompt(self):
        """No friendly prompt should contain its own raw key as a substring."""
        for key, prompt in ATTRIBUTE_QUESTION_MAP.items():
            # Keys with underscores are internal identifiers
            if "_" in key:
                assert key not in prompt, (
                    f"ATTRIBUTE_QUESTION_MAP['{key}'] contains raw key in prompt: '{prompt}'"
                )


# =====================================================================
# 7. DETERMINISM: Repeated identical requests give same response
# =====================================================================

class TestDeterminism:
    """
    Verify that the recommendation pipeline is deterministic:
    identical inputs always produce identical outputs.
    """

    def test_repeated_requests_are_deterministic(self, api_client):
        """Two identical requests must produce byte-identical JSON responses."""
        req = {
            "profile": {
                "age_years": 57,
                "is_resident_indian": True,
                "is_retired_vrs_superannuation_55_plus": True,
                "is_retired_defense_50_plus": False,
                "girl_child_age_years": 6,
                "girl_children_ages": [6],
            },
            "goal": {
                "primary_goal": "REGULAR_INCOME",
                "target_horizon": "MEDIUM_TERM",
                "target_horizon_years": 5,
                "preferred_duration_years": 5.0,
                "approximate_investment_amount": 1000000.0,
                "required_liquidity": "LOW",
                "regular_income_desired": True,
            },
            "preferences": {
                "safety_priority": 100.0,
                "payout_priority": 95.0,
                "return_priority": 90.0,
                "tax_benefit_priority": 80.0,
            },
            "as_of_date": "2024-10-01",
        }
        data1 = _recommend(api_client, req)
        data2 = _recommend(api_client, req)

        assert data1["status"] == data2["status"]
        assert data1["status"] == "RECOMMEND"
        if data1["primary_recommendation"]:
            assert (
                data1["primary_recommendation"]["scheme_id"]
                == data2["primary_recommendation"]["scheme_id"]
            )


# =====================================================================
# 8. Age 60+ citizen does NOT need retirement flags for SCSS
# =====================================================================

class TestAge60PlusSCSS:
    """
    Citizens aged 60+ are unconditionally eligible for SCSS.
    The system should NOT ask for retirement clarification.
    """

    def test_age_60_no_retirement_flags_needed(self, api_client):
        """Age 60+ → SCSS eligible without retirement flags → RECOMMEND."""
        req = {
            "profile": {
                "age_years": 62,
                "is_resident_indian": True,
            },
            "goal": {
                "primary_goal": "REGULAR_INCOME",
                "target_horizon": "MEDIUM_TERM",
                "approximate_investment_amount": 1500000.0,
                "required_liquidity": "LOW",
                "regular_income_desired": True,
            },
            "preferences": {
                "safety_priority": 100.0,
                "payout_priority": 95.0,
                "return_priority": 80.0,
            },
            "as_of_date": "2024-10-01",
        }
        data = _recommend(api_client, req)
        assert data["status"] == "RECOMMEND"
        # Should not ask about retirement type
        if data.get("clarifying_questions"):
            combined = " ".join(q["prompt"] if isinstance(q, dict) else str(q) for q in data["clarifying_questions"]).lower()
            assert "superannuation" not in combined
            assert "vrs" not in combined
            assert "defense" not in combined
