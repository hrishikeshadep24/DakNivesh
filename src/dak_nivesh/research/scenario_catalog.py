"""
Dak Nivesh Benchmark Research Scenario Catalog.
Defines 50 systematic, policy-grounded benchmark citizen scenarios across diverse demographics,
life stages, financial goals, time horizons, preference profiles, and statutory eligibility boundaries.

CRITICAL RESEARCH PRINCIPLES:
1. No Artificial Ground Truth: Scenarios specify 'expected_decision_context' (or EXPECTED_BEHAVIOR),
   never an authoritative 'ground_truth' label unless independently verified by statutory rule.
2. Three Experimental Classes:
   - CORRECTNESS: Tests hard eligibility / statutory policy boundaries.
   - RECOMMENDATION: Tests multi-criteria ranking and suitability among eligible candidates.
   - STRESS: Tests conflicting criteria priorities, minimal/incomplete inputs, or boundary scale.
3. Strict Determinism: Scenario IDs and definitions are stable, immutable, and fully repeatable.
"""
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import json
import csv

from src.dak_nivesh.citizen_domain import (
    CitizenProfile,
    CitizenGoal,
    GoalCategory,
    TimeHorizon,
    LiquidityRequirement,
    CitizenPreferences,
    PreferenceCriterion,
)
from src.dak_nivesh.mcdm import CitizenPairwiseComparison, CitizenAHPJudgments
from src.dak_nivesh.research.evaluation_models import ResearchScenario


def get_benchmark_scenario_catalog() -> List[ResearchScenario]:
    """
    Returns the systematic 50-scenario benchmark catalog for empirical MCDM research.
    Preserves all canonical scenarios (SCEN_01 - SCEN_18) and adds SCEN_19 - SCEN_50.
    """
    return [
        # Scenario 1: Young Long-Term Accumulator
        ResearchScenario(
            scenario_id="SCEN_01_YOUNG_ACCUMULATOR",
            name="Young Professional Long-Term Wealth Accumulator",
            description="25-year-old resident professional saving for retirement over long horizon; seeks maximum return and sovereign safety.",
            cohort="YOUNG_ACCUMULATOR",
            profile=CitizenProfile(age_years=25, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.RETIREMENT,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=150000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(return_priority=90.0, safety_priority=80.0, tax_benefit_priority=70.0),
            ahp_judgments=CitizenAHPJudgments(
                criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.TAX_BENEFIT],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=2.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.TAX_BENEFIT, intensity=3.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.TAX_BENEFIT, intensity=2.0),
                ],
            ),
            expected_decision_context="Long-term wealth accumulation where PPF/NPS/insurance alternatives compete.",
            experimental_classes=["RECOMMENDATION"],
            intended_purpose="Long-term accumulation for young earner evaluating PPF/PLI trade-offs.",
        ),

        # Scenario 2: Parent Saving for Girl Child Higher Education
        ResearchScenario(
            scenario_id="SCEN_02_GIRL_CHILD_EDUCATION",
            name="Parent Saving for 4-Year-Old Girl Child",
            description="35-year-old parent investing specifically for girl child higher education; high goal alignment and return priority.",
            cohort="CHILD_EDUCATION",
            profile=CitizenProfile(age_years=35, girl_child_age_years=4, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.CHILD_EDUCATION,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=50000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(goal_alignment_priority=100.0, return_priority=85.0, safety_priority=90.0),
            ahp_judgments=CitizenAHPJudgments(
                criteria=[PreferenceCriterion.GOAL_ALIGNMENT, PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.GOAL_ALIGNMENT, criterion_b=PreferenceCriterion.RETURN, intensity=3.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.GOAL_ALIGNMENT, criterion_b=PreferenceCriterion.SAFETY, intensity=2.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.RETURN, intensity=2.0),
                ],
            ),
            expected_decision_context="SSA dominance due to high sovereign interest rate and goal alignment for qualifying girl child.",
            experimental_classes=["RECOMMENDATION", "CORRECTNESS"],
            intended_purpose="Targeted child education goal evaluating SSA dominance when qualifying girl child present.",
            statutory_boundary="SSA_AGE_ELIGIBILITY",
        ),

        # Scenario 3: Senior Citizen Seeking Regular Quarterly Income
        ResearchScenario(
            scenario_id="SCEN_03_SENIOR_REGULAR_INCOME",
            name="Senior Citizen Regular Quarterly Income",
            description="65-year-old senior citizen seeking regular quarterly payout with sovereign capital preservation.",
            cohort="SENIOR_INCOME",
            profile=CitizenProfile(age_years=65, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.REGULAR_INCOME,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=500000.0,
                regular_income_desired=True,
            ),
            preferences=CitizenPreferences(safety_priority=100.0, return_priority=80.0, liquidity_priority=60.0),
            ahp_judgments=CitizenAHPJudgments(
                criteria=[PreferenceCriterion.SAFETY, PreferenceCriterion.RETURN, PreferenceCriterion.LIQUIDITY],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.RETURN, intensity=3.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=4.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=2.0),
                ],
            ),
            expected_decision_context="SCSS and POMIS are the primary competing candidates for quarterly income.",
            experimental_classes=["RECOMMENDATION"],
            intended_purpose="Senior citizen evaluating quarterly regular income instruments (SCSS vs POMIS).",
        ),

        # Scenario 4: High-Liquidity Emergency Buffer Saver
        ResearchScenario(
            scenario_id="SCEN_04_EMERGENCY_LIQUIDITY",
            name="Emergency Fund Saver with High Liquidity Need",
            description="28-year-old saver establishing an emergency fund; requires instant or high liquidity and absolute safety.",
            cohort="EMERGENCY_SAVINGS",
            profile=CitizenProfile(age_years=28, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.EMERGENCY_SAVINGS,
                target_horizon=TimeHorizon.SHORT_TERM,
                required_liquidity=LiquidityRequirement.HIGH,
                approximate_investment_amount=30000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(liquidity_priority=100.0, safety_priority=90.0, return_priority=30.0),
            ahp_judgments=CitizenAHPJudgments(
                criteria=[PreferenceCriterion.LIQUIDITY, PreferenceCriterion.SAFETY, PreferenceCriterion.RETURN],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.LIQUIDITY, criterion_b=PreferenceCriterion.SAFETY, intensity=2.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.LIQUIDITY, criterion_b=PreferenceCriterion.RETURN, intensity=6.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.RETURN, intensity=4.0),
                ],
            ),
            expected_decision_context="Post Office Savings Bank (PO_SB) and short RD evaluate against high liquidity priority.",
            experimental_classes=["RECOMMENDATION", "STRESS"],
            intended_purpose="Liquid capital preservation trade-off between PO_SB and PO_RD under high liquidity priority.",
        ),

        # Scenario 5: Mid-Career Professional Tax Bracket Optimizer
        ResearchScenario(
            scenario_id="SCEN_05_TAX_BRACKET_OPTIMIZER",
            name="Tax Planning Investor Maximizing Section 80C",
            description="42-year-old tax-paying professional maximizing Section 80C deductions; high tax benefit preference.",
            cohort="TAX_PLANNING",
            profile=CitizenProfile(age_years=42, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.TAX_SAVING,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=150000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(tax_benefit_priority=100.0, return_priority=80.0, safety_priority=70.0),
            ahp_judgments=CitizenAHPJudgments(
                criteria=[PreferenceCriterion.TAX_BENEFIT, PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.TAX_BENEFIT, criterion_b=PreferenceCriterion.RETURN, intensity=3.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.TAX_BENEFIT, criterion_b=PreferenceCriterion.SAFETY, intensity=4.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=2.0),
                ],
            ),
            expected_decision_context="PPF, NSC, and 5-Year TD directly compete under Section 80C deduction preference.",
            experimental_classes=["RECOMMENDATION"],
            intended_purpose="80C tax deduction optimization across PPF, NSC, and 5-Year Time Deposit.",
        ),

        # Scenario 6: Conservative Saver Prioritizing Capital Preservation
        ResearchScenario(
            scenario_id="SCEN_06_CAPITAL_PRESERVATION",
            name="Conservative Investor Prioritizing Capital Safety",
            description="52-year-old citizen with low risk appetite seeking absolute preservation of capital over 2-3 years.",
            cohort="CAPITAL_PRESERVATION",
            profile=CitizenProfile(age_years=52, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.SAFE_CAPITAL_PRESERVATION,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=200000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(safety_priority=100.0, return_priority=50.0, liquidity_priority=50.0),
            ahp_judgments=CitizenAHPJudgments(
                criteria=[PreferenceCriterion.SAFETY, PreferenceCriterion.RETURN, PreferenceCriterion.LIQUIDITY],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.RETURN, intensity=5.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=5.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=1.0),
                ],
            ),
            expected_decision_context="Time Deposits (PO_TD_2YR, PO_TD_3YR) and MIS evaluate against pure safety profile.",
            experimental_classes=["RECOMMENDATION"],
            intended_purpose="Pre-retirement capital preservation under low risk tolerance.",
        ),

        # Scenario 7: High-Return Goal Seeker
        ResearchScenario(
            scenario_id="SCEN_07_HIGH_RETURN_GROWTH",
            name="Growth Investor Seeking Maximum Available Yield",
            description="30-year-old accumulator with medium-long horizon seeking highest yield among sovereign postal instruments.",
            cohort="HIGH_RETURN_GROWTH",
            profile=CitizenProfile(age_years=30, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.WEALTH_GROWTH,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=100000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(return_priority=100.0, safety_priority=60.0, flexibility_priority=40.0),
            ahp_judgments=CitizenAHPJudgments(
                criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.FLEXIBILITY],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=4.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.FLEXIBILITY, intensity=5.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.FLEXIBILITY, intensity=2.0),
                ],
            ),
            expected_decision_context="Highest interest rate instruments (PPF, 5-Yr TD, NSC) evaluate against return priority.",
            experimental_classes=["RECOMMENDATION"],
            intended_purpose="Return-dominant wealth accumulation evaluating interest rate rankings.",
        ),

        # Scenario 8: Balanced Multi-Goal Investor
        ResearchScenario(
            scenario_id="SCEN_08_BALANCED_INVESTOR",
            name="Balanced Medium-Term Investor",
            description="38-year-old saver with balanced preferences across return, safety, and operational flexibility.",
            cohort="BALANCED_INVESTOR",
            profile=CitizenProfile(age_years=38, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.WEALTH_GROWTH,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=75000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(return_priority=70.0, safety_priority=70.0, flexibility_priority=60.0),
            ahp_judgments=CitizenAHPJudgments(
                criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.FLEXIBILITY],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=1.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.FLEXIBILITY, intensity=2.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.FLEXIBILITY, intensity=2.0),
                ],
            ),
            expected_decision_context="Balanced trade-offs across medium-term deposits and small savings certificates.",
            experimental_classes=["RECOMMENDATION"],
            intended_purpose="Multi-criteria balanced compromise across return, safety, and liquidity.",
        ),

        # Scenario 9: Low-Income Micro-Saver (Small Periodic Deposits)
        ResearchScenario(
            scenario_id="SCEN_09_RECURRING_MICRO_SAVER",
            name="Low-Income Periodic Micro-Saver",
            description="24-year-old micro-saver needing low minimum deposit barriers and recurring monthly savings discipline.",
            cohort="MICRO_SAVER",
            profile=CitizenProfile(age_years=24, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.WEALTH_GROWTH,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=24000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(flexibility_priority=80.0, return_priority=70.0, safety_priority=70.0),
            ahp_judgments=CitizenAHPJudgments(
                criteria=[PreferenceCriterion.FLEXIBILITY, PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.FLEXIBILITY, criterion_b=PreferenceCriterion.RETURN, intensity=2.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.FLEXIBILITY, criterion_b=PreferenceCriterion.SAFETY, intensity=2.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=1.0),
                ],
            ),
            expected_decision_context="Post Office Recurring Deposit (PO_RD) matches monthly periodic deposit discipline.",
            experimental_classes=["RECOMMENDATION"],
            intended_purpose="Low-ticket micro-saver testing small periodic deposit instruments (RD vs SB).",
        ),

        # Scenario 10: Fixed-Term 3-Year Savings Planner
        ResearchScenario(
            scenario_id="SCEN_10_FIXED_TERM_PLANNER",
            name="Fixed Horizon 3-Year Time Deposit Planner",
            description="45-year-old investor with explicit 3-year term horizon matching known future expense.",
            cohort="FIXED_HORIZON",
            profile=CitizenProfile(age_years=45, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.WEALTH_GROWTH,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=100000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(return_priority=80.0, safety_priority=80.0, flexibility_priority=40.0),
            ahp_judgments=CitizenAHPJudgments(
                criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.FLEXIBILITY],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=1.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.FLEXIBILITY, intensity=3.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.FLEXIBILITY, intensity=3.0),
                ],
            ),
            expected_decision_context="3-Year and 5-Year Time Deposits match fixed medium-term accumulation.",
            experimental_classes=["RECOMMENDATION"],
            intended_purpose="Fixed-duration 3-year term horizon evaluating Time Deposit and NSC maturities.",
        ),

        # Scenario 11: Rural Post Office Life Insurance Seeker
        ResearchScenario(
            scenario_id="SCEN_11_RURAL_LIFE_INSURANCE",
            name="Rural Citizen Seeking Life Cover & Savings",
            description="34-year-old rural resident seeking combined life cover and endowment savings under RPLI.",
            cohort="INSURANCE_GOAL",
            profile=CitizenProfile(age_years=34, is_resident_indian=True, is_rural_resident=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.LIFE_INSURANCE,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=50000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(goal_alignment_priority=100.0, safety_priority=90.0, return_priority=50.0),
            ahp_judgments=CitizenAHPJudgments(
                criteria=[PreferenceCriterion.GOAL_ALIGNMENT, PreferenceCriterion.SAFETY, PreferenceCriterion.RETURN],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.GOAL_ALIGNMENT, criterion_b=PreferenceCriterion.SAFETY, intensity=2.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.GOAL_ALIGNMENT, criterion_b=PreferenceCriterion.RETURN, intensity=5.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.RETURN, intensity=3.0),
                ],
            ),
            expected_decision_context="RPLI insurance schemes suitable; non-insurance savings unsuited to primary goal.",
            experimental_classes=["RECOMMENDATION", "CORRECTNESS"],
            intended_purpose="Rural resident seeking life insurance cover evaluating RPLI scheme eligibility and ranking.",
            statutory_boundary="RPLI_RURAL_JURISDICTION",
        ),

        # Scenario 12: Incomplete Preference Citizen (Unspecified / Baseline Test)
        ResearchScenario(
            scenario_id="SCEN_12_UNSPECIFIED_PREFERENCES",
            name="Citizen with Unspecified Explicit Preferences",
            description="29-year-old saver with clear goal (Wealth Growth) but unexpressed criteria priorities; tests baseline uniform weighting.",
            cohort="BASELINE_UNSPECIFIED",
            profile=CitizenProfile(age_years=29, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.WEALTH_GROWTH,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=60000.0,
                regular_income_desired=False,
            ),
            preferences=None,
            ahp_judgments=None,
            expected_decision_context="Tests graceful fallback to uniform baseline weighting when preferences and AHP are missing.",
            experimental_classes=["RECOMMENDATION", "STRESS"],
            intended_purpose="Evaluates algorithm behavior when citizen provides no explicit preference priorities (uniform fallback).",
        ),

        # Scenario 13: Female Saver Eligible for Mahila Samman Scheme
        ResearchScenario(
            scenario_id="SCEN_13_FEMALE_MSSC_SAVER",
            name="Female Citizen Exploring Mahila Samman Savings Certificate",
            description="28-year-old woman seeking medium-term 2-year sovereign savings under MSSC; high return and safety priority.",
            cohort="GENDER_SPECIFIC",
            profile=CitizenProfile(age_years=28, gender="FEMALE", is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.WEALTH_GROWTH,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=150000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(return_priority=85.0, safety_priority=80.0, flexibility_priority=50.0),
            ahp_judgments=CitizenAHPJudgments(
                criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.FLEXIBILITY],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=2.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.FLEXIBILITY, intensity=3.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.FLEXIBILITY, intensity=2.0),
                ],
            ),
            expected_decision_context="Mahila Samman Savings Certificate (PO_MSSC) eligible due to female gender.",
            experimental_classes=["RECOMMENDATION", "CORRECTNESS"],
            intended_purpose="Female saver evaluating Mahila Samman Savings Certificate (MSSC) statutory eligibility and ranking.",
            statutory_boundary="MSSC_GENDER_RESTRICTION",
        ),

        # Scenario 14: Conflicting Yield vs Liquidity Preferences
        ResearchScenario(
            scenario_id="SCEN_14_CONFLICTING_YIELD_LIQUIDITY",
            name="Investor with Conflicting High-Yield and High-Liquidity Needs",
            description="35-year-old saver expressing simultaneous extreme demand for both maximum yield and maximum liquidity.",
            cohort="CONFLICTING_PREFERENCES",
            profile=CitizenProfile(age_years=35, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.WEALTH_GROWTH,
                target_horizon=TimeHorizon.SHORT_TERM,
                required_liquidity=LiquidityRequirement.HIGH,
                approximate_investment_amount=100000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(return_priority=100.0, liquidity_priority=100.0, safety_priority=50.0),
            ahp_judgments=CitizenAHPJudgments(
                criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.LIQUIDITY, PreferenceCriterion.SAFETY],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=1.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=4.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.LIQUIDITY, criterion_b=PreferenceCriterion.SAFETY, intensity=4.0),
                ],
            ),
            expected_decision_context="Tests multi-attribute compromise resolution when two opposing criteria compete equally.",
            experimental_classes=["STRESS"],
            intended_purpose="Direct conflict between high return priority and high liquidity demand evaluating MCDM compromise.",
        ),

        # Scenario 15: Defense Pensioner Regular Income Seeker
        ResearchScenario(
            scenario_id="SCEN_15_DEFENSE_VETERAN_INCOME",
            name="Defense Retiree (Age 52) Utilizing SCSS Defense Exception",
            description="52-year-old retired defense personnel seeking quarterly income, qualifying for SCSS under defense exemption.",
            cohort="DEFENSE_RETIREE",
            profile=CitizenProfile(age_years=52, is_retired_defense_50_plus=True, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.REGULAR_INCOME,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=1000000.0,
                regular_income_desired=True,
            ),
            preferences=CitizenPreferences(safety_priority=100.0, return_priority=85.0, liquidity_priority=40.0),
            ahp_judgments=CitizenAHPJudgments(
                criteria=[PreferenceCriterion.SAFETY, PreferenceCriterion.RETURN, PreferenceCriterion.LIQUIDITY],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.RETURN, intensity=2.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=4.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=3.0),
                ],
            ),
            expected_decision_context="SCSS becomes eligible below age 60 strictly due to defense retirement exception.",
            experimental_classes=["RECOMMENDATION", "CORRECTNESS"],
            intended_purpose="Defense pensioner aged 50-60 utilizing defense service exception for SCSS eligibility.",
            statutory_boundary="SCSS_DEFENSE_RETIREE_EXCEPTION",
        ),

        # Scenario 16: Indifferent / Uniform Preference Citizen
        ResearchScenario(
            scenario_id="SCEN_16_INDIFFERENT_UNIFORM_PREF",
            name="Citizen with Uniform Weights Across All Criteria",
            description="40-year-old citizen giving equal priority (70.0) to all criteria; tests inherent scheme attribute dominance.",
            cohort="UNIFORM_PREFERENCES",
            profile=CitizenProfile(age_years=40, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.WEALTH_GROWTH,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=80000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(
                return_priority=70.0,
                safety_priority=70.0,
                liquidity_priority=70.0,
                tax_benefit_priority=70.0,
                flexibility_priority=70.0,
                ease_of_operation_priority=70.0,
            ),
            ahp_judgments=CitizenAHPJudgments(
                criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.LIQUIDITY],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.SAFETY, intensity=1.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=1.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=1.0),
                ],
            ),
            expected_decision_context="Identical criteria weights expose the raw normalized performance vector of candidates.",
            experimental_classes=["RECOMMENDATION", "STRESS"],
            intended_purpose="Strictly identical weights across all 6 criteria evaluating inherent scheme dominance.",
        ),

        # Scenario 17: Ultra-Conservative Sovereign Capital Safety
        ResearchScenario(
            scenario_id="SCEN_17_SOVEREIGN_SAFETY_ABSOLUTE",
            name="Elderly Saver Seeking Complete Sovereign Capital Preservation",
            description="62-year-old retired citizen demanding absolute sovereign safety (100.0) and zero capital loss risk.",
            cohort="SOVEREIGN_SAFETY",
            profile=CitizenProfile(age_years=62, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.SAFE_CAPITAL_PRESERVATION,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=400000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(safety_priority=100.0, return_priority=40.0, liquidity_priority=30.0),
            ahp_judgments=CitizenAHPJudgments(
                criteria=[PreferenceCriterion.SAFETY, PreferenceCriterion.RETURN, PreferenceCriterion.LIQUIDITY],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.RETURN, intensity=5.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=6.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.RETURN, criterion_b=PreferenceCriterion.LIQUIDITY, intensity=1.0),
                ],
            ),
            expected_decision_context="Highly concentrated weighting on sovereign safety.",
            experimental_classes=["RECOMMENDATION"],
            intended_purpose="Ultra-conservative senior citizen prioritizing absolute capital safety and stability.",
        ),

        # Scenario 18: Central Government Employee Long-Term Protection
        ResearchScenario(
            scenario_id="SCEN_18_GOV_EMPLOYEE_PROTECTION",
            name="Government Employee Long-Term Protection & Wealth",
            description="32-year-old central government employee seeking long-term retirement and family protection; PLI eligible.",
            cohort="GOVERNMENT_EMPLOYEE",
            profile=CitizenProfile(age_years=32, occupation_category="GOVERNMENT", is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.RETIREMENT,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=120000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(safety_priority=90.0, tax_benefit_priority=85.0, return_priority=80.0),
            ahp_judgments=CitizenAHPJudgments(
                criteria=[PreferenceCriterion.SAFETY, PreferenceCriterion.TAX_BENEFIT, PreferenceCriterion.RETURN],
                comparisons=[
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.TAX_BENEFIT, intensity=2.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.SAFETY, criterion_b=PreferenceCriterion.RETURN, intensity=3.0),
                    CitizenPairwiseComparison(criterion_a=PreferenceCriterion.TAX_BENEFIT, criterion_b=PreferenceCriterion.RETURN, intensity=2.0),
                ],
            ),
            expected_decision_context="Postal Life Insurance (PLI_SURAKSHA, PLI_SANTOSH) competing with PPF and 5-Yr TD.",
            experimental_classes=["RECOMMENDATION", "CORRECTNESS"],
            intended_purpose="Government employee qualifying for Postal Life Insurance (PLI) vs general small savings.",
            statutory_boundary="PLI_OCCUPATION_RESTRICTION",
        ),

        # =========================================================================
        # PHASE 11B EXPANSION: SCEN_19 TO SCEN_50
        # =========================================================================

        # Scenario 19: NRI Exclusion Boundary Test
        ResearchScenario(
            scenario_id="SCEN_19_NRI_EXCLUSION_TEST",
            name="Non-Resident Indian (NRI) Statutory Exclusion Test",
            description="35-year-old confirmed NRI seeking wealth accumulation; tests statutory exclusion from resident small savings.",
            cohort="STATUTORY_BOUNDARY",
            profile=CitizenProfile(age_years=35, is_resident_indian=False),
            goal=CitizenGoal(
                primary_goal=GoalCategory.WEALTH_GROWTH,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=100000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(return_priority=80.0, safety_priority=80.0),
            expected_decision_context="EXPECTED_BEHAVIOR: Confirmed NRI status disqualifies citizen from opening resident postal savings schemes.",
            experimental_classes=["CORRECTNESS"],
            intended_purpose="Verify NRI exclusion: non-resident Indians cannot open postal small savings or PPF accounts.",
            statutory_boundary="RESIDENCY_NRI_EXCLUSION",
        ),

        # Scenario 20: PMSBY Upper Entry Age Boundary Test (Age 70 Eligible)
        ResearchScenario(
            scenario_id="SCEN_20_PMSBY_AGE_70_BOUNDARY",
            name="Senior Citizen Aged Exactly 70 (PMSBY Boundary)",
            description="70-year-old senior seeking low-cost accidental life protection; verifies PMSBY statutory upper age limit (18-70 years).",
            cohort="STATUTORY_BOUNDARY",
            profile=CitizenProfile(age_years=70, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.LIFE_INSURANCE,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=50000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(safety_priority=90.0, return_priority=60.0),
            expected_decision_context="EXPECTED_BEHAVIOR: Citizen aged 70 remains eligible for PMSBY at statutory boundary.",
            experimental_classes=["CORRECTNESS", "RECOMMENDATION"],
            intended_purpose="Verify PMSBY upper entry boundary: citizen aged exactly 70 is eligible for Pradhan Mantri Suraksha Bima Yojana.",
            statutory_boundary="PMSBY_MAX_AGE_BOUNDARY_70",
        ),


        # Scenario 21: Sukanya Samriddhi Yojana Exact Age 10 Boundary
        ResearchScenario(
            scenario_id="SCEN_21_SSA_EXACT_AGE_10_BOUNDARY",
            name="Parent of Girl Child Aged Exactly 10 (SSA Boundary)",
            description="38-year-old parent investing for girl child who is exactly 10 years old; statutory upper limit for SSA opening.",
            cohort="STATUTORY_BOUNDARY",
            profile=CitizenProfile(age_years=38, is_resident_indian=True, girl_child_age_years=10),
            goal=CitizenGoal(
                primary_goal=GoalCategory.CHILD_EDUCATION,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=50000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(goal_alignment_priority=100.0, return_priority=85.0, safety_priority=90.0),
            expected_decision_context="EXPECTED_BEHAVIOR: Girl child aged exactly 10 remains eligible for SSA at statutory boundary.",
            experimental_classes=["CORRECTNESS", "RECOMMENDATION"],
            intended_purpose="Verify statutory upper age boundary: girl child aged exactly 10 is eligible for Sukanya Samriddhi Yojana.",
            statutory_boundary="SSA_MAX_AGE_BOUNDARY_10",
        ),

        # Scenario 22: Sukanya Samriddhi Yojana Age 11 Boundary Violation
        ResearchScenario(
            scenario_id="SCEN_22_SSA_AGE_11_INELIGIBLE",
            name="Parent of Girl Child Aged 11 (SSA Exclusion)",
            description="40-year-old parent investing for girl child who is 11 years old; exceeds statutory 10-year age cap for SSA.",
            cohort="STATUTORY_BOUNDARY",
            profile=CitizenProfile(age_years=40, is_resident_indian=True, girl_child_age_years=11),
            goal=CitizenGoal(
                primary_goal=GoalCategory.CHILD_EDUCATION,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=50000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(goal_alignment_priority=100.0, return_priority=80.0, safety_priority=80.0),
            expected_decision_context="EXPECTED_BEHAVIOR: Daughter aged 11 is ineligible for SSA; engine must recommend alternative child savings (PPF/NSC).",
            experimental_classes=["CORRECTNESS"],
            intended_purpose="Verify statutory age boundary breach: girl child aged 11 is ineligible for SSA, falling back to general child savings.",
            statutory_boundary="SSA_AGE_EXCLUSION_11",
        ),

        # Scenario 23: Child Education with Male Dependent (SSA Ineligible)
        ResearchScenario(
            scenario_id="SCEN_23_SSA_BOY_CHILD_INELIGIBLE",
            name="Parent Investing for Son Higher Education",
            description="36-year-old parent investing for a 6-year-old son; child education goal without qualifying female beneficiary.",
            cohort="STATUTORY_BOUNDARY",
            profile=CitizenProfile(age_years=36, is_resident_indian=True, has_children=True, child_age_years=6, children_ages=[6]),
            goal=CitizenGoal(
                primary_goal=GoalCategory.CHILD_EDUCATION,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=50000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(return_priority=85.0, safety_priority=85.0, tax_benefit_priority=70.0),
            expected_decision_context="EXPECTED_BEHAVIOR: SSA excluded due to male beneficiary; PPF, NSC, and Time Deposits evaluate for child education.",
            experimental_classes=["CORRECTNESS", "RECOMMENDATION"],
            intended_purpose="Verify SSA beneficiary restriction: child education investment for a male dependent excludes SSA.",
            statutory_boundary="SSA_GIRL_CHILD_RESTRICTION",
        ),

        # Scenario 24: Senior Citizen Scheme Normal Age Boundary (Age 59 Ineligible)
        ResearchScenario(
            scenario_id="SCEN_24_SCSS_AGE_59_INELIGIBLE_NORMAL",
            name="Pre-Senior (Age 59) Ineligible for SCSS Under Normal Rules",
            description="59-year-old non-retiree citizen seeking regular income; under statutory age 60 requirement for SCSS.",
            cohort="STATUTORY_BOUNDARY",
            profile=CitizenProfile(
                age_years=59,
                is_resident_indian=True,
                is_retired_vrs_superannuation_55_plus=False,
                is_retired_defense_50_plus=False,
            ),
            goal=CitizenGoal(
                primary_goal=GoalCategory.REGULAR_INCOME,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=500000.0,
                regular_income_desired=True,
            ),
            preferences=CitizenPreferences(safety_priority=100.0, return_priority=80.0),
            expected_decision_context="EXPECTED_BEHAVIOR: Age 59 citizen disqualified from SCSS; POMIS and TD are primary regular income candidates.",
            experimental_classes=["CORRECTNESS"],
            intended_purpose="Verify normal citizen SCSS boundary: age 59 without VRS or defense exception is ineligible for SCSS.",
            statutory_boundary="SCSS_MIN_AGE_60",
        ),

        # Scenario 25: SCSS VRS Exception Boundary (Age 56 Eligible)
        ResearchScenario(
            scenario_id="SCEN_25_SCSS_AGE_55_VRS_ELIGIBLE",
            name="VRS Retiree (Age 56) Eligible for SCSS",
            description="56-year-old retiree on superannuation/VRS seeking regular quarterly income; exercises SCSS age 55-60 exception.",
            cohort="STATUTORY_BOUNDARY",
            profile=CitizenProfile(
                age_years=56,
                is_resident_indian=True,
                is_retired_vrs_superannuation_55_plus=True,
            ),
            goal=CitizenGoal(
                primary_goal=GoalCategory.REGULAR_INCOME,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=800000.0,
                regular_income_desired=True,
            ),
            preferences=CitizenPreferences(safety_priority=95.0, return_priority=85.0),
            expected_decision_context="EXPECTED_BEHAVIOR: SCSS is eligible below age 60 under statutory VRS/superannuation exception.",
            experimental_classes=["CORRECTNESS", "RECOMMENDATION"],
            intended_purpose="Verify SCSS VRS exception: citizen aged 55-60 retired on superannuation/VRS is eligible for SCSS.",
            statutory_boundary="SCSS_VRS_EXCEPTION_55",
        ),

        # Scenario 26: SCSS VRS Under-55 Boundary Violation (Age 54 Ineligible)
        ResearchScenario(
            scenario_id="SCEN_26_SCSS_AGE_54_VRS_INELIGIBLE",
            name="VRS Retiree (Age 54) Ineligible for SCSS",
            description="54-year-old early VRS retiree seeking regular income; under minimum statutory age 55 threshold for VRS exception.",
            cohort="STATUTORY_BOUNDARY",
            profile=CitizenProfile(
                age_years=54,
                is_resident_indian=True,
                is_retired_vrs_superannuation_55_plus=True,
            ),
            goal=CitizenGoal(
                primary_goal=GoalCategory.REGULAR_INCOME,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=600000.0,
                regular_income_desired=True,
            ),
            preferences=CitizenPreferences(safety_priority=90.0, return_priority=80.0),
            expected_decision_context="EXPECTED_BEHAVIOR: Citizen aged 54 cannot access SCSS even with VRS; POMIS is the primary regular income vehicle.",
            experimental_classes=["CORRECTNESS"],
            intended_purpose="Verify SCSS VRS lower boundary: citizen aged under 55 even with VRS is strictly barred from SCSS.",
            statutory_boundary="SCSS_VRS_MIN_AGE_55",
        ),

        # Scenario 27: PLI Private Sector Ineligibility
        ResearchScenario(
            scenario_id="SCEN_27_PLI_PRIVATE_SECTOR_INELIGIBLE",
            name="Private Sector Employee Ineligible for Postal Life Insurance",
            description="30-year-old corporate private sector employee seeking life insurance; ineligible for PLI occupational pool.",
            cohort="STATUTORY_BOUNDARY",
            profile=CitizenProfile(
                age_years=30,
                is_resident_indian=True,
                occupation_category="PRIVATE",
                is_rural_resident=False,
            ),
            goal=CitizenGoal(
                primary_goal=GoalCategory.LIFE_INSURANCE,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=100000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(safety_priority=90.0, return_priority=60.0),
            expected_decision_context="EXPECTED_BEHAVIOR: Urban private employee disqualified from PLI; non-PLI schemes or social security evaluate.",
            experimental_classes=["CORRECTNESS"],
            intended_purpose="Verify PLI occupational restriction: private corporate employee is disqualified from Postal Life Insurance.",
            statutory_boundary="PLI_OCCUPATIONAL_ELIGIBILITY",
        ),

        # Scenario 28: RPLI Urban Resident Ineligibility
        ResearchScenario(
            scenario_id="SCEN_28_RPLI_URBAN_INELIGIBLE",
            name="Urban Citizen Ineligible for Rural Postal Life Insurance",
            description="32-year-old urban private employee seeking life cover; disqualified from RPLI branch post office jurisdiction.",
            cohort="STATUTORY_BOUNDARY",
            profile=CitizenProfile(
                age_years=32,
                is_resident_indian=True,
                is_rural_resident=False,
                occupation_category="PRIVATE",
            ),
            goal=CitizenGoal(
                primary_goal=GoalCategory.LIFE_INSURANCE,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=50000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(safety_priority=80.0, return_priority=60.0),
            expected_decision_context="EXPECTED_BEHAVIOR: Non-rural residency excludes RPLI schemes.",
            experimental_classes=["CORRECTNESS"],
            intended_purpose="Verify RPLI jurisdiction restriction: urban non-government citizen is disqualified from RPLI schemes.",
            statutory_boundary="RPLI_RURAL_JURISDICTION",
        ),

        # Scenario 29: Bal Jeevan Bima Childless Ineligibility
        ResearchScenario(
            scenario_id="SCEN_29_BAL_JEEVAN_NO_CHILD_INELIGIBLE",
            name="Childless Government Employee Ineligible for Bal Jeevan",
            description="30-year-old government employee with no children; verifies Bal Jeevan Bima exclusion per Phase 10 remediations.",
            cohort="STATUTORY_BOUNDARY",
            profile=CitizenProfile(
                age_years=30,
                is_resident_indian=True,
                has_children=False,
                occupation_category="GOVERNMENT",
            ),
            goal=CitizenGoal(
                primary_goal=GoalCategory.LIFE_INSURANCE,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=50000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(safety_priority=85.0, return_priority=70.0),
            expected_decision_context="EXPECTED_BEHAVIOR: Childless citizen disqualified from Bal Jeevan Bima children policies.",
            experimental_classes=["CORRECTNESS"],
            intended_purpose="Verify Bal Jeevan Bima child requirement: explicitly childless government citizen cannot be recommended children policy.",
            statutory_boundary="BAL_JEEVAN_CHILD_EXISTENCE",
        ),

        # Scenario 30: Bal Jeevan Bima Qualifying Child
        ResearchScenario(
            scenario_id="SCEN_30_BAL_JEEVAN_QUALIFYING_CHILD",
            name="Government Parent with 8-Year-Old Child Eligible for Bal Jeevan",
            description="35-year-old government employee with an 8-year-old child; eligible for PLI Bal Jeevan Bima children policy.",
            cohort="STATUTORY_BOUNDARY",
            profile=CitizenProfile(
                age_years=35,
                is_resident_indian=True,
                has_children=True,
                child_age_years=8,
                children_ages=[8],
                occupation_category="GOVERNMENT",
            ),
            goal=CitizenGoal(
                primary_goal=GoalCategory.LIFE_INSURANCE,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=50000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(safety_priority=90.0, goal_alignment_priority=80.0),
            expected_decision_context="EXPECTED_BEHAVIOR: Parent aged 18-45 with qualifying dependent child aged 5-18 qualifies for Bal Jeevan Bima.",
            experimental_classes=["CORRECTNESS", "RECOMMENDATION"],
            intended_purpose="Verify Bal Jeevan Bima eligibility: parent aged 18-45 with child aged 5-18 qualifies for Bal Jeevan Bima.",
            statutory_boundary="BAL_JEEVAN_VALID_AGE_RANGE",
        ),

        # Scenario 31: Bal Jeevan Bima Child Overage Boundary
        ResearchScenario(
            scenario_id="SCEN_31_BAL_JEEVAN_CHILD_OVERAGE",
            name="Parent of 21-Year-Old Dependent Ineligible for Bal Jeevan",
            description="44-year-old government employee whose dependent child is 21; child exceeds maximum 20-year entry limit for Bal Jeevan.",
            cohort="STATUTORY_BOUNDARY",
            profile=CitizenProfile(
                age_years=44,
                is_resident_indian=True,
                has_children=True,
                child_age_years=21,
                children_ages=[21],
                occupation_category="GOVERNMENT",
            ),
            goal=CitizenGoal(
                primary_goal=GoalCategory.LIFE_INSURANCE,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=50000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(safety_priority=80.0, return_priority=70.0),
            expected_decision_context="EXPECTED_BEHAVIOR: Dependent child aged 21 exceeds maximum age limit of 20; Bal Jeevan Bima disqualified.",
            experimental_classes=["CORRECTNESS"],
            intended_purpose="Verify Bal Jeevan Bima child upper age limit: child aged 21 exceeds the statutory 20-year cap.",
            statutory_boundary="BAL_JEEVAN_CHILD_MAX_AGE_20",
        ),

        # Scenario 32: Atal Pension Yojana Income Tax Payer Exclusion
        ResearchScenario(
            scenario_id="SCEN_32_APY_TAX_PAYER_EXCLUSION",
            name="Income Tax Payer Excluded from Atal Pension Yojana",
            description="28-year-old income tax payer seeking retirement pension; excluded from APY under post-2022 statutory tax assessee rules.",
            cohort="STATUTORY_BOUNDARY",
            profile=CitizenProfile(
                age_years=28,
                is_resident_indian=True,
                is_income_tax_payer=True,
            ),
            goal=CitizenGoal(
                primary_goal=GoalCategory.RETIREMENT,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=30000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(safety_priority=85.0, return_priority=80.0),
            expected_decision_context="EXPECTED_BEHAVIOR: Income tax payer disqualified from APY; PPF or voluntary small savings evaluated.",
            experimental_classes=["CORRECTNESS"],
            intended_purpose="Verify APY statutory tax-payer exclusion: income tax assessee is disqualified from Atal Pension Yojana.",
            statutory_boundary="APY_TAX_PAYER_EXCLUSION",
        ),

        # Scenario 33: Student / Young Adult Micro-Investor
        ResearchScenario(
            scenario_id="SCEN_33_STUDENT_YOUNG_SAVER",
            name="College Student Low-Capital Flexible Saver",
            description="19-year-old student investing first earnings with low capital and high liquidity need.",
            cohort="YOUNG_ADULT",
            profile=CitizenProfile(age_years=19, is_resident_indian=True, occupation_category="STUDENT"),
            goal=CitizenGoal(
                primary_goal=GoalCategory.WEALTH_GROWTH,
                target_horizon=TimeHorizon.SHORT_TERM,
                required_liquidity=LiquidityRequirement.HIGH,
                approximate_investment_amount=15000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(liquidity_priority=90.0, return_priority=70.0, safety_priority=60.0),
            expected_decision_context="Low entry barrier instruments (PO_SB, PO_RD) compete under high liquidity demand.",
            experimental_classes=["RECOMMENDATION"],
            intended_purpose="Examines low-capital short-term allocation for young adult students with high liquidity demand.",
        ),

        # Scenario 34: Rural Farmer Capital Preservation
        ResearchScenario(
            scenario_id="SCEN_34_RURAL_FARMER_SAVINGS",
            name="Rural Farmer Post-Harvest Capital Preservation",
            description="44-year-old rural farmer seeking safe post-harvest capital preservation over medium horizon.",
            cohort="RURAL_AGRICULTURE",
            profile=CitizenProfile(age_years=44, is_resident_indian=True, is_rural_resident=True, occupation_category="FARMER"),
            goal=CitizenGoal(
                primary_goal=GoalCategory.SAFE_CAPITAL_PRESERVATION,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=80000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(safety_priority=100.0, return_priority=60.0, liquidity_priority=50.0),
            expected_decision_context="Time Deposits (PO_TD_2YR, PO_TD_3YR) and NSC evaluated for rural capital safety.",
            experimental_classes=["RECOMMENDATION"],
            intended_purpose="Evaluates conservative postal savings ranking for rural agricultural workers with safety prioritization.",
        ),

        # Scenario 35: Self-Employed Informal Sector Retirement Accumulation
        ResearchScenario(
            scenario_id="SCEN_35_SELF_EMPLOYED_MICRO_ENTREPRENEUR",
            name="Self-Employed Informal Micro-Entrepreneur",
            description="38-year-old shopkeeper seeking structured long-term retirement accumulation without employer PF.",
            cohort="SELF_EMPLOYED",
            profile=CitizenProfile(age_years=38, is_resident_indian=True, is_income_tax_payer=False, occupation_category="SELF_EMPLOYED"),
            goal=CitizenGoal(
                primary_goal=GoalCategory.RETIREMENT,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=60000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(return_priority=80.0, safety_priority=80.0, tax_benefit_priority=40.0),
            expected_decision_context="PPF and long-term Time Deposits evaluated for voluntary retirement accumulation.",
            experimental_classes=["RECOMMENDATION"],
            intended_purpose="Evaluates long-term voluntary retirement accumulation for unorganized micro-entrepreneurs.",
        ),

        # Scenario 36: Super Senior Citizen Capital Safety & Regular Income
        ResearchScenario(
            scenario_id="SCEN_36_SUPER_SENIOR_CAPITAL_SAFETY",
            name="Super Senior Citizen (Age 78) Capital Safety & Payout",
            description="78-year-old super senior investing life savings for quarterly regular income with complete capital preservation.",
            cohort="SUPER_SENIOR",
            profile=CitizenProfile(age_years=78, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.REGULAR_INCOME,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=1500000.0,
                regular_income_desired=True,
            ),
            preferences=CitizenPreferences(safety_priority=100.0, return_priority=70.0, liquidity_priority=40.0),
            expected_decision_context="SCSS full quota utilization competing with Post Office Monthly Income Scheme (POMIS).",
            experimental_classes=["RECOMMENDATION"],
            intended_purpose="Tests regular income ranking for elderly super seniors optimizing SCSS and POMIS.",
        ),

        # Scenario 37: Pre-Retirement Consolidation (Age 57)
        ResearchScenario(
            scenario_id="SCEN_37_PRE_RETIREMENT_CONSOLIDATION",
            name="Pre-Retirement Asset Consolidation (Age 57)",
            description="57-year-old corporate employee 3 years from retirement consolidating savings into low-risk government instruments.",
            cohort="PRE_RETIREMENT",
            profile=CitizenProfile(age_years=57, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.SAFE_CAPITAL_PRESERVATION,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=300000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(safety_priority=90.0, return_priority=70.0, tax_benefit_priority=60.0),
            expected_decision_context="Medium-term 3-Year and 5-Year Time Deposits compete with NSC for pre-retirement stability.",
            experimental_classes=["RECOMMENDATION"],
            intended_purpose="Examines pre-retirement asset consolidation 3 years prior to superannuation.",
        ),

        # Scenario 38: High-Income 80C Tax Minimizer
        ResearchScenario(
            scenario_id="SCEN_38_HIGH_NET_WORTH_TAX_SAVER",
            name="High-Bracket Professional 80C Optimization",
            description="46-year-old professional investing full ₹1.5L statutory 80C allowance with strong tax optimization priority.",
            cohort="TAX_PLANNING",
            profile=CitizenProfile(age_years=46, is_resident_indian=True, is_rural_resident=False, is_income_tax_payer=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.TAX_SAVING,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=150000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(tax_benefit_priority=100.0, return_priority=85.0, safety_priority=75.0),
            expected_decision_context="PPF, NSC, and 5-Year Time Deposit evaluate directly under maximum tax deduction priority.",
            experimental_classes=["RECOMMENDATION"],
            intended_purpose="Evaluates 80C tax optimization ranking under maximum tax saving weight.",
        ),

        # Scenario 39: Family Emergency Buffer Saver
        ResearchScenario(
            scenario_id="SCEN_39_MODERATE_INCOME_FAMILY_EMERGENCY",
            name="Family Emergency Reserve Builder",
            description="34-year-old sole earner creating family emergency buffer; prioritizes high liquidity and zero capital risk.",
            cohort="EMERGENCY_SAVINGS",
            profile=CitizenProfile(age_years=34, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.EMERGENCY_SAVINGS,
                target_horizon=TimeHorizon.SHORT_TERM,
                required_liquidity=LiquidityRequirement.HIGH,
                approximate_investment_amount=50000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(liquidity_priority=95.0, safety_priority=85.0, return_priority=40.0),
            expected_decision_context="Post Office Savings Bank and 1-Year Time Deposit evaluated for emergency liquidity buffer.",
            experimental_classes=["RECOMMENDATION"],
            intended_purpose="Evaluates liquid reserve trade-offs for mid-income households prioritizing liquidity over yield.",
        ),

        # Scenario 40: Mid-Career Compounding Wealth Builder
        ResearchScenario(
            scenario_id="SCEN_40_MIDDLE_AGED_WEALTH_BUILDER",
            name="Mid-Career Compounding Wealth Builder",
            description="43-year-old private sector professional seeking compounding long-term capital accumulation.",
            cohort="WEALTH_BUILDER",
            profile=CitizenProfile(age_years=43, is_resident_indian=True, is_rural_resident=False, occupation_category="PRIVATE"),
            goal=CitizenGoal(
                primary_goal=GoalCategory.WEALTH_GROWTH,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=200000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(return_priority=85.0, safety_priority=70.0, tax_benefit_priority=50.0),
            expected_decision_context="PPF, NSC, and 5-Year Time Deposit compete for mid-career wealth accumulation.",
            experimental_classes=["RECOMMENDATION"],
            intended_purpose="Evaluates mid-career compounding growth alternatives between fixed deposits and small savings.",
        ),

        # Scenario 41: Conflict Test: Tax Saving vs Short Term Horizon
        ResearchScenario(
            scenario_id="SCEN_41_CONFLICT_TAX_SAVING_SHORT_HORIZON",
            name="Conflicting Goal: 80C Tax Saving with Short Horizon",
            description="31-year-old saver seeking Section 80C tax deduction but demanding short-term liquidity/horizon (1-2 years).",
            cohort="CONFLICT_STRESS",
            profile=CitizenProfile(age_years=31, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.TAX_SAVING,
                target_horizon=TimeHorizon.SHORT_TERM,
                required_liquidity=LiquidityRequirement.HIGH,
                approximate_investment_amount=100000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(tax_benefit_priority=100.0, liquidity_priority=90.0, return_priority=50.0),
            expected_decision_context="Stress test: 80C instruments have minimum 5-year lock-in; tests algorithm compromise behavior.",
            experimental_classes=["STRESS"],
            intended_purpose="Stress tests irreconcilable conflict between Section 80C lock-ins (min 5 years) and short-term liquidity requirement.",
        ),

        # Scenario 42: Conflict Test: Regular Income vs Compounding Growth
        ResearchScenario(
            scenario_id="SCEN_42_CONFLICT_REGULAR_INCOME_GROWTH",
            name="Conflicting Goal: Regular Income with High Long-Term Growth",
            description="48-year-old saver simultaneously demanding maximum compounding return and regular periodic income.",
            cohort="CONFLICT_STRESS",
            profile=CitizenProfile(age_years=48, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.REGULAR_INCOME,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=500000.0,
                regular_income_desired=True,
            ),
            preferences=CitizenPreferences(return_priority=100.0, safety_priority=90.0, liquidity_priority=30.0),
            expected_decision_context="Tests trade-off between cumulative compounding (PPF/NSC) and non-compounding monthly/quarterly payouts (POMIS).",
            experimental_classes=["STRESS"],
            intended_purpose="Stress tests MCDM resolution between compounding growth instruments and quarterly/monthly payout schemes.",
        ),

        # Scenario 43: Conflict Test: Maximum Return vs Maximum Safety
        ResearchScenario(
            scenario_id="SCEN_43_CONFLICT_HIGH_RETURN_MAX_SAFETY",
            name="Extreme Equal Priorities: 100% Return and 100% Safety",
            description="39-year-old investor assigning identical 100.0 maximum priority to both yield and capital safety.",
            cohort="CONFLICT_STRESS",
            profile=CitizenProfile(age_years=39, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.WEALTH_GROWTH,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=100000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(return_priority=100.0, safety_priority=100.0, liquidity_priority=50.0),
            expected_decision_context="Evaluates whether AHP pairwise weights and TOPSIS compromise handle tied opposing primary criteria gracefully.",
            experimental_classes=["STRESS"],
            intended_purpose="Stress tests rank ordering when opposing primary criteria (maximum yield vs absolute safety) receive identical 100% priority.",
        ),

        # Scenario 44: Conflict Test: Long Horizon vs Maximum Liquidity
        ResearchScenario(
            scenario_id="SCEN_44_CONFLICT_LONG_HORIZON_MAX_LIQUIDITY",
            name="Conflicting Goal: Long-Term Horizon with Immediate Liquidity",
            description="27-year-old saver declaring long-term wealth horizon but demanding high immediate liquidity.",
            cohort="CONFLICT_STRESS",
            profile=CitizenProfile(age_years=27, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.WEALTH_GROWTH,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.HIGH,
                approximate_investment_amount=75000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(liquidity_priority=100.0, return_priority=80.0, safety_priority=60.0),
            expected_decision_context="Tests Euclidean closeness penalty in TOPSIS when long target horizon clashes with maximum liquidity demand.",
            experimental_classes=["STRESS"],
            intended_purpose="Stress tests Euclidean closeness penalty in TOPSIS when a long-term goal coincides with maximum immediate liquidity demand.",
        ),

        # Scenario 45: Minimal Input Journey (Age + Goal Only)
        ResearchScenario(
            scenario_id="SCEN_45_MINIMAL_AGE_AND_GOAL_ONLY",
            name="Minimal Input Journey: Age and Primary Goal Only",
            description="32-year-old citizen providing solely age and wealth growth goal; tests simplified recommendation path without NEED_MORE_INFO dead-end.",
            cohort="MINIMAL_INPUT",
            profile=CitizenProfile(age_years=32),
            goal=CitizenGoal(primary_goal=GoalCategory.WEALTH_GROWTH),
            preferences=None,
            ahp_judgments=None,
            expected_decision_context="EXPECTED_BEHAVIOR: System produces valid top recommendations under default inferred parameters without error.",
            experimental_classes=["STRESS", "RECOMMENDATION"],
            intended_purpose="Verifies that minimal input journey (Age + Goal only) produces valid recommendations without NEED_MORE_INFO dead-end.",
        ),

        # Scenario 46: Minimal Input Journey with Amount (No Preferences)
        ResearchScenario(
            scenario_id="SCEN_46_MINIMAL_AGE_GOAL_AMOUNT_ONLY",
            name="Minimal Input with Investment Amount",
            description="45-year-old tax-saving investor providing age, goal, and ₹50k amount, but omitting all preference priority sliders.",
            cohort="MINIMAL_INPUT",
            profile=CitizenProfile(age_years=45),
            goal=CitizenGoal(
                primary_goal=GoalCategory.TAX_SAVING,
                approximate_investment_amount=50000.0,
            ),
            preferences=None,
            ahp_judgments=None,
            expected_decision_context="Evaluates default equal weighting on minimal financial journey without explicit preference sliders.",
            experimental_classes=["STRESS", "RECOMMENDATION"],
            intended_purpose="Evaluates default baseline weighting when financial amount is supplied but all preference sliders are omitted.",
        ),

        # Scenario 47: Unknown Residency Semantic Gate
        ResearchScenario(
            scenario_id="SCEN_47_UNKNOWN_RESIDENCY_ASSUMPTION",
            name="Citizen with Unknown Residency Status (Assumption Path)",
            description="29-year-old citizen with is_resident_indian=None; tests assumption-based recommendation path per Phase 10J.1 semantic rules.",
            cohort="INFORMATION_COMPLETENESS",
            profile=CitizenProfile(age_years=29, is_resident_indian=None),
            goal=CitizenGoal(
                primary_goal=GoalCategory.WEALTH_GROWTH,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=100000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(return_priority=80.0, safety_priority=80.0),
            expected_decision_context="EXPECTED_BEHAVIOR: Proceed on assumption-based resident path while documenting that final statutory eligibility requires verification.",
            experimental_classes=["CORRECTNESS", "STRESS"],
            intended_purpose="Verifies semantic correctness of assumption-based recommendation path when residency is UNKNOWN (None).",
            statutory_boundary="RESIDENCY_ASSUMPTION_GATE",
        ),

        # Scenario 48: Rural Parent Seeking Children Insurance (Gram Bal Jeevan Bima)
        ResearchScenario(
            scenario_id="SCEN_48_RURAL_PARENT_CHILD_INSURANCE",
            name="Rural Parent Seeking Children Insurance (Gram Bal Jeevan)",
            description="36-year-old rural resident with a 7-year-old dependent child seeking rural children life insurance under RPLI.",
            cohort="RURAL_FAMILY",
            profile=CitizenProfile(
                age_years=36,
                is_rural_resident=True,
                is_resident_indian=True,
                has_children=True,
                child_age_years=7,
                children_ages=[7],
            ),
            goal=CitizenGoal(
                primary_goal=GoalCategory.LIFE_INSURANCE,
                target_horizon=TimeHorizon.LONG_TERM,
                required_liquidity=LiquidityRequirement.LOW,
                approximate_investment_amount=50000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(safety_priority=90.0, return_priority=60.0),
            expected_decision_context="EXPECTED_BEHAVIOR: Rural parent with qualifying dependent child qualifies for RPLI Bal Jeevan Bima (Gram Bal Jeevan Bima).",
            experimental_classes=["CORRECTNESS", "RECOMMENDATION"],
            intended_purpose="Verifies rural children life insurance (Gram Bal Jeevan Bima) eligibility for rural parent with dependent child.",
            statutory_boundary="RPLI_BAL_JEEVAN_RURAL_CHILD",
        ),

        # Scenario 49: Degenerate Zero-Weight Preference Stress Test
        ResearchScenario(
            scenario_id="SCEN_49_ZERO_PREFERENCE_WEIGHTS",
            name="Degenerate All-Zero Preference Weight Inputs",
            description="33-year-old citizen providing 0.0 priority across all preference criteria; stress tests weight normalizer fallback.",
            cohort="DEGENERATE_INPUT_STRESS",
            profile=CitizenProfile(age_years=33, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.WEALTH_GROWTH,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=60000.0,
                regular_income_desired=False,
            ),
            preferences=CitizenPreferences(
                return_priority=0.0,
                safety_priority=0.0,
                liquidity_priority=0.0,
                tax_benefit_priority=0.0,
                flexibility_priority=0.0,
                ease_of_operation_priority=0.0,
            ),
            expected_decision_context="Weight normalizer must detect sum(w) == 0.0 and safely fall back to uniform distribution without dividing by zero.",
            experimental_classes=["STRESS"],
            intended_purpose="Stress tests weight normalizer to guarantee graceful fallback to uniform weighting when all user priorities are zero.",
        ),

        # Scenario 50: Large Capital Scale Exceeding Individual Deposit Limits
        ResearchScenario(
            scenario_id="SCEN_50_EXTREME_CAPITAL_SCALE",
            name="Senior Citizen with ₹50 Lakh Capital (Deposit Cap Test)",
            description="64-year-old senior investing ₹50 Lakhs; exceeds ₹30 Lakh individual SCSS limit, testing multi-product cap handling.",
            cohort="CAPITAL_SCALE_STRESS",
            profile=CitizenProfile(age_years=64, is_resident_indian=True),
            goal=CitizenGoal(
                primary_goal=GoalCategory.REGULAR_INCOME,
                target_horizon=TimeHorizon.MEDIUM_TERM,
                required_liquidity=LiquidityRequirement.MEDIUM,
                approximate_investment_amount=5000000.0,
                regular_income_desired=True,
            ),
            preferences=CitizenPreferences(return_priority=90.0, safety_priority=90.0, liquidity_priority=50.0),
            expected_decision_context="Tests candidate suitability and ranking when capital scale (₹50 Lakhs) exceeds individual scheme deposit limits.",
            experimental_classes=["STRESS", "RECOMMENDATION"],
            intended_purpose="Evaluates candidate suitability and ranking when capital scale (₹50 Lakhs) exceeds individual scheme deposit limits (SCSS ₹30L cap).",
            statutory_boundary="STATUTORY_MAX_DEPOSIT_LIMITS",
        ),
    ]


SCENARIO_CATALOG: List[ResearchScenario] = get_benchmark_scenario_catalog()


def generate_benchmark_coverage_matrix(catalog: Optional[List[ResearchScenario]] = None) -> Dict[str, Any]:
    """
    Constructs a machine-readable multi-dimensional coverage matrix across the benchmark catalog.
    Tracks life stage, primary goal, occupation, rural status, residency, child conditions,
    amount brackets, liquidity requirements, preference profiles, experimental classes,
    and statutory policy boundaries.
    """
    scenarios = catalog or get_benchmark_scenario_catalog()

    rows: List[Dict[str, Any]] = []
    class_dist: Dict[str, int] = {"CORRECTNESS": 0, "RECOMMENDATION": 0, "STRESS": 0}
    life_stage_dist: Dict[str, int] = {}
    goal_dist: Dict[str, int] = {}
    occupation_dist: Dict[str, int] = {}
    rural_dist: Dict[str, int] = {"RURAL": 0, "URBAN": 0, "UNKNOWN": 0}
    residency_dist: Dict[str, int] = {"RESIDENT": 0, "NRI": 0, "UNKNOWN": 0}
    boundary_scenarios: List[str] = []

    for sc in scenarios:
        # 1. Experimental Classes
        for ec in sc.experimental_classes:
            class_dist[ec] = class_dist.get(ec, 0) + 1

        # 2. Life Stage Mapping
        age = sc.profile.age_years
        if age is None:
            stage = "UNSPECIFIED"
        elif age < 18:
            stage = "MINOR"
        elif 18 <= age <= 25:
            stage = "YOUNG_ADULT"
        elif 26 <= age <= 35:
            stage = "EARLY_CAREER"
        elif 36 <= age <= 50:
            stage = "MIDDLE_AGED"
        elif 51 <= age <= 59:
            stage = "PRE_RETIREMENT"
        elif 60 <= age <= 74:
            stage = "SENIOR_CITIZEN"
        else:
            stage = "SUPER_SENIOR"
        life_stage_dist[stage] = life_stage_dist.get(stage, 0) + 1

        # 3. Goal
        goal_val = sc.goal.primary_goal.value if hasattr(sc.goal.primary_goal, "value") else str(sc.goal.primary_goal)
        goal_dist[goal_val] = goal_dist.get(goal_val, 0) + 1

        # 4. Occupation
        occ = sc.profile.occupation_category or "UNSPECIFIED"
        occupation_dist[occ] = occupation_dist.get(occ, 0) + 1

        # 5. Rural Status
        if sc.profile.is_rural_resident is True:
            r_stat = "RURAL"
        elif sc.profile.is_rural_resident is False:
            r_stat = "URBAN"
        else:
            r_stat = "UNKNOWN"
        rural_dist[r_stat] += 1

        # 6. Residency
        if sc.profile.is_resident_indian is True:
            res_stat = "RESIDENT"
        elif sc.profile.is_resident_indian is False:
            res_stat = "NRI"
        else:
            res_stat = "UNKNOWN"
        residency_dist[res_stat] += 1

        # 7. Child / Dependent Condition
        if sc.profile.girl_child_age_years is not None:
            if sc.profile.girl_child_age_years <= 10:
                child_cond = f"QUALIFYING_GIRL_CHILD (Age {sc.profile.girl_child_age_years})"
            else:
                child_cond = f"OVERAGE_GIRL_CHILD (Age {sc.profile.girl_child_age_years})"
        elif sc.profile.has_children is True and sc.profile.child_age_years is not None:
            if 5 <= sc.profile.child_age_years <= 18:
                child_cond = f"QUALIFYING_DEPENDENT_CHILD (Age {sc.profile.child_age_years})"
            elif sc.profile.child_age_years > 18:
                child_cond = f"OVERAGE_DEPENDENT_CHILD (Age {sc.profile.child_age_years})"
            else:
                child_cond = f"YOUNG_DEPENDENT_CHILD (Age {sc.profile.child_age_years})"
        elif sc.profile.has_children is False:
            child_cond = "EXPLICITLY_CHILDLESS"
        else:
            child_cond = "NONE"

        # 8. Amount Bracket
        amt = sc.goal.approximate_investment_amount
        if amt is None:
            amt_bracket = "UNSPECIFIED"
        elif amt < 50000:
            amt_bracket = "< 50K"
        elif 50000 <= amt <= 150000:
            amt_bracket = "50K - 1.5L"
        elif 150000 < amt <= 500000:
            amt_bracket = "1.5L - 5L"
        elif 500000 < amt <= 1500000:
            amt_bracket = "5L - 15L"
        else:
            amt_bracket = "> 15L"

        # 9. Liquidity
        liq = sc.goal.required_liquidity.value if (sc.goal.required_liquidity and hasattr(sc.goal.required_liquidity, "value")) else str(sc.goal.required_liquidity or "UNSPECIFIED")

        # 10. Preference Profile
        if sc.preferences is None:
            pref_type = "UNSPECIFIED (DEFAULT_EQUAL)"
        else:
            weights = {
                "return": sc.preferences.return_priority or 0.0,
                "safety": sc.preferences.safety_priority or 0.0,
                "liquidity": sc.preferences.liquidity_priority or 0.0,
                "tax": sc.preferences.tax_benefit_priority or 0.0,
                "flexibility": sc.preferences.flexibility_priority or 0.0,
            }
            max_val = max(weights.values()) if weights else 0.0
            if max_val == 0.0:
                pref_type = "DEGENERATE_ALL_ZERO"
            elif len(set(weights.values())) == 1:
                pref_type = "UNIFORM_BALANCED"
            else:
                top_crit = max(weights.items(), key=lambda x: x[1])[0]
                pref_type = f"{top_crit.upper()}_DOMINANT"

        if sc.statutory_boundary:
            boundary_scenarios.append(sc.scenario_id)

        rows.append({
            "scenario_id": sc.scenario_id,
            "name": sc.name,
            "experimental_classes": sc.experimental_classes,
            "life_stage": stage,
            "age_years": sc.profile.age_years,
            "primary_goal": goal_val,
            "occupation": occ,
            "rural_status": r_stat,
            "residency": res_stat,
            "child_condition": child_cond,
            "amount_bracket": amt_bracket,
            "approximate_amount": amt,
            "liquidity_requirement": liq,
            "preference_profile": pref_type,
            "statutory_boundary": sc.statutory_boundary or "NONE",
            "intended_purpose": sc.intended_purpose,
        })

    return {
        "metadata": {
            "total_scenarios": len(scenarios),
            "canonical_scenarios_count": 18,
            "expansion_scenarios_count": len(scenarios) - 18,
            "coverage_matrix_version": "Phase 11B Systematic Benchmark",
        },
        "summary_distributions": {
            "experimental_classes": class_dist,
            "life_stages": life_stage_dist,
            "goals": goal_dist,
            "occupations": occupation_dist,
            "rural_status": rural_dist,
            "residency": residency_dist,
            "statutory_boundary_scenarios_count": len(boundary_scenarios),
            "statutory_boundary_scenarios": boundary_scenarios,
        },
        "scenario_matrix": rows,
    }


def export_benchmark_coverage_matrix(
    catalog: Optional[List[ResearchScenario]] = None,
    output_dir: Optional[Path] = None,
) -> Tuple[Path, Path]:
    """
    Exports the machine-readable benchmark coverage matrix to both JSON and CSV formats.
    Guarantees zero mutation of existing final research results.
    """
    matrix_data = generate_benchmark_coverage_matrix(catalog)
    target_dir = output_dir or Path("research_results")
    target_dir.mkdir(parents=True, exist_ok=True)

    json_path = target_dir / "benchmark_coverage_matrix.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(matrix_data, f, indent=2)

    csv_path = target_dir / "benchmark_coverage_matrix.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "scenario_id",
            "name",
            "experimental_classes",
            "life_stage",
            "age_years",
            "primary_goal",
            "occupation",
            "rural_status",
            "residency",
            "child_condition",
            "amount_bracket",
            "approximate_amount",
            "liquidity_requirement",
            "preference_profile",
            "statutory_boundary",
            "intended_purpose",
        ])
        for row in matrix_data["scenario_matrix"]:
            writer.writerow([
                row["scenario_id"],
                row["name"],
                "; ".join(row["experimental_classes"]),
                row["life_stage"],
                row["age_years"],
                row["primary_goal"],
                row["occupation"],
                row["rural_status"],
                row["residency"],
                row["child_condition"],
                row["amount_bracket"],
                row["approximate_amount"],
                row["liquidity_requirement"],
                row["preference_profile"],
                row["statutory_boundary"],
                row["intended_purpose"],
            ])

    return json_path, csv_path