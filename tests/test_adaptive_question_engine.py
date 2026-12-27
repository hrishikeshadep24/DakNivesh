"""
DakNivesh - Tests for Phase 2.3 Adaptive Question Engine
Validates information sufficiency evaluation, deterministic decision impact prioritization,
single question output, prerequisite suppression rules, plain-language question contracts,
and safe answer application.
"""

from datetime import date
import pytest

from src.dak_nivesh.adaptive_engine import (
    AdaptiveQuestionEngine,
    AdaptiveEngineStatus,
    QuestionPriority,
    AdaptiveQuestion,
    CANONICAL_QUESTIONS,
)
from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile
from src.dak_nivesh.citizen_domain.goals import (
    CitizenGoal,
    GoalCategory,
    LiquidityRequirement,
)
from src.dak_nivesh.citizen_domain.citizen_financial_profile import (
    CitizenFinancialProfile,
    RegularIncomeRequirement,
    ExistingHolding,
)
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository


@pytest.fixture
def engine():
    repo = PolicyRepository()
    t_engine = TemporalPolicyEngine(repo)
    return AdaptiveQuestionEngine(engine=t_engine)


def test_1_complete_profile_returns_no_more_questions(engine):
    """A citizen whose attributes, financial capacity, liquidity, and goals are fully known requires no further questions."""
    profile = CitizenProfile(
        age_years=35,
        gender="FEMALE",
        pincode="110001",
        is_rural_resident=False,
        is_resident_indian=True,
        is_income_tax_payer=True,
        has_children=False,
        occupation_category="PRIVATE",
    )
    goal = CitizenGoal(
        primary_goal=GoalCategory.WEALTH_GROWTH,
        approximate_investment_amount=500000.0,
        required_liquidity=LiquidityRequirement.MEDIUM,
        regular_income_desired=False,
    )
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=500000.0,
        intended_postal_allocation_inr=500000.0,
        monthly_contribution_capacity_inr=10000.0,
        liquidity_requirement=LiquidityRequirement.MEDIUM,
        regular_income_requirement=RegularIncomeRequirement.NO,
        notes="no_existing_holdings",
    )

    res = engine.evaluate_next_question(
        citizen=profile,
        goal=goal,
        financial_profile=fin_profile,
        as_of_date=date(2025, 1, 1),
    )
    assert res.status == AdaptiveEngineStatus.NO_MORE_QUESTIONS
    assert res.next_question is None


def test_2_missing_ssa_child_age_asks_child_age(engine):
    """When guardian qualifies and user has a child, missing daughter's age triggers Q_SSA_GIRL_CHILD_AGE."""
    profile = CitizenProfile(
        age_years=32,
        is_resident_indian=True,
        has_children=True,
        has_girl_child=True,
        girl_child_age_years=None,  # Missing daughter age!
    )
    goal = CitizenGoal(primary_goal=GoalCategory.CHILD_EDUCATION)

    res = engine.evaluate_next_question(
        citizen=profile,
        goal=goal,
        as_of_date=date(2025, 1, 1),
    )
    assert res.status == AdaptiveEngineStatus.NEED_MORE_INFORMATION
    assert res.next_question is not None
    assert res.next_question.question_id == "Q_SSA_GIRL_CHILD_AGE"
    assert "daughter" in res.next_question.citizen_text.lower()
    assert res.next_question.priority == QuestionPriority.STATUTORY_ELIGIBILITY
    assert "PO_SSA" in res.next_question.affected_schemes


def test_3_no_children_suppresses_child_age_question(engine):
    """If user explicitly declared has_children=False, child-age questions are never asked."""
    profile = CitizenProfile(
        age_years=32,
        is_resident_indian=True,
        has_children=False,  # Explicitly childless
        girl_child_age_years=None,
    )
    goal = CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH)

    res = engine.evaluate_next_question(
        citizen=profile,
        goal=goal,
        as_of_date=date(2025, 1, 1),
    )
    if res.status == AdaptiveEngineStatus.NEED_MORE_INFORMATION:
        assert res.next_question.question_id != "Q_SSA_GIRL_CHILD_AGE"
        assert res.next_question.question_id != "Q_PLI_BAL_JEEVAN_CHILD_AGE"


def test_4_scss_edge_age_asks_retirement_status(engine):
    """A 56-year-old citizen is in the SCSS early entry bracket (55-59) where retirement status matters."""
    profile = CitizenProfile(
        age_years=56,
        is_resident_indian=True,
        is_retired_vrs_superannuation_55_plus=None,  # Missing retirement info!
    )
    goal = CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME)

    res = engine.evaluate_next_question(
        citizen=profile,
        goal=goal,
        as_of_date=date(2025, 1, 1),
    )
    assert res.status == AdaptiveEngineStatus.NEED_MORE_INFORMATION
    assert res.next_question is not None
    assert res.next_question.question_id == "Q_SCSS_RETIREMENT_STATUS"
    assert res.next_question.priority == QuestionPriority.STATUTORY_ELIGIBILITY
    assert "PO_SCSS" in res.next_question.affected_schemes


def test_5_clearly_eligible_senior_does_not_ask_retirement_status(engine):
    """A 68-year-old citizen qualifies for SCSS directly based on age. Retirement status is NOT asked."""
    profile = CitizenProfile(
        age_years=68,
        is_resident_indian=True,
        is_retired_vrs_superannuation_55_plus=None,  # Unspecified, but irrelevant because age >= 60
    )
    goal = CitizenGoal(primary_goal=GoalCategory.REGULAR_INCOME)

    res = engine.evaluate_next_question(
        citizen=profile,
        goal=goal,
        as_of_date=date(2025, 1, 1),
    )
    if res.status == AdaptiveEngineStatus.NEED_MORE_INFORMATION:
        assert res.next_question.question_id != "Q_SCSS_RETIREMENT_STATUS"


def test_6_missing_pli_occupation_asks_occupation(engine):
    """When PLI is candidate and user occupation is unspecified, engine asks Q_PLI_OCCUPATION."""
    profile = CitizenProfile(
        age_years=28,
        is_resident_indian=True,
        occupation_category=None,  # Unspecified occupation
    )
    goal = CitizenGoal(primary_goal=GoalCategory.LIFE_INSURANCE)

    res = engine.evaluate_next_question(
        citizen=profile,
        goal=goal,
        as_of_date=date(2025, 1, 1),
    )
    assert res.status == AdaptiveEngineStatus.NEED_MORE_INFORMATION
    assert res.next_question is not None
    assert res.next_question.question_id == "Q_PLI_OCCUPATION"
    assert res.next_question.priority == QuestionPriority.STATUTORY_ELIGIBILITY


def test_7_pli_question_suppressed_when_pli_not_relevant(engine):
    """For an NRI citizen (prohibited from PLI) or senior aged 62 (age-ineligible for PLI), occupation is not asked for PLI."""
    nri_profile = CitizenProfile(
        age_years=35,
        is_resident_indian=False,  # NRI
        occupation_category=None,
    )
    res = engine.evaluate_next_question(
        citizen=nri_profile,
        as_of_date=date(2025, 1, 1),
    )
    if res.status == AdaptiveEngineStatus.NEED_MORE_INFORMATION:
        assert res.next_question.question_id != "Q_PLI_OCCUPATION"

    senior_profile = CitizenProfile(
        age_years=62,  # Over PLI maximum entry age 55
        is_resident_indian=True,
        occupation_category=None,
    )
    res_senior = engine.evaluate_next_question(
        citizen=senior_profile,
        as_of_date=date(2025, 1, 1),
    )
    if res_senior.status == AdaptiveEngineStatus.NEED_MORE_INFORMATION:
        assert res_senior.next_question.question_id != "Q_PLI_OCCUPATION"


def test_8_missing_apy_tax_status_asked_only_when_age_eligible(engine):
    """Tax status for APY is relevant for a 25-year-old, but NOT for a 48-year-old (age ineligible)."""
    young_profile = CitizenProfile(
        age_years=25,
        is_resident_indian=True,
        is_income_tax_payer=None,
        occupation_category="PRIVATE",
    )
    goal = CitizenGoal(primary_goal=GoalCategory.PENSION)
    res_young = engine.evaluate_next_question(
        citizen=young_profile,
        goal=goal,
        as_of_date=date(2025, 1, 1),
    )
    assert res_young.status == AdaptiveEngineStatus.NEED_MORE_INFORMATION
    assert res_young.next_question.question_id == "Q_APY_TAX_STATUS"

    older_profile = CitizenProfile(
        age_years=48,  # Ineligible for APY (max entry age 40)
        is_resident_indian=True,
        is_income_tax_payer=None,
        occupation_category="PRIVATE",
    )
    res_older = engine.evaluate_next_question(
        citizen=older_profile,
        goal=goal,
        as_of_date=date(2025, 1, 1),
    )
    if res_older.status == AdaptiveEngineStatus.NEED_MORE_INFORMATION:
        assert res_older.next_question.question_id != "Q_APY_TAX_STATUS"


def test_9_missing_liquidity_requirement_asks_liquidity(engine):
    """When statutory eligibility and financial capacity are satisfied but liquidity requirement is UNKNOWN, engine asks liquidity."""
    profile = CitizenProfile(
        age_years=35,
        is_resident_indian=True,
        occupation_category="PRIVATE",
        has_children=False,
    )
    goal = CitizenGoal(
        primary_goal=GoalCategory.WEALTH_GROWTH,
        approximate_investment_amount=100000.0,
        required_liquidity=LiquidityRequirement.UNKNOWN,
    )
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=100000.0,
        monthly_contribution_capacity_inr=0.0,
        notes="no_existing_holdings",
        liquidity_requirement=LiquidityRequirement.UNKNOWN,
    )
    res = engine.evaluate_next_question(
        citizen=profile,
        goal=goal,
        financial_profile=fin_profile,
        as_of_date=date(2025, 1, 1),
    )
    assert res.status == AdaptiveEngineStatus.NEED_MORE_INFORMATION
    # Should ask liquidity or regular income (P3)
    assert res.next_question.priority == QuestionPriority.SUITABILITY_RANKING


def test_10_missing_regular_income_asks_income_question(engine):
    """When citizen goal is regular income and requirement is UNKNOWN, asks regular income question."""
    profile = CitizenProfile(
        age_years=45,
        is_resident_indian=True,
        occupation_category="PRIVATE",
        has_children=False,
    )
    goal = CitizenGoal(
        primary_goal=GoalCategory.REGULAR_INCOME,
        approximate_investment_amount=500000.0,
        required_liquidity=LiquidityRequirement.LOW,
        regular_income_desired=None,
    )
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=500000.0,
        monthly_contribution_capacity_inr=0.0,
        notes="no_existing_holdings",
        liquidity_requirement=LiquidityRequirement.LOW,
        regular_income_requirement=RegularIncomeRequirement.UNKNOWN,
    )
    res = engine.evaluate_next_question(
        citizen=profile,
        goal=goal,
        financial_profile=fin_profile,
        as_of_date=date(2025, 1, 1),
    )
    assert res.status == AdaptiveEngineStatus.NEED_MORE_INFORMATION
    assert res.next_question.question_id == "Q_REGULAR_INCOME_REQUIREMENT"
    assert res.next_question.priority == QuestionPriority.SUITABILITY_RANKING


def test_11_missing_investment_amount_asks_amount_question(engine):
    """When investment amounts are completely unknown, asks Q_INVESTMENT_AMOUNT."""
    profile = CitizenProfile(
        age_years=30,
        is_resident_indian=True,
        occupation_category="PRIVATE",
        has_children=False,
    )
    goal = CitizenGoal(
        primary_goal=GoalCategory.WEALTH_GROWTH,
        approximate_investment_amount=None,
    )
    fin_profile = CitizenFinancialProfile(available_lump_sum_inr=None)

    res = engine.evaluate_next_question(
        citizen=profile,
        goal=goal,
        financial_profile=fin_profile,
        as_of_date=date(2025, 1, 1),
    )
    assert res.status == AdaptiveEngineStatus.NEED_MORE_INFORMATION
    assert res.next_question.question_id == "Q_INVESTMENT_AMOUNT"
    assert res.next_question.priority in (QuestionPriority.FINANCIAL_CAPACITY, QuestionPriority.MANDATORY_FEASIBILITY)


def test_12_available_capital_does_not_become_intended_allocation(engine):
    """Providing available lump-sum capital leaves intended postal allocation as None (distinct concepts)."""
    profile = CitizenProfile(
        age_years=40,
        is_resident_indian=True,
        occupation_category="PRIVATE",
        has_children=False,
    )
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=3000000.0,
        intended_postal_allocation_inr=None,
    )
    # Available capital is ₹30L, but intended postal allocation is NOT assumed to be ₹30L
    assert fin_profile.available_lump_sum_inr == 3000000.0
    assert fin_profile.intended_postal_allocation_inr is None


def test_13_unknown_is_different_from_explicit_zero_or_no(engine):
    """None represents UNKNOWN; explicit False/0 represents a confirmed negative value."""
    p_unknown = CitizenProfile(age_years=30, has_children=None)
    p_false = CitizenProfile(age_years=30, has_children=False)
    assert p_unknown.has_children is None
    assert p_false.has_children is False
    assert p_unknown.has_children != p_false.has_children


def test_14_already_answered_question_never_repeated(engine):
    """Once a question is answered and stored in profile, the engine never returns that question again."""
    profile = CitizenProfile(
        age_years=30,
        is_resident_indian=True,
        has_children=True,
        has_girl_child=True,
        girl_child_age_years=None,
    )
    res1 = engine.evaluate_next_question(citizen=profile, as_of_date=date(2025, 1, 1))
    assert res1.next_question.question_id == "Q_SSA_GIRL_CHILD_AGE"

    # Apply answer
    new_profile, _, _ = engine.apply_answer(
        question_id="Q_SSA_GIRL_CHILD_AGE",
        answer=7,
        citizen=profile,
    )
    assert new_profile.girl_child_age_years == 7

    # Re-evaluate
    res2 = engine.evaluate_next_question(citizen=new_profile, as_of_date=date(2025, 1, 1))
    if res2.status == AdaptiveEngineStatus.NEED_MORE_INFORMATION:
        assert res2.next_question.question_id != "Q_SSA_GIRL_CHILD_AGE"


def test_15_child_dependent_questions_suppressed_when_no_children(engine):
    """When has_children=False, SSA and Bal Jeevan Bima questions are completely suppressed."""
    profile = CitizenProfile(
        age_years=25,
        is_resident_indian=True,
        has_children=False,
        occupation_category="PRIVATE",
    )
    res = engine.evaluate_next_question(citizen=profile, as_of_date=date(2025, 1, 1))
    if res.status == AdaptiveEngineStatus.NEED_MORE_INFORMATION:
        assert res.next_question.question_id not in ("Q_SSA_GIRL_CHILD_AGE", "Q_PLI_BAL_JEEVAN_CHILD_AGE")


def test_16_at_most_one_question_returned(engine):
    """The evaluation result guarantees returning exactly ONE question object or None."""
    profile = CitizenProfile(
        age_years=25,
        is_resident_indian=True,
        # Multiple missing fields: occupation, children, tax payer status, investment amount
    )
    res = engine.evaluate_next_question(citizen=profile, as_of_date=date(2025, 1, 1))
    assert res.status == AdaptiveEngineStatus.NEED_MORE_INFORMATION
    assert isinstance(res.next_question, AdaptiveQuestion)
    # Result object contains a single next_question, not a list


def test_17_deterministic_question_selection(engine):
    """Given identical inputs, the engine returns the identical question deterministically."""
    profile = CitizenProfile(age_years=28, is_resident_indian=True)
    res1 = engine.evaluate_next_question(citizen=profile, as_of_date=date(2025, 1, 1))
    res2 = engine.evaluate_next_question(citizen=profile, as_of_date=date(2025, 1, 1))
    assert res1.next_question.question_id == res2.next_question.question_id
    assert res1.priority == res2.priority


def test_18_no_remaining_material_questions_returns_no_more_questions(engine):
    """When all material questions are resolved, status is NO_MORE_QUESTIONS even if optional refinements remain unset."""
    profile = CitizenProfile(
        age_years=40,
        is_resident_indian=True,
        occupation_category="PRIVATE",
        has_children=False,
        is_income_tax_payer=True,
    )
    goal = CitizenGoal(
        primary_goal=GoalCategory.WEALTH_GROWTH,
        approximate_investment_amount=200000.0,
        required_liquidity=LiquidityRequirement.MEDIUM,
        regular_income_desired=False,
    )
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=200000.0,
        intended_postal_allocation_inr=None,  # Optional refinement remains UNSET
        monthly_contribution_capacity_inr=5000.0,
        liquidity_requirement=LiquidityRequirement.MEDIUM,
        regular_income_requirement=RegularIncomeRequirement.NO,
        notes="no_existing_holdings",
    )
    res = engine.evaluate_next_question(
        citizen=profile,
        goal=goal,
        financial_profile=fin_profile,
        as_of_date=date(2025, 1, 1),
    )
    assert res.status == AdaptiveEngineStatus.NO_MORE_QUESTIONS
    assert res.next_question is None


def test_19_answer_application_updates_only_target_field(engine):
    """Applying an answer updates strictly the target field and leaves all other fields intact."""
    profile = CitizenProfile(
        age_years=56,
        pincode="400001",
        is_resident_indian=True,
    )
    new_profile, _, _ = engine.apply_answer(
        question_id="Q_SCSS_RETIREMENT_STATUS",
        answer=True,
        citizen=profile,
    )
    assert new_profile.is_retired_vrs_superannuation_55_plus is True
    # Other fields remain unchanged
    assert new_profile.age_years == 56
    assert new_profile.pincode == "400001"
    assert new_profile.is_resident_indian is True


def test_20_invalid_answer_is_rejected(engine):
    """Invalid answers that cannot parse or violate bounds raise ValueError."""
    profile = CitizenProfile(age_years=30)

    # Negative child age
    with pytest.raises(ValueError):
        engine.apply_answer("Q_SSA_GIRL_CHILD_AGE", -5, profile)

    # Non-numeric child age
    with pytest.raises(ValueError):
        engine.apply_answer("Q_SSA_GIRL_CHILD_AGE", "five", profile)

    # Invalid occupation string
    with pytest.raises(ValueError):
        engine.apply_answer("Q_PLI_OCCUPATION", "ASTRONAUT_INVALID", profile)

    # Negative investment amount
    with pytest.raises(ValueError):
        engine.apply_answer("Q_INVESTMENT_AMOUNT", -1000.0, profile)


def test_21_adaptive_engine_asks_missing_monthly_capacity_even_if_lump_sum_known(engine):
    """Monthly capacity is not suppressed merely because lump-sum capital is known."""
    profile = CitizenProfile(
        age_years=30,
        is_resident_indian=True,
        occupation_category="PRIVATE",
        has_children=False,
    )
    goal = CitizenGoal(
        primary_goal=GoalCategory.WEALTH_GROWTH,
        approximate_investment_amount=500000.0,
        required_liquidity=LiquidityRequirement.MEDIUM,
        regular_income_desired=False,
    )
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=500000.0,
        monthly_contribution_capacity_inr=None,  # Not provided!
        liquidity_requirement=LiquidityRequirement.MEDIUM,
        regular_income_requirement=RegularIncomeRequirement.NO,
        notes="no_existing_holdings",
    )
    res = engine.evaluate_next_question(
        citizen=profile,
        goal=goal,
        financial_profile=fin_profile,
        as_of_date=date(2025, 1, 1),
    )
    # Since PO_RD is in eligible candidate schemes, recurring monthly capacity is relevant
    assert res.status == AdaptiveEngineStatus.NEED_MORE_INFORMATION
    assert res.next_question.question_id == "Q_MONTHLY_CAPACITY"
    assert res.next_question.priority in (QuestionPriority.FINANCIAL_CAPACITY, QuestionPriority.MANDATORY_FEASIBILITY)


def test_22_adaptive_engine_does_not_calculate_financial_headroom(engine):
    """The adaptive question engine does not calculate remaining financial headroom or eliminate schemes on cap breach."""
    profile = CitizenProfile(
        age_years=62,
        is_resident_indian=True,
        occupation_category="OTHER",
        has_children=False,
    )
    # Citizen with ₹40 Lakh capital (exceeds SCSS ₹30L cap and MIS ₹9L cap)
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=4000000.0,
        monthly_contribution_capacity_inr=10000.0,
        notes="no_existing_holdings",
        liquidity_requirement=LiquidityRequirement.LOW,
        regular_income_requirement=RegularIncomeRequirement.YES,
    )
    res = engine.evaluate_next_question(
        citizen=profile,
        financial_profile=fin_profile,
        as_of_date=date(2025, 1, 1),
    )
    # The adaptive engine does NOT declare SCSS or MIS infeasible or calculate headroom.
    # It observes all statutory, financial, and preference criteria are known and concludes clarification is complete.
    assert res.status == AdaptiveEngineStatus.NO_MORE_QUESTIONS
    assert res.next_question is None


def test_23_adaptive_engine_does_not_certify_scheme_affordability(engine):
    """The adaptive engine does not certify scheme affordability or eliminate schemes with deposit minimums above user capital."""
    profile = CitizenProfile(
        age_years=25,
        is_resident_indian=True,
        occupation_category="PRIVATE",
        has_children=False,
    )
    # ₹100 is below SCSS minimum (₹1000), PPF minimum (₹500), etc.
    fin_profile = CitizenFinancialProfile(
        available_lump_sum_inr=100.0,
        monthly_contribution_capacity_inr=100.0,
        notes="no_existing_holdings",
        liquidity_requirement=LiquidityRequirement.HIGH,
        regular_income_requirement=RegularIncomeRequirement.NO,
    )
    res = engine.evaluate_next_question(
        citizen=profile,
        financial_profile=fin_profile,
        as_of_date=date(2025, 1, 1),
    )
    # Adaptive engine identifies that all material clarification questions have been answered.
    # Scheme affordability certification is strictly delegated to Phase 2.4.
    assert res.status == AdaptiveEngineStatus.NO_MORE_QUESTIONS
    assert res.next_question is None


def test_24_q_intended_postal_allocation_classified_as_optional_refinement(engine):
    """Q_INTENDED_POSTAL_ALLOCATION is classified as OPTIONAL_REFINEMENT and does not block stopping."""
    q_def = CANONICAL_QUESTIONS["Q_INTENDED_POSTAL_ALLOCATION"]
    assert q_def.question.priority == QuestionPriority.OPTIONAL_REFINEMENT
    assert q_def.question.is_optional is True
    assert q_def.question.affects_feasibility is False
