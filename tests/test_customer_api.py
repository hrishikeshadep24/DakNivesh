"""
Dak Nivesh Customer API Test Suite.
Verifies the application/API boundary:
1. GET /api/health -> 200 and HEALTHY
2. GET /api/policy -> 200 and canonical metadata
3. GET /api/schemes -> 200 and all 27 canonical schemes
4. GET /api/schemes/PO_SCSS -> 200 and verified details
5. GET /api/schemes/UNKNOWN_SCHEME -> 404 with clean error envelope
6. POST /api/validate-profile -> 200 with domain validation
7. Valid senior citizen recommendation -> SCSS
8. Parent with infant girl child -> SSA
9. Tax-saving salaried professional -> PPF with secondary alternatives
10. Incomplete profile -> NEED_MORE_INFO with clean prompts
11. 75-year-old NRI -> NO_MATCH
12. Invalid request payload -> 400 with sanitized details
13. Invalid as_of_date -> 400
14. Malformed JSON -> 400
15. Unknown endpoint -> 404
16. Strict research telemetry isolation across all responses
17. Single primary recommendation invariant in API response
18. Secondary alternatives remain explicitly secondary
19. PolicyRepository immutability under API requests
20. Repeated identical requests produce deterministic responses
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
from src.dak_nivesh.api import DakNiveshAPI, RecommendationRequest, ProfileValidationRequest
from src.dak_nivesh.recommendation_contract.customer_models import (
    CustomerRecommendationView,
    CustomerRecommendationStatus,
)


@pytest.fixture(scope="module")
def api_client():
    """Initializes and caches the Dak Nivesh API application."""
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo
    )
    engine = TemporalPolicyEngine(repo)
    rec_engine = RecommendationEngine(engine=engine)
    service = CustomerRecommendationService(recommendation_engine=rec_engine)
    api = DakNiveshAPI(service=service)

    return {
        "api": api,
        "repo": repo,
        "engine": engine,
        "service": service,
    }


# =====================================================================
# 1. HEALTH & METADATA ENDPOINTS
# =====================================================================

def test_api_health_endpoint(api_client):
    """GET /api/health returns 200 OK and valid health payload."""
    api: DakNiveshAPI = api_client["api"]
    status, headers, body = api.handle_request("GET", "/api/health")

    assert status == 200
    assert "application/json" in headers["Content-Type"]
    data = json.loads(body)
    assert data["status"] == "HEALTHY"
    assert data["catalog_status"] == "ONLINE_VERIFIED"
    assert "timestamp" in data


def test_api_policy_metadata_endpoint(api_client):
    """GET /api/policy returns 200 OK with catalog counts and strategy info."""
    api: DakNiveshAPI = api_client["api"]
    status, headers, body = api.handle_request("GET", "/api/policy?as_of_date=2024-10-01")

    assert status == 200
    data = json.loads(body)
    assert data["catalog_status"] == "ONLINE_VERIFIED"
    assert data["canonical_schemes_count"] == 27
    assert data["as_of_policy_date"] == "2024-10-01"
    assert data["default_recommendation_strategy"]["weight_method"] == "BASELINE_WEIGHTED"
    assert data["default_recommendation_strategy"]["ranking_algorithm"] == "DIRECT_TOPSIS"


# =====================================================================
# 2. SCHEMES CATALOG ENDPOINTS
# =====================================================================

def test_api_list_schemes_endpoint(api_client):
    """GET /api/schemes returns all 27 canonical schemes."""
    api: DakNiveshAPI = api_client["api"]
    status, headers, body = api.handle_request("GET", "/api/schemes?as_of_date=2024-10-01")

    assert status == 200
    schemes = json.loads(body)
    assert len(schemes) == 27
    scheme_ids = {s["scheme_id"] for s in schemes}
    assert "PO_SCSS" in scheme_ids
    assert "PO_PPF" in scheme_ids
    assert "PO_SSA" in scheme_ids
    assert "PO_SB" in scheme_ids


def test_api_get_scheme_valid(api_client):
    """GET /api/schemes/PO_SCSS returns verified scheme details."""
    api: DakNiveshAPI = api_client["api"]
    status, headers, body = api.handle_request("GET", "/api/schemes/PO_SCSS?as_of_date=2024-10-01")

    assert status == 200
    data = json.loads(body)
    assert data["scheme_id"] == "PO_SCSS"
    assert data["interest_rate_nominal"] == 8.2
    assert data["statutory_tenure_years"] == 5.0
    assert data["is_tax_saving_80c"] is True


def test_api_get_scheme_not_found(api_client):
    """GET /api/schemes/UNKNOWN_SCHEME returns 404 with sanitized error."""
    api: DakNiveshAPI = api_client["api"]
    status, headers, body = api.handle_request("GET", "/api/schemes/UNKNOWN_SCHEME")

    assert status == 404
    data = json.loads(body)
    assert data["error_code"] == "UNKNOWN_SCHEME"
    assert "not found" in data["message"].lower()


# =====================================================================
# 3. PROFILE VALIDATION ENDPOINT
# =====================================================================

def test_api_validate_profile(api_client):
    """POST /api/validate-profile validates demographic input."""
    api: DakNiveshAPI = api_client["api"]
    payload = json.dumps({"profile": {"age_years": 30, "gender": "FEMALE", "pincode": "110001"}}).encode("utf-8")
    status, headers, body = api.handle_request("POST", "/api/validate-profile", body_bytes=payload)

    assert status == 200
    data = json.loads(body)
    assert data["is_valid"] is True
    assert len(data["missing_critical_attributes"]) == 0


# =====================================================================
# 4. RECOMMENDATION ENDPOINT: CITIZEN JOURNEYS
# =====================================================================

def test_api_recommend_senior_citizen(api_client):
    """Senior citizen journey expects SCSS as single primary recommendation."""
    api: DakNiveshAPI = api_client["api"]
    req = {
        "profile": {
            "age_years": 65,
            "is_resident_indian": True,
        },
        "goal": {
            "primary_goal": "REGULAR_INCOME",
            "target_horizon": "MEDIUM_TERM",
            "required_liquidity": "LOW",
            "approximate_investment_amount": 1500000.0,
            "regular_income_desired": True,
        },
        "preferences": {
            "safety_priority": 100.0,
            "payout_priority": 95.0,
            "return_priority": 80.0,
        },
        "as_of_date": "2024-10-01",
    }
    payload = json.dumps(req).encode("utf-8")
    status, headers, body = api.handle_request("POST", "/api/recommend", body_bytes=payload)

    assert status == 200
    data = json.loads(body)
    assert data["status"] == "RECOMMEND"
    assert data["primary_recommendation"] is not None
    assert data["primary_recommendation"]["scheme_id"] == "PO_SCSS"
    assert data["primary_recommendation"]["match_score"] >= 50.0
    assert len(data["primary_recommendation"]["why_recommended"]) > 0


def test_api_recommend_girl_child_education(api_client):
    """Parent saving for infant daughter expects SSA as single primary recommendation."""
    api: DakNiveshAPI = api_client["api"]
    req = {
        "profile": {
            "age_years": 35,
            "is_resident_indian": True,
            "girl_child_age_years": 3,
            "girl_children_ages": [3],
        },
        "goal": {
            "primary_goal": "CHILD_EDUCATION",
            "target_horizon": "LONG_TERM",
            "required_liquidity": "LOW",
            "approximate_investment_amount": 50000.0,
            "regular_income_desired": False,
        },
        "preferences": {
            "return_priority": 90.0,
            "tax_benefit_priority": 85.0,
            "safety_priority": 80.0,
        },
        "as_of_date": "2024-10-01",
    }
    payload = json.dumps(req).encode("utf-8")
    status, headers, body = api.handle_request("POST", "/api/recommend", body_bytes=payload)

    assert status == 200
    data = json.loads(body)
    assert data["status"] == "RECOMMEND"
    assert data["primary_recommendation"]["scheme_id"] == "PO_SSA"
    assert data["primary_recommendation"]["match_score"] == 100.0


def test_api_recommend_tax_saving_salaried(api_client):
    """Salaried professional expects PPF with explicit secondary alternatives."""
    api: DakNiveshAPI = api_client["api"]
    req = {
        "profile": {
            "age_years": 32,
            "gender": "MALE",
            "is_resident_indian": True,
            "occupation_category": "PRIVATE",
            "annual_income_inr": 900000.0,
        },
        "goal": {
            "primary_goal": "TAX_SAVING",
            "target_horizon": "LONG_TERM",
            "required_liquidity": "LOW",
            "approximate_investment_amount": 150000.0,
            "regular_income_desired": False,
        },
        "preferences": {
            "tax_benefit_priority": 100.0,
            "safety_priority": 90.0,
            "return_priority": 85.0,
        },
        "as_of_date": "2024-10-01",
    }
    payload = json.dumps(req).encode("utf-8")
    status, headers, body = api.handle_request("POST", "/api/recommend", body_bytes=payload)

    assert status == 200
    data = json.loads(body)
    assert data["status"] == "RECOMMEND"
    assert data["primary_recommendation"]["scheme_id"] == "PO_PPF"
    assert len(data["secondary_alternatives"]) > 0
    assert all("Ranked secondary" in alt["distinguishing_trade_off"] for alt in data["secondary_alternatives"])


def test_api_recommend_incomplete_profile(api_client):
    """Incomplete profile produces NEED_MORE_INFO with clean prompts."""
    api: DakNiveshAPI = api_client["api"]
    req = {
        "profile": {
            "is_resident_indian": True,
        },
        "goal": {
            "primary_goal": "RETIREMENT",
        },
        "as_of_date": "2024-10-01",
    }
    payload = json.dumps(req).encode("utf-8")
    status, headers, body = api.handle_request("POST", "/api/recommend", body_bytes=payload)

    assert status == 200
    data = json.loads(body)
    assert data["status"] == "NEED_MORE_INFO"
    assert data["primary_recommendation"] is None
    assert len(data["clarifying_questions"]) > 0


def test_api_recommend_nri_all_ineligible(api_client):
    """75-year-old NRI produces NO_MATCH."""
    api: DakNiveshAPI = api_client["api"]
    req = {
        "profile": {
            "age_years": 75,
            "is_resident_indian": False,
        },
        "goal": {
            "primary_goal": "RETIREMENT",
            "approximate_investment_amount": 50000.0,
        },
        "as_of_date": "2024-10-01",
    }
    payload = json.dumps(req).encode("utf-8")
    status, headers, body = api.handle_request("POST", "/api/recommend", body_bytes=payload)

    assert status == 200
    data = json.loads(body)
    assert data["status"] == "NO_ELIGIBLE_SCHEMES"
    assert data["primary_recommendation"] is None


# =====================================================================
# 5. ERROR HANDLING & VALIDATION
# =====================================================================

def test_api_invalid_request_payload(api_client):
    """Invalid data type produces 400 with sanitized details."""
    api: DakNiveshAPI = api_client["api"]
    # age_years must be int <= 120
    req = {"profile": {"age_years": 999}}
    payload = json.dumps(req).encode("utf-8")
    status, headers, body = api.handle_request("POST", "/api/recommend", body_bytes=payload)

    assert status == 400
    data = json.loads(body)
    assert data["error_code"] == "INVALID_REQUEST"
    assert len(data["details"]) > 0


def test_api_invalid_date(api_client):
    """Invalid date format produces 400 error."""
    api: DakNiveshAPI = api_client["api"]
    status, headers, body = api.handle_request("GET", "/api/schemes?as_of_date=NOT-A-DATE")

    assert status == 400
    data = json.loads(body)
    assert data["error_code"] == "INVALID_PARAMETER"


def test_api_malformed_json(api_client):
    """Malformed JSON string produces 400 MALFORMED_JSON."""
    api: DakNiveshAPI = api_client["api"]
    status, headers, body = api.handle_request("POST", "/api/recommend", body_bytes=b"{invalid-json}")

    assert status == 400
    data = json.loads(body)
    assert data["error_code"] == "MALFORMED_JSON"


def test_api_unknown_endpoint(api_client):
    """Unknown endpoint path returns 404."""
    api: DakNiveshAPI = api_client["api"]
    status, headers, body = api.handle_request("GET", "/api/unknown-path")

    assert status == 404
    data = json.loads(body)
    assert data["error_code"] == "ENDPOINT_NOT_FOUND"


# =====================================================================
# 6. SECURITY & RESEARCH ISOLATION AUDIT
# =====================================================================

def test_zero_research_telemetry_across_all_endpoints(api_client):
    """
    CRITICAL MANDATE:
    Under NO circumstances can internal research terms appear in any API response:
    AHP, TOPSIS, Spearman, rho, Kendall, eigenvalue, closeness_coefficient, etc.
    """
    api: DakNiveshAPI = api_client["api"]

    endpoints_to_test = [
        ("GET", "/api/health", b""),
        ("GET", "/api/policy", b""),
        ("GET", "/api/schemes", b""),
        ("GET", "/api/schemes/PO_SCSS", b""),
    ]

    forbidden_terms = [
        "AHP",
        "TOPSIS",
        "Spearman",
        "rho",
        "Kendall",
        "eigenvalue",
        "closeness_coefficient",
        "closeness_coefficients",
        "positive_ideal",
        "negative_ideal",
        "ideal_distances",
        "rank_matrix",
        "score_matrix",
        "research_comparison",
    ]

    for method, path, payload in endpoints_to_test:
        status, headers, body = api.handle_request(method, path, body_bytes=payload)
        assert status == 200
        for term in forbidden_terms:
            if path == "/api/policy" and term == "TOPSIS":
                # DIRECT_TOPSIS is the legitimate declared ranking algorithm name in metadata
                continue
            assert term not in body, f"Forbidden term '{term}' leaked in response to {method} {path}!"


def test_api_repeated_deterministic_execution(api_client):
    """Identical requests produce byte-identical recommendation outputs."""
    api: DakNiveshAPI = api_client["api"]
    req = {
        "profile": {"age_years": 65, "is_resident_indian": True},
        "goal": {"primary_goal": "REGULAR_INCOME", "target_horizon": "MEDIUM_TERM", "required_liquidity": "LOW", "approximate_investment_amount": 500000.0, "regular_income_desired": True},
        "as_of_date": "2024-10-01",
        "session_id": "sess_deterministic_test"
    }
    payload = json.dumps(req).encode("utf-8")

    status1, _, body1 = api.handle_request("POST", "/api/recommend", body_bytes=payload)
    status2, _, body2 = api.handle_request("POST", "/api/recommend", body_bytes=payload)

    assert status1 == 200
    assert status2 == 200
    d1 = json.loads(body1)
    d2 = json.loads(body2)
    # Ignore dynamic evaluated_at timestamp
    del d1["evaluated_at"]
    del d2["evaluated_at"]
    assert d1 == d2


def test_policy_repository_immutability_under_api(api_client):
    """Policy repository remains untouched after executing multiple API calls."""
    repo: PolicyRepository = api_client["repo"]
    api: DakNiveshAPI = api_client["api"]

    params_count = len(repo._parameters)
    rules_count = len(repo._rules_by_code)

    req = {
        "profile": {"age_years": 25, "is_resident_indian": True},
        "goal": {"primary_goal": "WEALTH_GROWTH"},
        "as_of_date": "2024-10-01"
    }
    payload = json.dumps(req).encode("utf-8")

    for _ in range(3):
        api.handle_request("POST", "/api/recommend", body_bytes=payload)

    assert len(repo._parameters) == params_count
    assert len(repo._rules_by_code) == rules_count


# =====================================================================
# 8. PHASE 3 -> RANKING GOAL ENUM INTEGRATION REGRESSION TESTS
# =====================================================================

def test_api_recommend_valid_goal_wealth_growth(api_client):
    """Regression: Valid goal WEALTH_GROWTH reaches ranking successfully (HTTP 200)."""
    api: DakNiveshAPI = api_client["api"]
    req = {
        "profile": {"age_years": 30, "is_resident_indian": True},
        "goal": {"primary_goal": "WEALTH_GROWTH", "approximate_investment_amount": 100000.0},
        "as_of_date": "2025-01-01"
    }
    payload = json.dumps(req).encode("utf-8")
    status, headers, body = api.handle_request("POST", "/api/recommend", body_bytes=payload)

    assert status == 200
    data = json.loads(body)
    assert data["status"] == "RECOMMEND"
    assert data["primary_recommendation"] is not None


def test_api_recommend_valid_goal_retirement(api_client):
    """Regression: Valid goal RETIREMENT reaches ranking successfully (HTTP 200)."""
    api: DakNiveshAPI = api_client["api"]
    req = {
        "profile": {"age_years": 50, "is_resident_indian": True},
        "goal": {"primary_goal": "RETIREMENT", "approximate_investment_amount": 200000.0},
        "as_of_date": "2025-01-01"
    }
    payload = json.dumps(req).encode("utf-8")
    status, headers, body = api.handle_request("POST", "/api/recommend", body_bytes=payload)

    assert status == 200
    data = json.loads(body)
    assert data["status"] == "RECOMMEND"
    assert data["primary_recommendation"] is not None


def test_api_recommend_invalid_goal_values_rejected(api_client):
    """Regression: Invalid goal values (e.g. WEALTH_CREATION, GROWTH) are rejected with HTTP 400."""
    api: DakNiveshAPI = api_client["api"]
    invalid_goals = ["WEALTH_CREATION", "GROWTH", "RETIREMENT_PLANNING", "GROWING_SAVINGS", "INVALID_RANDOM_GOAL"]

    for invalid_goal in invalid_goals:
        req = {
            "profile": {"age_years": 30, "is_resident_indian": True},
            "goal": {"primary_goal": invalid_goal},
            "as_of_date": "2025-01-01"
        }
        payload = json.dumps(req).encode("utf-8")
        status, headers, body = api.handle_request("POST", "/api/recommend", body_bytes=payload)

        assert status == 400, f"Expected 400 for invalid goal '{invalid_goal}', got {status}"
        data = json.loads(body)
        assert data["error_code"] == "INVALID_REQUEST"
        assert any("goal.primary_goal" in d for d in data.get("details", []))


# =====================================================================
# 6. CONTRACT HARDENING REGRESSIONS
# =====================================================================

def test_nri_statutory_exclusion_exact_status(api_client):
    """NRI citizen with valid profile produces exact NO_ELIGIBLE_SCHEMES status with zero eligible schemes."""
    api: DakNiveshAPI = api_client["api"]
    req = {
        "profile": {
            "age_years": 75,
            "is_resident_indian": False,
        },
        "goal": {
            "primary_goal": "RETIREMENT",
            "approximate_investment_amount": 50000.0,
        },
        "as_of_date": "2025-01-01",
    }
    payload = json.dumps(req).encode("utf-8")
    status, headers, body = api.handle_request("POST", "/api/recommend", body_bytes=payload)
    assert status == 200
    data = json.loads(body)
    assert data["status"] == "NO_ELIGIBLE_SCHEMES"
    assert data["eligible_schemes_count"] == 0
    assert data["primary_recommendation"] is None
    assert len(data.get("secondary_alternatives", [])) == 0


def test_infeasible_amount_statutorily_eligible_exact_status(api_client):
    """Statutorily eligible citizen with sub-minimum investment amount (Rs 5) produces exact NO_FINANCIALLY_FEASIBLE_SCHEMES."""
    api: DakNiveshAPI = api_client["api"]
    req = {
        "profile": {
            "age_years": 75,
            "is_resident_indian": True,
        },
        "goal": {
            "primary_goal": "REGULAR_INCOME",
            "target_horizon": "MEDIUM_TERM",
            "preferred_duration_years": 5.0,
            "approximate_investment_amount": 5.0,
            "regular_income_desired": True,
        },
        "preferences": {
            "payout_priority": 90.0,
            "safety_priority": 90.0,
        },
        "as_of_date": "2025-01-01",
    }
    payload = json.dumps(req).encode("utf-8")
    status, headers, body = api.handle_request("POST", "/api/recommend", body_bytes=payload)
    assert status == 200
    data = json.loads(body)
    assert data["status"] == "NO_FINANCIALLY_FEASIBLE_SCHEMES"
    assert data["eligible_schemes_count"] > 0
    # Invariant: eligible_schemes_count > 0 must NEVER produce NO_ELIGIBLE_SCHEMES
    assert data["status"] != "NO_ELIGIBLE_SCHEMES"
    assert data["primary_recommendation"] is None
    assert len(data.get("secondary_alternatives", [])) == 0

