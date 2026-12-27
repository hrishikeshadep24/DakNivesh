"""
Dak Nivesh MCDM Comparative Analysis Script.
Demonstrates multi-algorithm evaluation across realistic citizen scenarios:
1. Scenario 1: Young Adult Retirement Saving
2. Scenario 2: Parent Saving for Girl Child Higher Education
3. Scenario 3: Senior Citizen Seeking Regular Income & Safety

FOR RESEARCH AND EVALUATION USE ONLY.
This script is completely decoupled from the customer-facing recommendation pipeline.
"""
from datetime import date
from pathlib import Path
import sys

# Ensure repository root is on sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.dak_nivesh.citizen_domain import (
    CitizenProfile,
    CitizenGoal,
    GoalCategory,
    TimeHorizon,
    LiquidityRequirement,
    CitizenPreferences,
    PreferenceCriterion,
)
from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.mcdm import CitizenPairwiseComparison, CitizenAHPJudgments
from src.dak_nivesh.recommendation_contract import RecommendationEngine
from src.dak_nivesh.research import ResearchComparisonEngine, ResearchComparisonResult


def run_comparison():
    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo,
    )
    engine = TemporalPolicyEngine(repo)
    rec_engine = RecommendationEngine(engine=engine)
    comp_engine = ResearchComparisonEngine(recommendation_engine=rec_engine)
    as_of = date(2024, 6, 1)

    scenarios = [
        {
            "id": "SCENARIO_1",
            "name": "Young Adult Retirement (Age 25, Long-Term, High Return & Safety)",
            "profile": CitizenProfile(age_years=25, is_resident_indian=True),
            "goal": CitizenGoal(
                primary_goal=GoalCategory.RETIREMENT,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=150000.0,
                regular_income_desired=False,
            ),
            "pref": CitizenPreferences(return_priority=90.0, safety_priority=80.0),
            "ahp": CitizenAHPJudgments(
                criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=2.0)
                ]
            ),
        },
        {
            "id": "SCENARIO_2",
            "name": "Parent Saving for Girl Child Education (Age 35, Girl Child Age 4)",
            "profile": CitizenProfile(age_years=35, girl_child_age_years=4, is_resident_indian=True),
            "goal": CitizenGoal(
                primary_goal=GoalCategory.CHILD_EDUCATION,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=50000.0,
                regular_income_desired=False,
            ),
            "pref": CitizenPreferences(return_priority=100.0, safety_priority=80.0, goal_alignment_priority=90.0),
            "ahp": CitizenAHPJudgments(
                criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.GOAL_ALIGNMENT, PreferenceCriterion.SAFETY],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=5.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.GOAL_ALIGNMENT, intensity=1.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.GOAL_ALIGNMENT, criterion_b=PreferenceCriterion.SAFETY, intensity=5.0),
                ]
            ),
        },
        {
            "id": "SCENARIO_3",
            "name": "Senior Citizen Seeking Regular Quarterly Income (Age 65)",
            "profile": CitizenProfile(age_years=65, is_resident_indian=True),
            "goal": CitizenGoal(
                primary_goal=GoalCategory.REGULAR_INCOME,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=500000.0,
                regular_income_desired=True,
            ),
            "pref": CitizenPreferences(payout_priority=100.0, safety_priority=90.0, return_priority=70.0),
            "ahp": CitizenAHPJudgments(
                criteria=[PreferenceCriterion.PAYOUT, PreferenceCriterion.SAFETY, PreferenceCriterion.RETURN],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.PAYOUT, criterion_b=PreferenceCriterion.RETURN, intensity=3.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.PAYOUT, criterion_b=PreferenceCriterion.SAFETY, intensity=2.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.RETURN, intensity=2.0),
                ]
            ),
        },
    ]

    print("=" * 75)
    print("DAK NIVESH — MULTI-MCDM COMPARATIVE RESEARCH REPORT")
    print("Evaluating 4 canonical MCDM configurations on identical candidate pools")
    print("=" * 75)

    for sc in scenarios:
        res: ResearchComparisonResult = comp_engine.compare_scenario(
            citizen=sc["profile"],
            goal=sc["goal"],
            preferences=sc["pref"],
            as_of_date=as_of,
            ahp_judgments=sc["ahp"],
            scenario_id=sc["id"],
            scenario_description=sc["name"],
        )

        print(f"\nScenario: {sc['id']} — {sc['name']}")
        print(f"Candidate pool: {len(res.suitable_candidate_scheme_ids)} suitable schemes evaluated")
        print("-" * 75)
        print(f"{'Algorithm Configuration':<32} {'Winner Scheme':<16} {'Score':<10} {'Rank'}")
        print("-" * 75)

        for cfg_key, a_res in res.algorithm_results.items():
            if a_res.is_applicable:
                w_str = f"{a_res.winner_scheme_id}"
                sc_str = f"{a_res.winner_score:.2f}" if a_res.winner_score is not None else "N/A"
                print(f"{a_res.configuration.name:<32} {w_str:<16} {sc_str:<10} 1")
            else:
                print(f"{a_res.configuration.name:<32} {'N/A (Inapplicable)':<16} {'N/A':<10} -")

        print("-" * 75)
        print(f"Winner Agreement Ratio : {res.winner_agreement_ratio:.1%} (Consensus: {res.consensus_winner})")
        print(f"Fair Comparison Check  : {'VERIFIED' if res.fair_comparison_verified else 'FAILED'}")

        print("Pairwise Spearman Rank Correlations:")
        for pair, rho in res.pairwise_rank_correlations.items():
            print(f"  {pair:<36} : rho = {rho:+.4f}")
        print("=" * 75)


if __name__ == "__main__":
    run_comparison()
