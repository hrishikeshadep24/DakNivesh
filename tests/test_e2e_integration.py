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
from src.dak_nivesh.api.api_router import FORBIDDEN_RESEARCH_TERMS
from src.dak_nivesh.recommendation_contract.customer_models import CustomerRecommendationStatus


@pytest.fixture(scope="module")
def e2e_system():
    """Initializes and returns the complete integrated Dak Nivesh system."""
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


def test_e2e_senior_citizen_journey(e2e_system):
    api = e2e_system["api"]
    payload = {
        "profile": {
            "age_years": 65,
            "gender": "MALE",
            "is_resident_indian": True,
            "is_rural_resident": False,
            "is_income_tax_payer": True
        },
        "goal": {
            "primary_goal": "REGULAR_INCOME",
            "target_horizon": "MEDIUM_TERM",
            "approximate_investment_amount": 1500000.0,
            "required_liquidity": "LOW",
            "regular_income_desired": True
        },
        "preferences": {
            "importance_returns": 0.9,
            "importance_safety": 1.0,
            "importance_liquidity": 0.3,
            "importance_tax_saving": 0.4
        },
        "as_of_date": "2024-10-01"
    }

    status, headers, body = api.handle_request(
        method="POST",
        path="/api/recommend",
        body_bytes=json.dumps(payload).encode("utf-8")
    )

    assert status == 200
    data = json.loads(body)
    assert data["status"] == CustomerRecommendationStatus.RECOMMEND.value
    assert data["primary_recommendation"] is not None
    assert data["primary_recommendation"]["scheme_id"] == "PO_SCSS"
    assert "Senior Citizen" in data["primary_recommendation"]["scheme_name"]
    assert len(data["primary_recommendation"]["why_recommended"]) > 0
    for term in FORBIDDEN_RESEARCH_TERMS:
        assert term not in body


def test_e2e_sukanya_samriddhi_journey(e2e_system):
    api = e2e_system["api"]
    payload = {
        "profile": {
            "age_years": 32,
            "gender": "FEMALE",
            "is_resident_indian": True,
            "girl_child_age_years": 3,
            "girl_children_ages": [3],
            "is_income_tax_payer": True
        },
        "goal": {
            "primary_goal": "CHILD_EDUCATION",
            "target_horizon": "LONG_TERM",
            "approximate_investment_amount": 150000.0,
            "required_liquidity": "LOW",
            "regular_income_desired": False
        },
        "preferences": {
            "importance_returns": 0.9,
            "importance_safety": 1.0,
            "importance_liquidity": 0.2,
            "importance_tax_saving": 0.8
        },
        "as_of_date": "2024-10-01"
    }

    status, headers, body = api.handle_request(
        method="POST",
        path="/api/recommend",
        body_bytes=json.dumps(payload).encode("utf-8")
    )

    assert status == 200
    data = json.loads(body)
    assert data["status"] == CustomerRecommendationStatus.RECOMMEND.value
    assert data["primary_recommendation"] is not None
    assert data["primary_recommendation"]["scheme_id"] == "PO_SSA"
    assert "Sukanya Samriddhi" in data["primary_recommendation"]["scheme_name"]


def test_e2e_tax_saver_journey(e2e_system):
    api = e2e_system["api"]
    payload = {
        "profile": {
            "age_years": 32,
            "gender": "MALE",
            "is_resident_indian": True,
            "occupation_category": "PRIVATE",
            "annual_income_inr": 900000.0,
            "is_income_tax_payer": True
        },
        "goal": {
            "primary_goal": "TAX_SAVING",
            "target_horizon": "LONG_TERM",
            "approximate_investment_amount": 150000.0,
            "required_liquidity": "LOW",
            "regular_income_desired": False
        },
        "preferences": {
            "importance_returns": 0.8,
            "importance_safety": 0.9,
            "importance_liquidity": 0.3,
            "importance_tax_saving": 1.0
        },
        "as_of_date": "2024-10-01"
    }

    status, headers, body = api.handle_request(
        method="POST",
        path="/api/recommend",
        body_bytes=json.dumps(payload).encode("utf-8")
    )

    assert status == 200
    data = json.loads(body)
    assert data["status"] == CustomerRecommendationStatus.RECOMMEND.value
    assert data["primary_recommendation"] is not None
    assert data["primary_recommendation"]["scheme_id"] in ["PO_PPF", "PO_TD_5YR", "PO_NSC"]


def test_e2e_incomplete_profile_handling(e2e_system):
    api = e2e_system["api"]
    payload = {
        "profile": {
            "is_resident_indian": True
        },
        "goal": {
            "primary_goal": "RETIREMENT"
        },
        "as_of_date": "2024-10-01"
    }

    status, headers, body = api.handle_request(
        method="POST",
        path="/api/recommend",
        body_bytes=json.dumps(payload).encode("utf-8")
    )

    assert status == 200
    data = json.loads(body)
    assert data["status"] == CustomerRecommendationStatus.NEED_MORE_INFO.value
    assert data["primary_recommendation"] is None
    assert len(data["clarifying_questions"]) > 0


def test_e2e_nri_exclusion(e2e_system):
    api = e2e_system["api"]
    payload = {
        "profile": {
            "age_years": 75,
            "is_resident_indian": False
        },
        "goal": {
            "primary_goal": "RETIREMENT",
            "approximate_investment_amount": 50000.0
        },
        "as_of_date": "2024-10-01"
    }

    status, headers, body = api.handle_request(
        method="POST",
        path="/api/recommend",
        body_bytes=json.dumps(payload).encode("utf-8")
    )

    assert status == 200
    data = json.loads(body)
    assert data["status"] == CustomerRecommendationStatus.NO_ELIGIBLE_SCHEMES.value
    assert data["primary_recommendation"] is None


def test_e2e_method_not_allowed_enforcement(e2e_system):
    api = e2e_system["api"]

    status, headers, body = api.handle_request(method="POST", path="/api/health")
    assert status == 405
    assert headers.get("Allow") == "GET"
    data = json.loads(body)
    assert data["error_code"] == "METHOD_NOT_ALLOWED"

    status, headers, body = api.handle_request(method="GET", path="/api/recommend")
    assert status == 405
    assert headers.get("Allow") == "POST"
    data = json.loads(body)
    assert data["error_code"] == "METHOD_NOT_ALLOWED"

    status, headers, body = api.handle_request(method="PUT", path="/api/schemes")
    assert status == 405
    assert headers.get("Allow") == "GET"


def test_e2e_payload_size_limit_enforcement(e2e_system):
    api = e2e_system["api"]
    oversized_body = b"A" * 1_000_001

    status, headers, body = api.handle_request(
        method="POST",
        path="/api/recommend",
        body_bytes=oversized_body
    )
    assert status == 413
    data = json.loads(body)
    assert data["error_code"] == "PAYLOAD_TOO_LARGE"


def test_e2e_zero_research_telemetry_isolation(e2e_system):
    api = e2e_system["api"]

    endpoints = [
        ("GET", "/api/health", b""),
        ("GET", "/api/policy", b""),
        ("GET", "/api/schemes", b""),
        ("GET", "/api/schemes/PO_SCSS", b""),
        ("GET", "/api/schemes/PO_PPF", b""),
        ("GET", "/api/schemes/PO_SSA", b""),
        ("POST", "/api/validate-profile", json.dumps({"profile": {"age_years": 40}}).encode("utf-8")),
        ("POST", "/api/recommend", json.dumps({
            "profile": {"age_years": 40, "is_resident_indian": True},
            "goal": {"primary_goal": "RETIREMENT"},
            "as_of_date": "2024-10-01"
        }).encode("utf-8")),
    ]

    for method, path, body_bytes in endpoints:
        status, _, body = api.handle_request(method=method, path=path, body_bytes=body_bytes)
        assert status in (200, 204), f"Failed on {method} {path} with status {status}"
        body_to_check = body
        if path == "/api/policy":
            body_to_check = body.replace('"DIRECT_TOPSIS"', '""').replace('"TOPSIS"', '""')
        for term in FORBIDDEN_RESEARCH_TERMS:
            assert term not in body_to_check, f"Forbidden research telemetry '{term}' detected in {method} {path}"


def test_e2e_policy_immutability_under_stress(e2e_system):
    api = e2e_system["api"]
    repo: PolicyRepository = e2e_system["repo"]

    initial_param_count = len(repo._parameters)
    initial_rule_count = len(repo._rules_by_code)

    for i in range(20):
        age = 20 + i
        amount = 10000.0 * (i + 1)
        api.handle_request(
            method="POST",
            path="/api/recommend",
            body_bytes=json.dumps({
                "profile": {"age_years": age, "is_resident_indian": True},
                "goal": {"primary_goal": "WEALTH_GROWTH", "approximate_investment_amount": amount},
                "as_of_date": "2024-10-01"
            }).encode("utf-8")
        )

    assert len(repo._parameters) == initial_param_count
    assert len(repo._rules_by_code) == initial_rule_count
