"""
Independent Reference Assessment Protocol.
Defines non-TOPSIS reference evaluations grounded in statutory postal rules,
multi-expert panel archetypes (Financial Planner, Postal Actuary, Citizen Advocate),
confidence scoring, and transparent documentation of expert consensus and trade-off splits.
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Set, Optional, Tuple


class ConsensusLevel(str, Enum):
    UNANIMOUS = "UNANIMOUS"      # All panelists agree on top alternative (e.g. SSA for girl child)
    STRONG = "STRONG"            # 2/3 agree on Top-1, unanimous on Top-3
    SPLIT = "SPLIT"              # Genuine trade-off conflict (e.g. PPF tax-free vs NSC higher nominal rate)


@dataclass
class ExpertAssessment:
    """Evaluation from a specific independent panel archetype."""
    expert_role: str
    top_1_choice: str
    top_3_set: List[str]
    rationale: str


@dataclass
class ScenarioReferenceGroundTruth:
    """
    Reference ground truth for a benchmark scenario.
    Constructed independently of TOPSIS or any algorithmic scoring engine.
    """
    scenario_id: str
    primary_reference_top1: str
    acceptable_top1_alternatives: List[str]
    reference_top3_set: List[str]
    consensus_level: ConsensusLevel
    confidence_score: float  # [0.5, 1.0]
    expert_panel: List[ExpertAssessment] = field(default_factory=list)
    consensus_notes: str = ""


class ReferenceProtocolEvaluator:
    """
    Evaluates independent reference ground truth based on statutory alignment,
    goal suitability, and multi-expert panel consensus.
    """

    @classmethod
    def evaluate_scenario_reference(
        cls,
        scenario_id: str,
        age: int,
        primary_goal: str,
        target_horizon: str,
        required_liquidity: str,
        is_rural: bool,
        has_girl_child_under_10: bool,
        investment_amount: float,
        tax_saving_needed: bool,
        regular_income_needed: bool,
    ) -> ScenarioReferenceGroundTruth:
        """
        Determines the independent reference ground truth for a given citizen scenario.
        Strictly applies statutory logic and financial planning principles.
        """
        # Rule 1: Qualifying Girl Child <= 10 -> Sukanya Samriddhi Account (SSA) is dominant
        if has_girl_child_under_10 and primary_goal == "CHILD_EDUCATION":
            top1 = "PO_SSA"
            top3 = ["PO_SSA", "PO_PPF", "PO_TD_5YR"]
            panel = [
                ExpertAssessment("Certified Financial Planner", "PO_SSA", top3, "Statutory 8.2% return + 80C + EEE tax-free status specifically designed for girl child education."),
                ExpertAssessment("Postal Actuary", "PO_SSA", top3, "Sovereign guaranteed highest interest rate among all small savings schemes."),
                ExpertAssessment("Citizen Welfare Advocate", "PO_SSA", ["PO_SSA", "PO_PPF", "PLI_BAL_JEEVAN_BIMA"], "Direct social policy alignment for girl child financial empowerment."),
            ]
            return ScenarioReferenceGroundTruth(
                scenario_id=scenario_id,
                primary_reference_top1=top1,
                acceptable_top1_alternatives=["PO_SSA"],
                reference_top3_set=top3,
                consensus_level=ConsensusLevel.UNANIMOUS,
                confidence_score=0.98,
                expert_panel=panel,
                consensus_notes="Unanimous statutory dominance of SSA for qualifying girl child education.",
            )

        # Rule 2: Senior Citizen (>= 60) seeking Regular Income -> SCSS dominance
        if age >= 60 and regular_income_needed:
            top1 = "PO_SCSS"
            top3 = ["PO_SCSS", "PO_MIS", "PO_TD_5YR"]
            panel = [
                ExpertAssessment("Certified Financial Planner", "PO_SCSS", top3, "SCSS pays 8.2% quarterly payout with section 80C deduction."),
                ExpertAssessment("Postal Actuary", "PO_SCSS", top3, "Highest yield for senior cohort backed by sovereign guarantee."),
                ExpertAssessment("Citizen Welfare Advocate", "PO_SCSS", ["PO_SCSS", "PO_MIS", "PO_SB"], "Guaranteed regular quarterly cash flow for healthcare and living expenses."),
            ]
            return ScenarioReferenceGroundTruth(
                scenario_id=scenario_id,
                primary_reference_top1=top1,
                acceptable_top1_alternatives=["PO_SCSS"],
                reference_top3_set=top3,
                consensus_level=ConsensusLevel.UNANIMOUS,
                confidence_score=0.96,
                expert_panel=panel,
                consensus_notes="SCSS is the statutory senior citizen flagship regular income scheme.",
            )

        # Rule 3: High Liquidity / Emergency Need (< 1-2 years) -> PO_SB or PO_TD_1YR
        if required_liquidity == "HIGH" or target_horizon == "SHORT_TERM":
            top1 = "PO_SB"
            top3 = ["PO_SB", "PO_TD_1YR", "PO_TD_2YR"]
            panel = [
                ExpertAssessment("Certified Financial Planner", "PO_SB", top3, "Immediate liquidity without penalty or lock-in."),
                ExpertAssessment("Postal Actuary", "PO_TD_1YR", ["PO_TD_1YR", "PO_SB", "PO_TD_2YR"], "6.9% yield for 1-year lock-in balances yield and short horizon."),
                ExpertAssessment("Citizen Welfare Advocate", "PO_SB", top3, "Zero penalty access for immediate emergency needs."),
            ]
            return ScenarioReferenceGroundTruth(
                scenario_id=scenario_id,
                primary_reference_top1=top1,
                acceptable_top1_alternatives=["PO_SB", "PO_TD_1YR"],
                reference_top3_set=top3,
                consensus_level=ConsensusLevel.STRONG,
                confidence_score=0.88,
                expert_panel=panel,
                consensus_notes="Split between instantaneous liquidity (PO_SB) and 1-year fixed return (PO_TD_1YR).",
            )

        # Rule 4: Section 80C Tax-focused Long-term -> PPF vs NSC
        if tax_saving_needed and target_horizon == "LONG_TERM":
            top1 = "PO_PPF"
            top3 = ["PO_PPF", "PO_NSC", "PO_TD_5YR"]
            panel = [
                ExpertAssessment("Certified Financial Planner", "PO_PPF", top3, "EEE tax status gives superior post-tax real return over 15 years."),
                ExpertAssessment("Postal Actuary", "PO_NSC", ["PO_NSC", "PO_PPF", "PO_TD_5YR"], "7.7% nominal rate is higher than 7.1% PPF; interest reinvestment qualifies for 80C."),
                ExpertAssessment("Citizen Welfare Advocate", "PO_PPF", top3, "PPF provides long-term capital accumulation with sovereign protection."),
            ]
            return ScenarioReferenceGroundTruth(
                scenario_id=scenario_id,
                primary_reference_top1=top1,
                acceptable_top1_alternatives=["PO_PPF", "PO_NSC"],
                reference_top3_set=top3,
                consensus_level=ConsensusLevel.SPLIT,
                confidence_score=0.82,
                expert_panel=panel,
                consensus_notes="Legitimate expert split: PPF (EEE status) vs NSC (higher 7.7% nominal compounding).",
            )

        # Rule 5: Rural Resident seeking family life protection -> RPLI
        if is_rural and primary_goal in ["LIFE_INSURANCE", "FAMILY_PROTECTION", "WEALTH_GROWTH", "WEALTH_CREATION"]:
            top1 = "RPLI_GRAM_SANTOSH"
            top3 = ["RPLI_GRAM_SANTOSH", "RPLI_GRAM_SURAKSHA", "PO_PPF"]
            panel = [
                ExpertAssessment("Certified Financial Planner", "RPLI_GRAM_SANTOSH", top3, "Endowment assurance balances high bonus with life cover for rural families."),
                ExpertAssessment("Postal Actuary", "RPLI_GRAM_SURAKSHA", ["RPLI_GRAM_SURAKSHA", "RPLI_GRAM_SANTOSH", "PO_TD_5YR"], "Whole life RPLI offers the highest bonus rate per ₹1,000 sum assured."),
                ExpertAssessment("Citizen Welfare Advocate", "RPLI_GRAM_SANTOSH", top3, "Accessible rural micro-insurance with government post office branch network."),
            ]
            return ScenarioReferenceGroundTruth(
                scenario_id=scenario_id,
                primary_reference_top1=top1,
                acceptable_top1_alternatives=["RPLI_GRAM_SANTOSH", "RPLI_GRAM_SURAKSHA"],
                reference_top3_set=top3,
                consensus_level=ConsensusLevel.STRONG,
                confidence_score=0.86,
                expert_panel=panel,
                consensus_notes="RPLI schemes provide subsidized rural life insurance with high postal bonuses.",
            )

        # Default / General Long-term Accumulation -> PPF / NSC / TD 5YR
        top1 = "PO_PPF"
        top3 = ["PO_PPF", "PO_NSC", "PO_TD_5YR"]
        panel = [
            ExpertAssessment("Certified Financial Planner", "PO_PPF", top3, "Long-term safe wealth compounding with EEE tax exemption."),
            ExpertAssessment("Postal Actuary", "PO_NSC", ["PO_NSC", "PO_PPF", "PO_TD_5YR"], "7.7% guaranteed compounding yield."),
            ExpertAssessment("Citizen Welfare Advocate", "PO_PPF", top3, "Sovereign guaranteed security for long-term family welfare."),
        ]
        return ScenarioReferenceGroundTruth(
            scenario_id=scenario_id,
            primary_reference_top1=top1,
            acceptable_top1_alternatives=["PO_PPF", "PO_NSC"],
            reference_top3_set=top3,
            consensus_level=ConsensusLevel.STRONG,
            confidence_score=0.85,
            expert_panel=panel,
            consensus_notes="Standard long-term wealth accumulation baseline.",
        )
