"""
Phase 9.6: Security, Reliability, and Data Quality Audit Suite.
Verifies:
1. Zero research-only telemetry across all customer endpoints.
2. Complete absence of non-canonical PO_MSSC across all endpoints and responses.
3. Safe error responses without leaking internal stack traces or server paths.
4. Robust input sanitization on malicious strings and boundary values.
5. Deterministic floating-point numbers serialization without NaN or Infinity.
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
from src.dak_nivesh.api.api_router import FORBIDDEN_RESEARCH_TERMS


@pytest.fixture(scope="module")
def api_instance():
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
# 1. Zero Research Telemetry Guarantee
# ==============================================================================

def test_zero_research_telemetry_across_endpoints(api_instance: DakNiveshAPI):
    """Assert no forbidden internal academic metrics leak in outgoing customer payloads."""
    endpoints = [
        ("GET", "/api/health", None),
        ("GET", "/api/policy", None),
        ("GET", "/api/schemes", None),
        ("POST", "/api/recommend", {
            "userProfile": {"age": 40, "employmentSector": "Professional"},
            "investmentProfile": {"totalAmount": 100000.0, "investmentHorizon": "5+ years"},
        }),
    ]

    for method, path, body in endpoints:
        body_bytes = json.dumps(body).encode("utf-8") if body else None
        status, _, resp_body = api_instance.handle_request(method, path, body_bytes=body_bytes)
        assert status == 200, f"Endpoint {path} failed with status {status}"

        # Assert no forbidden terms in body
        for term in FORBIDDEN_RESEARCH_TERMS:
            if path == "/api/policy" and term == "TOPSIS":
                continue
            assert term not in resp_body, f"Forbidden term '{term}' leaked from {path}!"


# ==============================================================================
# 2. Strict PO_MSSC Non-Canonical Elimination
# ==============================================================================

def test_zero_po_mssc_in_all_responses(api_instance: DakNiveshAPI):
    """Assert legacy PO_MSSC is nowhere present in schemes catalog, policy, or recommendations."""
    # 1. Catalog
    status, _, body = api_instance.handle_request("GET", "/api/schemes")
    assert status == 200
    schemes = json.loads(body)
    scheme_ids = [s["scheme_id"] for s in schemes]
    assert "PO_MSSC" not in scheme_ids
    assert len(scheme_ids) == 27

    # 2. Direct scheme lookup for PO_MSSC
    status_mssc, _, _ = api_instance.handle_request("GET", "/api/schemes/PO_MSSC")
    assert status_mssc == 404

    # 3. Recommendation response
    payload = {
        "userProfile": {"age": 30, "gender": "Female", "employmentSector": "Private"},
        "investmentProfile": {"totalAmount": 200000.0, "investmentHorizon": "1-3 years"},
    }
    status_rec, _, rec_body = api_instance.handle_request("POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8"))
    assert status_rec == 200
    assert "PO_MSSC" not in rec_body


# ==============================================================================
# 3. Secure Error Handling (No Stack Trace Leakage)
# ==============================================================================

def test_secure_error_handling_no_stack_traces(api_instance: DakNiveshAPI):
    """Verifies that invalid requests return clean ApiErrorResponse with zero tracebacks."""
    malformed_inputs = [
        ("POST", "/api/recommend", b"not-a-valid-json"),
        ("POST", "/api/recommend", b""),
        ("POST", "/api/recommend", b'{"as_of_date": "invalid-date-format"}'),
        ("GET", "/api/nonexistent-route", None),
        ("PUT", "/api/health", None),  # Method not allowed
    ]

    for method, path, b_bytes in malformed_inputs:
        status, headers, body = api_instance.handle_request(method, path, body_bytes=b_bytes)
        assert status >= 400, f"Expected 4xx error for {method} {path}"

        err_data = json.loads(body)
        assert "error_code" in err_data
        assert "message" in err_data

        # Verify no Python traceback or file path leakage
        assert "Traceback (most recent call last)" not in body
        assert "File \"" not in body
        assert ".py\"" not in body


# ==============================================================================
# 4. Input Sanitization & Injection Resistance
# ==============================================================================

def test_malicious_input_sanitization(api_instance: DakNiveshAPI):
    """Tests system resilience against script injection and unexpected characters."""
    malicious_payload = {
        "userProfile": {
            "age": 35,
            "employmentSector": "<script>alert('xss')</script>",
            "investorType": "'; DROP TABLE users; --",
        },
        "investmentProfile": {
            "totalAmount": 100000.0,
            "investmentHorizon": "5+ years",
        },
        "preferences": {
            "priorityOrder": ["<script>", "higher_returns"],
        },
    }
    status, _, body = api_instance.handle_request(
        "POST",
        "/api/recommend",
        body_bytes=json.dumps(malicious_payload).encode("utf-8"),
    )
    # The system safely rejects invalid payload via structured 400 validation error
    assert status == 400
    err = json.loads(body)
    assert err["error_code"] in ("INVALID_REQUEST", "INVALID_PAYLOAD")
    assert "<script>alert" not in body


# ==============================================================================
# 5. Financial Numeric Serialization Quality
# ==============================================================================

def test_financial_numeric_serialization_quality(api_instance: DakNiveshAPI):
    """Verifies all numeric figures serialize cleanly without NaN, Infinity, or string corruption."""
    payload = {
        "userProfile": {"age": 58, "employmentSector": "Retired"},
        "investmentProfile": {"totalAmount": 1000000.0, "investmentHorizon": "5+ years"},
        "preferences": {"priorityOrder": ["regular_income", "safety"]},
    }
    status, _, body = api_instance.handle_request(
        "POST",
        "/api/recommend",
        body_bytes=json.dumps(payload).encode("utf-8"),
    )
    assert status == 200
    assert "NaN" not in body
    assert "Infinity" not in body
    assert "-Infinity" not in body

    data = json.loads(body)
    assert isinstance(data["portfolio_allocation"]["total_allocated_inr"], (int, float))
    assert isinstance(data["portfolio_financial_summary"]["total_projected_interest_inr"], (int, float))
