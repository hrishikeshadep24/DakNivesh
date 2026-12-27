"""
Dak Nivesh Customer Recommendation CLI Demo.
Demonstrates realistic, transparent citizen journeys through the customer recommendation product:
1. Senior citizen seeking regular income
2. Parent saving for daughter's education
3. Salaried employee seeking tax-efficient long-term savings
4. Missing critical profile information (interactive prompt demonstration)
5. Rural citizen seeking affordable life protection

Strict invariants:
- Displays exactly ONE primary recommendation.
- Alternatives are clearly marked as secondary.
- Zero research telemetry (no AHP, TOPSIS, eigenvalues, Spearman rho, closeness coefficients).
- Grounded, deterministic explanations and statutory disclaimer.
"""
import sys
from datetime import date
from pathlib import Path

# Add project root to sys.path
root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.recommendation_contract import RecommendationEngine
from src.dak_nivesh.service import CustomerRecommendationService
from src.dak_nivesh.citizen_domain import (
    CitizenProfile,
    CitizenGoal,
    GoalCategory,
    TimeHorizon,
    LiquidityRequirement,
    CitizenPreferences,
)
from src.dak_nivesh.recommendation_contract.customer_models import (
    CustomerRecommendationView,
    CustomerRecommendationStatus,
)


def render_customer_view(view: CustomerRecommendationView, journey_title: str) -> None:
    """Renders a citizen-safe, formatted recommendation output to terminal."""
    border = "=" * 76
    sub_border = "-" * 76

    print(f"\n{border}")
    print(f"  DAK NIVESH POSTAL SAVINGS RECOMMENDATION")
    print(f"  Journey: {journey_title}")
    print(f"  Session ID: {view.session_id} | Policy Date: {view.as_of_policy_date}")
    print(f"{border}")
    print(f"  Outcome Status: {view.status.value}")
    print(f"  Eligible Schemes Evaluated: {view.eligible_schemes_count} | Suitable Matches: {view.suitable_schemes_count}")
    print(sub_border)

    if view.status == CustomerRecommendationStatus.RECOMMEND and view.primary_recommendation:
        rec = view.primary_recommendation
        print(f"\n  [* PRIMARY RECOMMENDATION]")
        print(f"  Scheme: {rec.scheme_name} ({rec.scheme_id})")
        print(f"  Citizen Match Score: {rec.match_score:.1f} / 100.0")
        print(f"  Headline: {rec.summary_headline}")
        print()
        print(f"  Why This Scheme Was Recommended:")
        for reason in rec.why_recommended:
            print(f"    - {reason}")
        print()
        print(f"  Key Characteristics:")
        for char in rec.key_characteristics:
            detail_str = f" ({char.detail})" if char.detail else ""
            print(f"    - {char.label:22}: {char.value}{detail_str}")
        print()
        print(f"  Important Trade-Offs & Conditions:")
        for to in rec.trade_offs_to_consider:
            print(f"    ! {to}")
        print()
        print(f"  Statutory Verification:")
        print(f"    [OK] {rec.statutory_eligibility_note}")

        if view.secondary_alternatives:
            print(f"\n  {sub_border}")
            print(f"  [SECONDARY ALTERNATIVES (FOR COMPARISON)]")
            print(f"  (Note: The schemes below are suitable alternatives, but ranked behind your primary match)")
            for idx, alt in enumerate(view.secondary_alternatives, start=1):
                print(f"\n    Alternative {idx}: {alt.scheme_name} ({alt.scheme_id})")
                print(f"      - Match Score: {alt.match_score:.1f} / 100.0")
                print(f"      - Relative Fit: {alt.relative_fit}")
                print(f"      - Distinguishing Difference: {alt.distinguishing_trade_off}")

    elif view.status == CustomerRecommendationStatus.NEED_MORE_INFO:
        print(f"\n  [ADDITIONAL INFORMATION NEEDED]")
        print(f"  To give you an exact, personalized recommendation, please answer:")
        for q in view.clarifying_questions:
            print(f"    ? {q}")

    elif view.status == CustomerRecommendationStatus.NO_MATCH:
        print(f"\n  [NO DIRECT SCHEME MATCH]")
        print(f"  Based on the current inputs, no postal savings scheme satisfies all your criteria.")
        print(f"  Total excluded schemes: {view.excluded_schemes_count}")

    print(f"\n{sub_border}")
    print(f"  DISCLAIMER:")
    print(f"  {view.disclaimer}")
    print(f"{border}\n")


def main():
    print("\nInitializing Dak Nivesh Verified Policy Knowledge Base...")
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo
    )
    temporal_engine = TemporalPolicyEngine(repo)
    rec_engine = RecommendationEngine(engine=temporal_engine)
    service = CustomerRecommendationService(recommendation_engine=rec_engine)

    as_of = date(2024, 10, 1)

    # Journey 1: Senior Citizen Seeking Regular Income
    j1_profile = CitizenProfile(age_years=65, is_resident_indian=True)
    j1_goal = CitizenGoal(
        primary_goal=GoalCategory.REGULAR_INCOME,
        target_horizon=TimeHorizon.MEDIUM_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=1500000.0,
        regular_income_desired=True
    )
    j1_pref = CitizenPreferences(safety_priority=100.0, payout_priority=95.0, return_priority=80.0)
    v1 = service.evaluate_customer_session(j1_profile, j1_goal, j1_pref, as_of_date=as_of)
    render_customer_view(v1, "1. Senior Citizen Seeking Regular Quarterly Income")

    # Journey 2: Parent Saving for Daughter's Education
    j2_profile = CitizenProfile(
        age_years=35,
        is_resident_indian=True,
        girl_child_age_years=3,
        girl_children_ages=[3]
    )
    j2_goal = CitizenGoal(
        primary_goal=GoalCategory.CHILD_EDUCATION,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=50000.0,
        regular_income_desired=False
    )
    j2_pref = CitizenPreferences(return_priority=90.0, tax_benefit_priority=85.0, safety_priority=80.0)
    v2 = service.evaluate_customer_session(j2_profile, j2_goal, j2_pref, as_of_date=as_of)
    render_customer_view(v2, "2. Parent Saving for Infant Daughter's Education (SSA)")

    # Journey 3: Salaried Employee Seeking Tax-Efficient Long-Term Wealth
    j3_profile = CitizenProfile(
        age_years=32,
        gender="MALE",
        is_resident_indian=True,
        occupation_category="PRIVATE",
        annual_income_inr=900000.0
    )
    j3_goal = CitizenGoal(
        primary_goal=GoalCategory.TAX_SAVING,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=150000.0,
        regular_income_desired=False
    )
    j3_pref = CitizenPreferences(tax_benefit_priority=100.0, safety_priority=90.0, return_priority=85.0)
    v3 = service.evaluate_customer_session(j3_profile, j3_goal, j3_pref, as_of_date=as_of)
    render_customer_view(v3, "3. Salaried Professional Seeking 80C Tax-Saving & Safety")

    # Journey 4: Missing Critical Demographic Information
    j4_profile = CitizenProfile(is_resident_indian=True)  # Missing age, residency, etc.
    j4_goal = CitizenGoal(
        primary_goal=GoalCategory.RETIREMENT,
        target_horizon=TimeHorizon.LONG_TERM
    )
    v4 = service.evaluate_customer_session(j4_profile, j4_goal, as_of_date=as_of)
    render_customer_view(v4, "4. Incomplete Profile Requiring Citizen Clarification")

    # Journey 5: Rural Resident Looking for Low-Cost Life Protection
    j5_profile = CitizenProfile(
        age_years=28,
        gender="MALE",
        is_resident_indian=True,
        is_rural_resident=True,
        is_income_tax_payer=False,
        occupation_category="FARMER",
        annual_income_inr=180000.0
    )
    j5_goal = CitizenGoal(
        primary_goal=GoalCategory.LIFE_INSURANCE,
        target_horizon=TimeHorizon.LONG_TERM,
        required_liquidity=LiquidityRequirement.LOW,
        approximate_investment_amount=50000.0,
        regular_income_desired=False
    )
    j5_pref = CitizenPreferences(safety_priority=95.0, return_priority=75.0)
    v5 = service.evaluate_customer_session(j5_profile, j5_goal, j5_pref, as_of_date=as_of)
    render_customer_view(v5, "5. Rural Resident Seeking Affordable Life Insurance (RPLI)")


if __name__ == "__main__":
    main()
