"""
Test Suite for DakNivesh Recommendation Engine Redesign:
Candidate Set & 1 -> N Scheme Selection.

Covers:
1. Exact user edge case: Age 35, Private, Child, Girl Child age 8, Rs 10 Lakhs,
   Access: 'May need some of it', Horizon: 10+ years,
   Priorities: returns > safety > growth > liquidity.
2. Sukanya is evaluated for eligibility.
3. Sukanya is NOT selected merely because investorType = child.
4. Sukanya is NOT excluded merely because old goal concept is absent.
5. System evaluates other eligible schemes too.
6. Priority order directly affects scoring.
7. System returns more than 1 meaningful candidate when appropriate (capacity saturation & liquidity duality).
8. Engine does NOT ask user to allocate money or choose schemes.
9. Engine does NOT hard-code a fixed number of recommendations.
10. Backward compatibility with primary_recommendation and secondary_alternatives.
"""
import json
from datetime import date
from pathlib import Path
import pytest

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
    RecommendedCandidate,
)
from src.dak_nivesh.service import CustomerRecommendationService
from src.dak_nivesh.citizen_domain import (
    CitizenProfile,
    CitizenGoal,
    CitizenPreferences,
    CitizenFinancialProfile,
    EligibilityStatus,
    TimeHorizon,
    PreferenceCriterion,
)


@pytest.fixture(scope="module")
def rec_system():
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
    return {
        "engine": rec_engine,
        "service": service,
        "api": api,
    }


# =====================================================================
# 1. EXACT EDGE CASE SCENARIO TEST
# =====================================================================

def test_exact_edge_case_scenario(rec_system):
    """
    Exact scenario from user specification:
    Age: 35
    Employment sector: Private
    Investing for: Child
    Girl child: Yes
    Girl child age: 8
    Total amount: ₹10,00,000
    Access: 'I may need some of it, but I can keep the rest invested longer'
    Horizon: 10+ years
    Priority order:
    1. higher_returns
    2. safety
    3. long_term_growth
    4. liquidity
    """
    service: CustomerRecommendationService = rec_system["service"]
    api: DakNiveshAPI = rec_system["api"]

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
            "accessRequirement": "I may need some of it, but I can keep the rest invested longer",
            "investmentHorizon": "10+ years",
        },
        "preferences": {
            "selectedNeeds": ["higher_returns", "safety", "long_term_growth", "liquidity"],
            "priorityOrder": ["higher_returns", "safety", "long_term_growth", "liquidity"],
        },
    }

    req = RecommendationRequest(**payload)
    profile = req.get_domain_profile()
    goal = req.get_domain_goal()
    prefs = req.get_domain_preferences()
    fin_prof = CitizenFinancialProfile(available_lump_sum_inr=1000000.0)

    # 1. Verify Sukanya is evaluated for eligibility and confirmed eligible
    rec_engine: RecommendationEngine = rec_system["engine"]
    all_elig = rec_engine.eligibility_filter.evaluate_all_schemes(profile, date.today())
    ssa_elig = next((e for e in all_elig if e.scheme_id == "PO_SSA"), None)
    assert ssa_elig is not None, "Sukanya (PO_SSA) must be evaluated for eligibility."
    assert ssa_elig.status == EligibilityStatus.ELIGIBLE, "Citizen with 8yo girl child must be eligible for PO_SSA."

    # 2. Verify other eligible schemes are evaluated too (at least 10+ schemes)
    eligible_count = len([e for e in all_elig if e.status == EligibilityStatus.ELIGIBLE])
    assert eligible_count >= 10, f"System must evaluate all 27 schemes; expected >=10 eligible, got {eligible_count}"

    # 3. Execute recommendation session
    view = service.evaluate_customer_session(
        citizen=profile,
        goal=goal,
        preferences=prefs,
        financial_profile=fin_prof,
    )

    # 4. Verify recommendation status
    assert view.status.value == "RECOMMEND"

    # 5. Verify candidates returned: 1 -> N (NOT hardcoded to 1)
    assert len(view.candidates) > 1, (
        f"Expected multiple candidates due to SSA ₹1.5L cap deficit on ₹10L and liquidity duality, got {len(view.candidates)}"
    )
    assert len(view.candidates) <= 4, "Should not overwhelm citizen with unnecessary candidate complexity."

    candidate_ids = [c.scheme_id for c in view.candidates]
    # SSA should be in the candidate set because it has the highest interest rate (8.2%) and matches 10+ yr horizon
    assert "PO_SSA" in candidate_ids

    # 6. Verify complementary scheme(s) included for capital absorption (remaining ₹8.5L) and/or liquidity
    roles = {c.scheme_id: c.role for c in view.candidates}
    assert roles.get("PO_SSA") == "PRIMARY_GROWTH"
    assert "CAPITAL_ABSORPTION" in roles.values(), "Must include capital absorption candidate since SSA is capped at ₹1.5L"
    assert "LIQUIDITY_BUFFER" in roles.values(), "Must include liquidity buffer since citizen expressed need for some access"

    # 7. Verify allocation-ready data contract
    for c in view.candidates:
        assert isinstance(c, RecommendedCandidate)
        assert c.match_score > 0.0
        assert c.rank >= 1
        assert c.why_included, f"Candidate {c.scheme_id} must have citizen-facing why_included rationale."
        assert "min_investment_inr" in c.statutory_constraints
        assert "interest_rate_nominal" in c.complementary_characteristics
        assert "maximum_allocatable_amount_inr" in c.allocation_capacity
        assert "remaining_headroom_inr" in c.allocation_capacity

    # 8. Verify API endpoint returns candidates in JSON response
    status, headers, body = api.handle_request(
        "POST", "/api/recommend", body_bytes=json.dumps(payload).encode("utf-8")
    )
    assert status == 200
    res = json.loads(body)
    assert "candidates" in res
    assert len(res["candidates"]) == len(view.candidates)
    assert res["candidates"][0]["scheme_id"] == view.candidates[0].scheme_id


# =====================================================================
# 2. NON-COERCIVE LOGIC: INVESTOR_TYPE=CHILD WITHOUT GIRL CHILD
# =====================================================================

def test_investor_type_child_without_girl_child_does_not_select_sukanya(rec_system):
    """
    Verify that selecting investorType = 'child' does NOT recommend Sukanya
    if the citizen does NOT have an eligible girl child (e.g. boy child or unspecified).
    """
    service: CustomerRecommendationService = rec_system["service"]

    payload = {
        "userProfile": {
            "age": 35,
            "employmentSector": "Private",
            "investorType": "child",
            "hasGirlChild": False,  # No girl child
            "girlChildAge": None,
        },
        "investmentProfile": {
            "totalAmount": 1000000.0,
            "accessRequirement": "I may need some of it, but I can keep the rest invested longer",
            "investmentHorizon": "10+ years",
        },
        "preferences": {
            "selectedNeeds": ["higher_returns", "safety", "long_term_growth", "liquidity"],
            "priorityOrder": ["higher_returns", "safety", "long_term_growth", "liquidity"],
        },
    }

    req = RecommendationRequest(**payload)
    profile = req.get_domain_profile()
    goal = req.get_domain_goal()
    prefs = req.get_domain_preferences()
    fin_prof = CitizenFinancialProfile(available_lump_sum_inr=1000000.0)

    view = service.evaluate_customer_session(
        citizen=profile,
        goal=goal,
        preferences=prefs,
        financial_profile=fin_prof,
    )

    candidate_ids = [c.scheme_id for c in view.candidates]
    assert "PO_SSA" not in candidate_ids, "Sukanya must NEVER be recommended when citizen has no eligible girl child."
    assert len(view.candidates) >= 1, "Should recommend other eligible schemes (e.g. PPF, KVP, TD)."


# =====================================================================
# 3. PRIORITY ORDER DIRECTLY AFFECTS SCORING
# =====================================================================

def test_priority_order_directly_affects_scoring(rec_system):
    """
    Verifies that changing priority order shifts weights and changes criteria scores/ranking.
    """
    rec_engine: RecommendationEngine = rec_system["engine"]

    base_profile = CitizenProfile(
        age_years=35,
        is_resident_indian=True,
        occupation_category="PRIVATE",
        has_children=True,
        girl_child_age_years=8,
    )
    goal = CitizenGoal(
        target_horizon=TimeHorizon.LONG_TERM,
        approximate_investment_amount=500000.0,
        required_liquidity=None,
    )
    fin_prof = CitizenFinancialProfile(available_lump_sum_inr=500000.0)

    # Order A: Higher Returns priority #1
    prefs_a = CitizenPreferences(
        priority_order=["higher_returns", "safety", "long_term_growth", "liquidity"],
        selected_needs=["higher_returns", "safety", "long_term_growth", "liquidity"],
        return_priority=100.0,
        safety_priority=80.0,
        duration_priority=60.0,
        liquidity_priority=40.0,
    )
    res_a = rec_engine.evaluate_session(
        citizen=base_profile,
        goal=goal,
        preferences=prefs_a,
        financial_profile=fin_prof,
    )

    # Order B: Liquidity priority #1
    prefs_b = CitizenPreferences(
        priority_order=["liquidity", "safety", "higher_returns", "long_term_growth"],
        selected_needs=["liquidity", "safety", "higher_returns", "long_term_growth"],
        liquidity_priority=100.0,
        safety_priority=80.0,
        return_priority=60.0,
        duration_priority=40.0,
    )
    res_b = rec_engine.evaluate_session(
        citizen=base_profile,
        goal=goal,
        preferences=prefs_b,
        financial_profile=fin_prof,
    )

    # In Order A, Return weight must be higher than Liquidity weight
    assert res_a.active_weights[PreferenceCriterion.RETURN] > res_a.active_weights[PreferenceCriterion.LIQUIDITY]

    # In Order B, Liquidity weight must be higher than Return weight
    assert res_b.active_weights[PreferenceCriterion.LIQUIDITY] > res_b.active_weights[PreferenceCriterion.RETURN]

    # The scores of high-liquidity vs high-return schemes must reflect the shifted priorities
    score_sb_a = next(r.final_score for r in res_a.ranked_recommendations if r.scheme_id == "PO_SB")
    score_sb_b = next(r.final_score for r in res_b.ranked_recommendations if r.scheme_id == "PO_SB")
    assert score_sb_b > score_sb_a, "PO_SB (highest liquidity) must score higher when liquidity is priority #1."


# =====================================================================
# 4. NO USER ALLOCATION REQUIRED
# =====================================================================

def test_no_user_allocation_required(rec_system):
    """
    Verify that the engine does NOT ask the user to allocate money,
    nor require user input to divide capital between schemes.
    """
    service: CustomerRecommendationService = rec_system["service"]

    payload = {
        "userProfile": {
            "age": 40,
            "employmentSector": "Government",
            "investorType": "myself",
        },
        "investmentProfile": {
            "totalAmount": 200000.0,
            "accessRequirement": "I do not expect to need this money soon",
            "investmentHorizon": "5-10 years",
        },
        "preferences": {
            "selectedNeeds": ["higher_returns", "safety"],
            "priorityOrder": ["higher_returns", "safety"],
        },
    }

    req = RecommendationRequest(**payload)
    view = service.evaluate_customer_session(
        citizen=req.get_domain_profile(),
        goal=req.get_domain_goal(),
        preferences=req.get_domain_preferences(),
        financial_profile=req.financial_profile,
    )

    assert view.status.value == "RECOMMEND"
    # Clarifying questions must be empty on successful recommendation
    assert len(view.clarifying_questions) == 0
    # User was not asked to allocate
    for q in view.clarifying_questions:
        assert "allocate" not in q.lower()
        assert "split" not in q.lower()
        assert "how much" not in q.lower()


# =====================================================================
# 5. BACKWARD COMPATIBILITY
# =====================================================================

def test_backward_compatibility_maintained(rec_system):
    """
    Verify that primary_recommendation and secondary_alternatives remain populated
    and accurate alongside candidates for existing frontend components.
    """
    service: CustomerRecommendationService = rec_system["service"]

    payload = {
        "userProfile": {
            "age": 28,
            "employmentSector": "Private",
            "investorType": "myself",
        },
        "investmentProfile": {
            "totalAmount": 150000.0,
            "accessRequirement": "I do not expect to need this money soon",
            "investmentHorizon": "3-5 years",
        },
        "preferences": {
            "selectedNeeds": ["higher_returns", "safety"],
            "priorityOrder": ["higher_returns", "safety"],
        },
    }

    req = RecommendationRequest(**payload)
    view = service.evaluate_customer_session(
        citizen=req.get_domain_profile(),
        goal=req.get_domain_goal(),
        preferences=req.get_domain_preferences(),
        financial_profile=req.financial_profile,
    )

    assert view.primary_recommendation is not None
    assert view.primary_recommendation.scheme_id == view.candidates[0].scheme_id
    assert len(view.secondary_alternatives) >= 1
