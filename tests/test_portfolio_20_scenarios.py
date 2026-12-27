"""
Independent Verification: 22 Representative Portfolio Scenarios.
Tests live RecommendationEngine / API across:
- Single-scheme optimal allocation
- Two-scheme complementary allocation
- Three-scheme allocation
- Tax-priority investors
- Regular-income investors
- Liquidity-priority investors
- Short and long investment horizons
- Statutory ceiling constraints
- Insufficient deployable capital
- Residual unallocated capital
- PPF and SSA annual contribution limits
- Existing holdings headroom deduction
- Monthly and recurring contribution profiles
- Hard horizon violation prevention
- Zero capital & statutory ineligibility
"""
import json
from pathlib import Path
import pytest
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.recommendation_contract import RecommendationEngine
from src.dak_nivesh.service import CustomerRecommendationService
from src.dak_nivesh.api import DakNiveshAPI

@pytest.fixture(scope="module")
def api():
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

def run_recommend(api, payload: dict) -> dict:
    body = json.dumps(payload).encode("utf-8")
    status, _, data = api.handle_request("POST", "/api/recommend", body_bytes=body)
    assert status == 200, f"API failed with status {status}: {data}"
    return json.loads(data)

def test_scenario_01_single_scheme_optimal_growth(api):
    """Scenario 1: Single-scheme optimal - 5-year growth, 100k capital, no liquidity need."""
    payload = {
        "profile": {"age_years": 32, "resident_status": "RESIDENT_INDIAN", "employment_status": "PRIVATE_SECTOR"},
        "goal": {"goal_category": "WEALTH_GROWTH", "target_horizon": "5-10 years", "required_liquidity": "LOW"},
        "preferences": {"priority_order": ["higher_returns", "capital_protection"]},
        "financial_profile": {"lump_sum_amount": 100000.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    assert alloc.get("allocation_status") in ("FULLY_ALLOCATED", "ALLOCATED")
    allocs = alloc.get("allocations", [])
    assert len(allocs) == 1, f"Expected single scheme, got {len(allocs)}: {[a['scheme_id'] for a in allocs]}"
    assert allocs[0]["scheme_id"] == "PO_NSC"
    assert allocs[0]["allocated_amount_inr"] == 100000.0
    assert alloc.get("unallocated_amount_inr") == 0.0

def test_scenario_02_two_scheme_complementary_growth_plus_liquidity(api):
    """Scenario 2: Two-scheme complementary - Growth + Dedicated Liquidity Buffer."""
    payload = {
        "profile": {"age_years": 35, "resident_status": "RESIDENT_INDIAN", "employment_status": "PRIVATE_SECTOR"},
        "goal": {"goal_category": "WEALTH_GROWTH", "target_horizon": "5-10 years", "required_liquidity": "HIGH"},
        "preferences": {"priority_order": ["easy_access", "higher_returns"], "liquidity_priority": 80.0},
        "financial_profile": {"lump_sum_amount": 200000.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    allocs = alloc.get("allocations", [])
    active = [a for a in allocs if a["allocated_amount_inr"] > 0]
    assert len(active) == 2, f"Expected 2 schemes, got {[a['scheme_id'] for a in active]}"
    sids = {a["scheme_id"] for a in active}
    assert "PO_SB" in sids, "PO_SB must be present as liquidity buffer"
    roles = {a["role"] for a in active}
    assert "LIQUIDITY_BUFFER" in roles

def test_scenario_03_three_scheme_girl_child_overflow_tax_synergy(api):
    """Scenario 3: Three-scheme complementary - SSA (1.5L) + PPF (1.5L) + NSC (2.0L)."""
    payload = {
        "profile": {
            "age_years": 38, "resident_status": "RESIDENT_INDIAN", "employment_status": "PRIVATE_SECTOR",
            "has_girl_child": True, "girl_child_age_years": 5
        },
        "goal": {"goal_category": "CHILD_EDUCATION", "target_horizon": "10+ years", "required_liquidity": "LOW"},
        "preferences": {"priority_order": ["tax_saving", "higher_returns", "capital_protection"]},
        "financial_profile": {"lump_sum_amount": 500000.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    allocs = [a for a in alloc.get("allocations", []) if a["allocated_amount_inr"] > 0]
    assert len(allocs) == 3, f"Expected 3 schemes for 500k girl child, got {[a['scheme_id'] for a in allocs]}"
    alloc_map = {a["scheme_id"]: a["allocated_amount_inr"] for a in allocs}
    assert alloc_map.get("PO_SSA") == 150000.0, "SSA must be capped at 1.5L"
    assert alloc_map.get("PO_PPF") == 150000.0, "PPF must be capped at 1.5L"
    assert alloc_map.get("PO_NSC") == 200000.0, "NSC must absorb remaining 2.0L"
    assert alloc.get("unallocated_amount_inr") == 0.0

def test_scenario_04_tax_priority_investor_ppf(api):
    """Scenario 4: Tax-priority investor with 1.5L capital, 15y horizon -> PPF."""
    payload = {
        "profile": {"age_years": 29, "resident_status": "RESIDENT_INDIAN", "employment_status": "PRIVATE_SECTOR", "has_girl_child": False},
        "goal": {"goal_category": "WEALTH_GROWTH", "target_horizon": "10+ years", "required_liquidity": "LOW"},
        "preferences": {"priority_order": ["tax_saving", "capital_protection", "higher_returns"], "tax_saving_priority": 90.0},
        "financial_profile": {"lump_sum_amount": 150000.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    allocs = [a for a in alloc.get("allocations", []) if a["allocated_amount_inr"] > 0]
    assert len(allocs) == 1
    assert allocs[0]["scheme_id"] == "PO_PPF"
    assert allocs[0]["allocated_amount_inr"] == 150000.0

def test_scenario_05_regular_income_senior_citizen(api):
    """Scenario 5: Regular income for Senior Citizen -> SCSS."""
    payload = {
        "profile": {"age_years": 65, "resident_status": "RESIDENT_INDIAN", "employment_status": "RETIRED", "is_retired_vrs_superannuation_55_plus": True},
        "goal": {"goal_category": "REGULAR_INCOME", "target_horizon": "5-10 years", "required_liquidity": "LOW"},
        "preferences": {"priority_order": ["regular_income", "safety", "predictable_returns"]},
        "financial_profile": {"lump_sum_amount": 1500000.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    allocs = [a for a in alloc.get("allocations", []) if a["allocated_amount_inr"] > 0]
    assert len(allocs) == 1
    assert allocs[0]["scheme_id"] == "PO_SCSS"
    assert allocs[0]["allocated_amount_inr"] == 1500000.0
    assert allocs[0]["role"] in ("REGULAR_PAYOUT", "PRIMARY_GROWTH")

def test_scenario_06_regular_income_non_senior_mis(api):
    """Scenario 6: Regular income for non-senior -> PO_MIS."""
    payload = {
        "profile": {"age_years": 45, "resident_status": "RESIDENT_INDIAN", "employment_status": "SELF_EMPLOYED"},
        "goal": {"goal_category": "REGULAR_INCOME", "target_horizon": "5-10 years", "required_liquidity": "LOW"},
        "preferences": {"priority_order": ["regular_income", "safety"]},
        "financial_profile": {"lump_sum_amount": 800000.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    allocs = [a for a in alloc.get("allocations", []) if a["allocated_amount_inr"] > 0]
    assert len(allocs) == 1
    assert allocs[0]["scheme_id"] == "PO_MIS"
    assert allocs[0]["allocated_amount_inr"] == 800000.0
    assert allocs[0]["role"] == "REGULAR_PAYOUT"

def test_scenario_07_liquidity_priority_investor(api):
    """Scenario 7: Short-term emergency fund with high liquidity."""
    payload = {
        "profile": {"age_years": 27, "resident_status": "RESIDENT_INDIAN", "employment_status": "PRIVATE_SECTOR"},
        "goal": {"goal_category": "EMERGENCY_FUND", "target_horizon": "1-3 years", "required_liquidity": "HIGH"},
        "preferences": {"priority_order": ["easy_access", "capital_protection"]},
        "financial_profile": {"lump_sum_amount": 50000.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    allocs = [a for a in alloc.get("allocations", []) if a["allocated_amount_inr"] > 0]
    sids = {a["scheme_id"] for a in allocs}
    assert "PO_SB" in sids, "PO_SB must be included for high liquidity emergency fund"

def test_scenario_08_short_horizon_1_year_gate(api):
    """Scenario 8: 1-year horizon strict gate - 5y and 15y schemes must be excluded."""
    payload = {
        "profile": {"age_years": 25, "resident_status": "RESIDENT_INDIAN", "employment_status": "PRIVATE_SECTOR"},
        "goal": {"goal_category": "WEALTH_GROWTH", "target_horizon": "1-3 years", "required_liquidity": "LOW"},
        "preferences": {"priority_order": ["predictable_returns", "capital_protection"]},
        "financial_profile": {"lump_sum_amount": 100000.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    allocs = [a for a in alloc.get("allocations", []) if a["allocated_amount_inr"] > 0]
    forbidden_long = {"PO_NSC", "PO_MIS", "PO_SCSS", "PO_PPF", "PO_SSA", "PO_KVP", "PO_TD_5YR"}
    for a in allocs:
        assert a["scheme_id"] not in forbidden_long, f"Long-term scheme {a['scheme_id']} allocated for 1-3y horizon!"

def test_scenario_09_long_horizon_15_years(api):
    """Scenario 9: 15-year horizon permits PPF and NSC."""
    payload = {
        "profile": {"age_years": 30, "resident_status": "RESIDENT_INDIAN", "employment_status": "PRIVATE_SECTOR", "has_girl_child": False},
        "goal": {"goal_category": "RETIREMENT", "target_horizon": "10+ years", "required_liquidity": "LOW"},
        "preferences": {"priority_order": ["tax_saving", "higher_returns"]},
        "financial_profile": {"lump_sum_amount": 100000.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    allocs = [a for a in alloc.get("allocations", []) if a["allocated_amount_inr"] > 0]
    assert len(allocs) >= 1
    assert allocs[0]["scheme_id"] in ("PO_PPF", "PO_NSC")

def test_scenario_10_statutory_ceiling_ssa_overflow(api):
    """Scenario 10: 300k capital for SSA (annual cap 150k) -> overflow absorbed."""
    payload = {
        "profile": {
            "age_years": 30, "resident_status": "RESIDENT_INDIAN", "employment_status": "PRIVATE_SECTOR",
            "has_girl_child": True, "girl_child_age_years": 4
        },
        "goal": {"goal_category": "CHILD_EDUCATION", "target_horizon": "10+ years", "required_liquidity": "LOW"},
        "preferences": {"priority_order": ["higher_returns", "tax_saving"]},
        "financial_profile": {"lump_sum_amount": 300000.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    allocs = [a for a in alloc.get("allocations", []) if a["allocated_amount_inr"] > 0]
    alloc_map = {a["scheme_id"]: a["allocated_amount_inr"] for a in allocs}
    assert alloc_map.get("PO_SSA") == 150000.0, "SSA must not exceed 1.5L annual cap"
    assert alloc.get("total_allocated_inr") == 300000.0

def test_scenario_11_statutory_ceiling_scss_30_lakh_cap(api):
    """Scenario 11: 40 Lakh capital for SCSS (statutory cap 30 Lakh)."""
    payload = {
        "profile": {"age_years": 62, "resident_status": "RESIDENT_INDIAN", "employment_status": "RETIRED", "is_retired_vrs_superannuation_55_plus": True},
        "goal": {"goal_category": "REGULAR_INCOME", "target_horizon": "5-10 years", "required_liquidity": "LOW"},
        "preferences": {"priority_order": ["regular_income", "safety"]},
        "financial_profile": {"lump_sum_amount": 4000000.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    allocs = [a for a in alloc.get("allocations", []) if a["allocated_amount_inr"] > 0]
    alloc_map = {a["scheme_id"]: a["allocated_amount_inr"] for a in allocs}
    assert alloc_map.get("PO_SCSS") <= 3000000.0, f"SCSS exceeded 30L cap: {alloc_map.get('PO_SCSS')}"
    # Surplus should either be absorbed in MIS (up to 9L) or residual
    assert alloc.get("total_allocated_inr") + alloc.get("unallocated_amount_inr") == 4000000.0

def test_scenario_12_insufficient_deployable_capital(api):
    """Scenario 12: Deployable capital ₹50 (below any scheme minimum deposit)."""
    payload = {
        "profile": {"age_years": 25, "resident_status": "RESIDENT_INDIAN", "employment_status": "PRIVATE_SECTOR"},
        "goal": {"goal_category": "WEALTH_GROWTH", "target_horizon": "1-3 years"},
        "preferences": {"priority_order": ["higher_returns"]},
        "financial_profile": {"lump_sum_amount": 50.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    assert res.get("recommendation_status") == "NO_FINANCIALLY_FEASIBLE_SCHEMES"

def test_scenario_13_exact_minimum_deposit(api):
    """Scenario 13: Exact minimum deposit ₹500 for PO_SB."""
    payload = {
        "profile": {"age_years": 25, "resident_status": "RESIDENT_INDIAN", "employment_status": "PRIVATE_SECTOR"},
        "goal": {"goal_category": "EMERGENCY_FUND", "target_horizon": "1-3 years", "required_liquidity": "HIGH"},
        "preferences": {"priority_order": ["easy_access"]},
        "financial_profile": {"lump_sum_amount": 500.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    assert alloc.get("total_allocated_inr") == 500.0
    allocs = [a for a in alloc.get("allocations", []) if a["allocated_amount_inr"] > 0]
    assert len(allocs) == 1
    assert allocs[0]["scheme_id"] == "PO_SB"

def test_scenario_14_residual_unallocated_capital_mis_cap(api):
    """Scenario 14: ₹15L capital for strict monthly income (MIS cap is ₹9L for single)."""
    payload = {
        "profile": {"age_years": 48, "resident_status": "RESIDENT_INDIAN", "employment_status": "SELF_EMPLOYED"},
        "goal": {"goal_category": "REGULAR_INCOME", "target_horizon": "5-10 years", "required_liquidity": "LOW"},
        "preferences": {"priority_order": ["regular_income"]},
        "financial_profile": {"lump_sum_amount": 1500000.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    alloc_map = {a["scheme_id"]: a["allocated_amount_inr"] for a in alloc.get("allocations", [])}
    assert alloc_map.get("PO_MIS") == 900000.0, "MIS single account cap is 9L"
    assert alloc.get("unallocated_amount_inr") == 600000.0
    assert alloc.get("allocation_status") == "CAPACITY_CONSTRAINED"

def test_scenario_15_ppf_annual_cap_150k(api):
    """Scenario 15: ₹2,50,000 capital with PPF tax priority -> PPF gets exactly 1.5L."""
    payload = {
        "profile": {"age_years": 35, "resident_status": "RESIDENT_INDIAN", "employment_status": "PRIVATE_SECTOR", "has_girl_child": False},
        "goal": {"goal_category": "WEALTH_GROWTH", "target_horizon": "10+ years", "required_liquidity": "LOW"},
        "preferences": {"priority_order": ["tax_saving", "higher_returns"]},
        "financial_profile": {"lump_sum_amount": 250000.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    alloc_map = {a["scheme_id"]: a["allocated_amount_inr"] for a in alloc.get("allocations", [])}
    assert alloc_map.get("PO_PPF") == 150000.0, "PPF must not exceed 1.5L"
    assert alloc.get("total_allocated_inr") == 250000.0

def test_scenario_16_ssa_annual_cap_150k(api):
    """Scenario 16: ₹2,00,000 capital for girl child -> SSA gets exactly 1.5L."""
    payload = {
        "profile": {
            "age_years": 32, "resident_status": "RESIDENT_INDIAN", "employment_status": "PRIVATE_SECTOR",
            "has_girl_child": True, "girl_child_age_years": 6
        },
        "goal": {"goal_category": "CHILD_EDUCATION", "target_horizon": "10+ years", "required_liquidity": "LOW"},
        "preferences": {"priority_order": ["higher_returns", "capital_protection"]},
        "financial_profile": {"lump_sum_amount": 200000.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    alloc_map = {a["scheme_id"]: a["allocated_amount_inr"] for a in alloc.get("allocations", [])}
    assert alloc_map.get("PO_SSA") == 150000.0, "SSA must not exceed 1.5L"
    assert alloc.get("total_allocated_inr") == 200000.0

def test_scenario_17_existing_holdings_headroom_scss(api):
    """Scenario 17: Existing holdings headroom deduction for SCSS."""
    payload = {
        "profile": {"age_years": 64, "resident_status": "RESIDENT_INDIAN", "employment_status": "RETIRED", "is_retired_vrs_superannuation_55_plus": True},
        "goal": {"goal_category": "REGULAR_INCOME", "target_horizon": "5-10 years", "required_liquidity": "LOW"},
        "preferences": {"priority_order": ["regular_income", "safety"]},
        "financial_profile": {
            "lump_sum_amount": 1500000.0,
            "monthly_capacity": 0.0,
            "existing_scheme_holdings": {"PO_SCSS": 2000000.0}  # 20L already invested; 10L headroom left
        }
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    alloc_map = {a["scheme_id"]: a["allocated_amount_inr"] for a in alloc.get("allocations", [])}
    assert alloc_map.get("PO_SCSS", 0.0) <= 1000000.0, f"SCSS headroom violated: allocated {alloc_map.get('PO_SCSS')}"

def test_scenario_18_existing_holdings_headroom_mis(api):
    """Scenario 18: Existing holdings headroom deduction for MIS."""
    payload = {
        "profile": {"age_years": 50, "resident_status": "RESIDENT_INDIAN", "employment_status": "SELF_EMPLOYED"},
        "goal": {"goal_category": "REGULAR_INCOME", "target_horizon": "5-10 years", "required_liquidity": "LOW"},
        "preferences": {"priority_order": ["regular_income"]},
        "financial_profile": {
            "lump_sum_amount": 600000.0,
            "monthly_capacity": 0.0,
            "existing_scheme_holdings": {"PO_MIS": 500000.0}  # 5L held; 4L headroom left
        }
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    alloc_map = {a["scheme_id"]: a["allocated_amount_inr"] for a in alloc.get("allocations", [])}
    assert alloc_map.get("PO_MIS", 0.0) <= 400000.0, f"MIS headroom violated: allocated {alloc_map.get('PO_MIS')}"

def test_scenario_19_monthly_recurring_profile(api):
    """Scenario 19: Pure monthly recurring deposit capacity ₹5,000/mo, lump sum ₹0."""
    payload = {
        "profile": {"age_years": 28, "resident_status": "RESIDENT_INDIAN", "employment_status": "PRIVATE_SECTOR"},
        "goal": {"goal_category": "WEALTH_GROWTH", "target_horizon": "5-10 years"},
        "preferences": {"priority_order": ["predictable_returns"]},
        "financial_profile": {"lump_sum_amount": 0.0, "monthly_capacity": 5000.0}
    }
    res = run_recommend(api, payload)
    # Status should indicate monthly feasibility or evaluation
    cand_ids = [c["scheme_id"] for c in res.get("recommended_candidates", [])]
    assert "PO_RD" in cand_ids, "PO_RD must be recommended for monthly recurring deposit"

def test_scenario_20_hard_horizon_violation_rejection_2_year(api):
    """Scenario 20: 2-Year Horizon strictly excludes 5y and 15y products."""
    payload = {
        "profile": {"age_years": 30, "resident_status": "RESIDENT_INDIAN", "employment_status": "PRIVATE_SECTOR"},
        "goal": {"goal_category": "WEALTH_GROWTH", "target_horizon": "1-3 years", "required_liquidity": "LOW"},
        "preferences": {"priority_order": ["higher_returns"]},
        "financial_profile": {"lump_sum_amount": 100000.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    allocs = [a for a in alloc.get("allocations", []) if a["allocated_amount_inr"] > 0]
    for a in allocs:
        assert a["scheme_id"] not in ("PO_NSC", "PO_PPF", "PO_MIS", "PO_SCSS", "PO_SSA", "PO_KVP", "PO_TD_5YR")
    sids = [a["scheme_id"] for a in allocs]
    assert any(s in ("PO_TD_1YR", "PO_TD_2YR", "PO_TD_3YR", "PO_SB") for s in sids)

def test_scenario_21_zero_capital(api):
    """Scenario 21: Zero deployable capital."""
    payload = {
        "profile": {"age_years": 30, "resident_status": "RESIDENT_INDIAN", "employment_status": "PRIVATE_SECTOR"},
        "goal": {"goal_category": "WEALTH_GROWTH", "target_horizon": "5-10 years"},
        "preferences": {"priority_order": ["higher_returns"]},
        "financial_profile": {"lump_sum_amount": 0.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    alloc = res.get("portfolio_allocation", {})
    assert alloc.get("total_allocated_inr") == 0.0
    assert alloc.get("unallocated_amount_inr") == 0.0
    assert alloc.get("allocation_status") == "ZERO_CAPITAL"

def test_scenario_22_statutory_ineligibility_nri(api):
    """Scenario 22: Non-Resident Indian (statutory exclusion from opening POSB accounts)."""
    payload = {
        "profile": {"age_years": 35, "resident_status": "NRI", "employment_status": "PRIVATE_SECTOR"},
        "goal": {"goal_category": "WEALTH_GROWTH", "target_horizon": "5-10 years"},
        "preferences": {"priority_order": ["higher_returns"]},
        "financial_profile": {"lump_sum_amount": 500000.0, "monthly_capacity": 0.0}
    }
    res = run_recommend(api, payload)
    assert res.get("recommendation_status") in ("NO_ELIGIBLE_SCHEMES", "NO_FINANCIALLY_FEASIBLE_SCHEMES")
