"""
Dak Nivesh: Test Suite for Phase 2 Step 3.
Verifies Transparent Normalized Weighted Scoring Recommendation Baseline.
Strictly enforces:
1. Eligibility != Suitability != Preference
2. INELIGIBLE schemes NEVER enter ranked_recommendations
3. ELIGIBLE + UNSUITABLE schemes are segregated into unsuitable_alternatives
4. Only ELIGIBLE + SUITABLE schemes enter ranked_recommendations
5. Zero-inference, dynamic criteria masking, zero-weight handling, and Policy KB immutability.
"""
from datetime import date
from pathlib import Path
import pytest

from schemas.pydantic.common import DecisionState
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.citizen_domain import (
    CitizenProfile,
    CitizenBeliefState,
    CitizenGoal,
    GoalCategory,
    TimeHorizon,
    LiquidityRequirement,
    CitizenPreferences,
    PreferenceCriterion,
    EligibilityStatus,
    SuitabilityStatus,
    SchemeSuitabilityRegistry,
)
from src.dak_nivesh.scoring import (
    STATIC_CRITERIA_REGISTRY,
    CriteriaEvaluator,
    WeightNormalizer,
    NormalizedWeightProfile,
    WeightedScorer,
)
from src.dak_nivesh.recommendation_contract import (
    RecommendationEngine,
    RecommendationSessionResult,
    ScoredSchemeRecommendation,
)


@pytest.fixture(scope="module")
def rec_env():
    """Builds and caches the complete 27-scheme policy and recommendation environment."""
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo
    )
    engine = TemporalPolicyEngine(repo)
    rec_engine = RecommendationEngine(engine=engine)
    return {
        "repo": repo,
        "engine": engine,
        "rec_engine": rec_engine,
        "as_of_date": date(2024, 1, 1)
    }


# =====================================================================
# 1. STATIC CRITERIA REGISTRY INTEGRITY
# =====================================================================
def test_static_criteria_registry_integrity():
    """Verifies all static analytical entries have valid bounded scores and rationales."""
    assert len(STATIC_CRITERIA_REGISTRY) > 0

    for (scheme_id, crit), mapping in STATIC_CRITERIA_REGISTRY.items():
        assert mapping.scheme_id == scheme_id
        assert mapping.criterion == crit
        assert 0.0 <= mapping.score <= 100.0
        assert len(mapping.rationale.strip()) > 10
        assert mapping.source_reference is not None
        assert mapping.config_version == "v1.0.0"


# =====================================================================
# 2. WEIGHT NORMALIZATION & DYNAMIC MASKING
# =====================================================================
def test_weight_normalizer_explicit_preferences():
    pref = CitizenPreferences(
        return_priority=80.0,
        tax_benefit_priority=60.0,
        safety_priority=60.0
    )
    computable = {PreferenceCriterion.RETURN, PreferenceCriterion.TAX_BENEFIT, PreferenceCriterion.SAFETY}
    profile = WeightNormalizer.normalize_weights(pref, computable)

    assert profile.is_valid is True
    assert profile.preference_mode == "EXPLICIT_NORMALIZED"
    assert profile.total_raw_weight == 200.0
    # 80/200 = 0.40, 60/200 = 0.30, 60/200 = 0.30
    assert profile.normalized_weights[PreferenceCriterion.RETURN] == 0.40
    assert profile.normalized_weights[PreferenceCriterion.TAX_BENEFIT] == 0.30
    assert profile.normalized_weights[PreferenceCriterion.SAFETY] == 0.30
    assert round(sum(profile.normalized_weights.values()), 6) == 1.0


def test_weight_normalizer_uniform_baseline_unspecified():
    """Unspecified preferences must use explicit uniform baseline across computable criteria."""
    computable = {
        PreferenceCriterion.RETURN, PreferenceCriterion.LIQUIDITY,
        PreferenceCriterion.TAX_BENEFIT, PreferenceCriterion.SAFETY
    }
    profile = WeightNormalizer.normalize_weights(None, computable)

    assert profile.is_valid is True
    assert profile.preference_mode == "UNIFORM_BASELINE_UNSPECIFIED"
    assert len(profile.normalized_weights) == 4
    for w in profile.normalized_weights.values():
        assert round(w, 2) == 0.25
    assert round(sum(profile.normalized_weights.values()), 6) == 1.0


def test_weight_normalizer_all_zero_weights_rejected():
    """If all supplied weights are 0.0, must deterministically reject without ZeroDivisionError."""
    pref = CitizenPreferences(return_priority=0.0, safety_priority=0.0)
    computable = {PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY}
    profile = WeightNormalizer.normalize_weights(pref, computable)

    assert profile.is_valid is False
    assert profile.preference_mode == "ALL_ZERO_WEIGHTS"
    assert "All supplied preference weights are zero" in profile.error_message


def test_dynamic_criteria_masking():
    """When a criterion is uncomputable, it is masked and weight redistributed."""
    pref = CitizenPreferences(
        return_priority=50.0,
        duration_priority=50.0
    )
    computable = {PreferenceCriterion.RETURN}
    uncomputable = {PreferenceCriterion.DURATION: "preferred_duration_years missing"}

    profile = WeightNormalizer.normalize_weights(pref, computable, uncomputable)

    assert profile.is_valid is True
    assert PreferenceCriterion.DURATION in profile.masked_criteria
    assert PreferenceCriterion.DURATION not in profile.normalized_weights
    # RETURN gets 100% of active weight
    assert profile.normalized_weights[PreferenceCriterion.RETURN] == 1.0


# =====================================================================
# 3. CRITERIA EVALUATION & SCORING LOGIC
# =====================================================================
def test_criteria_evaluator_return_min_max(rec_env):
    engine: TemporalPolicyEngine = rec_env["engine"]
    as_of: date = rec_env["as_of_date"]

    factors_ssa = SchemeSuitabilityRegistry.get_factors("PO_SSA", "SSA", engine, as_of)
    factors_sb = SchemeSuitabilityRegistry.get_factors("PO_SB", "POSB", engine, as_of)
    factors_pmjjby = SchemeSuitabilityRegistry.get_factors("SOC_SEC_PMJJBY", "PMJJBY", engine, as_of)

    # With universe bounds [4.0%, 8.2%]
    ev_ssa = CriteriaEvaluator.evaluate_return("PO_SSA", factors_ssa, 4.0, 8.2)
    assert ev_ssa.normalized_score == 100.0

    ev_sb = CriteriaEvaluator.evaluate_return("PO_SB", factors_sb, 4.0, 8.2)
    assert ev_sb.normalized_score == 0.0

    # Pure insurance with no nominal interest rate
    ev_pmjjby = CriteriaEvaluator.evaluate_return("SOC_SEC_PMJJBY", factors_pmjjby, 4.0, 8.2)
    assert ev_pmjjby.normalized_score == 0.0
    assert "Pure term protection" in ev_pmjjby.rationale


def test_criteria_evaluator_payout_logic(rec_env):
    engine: TemporalPolicyEngine = rec_env["engine"]
    as_of: date = rec_env["as_of_date"]

    factors_mis = SchemeSuitabilityRegistry.get_factors("PO_MIS", "MIS", engine, as_of)
    factors_ppf = SchemeSuitabilityRegistry.get_factors("PO_PPF", "PPF", engine, as_of)

    # Regular income desired
    g_reg = CitizenGoal(regular_income_desired=True)
    ev_mis_reg = CriteriaEvaluator.evaluate_payout(factors_mis, g_reg)
    assert ev_mis_reg.normalized_score == 100.0

    ev_ppf_reg = CriteriaEvaluator.evaluate_payout(factors_ppf, g_reg)
    assert ev_ppf_reg.normalized_score == 0.0

    # Lump sum desired
    g_lump = CitizenGoal(regular_income_desired=False)
    ev_ppf_lump = CriteriaEvaluator.evaluate_payout(factors_ppf, g_lump)
    assert ev_ppf_lump.normalized_score == 100.0


# =====================================================================
# 4. CORE INVARIANT 1: HARD ELIGIBILITY IS NON-NEGOTIABLE
# =====================================================================
def test_ineligible_scheme_never_enters_recommendations(rec_env):
    """
    CRITICAL MANDATE:
    A scheme evaluated as INELIGIBLE must NEVER appear in ranked_recommendations
    or unsuitable_alternatives, regardless of preference weights or interest rates.
    """
    rec_engine: RecommendationEngine = rec_env["rec_engine"]
    as_of: date = rec_env["as_of_date"]

    # 25-year-old software engineer: SCSS is statutorily INELIGIBLE (requires >= 60)
    profile = CitizenProfile(age_years=25, is_resident_indian=True, is_income_tax_payer=True)
    # Even if citizen seeks regular income with maximum safety (where SCSS would score high)
    goal = CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME, regular_income_desired=True)
    pref = CitizenPreferences(return_priority=100.0, payout_priority=100.0)

    result: RecommendationSessionResult = rec_engine.evaluate_session(profile, goal, pref, as_of)

    # Assert SCSS is NOT in ranked recommendations
    ranked_ids = [r.scheme_id for r in result.ranked_recommendations]
    assert "PO_SCSS" not in ranked_ids, "INELIGIBLE scheme PO_SCSS must NEVER be recommended!"

    # Assert SCSS is NOT in unsuitable alternatives (it failed eligibility, not suitability)
    alt_ids = [r.scheme_id for r in result.unsuitable_alternatives]
    assert "PO_SCSS" not in alt_ids, "INELIGIBLE scheme PO_SCSS must NOT be in unsuitable_alternatives!"

    # Assert SCSS is in ineligible_schemes with statutory failure explanation
    ineligible_ids = [er.scheme_id for er in result.ineligible_schemes]
    assert "PO_SCSS" in ineligible_ids
    scss_er = next(er for er in result.ineligible_schemes if er.scheme_id == "PO_SCSS")
    assert any("RULE_SCSS_AGE_ELIGIBILITY" in r for r in scss_er.reasons)


# =====================================================================
# 5. CORE INVARIANT 2: SUITABILITY SEGREGATION
# =====================================================================
def test_eligible_but_unsuitable_scheme_separated_into_alternatives(rec_env):
    """
    CRITICAL MANDATE:
    A scheme that is ELIGIBLE but UNSUITABLE (e.g. 15-yr PPF for emergency buffer)
    must be segregated into unsuitable_alternatives with trade-off disclosures.
    """
    rec_engine: RecommendationEngine = rec_env["rec_engine"]
    as_of: date = rec_env["as_of_date"]

    # 30-year-old citizen parking emergency savings buffer needing HIGH liquidity in SHORT TERM
    profile = CitizenProfile(age_years=30, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.EMERGENCY_SAVINGS,
        target_horizon=TimeHorizon.SHORT_TERM,
        required_liquidity=LiquidityRequirement.HIGH,
        approximate_investment_amount=50000.0,
        regular_income_desired=False
    )
    pref = CitizenPreferences(liquidity_priority=100.0, safety_priority=80.0)

    result: RecommendationSessionResult = rec_engine.evaluate_session(profile, goal, pref, as_of)

    # Citizen is ELIGIBLE for PPF under General POSB rules
    eligible_ids = [r.scheme_id for r in result.ranked_recommendations] + [r.scheme_id for r in result.unsuitable_alternatives]
    assert "PO_PPF" in eligible_ids

    # BUT PPF is completely UNSUITABLE for emergency short-term high liquidity
    ranked_ids = [r.scheme_id for r in result.ranked_recommendations]
    assert "PO_PPF" not in ranked_ids, "PPF must NOT be recommended for high-liquidity emergency fund!"

    # PPF must be in unsuitable_alternatives
    unsuitable_ids = [r.scheme_id for r in result.unsuitable_alternatives]
    assert "PO_PPF" in unsuitable_ids
    ppf_alt = next(r for r in result.unsuitable_alternatives if r.scheme_id == "PO_PPF")
    assert ppf_alt.suitability_status == SuitabilityStatus.UNSUITABLE
    assert any("SHORT_TERM" in r or "lock-in" in r for r in ppf_alt.trade_offs)


# =====================================================================
# 6. DECISION STATE INTEGRITY (RECOMMEND, ASK, ABSTAIN_ESCALATE)
# =====================================================================
def test_decision_state_ask_on_zero_weights(rec_env):
    rec_engine: RecommendationEngine = rec_env["rec_engine"]
    as_of: date = rec_env["as_of_date"]

    profile = CitizenProfile(age_years=35, is_resident_indian=True)
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH)
    pref = CitizenPreferences(return_priority=0.0, safety_priority=0.0)  # All zero weights

    result = rec_engine.evaluate_session(profile, goal, pref, as_of)
    assert result.decision_state == DecisionState.ASK
    assert any("zero" in q.lower() for q in result.missing_critical_questions)


def test_decision_state_ask_when_critical_demographics_missing(rec_env):
    """When age or residency is unknown, engine returns ASK."""
    rec_engine: RecommendationEngine = rec_env["rec_engine"]
    as_of: date = rec_env["as_of_date"]

    profile = CitizenProfile()  # Completely empty demographic profile
    goal = CitizenGoal(primary_goal=GoalCategory.RETIREMENT)

    result = rec_engine.evaluate_session(profile, goal, None, as_of)
    assert result.decision_state == DecisionState.ASK
    assert len(result.missing_critical_questions) > 0


def test_decision_state_abstain_when_all_ineligible(rec_env):
    rec_engine: RecommendationEngine = rec_env["rec_engine"]
    as_of: date = rec_env["as_of_date"]

    # 75-year-old NRI is statutorily ineligible across all 27 canonical schemes
    profile = CitizenProfile(age_years=75, is_resident_indian=False)
    goal = CitizenGoal(primary_goal=GoalCategory.RETIREMENT)

    result = rec_engine.evaluate_session(profile, goal, None, as_of)
    assert result.decision_state == DecisionState.ABSTAIN_ESCALATE
    assert len(result.ranked_recommendations) == 0
    assert len(result.ineligible_schemes) == 27


# =====================================================================
# 7. REALISTIC CITIZEN INTEGRATION SCENARIOS (4 SCENARIOS)
# =====================================================================
def test_scenario_1_young_adult_retirement(rec_env):
    """Profile 1: Young adult saving long term for retirement with 80C focus."""
    rec_engine: RecommendationEngine = rec_env["rec_engine"]
    as_of: date = rec_env["as_of_date"]

    profile = CitizenProfile(age_years=28, is_resident_indian=True, is_income_tax_payer=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.RETIREMENT,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=100000.0,
        regular_income_desired=False
    )
    pref = CitizenPreferences(return_priority=80.0, tax_benefit_priority=90.0, safety_priority=100.0)

    result = rec_engine.evaluate_session(profile, goal, pref, as_of)
    assert result.decision_state == DecisionState.RECOMMEND
    assert len(result.ranked_recommendations) > 0

    # PPF is Rank 1 due to high tax benefit (EEE), sovereign safety, and strong yield
    top_rec = result.ranked_recommendations[0]
    assert top_rec.scheme_id == "PO_PPF"
    assert top_rec.final_score > 90.0
    assert len(top_rec.positive_drivers) > 0


def test_scenario_2_parent_girl_child_education(rec_env):
    """Profile 2: Parent with 5-year-old daughter saving for child's future."""
    rec_engine: RecommendationEngine = rec_env["rec_engine"]
    as_of: date = rec_env["as_of_date"]

    profile = CitizenProfile(
        age_years=32,
        is_resident_indian=True,
        girl_child_age_years=5
    )
    goal = CitizenGoal(
        primary_goal=GoalCategory.CHILD_EDUCATION,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=50000.0,
        regular_income_desired=False
    )
    pref = CitizenPreferences(return_priority=90.0, tax_benefit_priority=85.0)

    result = rec_engine.evaluate_session(profile, goal, pref, as_of)
    assert result.decision_state == DecisionState.RECOMMEND

    # Sukanya Samriddhi Account (SSA) must be Rank 1
    top_rec = result.ranked_recommendations[0]
    assert top_rec.scheme_id == "PO_SSA"
    assert top_rec.final_score > 90.0


def test_scenario_3_senior_citizen_quarterly_income(rec_env):
    """Profile 3: 65-year-old senior citizen seeking safe quarterly income with ₹15L lump-sum."""
    rec_engine: RecommendationEngine = rec_env["rec_engine"]
    as_of: date = rec_env["as_of_date"]

    profile = CitizenProfile(age_years=65, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.REGULAR_INCOME,
        target_horizon=TimeHorizon.MEDIUM_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=1500000.0,
        regular_income_desired=True
    )
    pref = CitizenPreferences(safety_priority=100.0, payout_priority=95.0, return_priority=80.0)

    result = rec_engine.evaluate_session(profile, goal, pref, as_of)
    assert result.decision_state == DecisionState.RECOMMEND

    # SCSS is Rank 1
    top_rec = result.ranked_recommendations[0]
    assert top_rec.scheme_id == "PO_SCSS"
    assert top_rec.final_score > 85.0


def test_scenario_4_high_liquidity_emergency(rec_env):
    """Profile 4: Citizen parking ₹25k emergency fund requiring instant liquidity."""
    rec_engine: RecommendationEngine = rec_env["rec_engine"]
    as_of: date = rec_env["as_of_date"]

    profile = CitizenProfile(age_years=29, is_resident_indian=True)
    goal = CitizenGoal(
        primary_goal=GoalCategory.EMERGENCY_SAVINGS,
        target_horizon=TimeHorizon.SHORT_TERM,
        required_liquidity=LiquidityRequirement.HIGH,
        approximate_investment_amount=25000.0,
        regular_income_desired=False
    )
    pref = CitizenPreferences(liquidity_priority=100.0, safety_priority=80.0)

    result = rec_engine.evaluate_session(profile, goal, pref, as_of)
    assert result.decision_state == DecisionState.RECOMMEND

    # Post Office Savings Bank (PO_SB) must rank top
    top_rec = result.ranked_recommendations[0]
    assert top_rec.scheme_id == "PO_SB"


# =====================================================================
# 8. STRICT POLICY KB IMMUTABILITY
# =====================================================================
def test_policy_repository_immutability_during_recommendations(rec_env):
    """
    CRITICAL MANDATE:
    Executing recommendation sessions must NEVER mutate the PolicyRepository.
    """
    repo: PolicyRepository = rec_env["repo"]
    rec_engine: RecommendationEngine = rec_env["rec_engine"]
    as_of: date = rec_env["as_of_date"]

    param_count_before = len(repo._parameters)
    rule_count_before = len(repo._rules_by_code)
    source_count_before = len(repo._sources)
    doc_count_before = len(repo._source_documents)

    profiles = [
        CitizenProfile(age_years=22, is_resident_indian=True),
        CitizenProfile(age_years=68, is_resident_indian=True),
        CitizenProfile(age_years=35, girl_child_age_years=6, is_resident_indian=True),
    ]

    for p in profiles:
        rec_engine.evaluate_session(p, CitizenGoal(primary_goal=GoalCategory.RETIREMENT), None, as_of)

    assert len(repo._parameters) == param_count_before
    assert len(repo._rules_by_code) == rule_count_before
    assert len(repo._sources) == source_count_before
    assert len(repo._source_documents) == doc_count_before
