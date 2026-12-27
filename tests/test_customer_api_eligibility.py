"""
Dak Nivesh Customer API: Direct Hard Eligibility Endpoint Test Suite.
Tests POST /api/eligibility across all 12 Phase 3 user journeys:
1. 25-year-old resident
2. 40-year-old resident
3. 65-year-old resident
4. rural resident
5. urban resident
6. NRI (is_resident_indian=False)
7. user without child information
8. user with child-related goal / girl child
9. user with unknown residency (is_resident_indian=None)
10. user without occupation information
11. user changing age through Edit information
12. user changing residency through Edit information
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


@pytest.fixture(scope="module")
def api_client():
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
        "as_of_date": date(2024, 4, 1)
    }


def _call_eligibility(api: DakNiveshAPI, payload: dict) -> tuple[int, dict]:
    status_code, headers, body_str = api.handle_request(
        method="POST",
        path="/api/eligibility",
        body_bytes=json.dumps(payload).encode("utf-8")
    )
    return status_code, json.loads(body_str)


# 1. 25-year-old resident
def test_scenario_1_resident_age_25(api_client):
    api: DakNiveshAPI = api_client["api"]
    payload = {
        "profile": {"age_years": 25, "is_resident_indian": True},
        "as_of_date": "2024-04-01"
    }
    status, data = _call_eligibility(api, payload)
    assert status == 200
    assert data["total_schemes_evaluated"] == 27
    eligible_ids = [s["scheme_id"] for s in data["eligible_schemes"]]
    assert "PO_SB" in eligible_ids
    assert "PO_TD_1YR" in eligible_ids
    assert "SOC_SEC_PMJJBY" in eligible_ids
    assert "PO_SCSS" in [s["scheme_id"] for s in data["ineligible_schemes"]]


# 2. 40-year-old resident
def test_scenario_2_resident_age_40(api_client):
    api: DakNiveshAPI = api_client["api"]
    payload = {
        "profile": {"age_years": 40, "is_resident_indian": True, "is_income_tax_payer": False},
        "as_of_date": "2024-04-01"
    }
    status, data = _call_eligibility(api, payload)
    assert status == 200
    eligible_ids = [s["scheme_id"] for s in data["eligible_schemes"]]
    assert "SOC_SEC_APY" in eligible_ids
    assert "SOC_SEC_PMJJBY" in eligible_ids


# 3. 65-year-old senior resident
def test_scenario_3_senior_age_65(api_client):
    api: DakNiveshAPI = api_client["api"]
    payload = {
        "profile": {"age_years": 65, "is_resident_indian": True},
        "as_of_date": "2024-04-01"
    }
    status, data = _call_eligibility(api, payload)
    assert status == 200
    eligible_ids = [s["scheme_id"] for s in data["eligible_schemes"]]
    ineligible_ids = [s["scheme_id"] for s in data["ineligible_schemes"]]
    assert "PO_SCSS" in eligible_ids
    assert "SOC_SEC_PMSBY" in eligible_ids
    assert "SOC_SEC_APY" in ineligible_ids
    assert "SOC_SEC_PMJJBY" in ineligible_ids


# 4. Rural resident
def test_scenario_4_rural_resident(api_client):
    api: DakNiveshAPI = api_client["api"]
    payload = {
        "profile": {"age_years": 30, "is_resident_indian": True, "is_rural_resident": True},
        "as_of_date": "2024-04-01"
    }
    status, data = _call_eligibility(api, payload)
    assert status == 200
    eligible_ids = [s["scheme_id"] for s in data["eligible_schemes"]]
    assert "RPLI_GRAM_SURAKSHA" in eligible_ids
    assert "RPLI_GRAM_SANTOSH" in eligible_ids


# 5. Urban resident
def test_scenario_5_urban_resident(api_client):
    api: DakNiveshAPI = api_client["api"]
    payload = {
        "profile": {"age_years": 30, "is_resident_indian": True, "is_rural_resident": False},
        "as_of_date": "2024-04-01"
    }
    status, data = _call_eligibility(api, payload)
    assert status == 200
    ineligible_ids = [s["scheme_id"] for s in data["ineligible_schemes"]]
    assert "RPLI_GRAM_SURAKSHA" in ineligible_ids


# 6. NRI (is_resident_indian=False)
def test_scenario_6_nri(api_client):
    api: DakNiveshAPI = api_client["api"]
    payload = {
        "profile": {"age_years": 30, "is_resident_indian": False},
        "as_of_date": "2024-04-01"
    }
    status, data = _call_eligibility(api, payload)
    assert status == 200
    ineligible_ids = [s["scheme_id"] for s in data["ineligible_schemes"]]
    assert "PO_SB" in ineligible_ids
    assert "PO_PPF" in ineligible_ids
    assert "PLI_SURAKSHA" in ineligible_ids


# 7. User without child information
def test_scenario_7_without_child_info(api_client):
    api: DakNiveshAPI = api_client["api"]
    payload = {
        "profile": {"age_years": 30, "is_resident_indian": True},
        "as_of_date": "2024-04-01"
    }
    status, data = _call_eligibility(api, payload)
    assert status == 200
    unknown_ids = [s["scheme_id"] for s in data["unknown_schemes"]]
    eligible_ids = [s["scheme_id"] for s in data["eligible_schemes"]]
    assert "PO_SSA" in unknown_ids
    assert "PLI_BAL_JEEVAN_BIMA" in unknown_ids
    assert "PO_SB" in eligible_ids
    assert "PO_TD_5YR" in eligible_ids


# 8. User with child information
def test_scenario_8_with_child_info(api_client):
    api: DakNiveshAPI = api_client["api"]
    payload = {
        "profile": {"age_years": 35, "is_resident_indian": True, "girl_child_age_years": 6},
        "as_of_date": "2024-04-01"
    }
    status, data = _call_eligibility(api, payload)
    assert status == 200
    eligible_ids = [s["scheme_id"] for s in data["eligible_schemes"]]
    assert "PO_SSA" in eligible_ids
    assert "PO_SSA" in [s["scheme_id"] for s in data["candidate_pool"]]


# 9. User with unknown residency (is_resident_indian=None)
def test_scenario_9_unknown_residency_provisional(api_client):
    api: DakNiveshAPI = api_client["api"]
    payload = {
        "profile": {"age_years": 30},
        "as_of_date": "2024-04-01"
    }
    status, data = _call_eligibility(api, payload)
    assert status == 200
    provisional_ids = [s["scheme_id"] for s in data["provisionally_eligible_schemes"]]
    assert "PO_SB" in provisional_ids
    assert len(data["confirmed_eligible_schemes"]) == 2


# 10. User without occupation information
def test_scenario_10_without_occupation(api_client):
    api: DakNiveshAPI = api_client["api"]
    payload = {
        "profile": {"age_years": 30, "is_resident_indian": True},
        "as_of_date": "2024-04-01"
    }
    status, data = _call_eligibility(api, payload)
    assert status == 200
    eligible_ids = [s["scheme_id"] for s in data["eligible_schemes"]]
    assert "PO_SB" in eligible_ids
    assert "PO_PPF" in eligible_ids


# 11. User changing age through Edit information
def test_scenario_11_edit_age(api_client):
    api: DakNiveshAPI = api_client["api"]
    payload1 = {
        "profile": {"age_years": 25, "is_resident_indian": True},
        "as_of_date": "2024-04-01"
    }
    status1, data1 = _call_eligibility(api, payload1)
    assert status1 == 200
    assert "PO_SCSS" in [s["scheme_id"] for s in data1["ineligible_schemes"]]

    payload2 = {
        "profile": {"age_years": 65, "is_resident_indian": True},
        "as_of_date": "2024-04-01"
    }
    status2, data2 = _call_eligibility(api, payload2)
    assert status2 == 200
    assert "PO_SCSS" in [s["scheme_id"] for s in data2["eligible_schemes"]]


# 12. User changing residency through Edit information
def test_scenario_12_edit_residency(api_client):
    api: DakNiveshAPI = api_client["api"]
    payload1 = {
        "profile": {"age_years": 30, "is_resident_indian": False},
        "as_of_date": "2024-04-01"
    }
    status1, data1 = _call_eligibility(api, payload1)
    assert status1 == 200
    assert "PO_SB" in [s["scheme_id"] for s in data1["ineligible_schemes"]]

    payload2 = {
        "profile": {"age_years": 30, "is_resident_indian": True},
        "as_of_date": "2024-04-01"
    }
    status2, data2 = _call_eligibility(api, payload2)
    assert status2 == 200
    assert "PO_SB" in [s["scheme_id"] for s in data2["eligible_schemes"]]
