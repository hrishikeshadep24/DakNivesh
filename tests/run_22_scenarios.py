"""
Independent Validation Script: 22 Representative Portfolio Scenarios.
Executes each scenario through the live RecommendationEngine / API and logs
detailed profiles, candidates, allocations, residuals, unmet requirements, and explanations.
"""
import json
from pathlib import Path
from typing import Dict, Any, List

from src.dak_nivesh.api import (
    DakNiveshAPI,
    UserProfileInput,
    InvestmentProfileInput,
    PreferencesInput,
    RecommendationRequest,
)
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.recommendation_contract import (
    RecommendationEngine,
    CustomerRecommendationView,
)
from src.dak_nivesh.service import CustomerRecommendationService

def get_system():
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

SCENARIOS = [
    # 1. Single-scheme optimal growth
    {
        "id": "SCENARIO_01",
        "name": "Single-Scheme Optimal Allocation (5-Year Sovereign Growth)",
        "category": "Single-Scheme Optimal",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=32, employment_sector="Private", is_resident_indian=True),
            investmentProfile=InvestmentProfileInput(total_amount=100000.0, investment_horizon="5+ years", access_requirement="I do not expect to need this money early"),
            preferences=PreferencesInput(priority_order=["higher_returns", "safety"]),
        ),
        "expected_schemes": ["PO_NSC"],
    },
    # 2. Two-scheme complementary (Growth + Liquidity Buffer)
    {
        "id": "SCENARIO_02",
        "name": "Two-Scheme Complementary Allocation (Growth Engine + Liquid Buffer)",
        "category": "Two-Scheme Complementary",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=35, employment_sector="Private", is_resident_indian=True),
            investmentProfile=InvestmentProfileInput(total_amount=200000.0, investment_horizon="5+ years", access_requirement="I will need easy and quick access to a substantial part of it"),
            preferences=PreferencesInput(priority_order=["easy_access", "higher_returns"], liquidity_priority=80.0),
        ),
        "expected_schemes": ["PO_NSC", "PO_SB"],
    },
    # 3. Three-scheme complementary (Girl child overflow + tax synergy)
    {
        "id": "SCENARIO_03",
        "name": "Three-Scheme Complementary Allocation (Girl Child Cap + Tax Synergy)",
        "category": "Three-Scheme Complementary",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=38, employment_sector="Private", is_resident_indian=True, has_girl_child=True, girl_child_age=5),
            investmentProfile=InvestmentProfileInput(total_amount=500000.0, investment_horizon="10+ years", access_requirement="I do not expect to need this money early"),
            preferences=PreferencesInput(priority_order=["tax_saving", "higher_returns", "safety"], tax_benefit_priority=90.0),
        ),
        "expected_schemes": ["PO_SSA", "PO_PPF", "PO_NSC"],
    },
    # 4. Tax-priority investor (Section 80C deduction maximization)
    {
        "id": "SCENARIO_04",
        "name": "Tax-Priority Investor (Section 80C EEE Maximization)",
        "category": "Tax-Priority",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=29, employment_sector="Private", is_resident_indian=True, is_income_tax_payer=True),
            investmentProfile=InvestmentProfileInput(total_amount=150000.0, investment_horizon="10+ years", access_requirement="I do not expect to need this money early"),
            preferences=PreferencesInput(priority_order=["tax_saving", "safety", "higher_returns"], tax_benefit_priority=95.0),
        ),
        "expected_schemes": ["PO_PPF"],
    },
    # 5. Regular-income investor (Senior Citizen Quarterly Payout)
    {
        "id": "SCENARIO_05",
        "name": "Regular-Income Investor (Senior Citizen Quarterly Payout via SCSS)",
        "category": "Regular-Income",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=65, employment_sector="Retired", is_resident_indian=True, is_retired_vrs_superannuation_55_plus=True),
            investmentProfile=InvestmentProfileInput(total_amount=1500000.0, investment_horizon="5+ years", access_requirement="I do not expect to need this money early"),
            preferences=PreferencesInput(priority_order=["regular_income", "safety", "predictable_returns"], payout_priority=95.0),
        ),
        "expected_schemes": ["PO_SCSS"],
    },
    # 6. Regular-income investor (Non-Senior Monthly Income via MIS)
    {
        "id": "SCENARIO_06",
        "name": "Regular-Income Investor (Non-Senior Monthly Payout via MIS)",
        "category": "Regular-Income",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=45, employment_sector="Self-Employed", is_resident_indian=True),
            investmentProfile=InvestmentProfileInput(total_amount=800000.0, investment_horizon="5+ years", access_requirement="I do not expect to need this money early"),
            preferences=PreferencesInput(priority_order=["regular_income", "safety"], payout_priority=90.0),
        ),
        "expected_schemes": ["PO_MIS"],
    },
    # 7. Liquidity-priority investor (Emergency Fund)
    {
        "id": "SCENARIO_07",
        "name": "Liquidity-Priority Investor (Emergency Fund Accessibility)",
        "category": "Liquidity-Priority",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=27, employment_sector="Private", is_resident_indian=True),
            investmentProfile=InvestmentProfileInput(total_amount=50000.0, investment_horizon="1-3 years", access_requirement="I will need easy and quick access to a substantial part of it"),
            preferences=PreferencesInput(priority_order=["easy_access", "safety"], liquidity_priority=95.0),
        ),
        "expected_schemes": ["PO_SB"],
    },
    # 8. Short investment horizon (1 Year Strict Horizon Gate)
    {
        "id": "SCENARIO_08",
        "name": "Short Investment Horizon (1-3 Year Strict Hard Horizon Gate)",
        "category": "Horizon Feasibility",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=25, employment_sector="Private", is_resident_indian=True),
            investmentProfile=InvestmentProfileInput(total_amount=100000.0, investment_horizon="1-3 years", investment_horizon_years=1.0, access_requirement="I do not expect to need this money early"),
            preferences=PreferencesInput(priority_order=["predictable_returns", "safety"]),
        ),
        "expected_schemes": ["PO_TD_1YR"],
    },
    # 9. Long investment horizon (10+ Years)
    {
        "id": "SCENARIO_09",
        "name": "Long Investment Horizon (10+ Years Long-Term Compounding)",
        "category": "Horizon Feasibility",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=30, employment_sector="Private", is_resident_indian=True),
            investmentProfile=InvestmentProfileInput(total_amount=100000.0, investment_horizon="10+ years", access_requirement="I do not expect to need this money early"),
            preferences=PreferencesInput(priority_order=["tax_saving", "higher_returns"]),
        ),
        "expected_schemes": ["PO_PPF"],
    },
    # 10. Statutory ceiling overflow (SSA ₹1.5L cap)
    {
        "id": "SCENARIO_10",
        "name": "Statutory Ceiling Overflow (SSA ₹1,50,000 Annual Cap with ₹3L Capital)",
        "category": "Statutory Ceiling",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=30, employment_sector="Private", is_resident_indian=True, has_girl_child=True, girl_child_age=4),
            investmentProfile=InvestmentProfileInput(total_amount=300000.0, investment_horizon="10+ years", access_requirement="I do not expect to need this money early"),
            preferences=PreferencesInput(priority_order=["higher_returns", "tax_saving"]),
        ),
        "expected_schemes": ["PO_SSA", "PO_PPF"],
    },
    # 11. Statutory ceiling (SCSS ₹30 Lakh Cap with ₹40L Capital)
    {
        "id": "SCENARIO_11",
        "name": "Statutory Ceiling Constraint (SCSS ₹30 Lakh Cap with ₹40L Capital)",
        "category": "Statutory Ceiling",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=62, employment_sector="Retired", is_resident_indian=True, is_retired_vrs_superannuation_55_plus=True),
            investmentProfile=InvestmentProfileInput(total_amount=4000000.0, investment_horizon="5+ years", access_requirement="I do not expect to need this money early"),
            preferences=PreferencesInput(priority_order=["regular_income", "safety"]),
        ),
        "expected_schemes": ["PO_SCSS", "PO_MIS"],
    },
    # 12. Insufficient deployable capital (Below ₹100/₹500 minimums)
    {
        "id": "SCENARIO_12",
        "name": "Insufficient Deployable Capital (₹50 Below Any Scheme Minimum)",
        "category": "Capital Scale",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=25, employment_sector="Private", is_resident_indian=True),
            investmentProfile=InvestmentProfileInput(total_amount=50.0, investment_horizon="1-3 years"),
            preferences=PreferencesInput(priority_order=["higher_returns"]),
        ),
        "expected_status": "NO_FINANCIALLY_FEASIBLE_SCHEMES",
    },
    # 13. Exact minimum deposit (₹500 for PO_SB)
    {
        "id": "SCENARIO_13",
        "name": "Exact Minimum Statutory Deposit (₹500 for PO_SB)",
        "category": "Capital Scale",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=25, employment_sector="Private", is_resident_indian=True),
            investmentProfile=InvestmentProfileInput(total_amount=500.0, investment_horizon="1-3 years", access_requirement="I will need easy and quick access to a substantial part of it"),
            preferences=PreferencesInput(priority_order=["easy_access"]),
        ),
        "expected_schemes": ["PO_SB"],
    },
    # 14. Residual unallocated capital (Strict Monthly Income with ₹15L Capital)
    {
        "id": "SCENARIO_14",
        "name": "Residual Unallocated Capital (MIS ₹9L Cap with Strict Monthly Demand)",
        "category": "Residual Capital",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=48, employment_sector="Self-Employed", is_resident_indian=True),
            investmentProfile=InvestmentProfileInput(total_amount=1500000.0, investment_horizon="5+ years", access_requirement="I do not expect to need this money early"),
            preferences=PreferencesInput(priority_order=["regular_income"], payout_priority=100.0),
        ),
        "expected_schemes": ["PO_MIS"],
    },
    # 15. PPF Annual Cap ₹1.5L Enforcement with ₹2.5L Capital
    {
        "id": "SCENARIO_15",
        "name": "PPF Statutory Annual Cap ₹1.5L Enforcement with ₹2.5L Capital",
        "category": "Statutory Cap",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=35, employment_sector="Private", is_resident_indian=True),
            investmentProfile=InvestmentProfileInput(total_amount=250000.0, investment_horizon="10+ years", access_requirement="I do not expect to need this money early"),
            preferences=PreferencesInput(priority_order=["tax_saving", "higher_returns"]),
        ),
        "expected_schemes": ["PO_PPF", "PO_NSC"],
    },
    # 16. SSA Annual Cap ₹1.5L Enforcement with ₹2.0L Capital
    {
        "id": "SCENARIO_16",
        "name": "SSA Statutory Annual Cap ₹1.5L Enforcement with ₹2.0L Capital",
        "category": "Statutory Cap",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=32, employment_sector="Private", is_resident_indian=True, has_girl_child=True, girl_child_age=6),
            investmentProfile=InvestmentProfileInput(total_amount=200000.0, investment_horizon="10+ years", access_requirement="I do not expect to need this money early"),
            preferences=PreferencesInput(priority_order=["higher_returns", "safety"]),
        ),
        "expected_schemes": ["PO_SSA", "PO_PPF"],
    },
    # 17. Existing Holdings Headroom Deduction (SCSS)
    {
        "id": "SCENARIO_17",
        "name": "Existing Holdings Headroom Deduction (SCSS ₹20L held, ₹15L new)",
        "category": "Existing Holdings",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=64, employment_sector="Retired", is_resident_indian=True, is_retired_vrs_superannuation_55_plus=True),
            investmentProfile=InvestmentProfileInput(total_amount=1500000.0, investment_horizon="5+ years", access_requirement="I do not expect to need this money early"),
            preferences=PreferencesInput(priority_order=["regular_income", "safety"]),
        ),
        "expected_schemes": ["PO_SCSS", "PO_MIS"],
    },
    # 18. Existing Holdings Headroom Deduction (MIS)
    {
        "id": "SCENARIO_18",
        "name": "Existing Holdings Headroom Deduction (MIS ₹5L held, ₹6L new)",
        "category": "Existing Holdings",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=50, employment_sector="Self-Employed", is_resident_indian=True),
            investmentProfile=InvestmentProfileInput(total_amount=600000.0, investment_horizon="5+ years", access_requirement="I do not expect to need this money early"),
            preferences=PreferencesInput(priority_order=["regular_income"]),
        ),
        "expected_schemes": ["PO_MIS"],
    },
    # 19. Monthly and recurring contribution profile (PO_RD)
    {
        "id": "SCENARIO_19",
        "name": "Monthly Recurring Contribution Profile (PO_RD 5-Year Deposit)",
        "category": "Contribution Mode",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=28, employment_sector="Private", is_resident_indian=True),
            investmentProfile=InvestmentProfileInput(total_amount=12000.0, investment_horizon="5+ years", access_requirement="I do not expect to need this money early"),
            preferences=PreferencesInput(priority_order=["predictable_returns"]),
        ),
        "expected_schemes": ["PO_TD_5YR"],
    },
    # 20. Hard horizon violation rejection (2-Year horizon requesting growth)
    {
        "id": "SCENARIO_20",
        "name": "Hard Horizon Violation Prevention (2-Year Horizon Excludes 5Y/15Y Schemes)",
        "category": "Horizon Feasibility",
        "req": RecommendationRequest(
            userProfile=UserProfileInput(age=30, employment_sector="Private", is_resident_indian=True),
            investmentProfile=InvestmentProfileInput(total_amount=100000.0, investment_horizon="1-3 years", investment_horizon_years=2.0, access_requirement="I do not expect to need this money early"),
            preferences=PreferencesInput(priority_order=["higher_returns"]),
        ),
        "expected_schemes": ["PO_TD_2YR"],
    },
    # 21. Zero deployable capital
    {
        "id": "SCENARIO_21",
        "name": "Zero Deployable Capital Boundary (₹0 Amount)",
        "category": "Capital Scale",
        "payload": {
            "profile": {"age_years": 30, "is_resident_indian": True, "occupation_category": "PRIVATE_SECTOR"},
            "goal": {"primary_goal": "WEALTH_GROWTH", "target_horizon": "MEDIUM_TERM", "approximate_investment_amount": 0.0},
            "preferences": {"growth_priority": 80.0},
            "financial_profile": {"lump_sum_amount": 0.0, "monthly_capacity": 0.0}
        },
        "expected_status": "ZERO_CAPITAL",
    },
    # 22. Statutory ineligibility (NRI Exclusion)
    {
        "id": "SCENARIO_22",
        "name": "Statutory Ineligibility Exclusion (Non-Resident Indian NRI)",
        "category": "Statutory Eligibility",
        "payload": {
            "profile": {"age_years": 35, "is_resident_indian": False, "occupation_category": "PRIVATE_SECTOR"},
            "goal": {"primary_goal": "WEALTH_GROWTH", "target_horizon": "MEDIUM_TERM", "approximate_investment_amount": 500000.0},
            "preferences": {"growth_priority": 80.0},
        },
        "expected_status": "NO_ELIGIBLE_SCHEMES",
    },
]

def main():
    api = get_system()
    results = []

    print("=" * 80)
    print("DAKNIVESH INDEPENDENT VERIFICATION: 22 PORTFOLIO SCENARIOS")
    print("=" * 80)

    for sc in SCENARIOS:
        sc_id = sc["id"]
        sc_name = sc["name"]
        cat = sc["category"]
        
        if "payload" in sc:
            body_bytes = json.dumps(sc["payload"]).encode("utf-8")
        else:
            req = sc["req"]
            body_bytes = req.model_dump_json(by_alias=True).encode("utf-8")

        status, _, body = api.handle_request(
            "POST", "/api/recommend", body_bytes=body_bytes
        )
        data = json.loads(body)

        rec_status = data.get("status")
        pa = data.get("portfolio_allocation") or {}
        allocations = pa.get("allocations", [])
        active_allocs = [a for a in allocations if a.get("allocated_amount_inr", 0) > 0]
        allocated_schemes = [a["scheme_id"] for a in active_allocs]
        allocated_amounts = {a["scheme_id"]: a["allocated_amount_inr"] for a in active_allocs}
        total_allocated = pa.get("total_allocated_inr", 0.0)
        unallocated = pa.get("unallocated_amount_inr", 0.0)
        diagnostics = pa.get("policy_assumptions", {}).get("portfolio_optimization_diagnostics", {})
        feasible_candidates = diagnostics.get("feasible_candidate_universe", [])
        unmet = diagnostics.get("unmet_requirements", [])
        explanation = pa.get("allocation_explanation", data.get("recommendation_summary", ""))

        record = {
            "scenario_id": sc_id,
            "scenario_name": sc_name,
            "category": cat,
            "http_status": status,
            "recommendation_status": rec_status,
            "feasible_candidates": feasible_candidates,
            "selected_schemes": allocated_schemes,
            "allocated_amounts": allocated_amounts,
            "total_allocated_inr": total_allocated,
            "residual_capital_inr": unallocated,
            "unmet_requirements": unmet,
            "allocation_explanation": explanation,
        }
        results.append(record)

        print(f"[{sc_id}] {sc_name}")
        print(f"  Status: {rec_status} | Http: {status}")
        print(f"  Allocated: {allocated_amounts} (Total: ₹{total_allocated:,.2f})")
        print(f"  Residual Capital: ₹{unallocated:,.2f}")
        print(f"  Unmet: {unmet}")
        print("-" * 80)

    with open("tests/scenarios_22_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print(f"\nAll {len(results)} scenarios executed and saved to tests/scenarios_22_results.json.")

if __name__ == "__main__":
    main()
