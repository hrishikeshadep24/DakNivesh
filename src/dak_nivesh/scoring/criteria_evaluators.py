"""
Dak Nivesh Decision Criteria Evaluators & Static Analytical Scoring Registry.
Provides deterministic, explainable criterion-level scores in [0.0, 100.0]
across the 8 statutory and financial decision dimensions:
- RETURN, LIQUIDITY, TAX_BENEFIT, PAYOUT, DURATION, FLEXIBILITY, SAFETY, GOAL_ALIGNMENT.

Distinguishes:
A. Statutory/policy facts (queried from TemporalPolicyEngine)
B. Scheme design factors (from SchemeSuitabilityFactors)
C. Derived analytical scores (configured in static registry with explicit rationale)
"""
from enum import Enum
from typing import Optional, Dict, Tuple, List, Any
from pydantic import BaseModel, Field

from src.dak_nivesh.citizen_domain.goals import CitizenGoal, GoalCategory, TimeHorizon
from src.dak_nivesh.citizen_domain.preferences import PreferenceCriterion
from src.dak_nivesh.citizen_domain.scheme_factors import (
    SchemeSuitabilityFactors,
    PayoutNature,
    SchemeLiquidityLevel,
)
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.knowledge.policy_state import PolicyQueryState


class StaticCriterionMapping(BaseModel):
    """
    Explicit static analytical score entry for a scheme and criterion.
    Guarantees no arbitrary numbers buried inside code functions.
    """
    scheme_id: str
    criterion: PreferenceCriterion
    score: float = Field(..., ge=0.0, le=100.0)
    rationale: str
    source_reference: Optional[str] = None
    config_version: str = "v1.0.0"


class EvaluatedCriterionScore(BaseModel):
    """Result of scoring a single criterion for a scheme."""
    criterion: PreferenceCriterion
    raw_metric_display: str
    normalized_score: float = Field(..., ge=0.0, le=100.0)
    rationale: str
    provenance_ref: Optional[str] = None
    is_computable: bool = True
    masking_reason: Optional[str] = None


# =====================================================================
# STATIC ANALYTICAL SCORING REGISTRY
# Explicitly documents safety, flexibility, liquidity, and tax mappings.
# =====================================================================

# 1. SAFETY: All Post Office schemes enjoy the Sovereign Guarantee of India
SOVEREIGN_SAFETY_RATIONALE = "Backed by the Sovereign Guarantee of the Union of India (Consolidated Fund of India)."

# 2. Complete Static Analytical Registry for all 27 schemes
STATIC_CRITERIA_REGISTRY: Dict[Tuple[str, PreferenceCriterion], StaticCriterionMapping] = {}

def _register_static(scheme_id: str, crit: PreferenceCriterion, score: float, rationale: str, src: str):
    STATIC_CRITERIA_REGISTRY[(scheme_id, crit)] = StaticCriterionMapping(
        scheme_id=scheme_id,
        criterion=crit,
        score=score,
        rationale=rationale,
        source_reference=src
    )

# The authoritative canonical 27-scheme universe defined in the Master Blueprint
# Small Savings (12), PLI (6), RPLI (6), Social Security (3)
CANONICAL_27_SCHEME_IDS = [
    # Small Savings (12)
    "PO_SB", "PO_TD_1YR", "PO_TD_2YR", "PO_TD_3YR", "PO_TD_5YR",
    "PO_RD", "PO_MIS", "PO_SCSS", "PO_PPF", "PO_SSA", "PO_NSC", "PO_KVP",
    # Postal Life Insurance (6)
    "PLI_SURAKSHA", "PLI_SUVIDHA", "PLI_SANTOSH", "PLI_SUMANGAL", "PLI_YUGAL_SURAKSHA", "PLI_BAL_JEEVAN_BIMA",
    # Rural Postal Life Insurance (6)
    "RPLI_GRAM_SURAKSHA", "RPLI_GRAM_SUVIDHA", "RPLI_GRAM_SANTOSH", "RPLI_GRAM_SUMANGAL", "RPLI_GRAM_PRIYA", "RPLI_BAL_JEEVAN_BIMA",
    # Central Social Security (3)
    "SOC_SEC_APY", "SOC_SEC_PMJJBY", "SOC_SEC_PMSBY"
]

# Alias for backwards compatibility
ALL_27_SCHEME_IDS = CANONICAL_27_SCHEME_IDS


# Register SAFETY for all schemes
for sid in ALL_27_SCHEME_IDS:
    _register_static(sid, PreferenceCriterion.SAFETY, 100.0, SOVEREIGN_SAFETY_RATIONALE, "Government Savings Promotion Act 1873 / DoP")

# Register LIQUIDITY static scores
_register_static("PO_SB", PreferenceCriterion.LIQUIDITY, 100.0, "On-demand instant ATM/counter withdrawal without penalty.", "POSB Scheme Rules 2019")
_register_static("PO_TD_1YR", PreferenceCriterion.LIQUIDITY, 75.0, "Premature closure permitted after 6 months with POSB interest rate.", "POTD Scheme Rules 2019")
_register_static("PO_TD_2YR", PreferenceCriterion.LIQUIDITY, 70.0, "Premature closure permitted after 6 months with POSB interest rate.", "POTD Scheme Rules 2019")
_register_static("PO_TD_3YR", PreferenceCriterion.LIQUIDITY, 70.0, "Premature closure permitted after 6 months with POSB interest rate.", "POTD Scheme Rules 2019")
_register_static("PO_TD_5YR", PreferenceCriterion.LIQUIDITY, 50.0, "Premature closure allowed after 6 months, but lock-in applies if 80C claimed.", "POTD Scheme Rules 2019")
_register_static("PO_RD", PreferenceCriterion.LIQUIDITY, 65.0, "Loan facility up to 50% after 1 year; premature closure after 3 years.", "PORD Scheme Rules 2019")
_register_static("PO_MIS", PreferenceCriterion.LIQUIDITY, 60.0, "Premature exit after 1 year with 2% deduction; after 3 years with 1% deduction.", "POMIS Scheme Rules 2019")
_register_static("PO_SCSS", PreferenceCriterion.LIQUIDITY, 45.0, "Premature exit allowed with 1.5% deduction after 1 yr; 1% after 2 yrs.", "SCSS Scheme Rules 2019")
_register_static("PO_KVP", PreferenceCriterion.LIQUIDITY, 40.0, "Statutory lock-in 2.5 years; encashable thereafter.", "KVP Scheme Rules 2019")
_register_static("PO_PPF", PreferenceCriterion.LIQUIDITY, 25.0, "15-year statutory lock-in; partial withdrawal only from 7th financial year.", "PPF Scheme Rules 2019")
_register_static("PO_SSA", PreferenceCriterion.LIQUIDITY, 20.0, "21-year statutory lock-in; partial withdrawal up to 50% only after age 18 / 10th standard.", "SSA Scheme Rules 2019")
_register_static("PO_NSC", PreferenceCriterion.LIQUIDITY, 20.0, "5-year strict lock-in; no premature closure except death or court order.", "NSC Scheme Rules 2019")
for pli_id in ["PLI_SURAKSHA", "PLI_SUVIDHA", "PLI_SANTOSH", "PLI_SUMANGAL", "PLI_YUGAL_SURAKSHA", "PLI_BAL_JEEVAN_BIMA"]:
    _register_static(pli_id, PreferenceCriterion.LIQUIDITY, 35.0, "Surrender permitted after 3 years with proportionate loss of accrued bonus.", "Post Office Life Insurance Rules 2011")
for rpli_id in ["RPLI_GRAM_SURAKSHA", "RPLI_GRAM_SUVIDHA", "RPLI_GRAM_SANTOSH", "RPLI_GRAM_SUMANGAL", "RPLI_GRAM_PRIYA", "RPLI_BAL_JEEVAN_BIMA"]:
    _register_static(rpli_id, PreferenceCriterion.LIQUIDITY, 35.0, "Surrender permitted after 3 years with proportionate loss of accrued bonus.", "Rural Post Office Life Insurance Rules 2011")
_register_static("SOC_SEC_APY", PreferenceCriterion.LIQUIDITY, 20.0, "Statutory pension lock-in until age 60; voluntary exit before 60 returns only contributions + net interest.", "PFRDA APY Guidelines")
_register_static("SOC_SEC_PMJJBY", PreferenceCriterion.LIQUIDITY, 15.0, "Annual renewable term insurance; premium is completely non-refundable.", "DFS PMJJBY Scheme Rules")
_register_static("SOC_SEC_PMSBY", PreferenceCriterion.LIQUIDITY, 15.0, "Annual renewable accidental insurance; premium is completely non-refundable.", "DFS PMSBY Scheme Rules")

# Register TAX_BENEFIT static scores
_register_static("PO_PPF", PreferenceCriterion.TAX_BENEFIT, 100.0, "Exempt-Exempt-Exempt (EEE): Section 80C deduction, tax-free interest, tax-free maturity.", "Income Tax Act Sec 10(11), 80C")
_register_static("PO_SSA", PreferenceCriterion.TAX_BENEFIT, 100.0, "Exempt-Exempt-Exempt (EEE): Section 80C deduction, tax-free interest, tax-free maturity.", "Income Tax Act Sec 10(11A), 80C")
_register_static("PO_SCSS", PreferenceCriterion.TAX_BENEFIT, 80.0, "Section 80C deduction on deposit; interest is taxable as per investor income slab.", "Income Tax Act Sec 80C")
_register_static("PO_TD_5YR", PreferenceCriterion.TAX_BENEFIT, 80.0, "Section 80C deduction on deposit for 5-year tenure; interest is taxable.", "Income Tax Act Sec 80C")
_register_static("PO_NSC", PreferenceCriterion.TAX_BENEFIT, 80.0, "Section 80C deduction on deposit and accrued interest reinvested; maturity is taxable.", "Income Tax Act Sec 80C")
_register_static("SOC_SEC_APY", PreferenceCriterion.TAX_BENEFIT, 85.0, "Section 80CCD(1) and additional ₹50,000 deduction under Section 80CCD(1B).", "Income Tax Act Sec 80CCD")
for pli_id in ["PLI_SURAKSHA", "PLI_SUVIDHA", "PLI_SANTOSH", "PLI_SUMANGAL", "PLI_YUGAL_SURAKSHA", "PLI_BAL_JEEVAN_BIMA"]:
    _register_static(pli_id, PreferenceCriterion.TAX_BENEFIT, 80.0, "Section 80C deduction for life insurance premiums paid; maturity exempt under 10(10D).", "Income Tax Act Sec 80C, 10(10D)")
for rpli_id in ["RPLI_GRAM_SURAKSHA", "RPLI_GRAM_SUVIDHA", "RPLI_GRAM_SANTOSH", "RPLI_GRAM_SUMANGAL", "RPLI_GRAM_PRIYA", "RPLI_BAL_JEEVAN_BIMA"]:
    _register_static(rpli_id, PreferenceCriterion.TAX_BENEFIT, 80.0, "Section 80C deduction for rural life insurance premiums paid; maturity exempt under 10(10D).", "Income Tax Act Sec 80C, 10(10D)")
_register_static("PO_SB", PreferenceCriterion.TAX_BENEFIT, 40.0, "Section 80TTA deduction on savings interest up to ₹10,000 per financial year.", "Income Tax Act Sec 80TTA")
_register_static("SOC_SEC_PMJJBY", PreferenceCriterion.TAX_BENEFIT, 50.0, "Section 80C deduction for life insurance premium paid.", "Income Tax Act Sec 80C")
_register_static("SOC_SEC_PMSBY", PreferenceCriterion.TAX_BENEFIT, 20.0, "No specific income tax exemption under 80C/80D for nominal accidental premium.", "Income Tax Act")
_register_static("PO_TD_1YR", PreferenceCriterion.TAX_BENEFIT, 20.0, "No Section 80C deduction; interest fully taxable.", "Income Tax Act")
_register_static("PO_TD_2YR", PreferenceCriterion.TAX_BENEFIT, 20.0, "No Section 80C deduction; interest fully taxable.", "Income Tax Act")
_register_static("PO_TD_3YR", PreferenceCriterion.TAX_BENEFIT, 20.0, "No Section 80C deduction; interest fully taxable.", "Income Tax Act")
_register_static("PO_RD", PreferenceCriterion.TAX_BENEFIT, 20.0, "No Section 80C deduction; interest fully taxable.", "Income Tax Act")
_register_static("PO_MIS", PreferenceCriterion.TAX_BENEFIT, 20.0, "No Section 80C deduction; monthly interest fully taxable.", "Income Tax Act")
_register_static("PO_KVP", PreferenceCriterion.TAX_BENEFIT, 20.0, "No Section 80C deduction; interest taxable on accrual/maturity.", "Income Tax Act")

# Register FLEXIBILITY static scores
_register_static("PO_PPF", PreferenceCriterion.FLEXIBILITY, 90.0, "Loan facility from 3rd yr, partial withdrawal from 7th yr, 5-yr block extensions indefinitely.", "PPF Rules 2019")
_register_static("PO_SCSS", PreferenceCriterion.FLEXIBILITY, 85.0, "3-year extension facility, premature exit with penalty, joint account with spouse.", "SCSS Rules 2019")
_register_static("PO_SB", PreferenceCriterion.FLEXIBILITY, 85.0, "Checkbook, ATM, internet banking, nationwide inter-branch transfer, no tenure lock-in.", "POSB Rules 2019")
_register_static("PO_RD", PreferenceCriterion.FLEXIBILITY, 80.0, "Up to 50% loan after 1 year, 5-year extension facility, advance deposit rebate.", "PORD Rules 2019")
_register_static("PO_MIS", PreferenceCriterion.FLEXIBILITY, 70.0, "Transferable across post offices, joint account option, monthly auto-credit to POSB.", "POMIS Rules 2019")
_register_static("PO_TD_1YR", PreferenceCriterion.FLEXIBILITY, 70.0, "Pledgeable as collateral, transferable across post offices, premature closure allowed.", "POTD Rules 2019")
_register_static("PO_TD_2YR", PreferenceCriterion.FLEXIBILITY, 70.0, "Pledgeable as collateral, transferable across post offices, premature closure allowed.", "POTD Rules 2019")
_register_static("PO_TD_3YR", PreferenceCriterion.FLEXIBILITY, 70.0, "Pledgeable as collateral, transferable across post offices, premature closure allowed.", "POTD Rules 2019")
_register_static("PO_TD_5YR", PreferenceCriterion.FLEXIBILITY, 70.0, "Pledgeable as collateral, transferable across post offices, premature closure allowed.", "POTD Rules 2019")
_register_static("PO_KVP", PreferenceCriterion.FLEXIBILITY, 65.0, "Pledgeable as bank collateral, transferable between holders and post offices.", "KVP Rules 2019")
_register_static("PO_NSC", PreferenceCriterion.FLEXIBILITY, 60.0, "Pledgeable as bank collateral, transferable between holders, no premature closure.", "NSC Rules 2019")
_register_static("PO_SSA", PreferenceCriterion.FLEXIBILITY, 60.0, "Partial withdrawal up to 50% for girl child higher education after age 18.", "SSA Rules 2019")
for pli_id in ["PLI_SURAKSHA", "PLI_SUVIDHA", "PLI_SANTOSH", "PLI_SUMANGAL", "PLI_YUGAL_SURAKSHA", "PLI_BAL_JEEVAN_BIMA"]:
    _register_static(pli_id, PreferenceCriterion.FLEXIBILITY, 70.0, "Loan facility after 3-4 years, policy conversion options, surrender permitted.", "POLI Rules 2011")
for rpli_id in ["RPLI_GRAM_SURAKSHA", "RPLI_GRAM_SUVIDHA", "RPLI_GRAM_SANTOSH", "RPLI_GRAM_SUMANGAL", "RPLI_GRAM_PRIYA", "RPLI_BAL_JEEVAN_BIMA"]:
    _register_static(rpli_id, PreferenceCriterion.FLEXIBILITY, 70.0, "Loan facility after 3-4 years, policy conversion options, surrender permitted.", "RPOLI Rules 2011")
_register_static("SOC_SEC_APY", PreferenceCriterion.FLEXIBILITY, 50.0, "Contribution upgrade/downgrade once a year, voluntary exit permitted with restrictions.", "PFRDA APY Rules")
_register_static("SOC_SEC_PMJJBY", PreferenceCriterion.FLEXIBILITY, 40.0, "Annual auto-debit, zero loan or surrender option.", "DFS PMJJBY Rules")
_register_static("SOC_SEC_PMSBY", PreferenceCriterion.FLEXIBILITY, 40.0, "Annual auto-debit, zero loan or surrender option.", "DFS PMSBY Rules")


class CriteriaEvaluator:
    """
    Evaluates individual decision criteria scores on [0.0, 100.0].
    Combines verified temporal policy facts, statutory design factors,
    and static analytical registry entries.
    """

    @classmethod
    def evaluate_return(
        cls,
        scheme_id: str,
        factors: SchemeSuitabilityFactors,
        min_rate: float,
        max_rate: float
    ) -> EvaluatedCriterionScore:
        """
        Min-max normalized interest rate yield.
        Formula: score = ((rate - min_rate) / (max_rate - min_rate)) * 100
        Safely handles min_rate == max_rate.
        """
        rate = factors.interest_rate_nominal
        if rate is None:
            # Scheme has no nominal interest rate (e.g. pure insurance)
            return EvaluatedCriterionScore(
                criterion=PreferenceCriterion.RETURN,
                raw_metric_display="N/A (Pure Protection)",
                normalized_score=0.0,
                rationale="Pure term protection scheme; provides no financial interest yield.",
                provenance_ref="Statutory Insurance Design",
                is_computable=True
            )

        if max_rate == min_rate:
            score = 100.0
        else:
            score = ((rate - min_rate) / (max_rate - min_rate)) * 100.0
            score = max(0.0, min(100.0, score))

        return EvaluatedCriterionScore(
            criterion=PreferenceCriterion.RETURN,
            raw_metric_display=f"{rate:.2f}% p.a.",
            normalized_score=round(score, 2),
            rationale=f"Min-max normalized yield based on active interest rate {rate:.2f}% (universe bounds: [{min_rate:.2f}%, {max_rate:.2f}%]).",
            provenance_ref="MoF Gazette Notification / TemporalPolicyEngine",
            is_computable=True
        )

    @classmethod
    def evaluate_payout(
        cls,
        factors: SchemeSuitabilityFactors,
        goal: Optional[CitizenGoal]
    ) -> EvaluatedCriterionScore:
        payout_nature = factors.payout_nature
        reg_income = goal.regular_income_desired if goal else None

        if reg_income is None:
            # Citizen did not specify payout preference -> neutral score
            return EvaluatedCriterionScore(
                criterion=PreferenceCriterion.PAYOUT,
                raw_metric_display=payout_nature.value,
                normalized_score=50.0,
                rationale=f"Regular income preference unspecified; neutral score assigned to {payout_nature.value}.",
                is_computable=True
            )

        if reg_income is True:
            if payout_nature == PayoutNature.REGULAR_MONTHLY:
                return EvaluatedCriterionScore(
                    criterion=PreferenceCriterion.PAYOUT,
                    raw_metric_display="REGULAR_MONTHLY",
                    normalized_score=100.0,
                    rationale="Directly matches citizen demand for regular monthly payout.",
                    is_computable=True
                )
            elif payout_nature == PayoutNature.REGULAR_QUARTERLY:
                return EvaluatedCriterionScore(
                    criterion=PreferenceCriterion.PAYOUT,
                    raw_metric_display="REGULAR_QUARTERLY",
                    normalized_score=95.0,
                    rationale="Directly matches citizen demand for periodic quarterly payout.",
                    is_computable=True
                )
            elif payout_nature == PayoutNature.PERIODIC_SURVIVAL:
                return EvaluatedCriterionScore(
                    criterion=PreferenceCriterion.PAYOUT,
                    raw_metric_display="PERIODIC_SURVIVAL",
                    normalized_score=75.0,
                    rationale="Provides periodic survival benefit disbursements during policy term.",
                    is_computable=True
                )
            else:
                return EvaluatedCriterionScore(
                    criterion=PreferenceCriterion.PAYOUT,
                    raw_metric_display=payout_nature.value,
                    normalized_score=0.0,
                    rationale="Citizen desires regular periodic income, but scheme pays only upon maturity.",
                    is_computable=True
                )
        else:
            # Lump sum maturity preferred
            if payout_nature in [PayoutNature.LUMP_SUM_MATURITY, PayoutNature.ON_DEMAND]:
                return EvaluatedCriterionScore(
                    criterion=PreferenceCriterion.PAYOUT,
                    raw_metric_display=payout_nature.value,
                    normalized_score=100.0,
                    rationale="Provides cumulative maturity / on-demand payout without compulsory periodic disbursements.",
                    is_computable=True
                )
            return EvaluatedCriterionScore(
                criterion=PreferenceCriterion.PAYOUT,
                raw_metric_display=payout_nature.value,
                normalized_score=60.0,
                rationale="Disburses periodic income requiring manual reinvestment by citizen.",
                is_computable=True
            )

    @classmethod
    def evaluate_duration(
        cls,
        factors: SchemeSuitabilityFactors,
        goal: Optional[CitizenGoal]
    ) -> EvaluatedCriterionScore:
        tenure = factors.statutory_tenure_years or factors.lock_in_years or 5.0
        pref_dur = goal.preferred_duration_years if goal else None

        if pref_dur is None:
            # Check qualitative target horizon
            if goal and goal.target_horizon == TimeHorizon.SHORT_TERM:
                pref_dur = 2.0
            elif goal and goal.target_horizon == TimeHorizon.MEDIUM_TERM:
                pref_dur = 4.0
            elif goal and goal.target_horizon == TimeHorizon.LONG_TERM:
                pref_dur = 15.0

        if pref_dur is None:
            # Cannot compute duration score meaningfully
            return EvaluatedCriterionScore(
                criterion=PreferenceCriterion.DURATION,
                raw_metric_display=f"Tenure: {tenure}y",
                normalized_score=50.0,
                rationale=f"Citizen target duration is unspecified; neutral score assigned based on statutory tenure {tenure}y.",
                is_computable=False,
                masking_reason="preferred_duration_years and target_horizon are both missing"
            )

        # Proximity score:
        # If citizen prefers long-term horizon (pref_dur >= 15.0) and scheme is statutory long-term (tenure >= 15.0),
        # both PPF (15y) and SSA (21y) fully satisfy long-term compounding objectives.
        if pref_dur >= 15.0 and tenure >= 15.0:
            diff = 0.0
            score = 100.0
        else:
            diff = abs(tenure - pref_dur)
            score = max(0.0, min(100.0, 100.0 - (12.5 * diff)))

        return EvaluatedCriterionScore(
            criterion=PreferenceCriterion.DURATION,
            raw_metric_display=f"Scheme: {tenure}y vs Target: {pref_dur}y",
            normalized_score=round(score, 2),
            rationale=f"Tenure proximity score (|{tenure}y - {pref_dur}y| = {diff:.1f}y distance).",
            is_computable=True
        )

    @classmethod
    def evaluate_goal_alignment(
        cls,
        factors: SchemeSuitabilityFactors,
        goal: Optional[CitizenGoal]
    ) -> EvaluatedCriterionScore:
        if goal is None or goal.primary_goal is None:
            return EvaluatedCriterionScore(
                criterion=PreferenceCriterion.GOAL_ALIGNMENT,
                raw_metric_display="Goal Unspecified",
                normalized_score=50.0,
                rationale="Primary financial goal unspecified; neutral baseline score assigned.",
                is_computable=False,
                masking_reason="primary_goal is missing"
            )

        pg = goal.primary_goal
        if pg in factors.primary_goals:
            # Dedicated vs broad multi-purpose small savings schemes for child education/marriage:
            # Dedicated schemes (PO_SSA, PLI_BAL_JEEVAN_BIMA, RPLI_BAL_JEEVAN_BIMA) receive 100.0.
            # Versatile general savings vehicles (PO_PPF, PO_NSC, PO_TD_5YR) act as valuable fallbacks, receiving 85.0.
            if pg in (GoalCategory.CHILD_EDUCATION, GoalCategory.CHILD_MARRIAGE) and factors.scheme_id in ("PO_PPF", "PO_NSC", "PO_TD_5YR"):
                return EvaluatedCriterionScore(
                    criterion=PreferenceCriterion.GOAL_ALIGNMENT,
                    raw_metric_display=f"Multi-Purpose: {pg.value}",
                    normalized_score=85.0,
                    rationale=f"Scheme provides disciplined long-term capital growth suitable for {pg.value}.",
                    is_computable=True
                )

            return EvaluatedCriterionScore(
                criterion=PreferenceCriterion.GOAL_ALIGNMENT,
                raw_metric_display=f"Primary: {pg.value}",
                normalized_score=100.0,
                rationale=f"Scheme purpose directly matches citizen primary goal '{pg.value}'.",
                is_computable=True
            )

        if any(sg in factors.primary_goals for sg in goal.secondary_goals):
            matched = [sg.value for sg in goal.secondary_goals if sg in factors.primary_goals]
            return EvaluatedCriterionScore(
                criterion=PreferenceCriterion.GOAL_ALIGNMENT,
                raw_metric_display=f"Secondary: {', '.join(matched)}",
                normalized_score=70.0,
                rationale=f"Scheme supports citizen secondary goal(s): {', '.join(matched)}.",
                is_computable=True
            )

        # Generic safe capital preservation
        if GoalCategory.SAFE_CAPITAL_PRESERVATION in factors.primary_goals:
            return EvaluatedCriterionScore(
                criterion=PreferenceCriterion.GOAL_ALIGNMENT,
                raw_metric_display="Capital Preservation",
                normalized_score=40.0,
                rationale="Scheme provides general capital preservation but is not tailored to citizen goal.",
                is_computable=True
            )

        return EvaluatedCriterionScore(
            criterion=PreferenceCriterion.GOAL_ALIGNMENT,
            raw_metric_display="Unaligned",
            normalized_score=0.0,
            rationale=f"Scheme statutory purpose does not align with citizen goal '{pg.value}'.",
            is_computable=True
        )

    @classmethod
    def evaluate_scheme_criteria(
        cls,
        scheme_id: str,
        factors: SchemeSuitabilityFactors,
        goal: Optional[CitizenGoal],
        min_rate: float,
        max_rate: float
    ) -> Dict[PreferenceCriterion, EvaluatedCriterionScore]:
        """
        Evaluates all 8 criteria for a single scheme.
        """
        results: Dict[PreferenceCriterion, EvaluatedCriterionScore] = {}

        # 1. RETURN (Dynamic Min-Max)
        results[PreferenceCriterion.RETURN] = cls.evaluate_return(scheme_id, factors, min_rate, max_rate)

        # 2. LIQUIDITY (Static Analytical Registry)
        liq_map = STATIC_CRITERIA_REGISTRY.get((scheme_id, PreferenceCriterion.LIQUIDITY))
        if liq_map:
            results[PreferenceCriterion.LIQUIDITY] = EvaluatedCriterionScore(
                criterion=PreferenceCriterion.LIQUIDITY,
                raw_metric_display=factors.liquidity_level.value,
                normalized_score=liq_map.score,
                rationale=liq_map.rationale,
                provenance_ref=liq_map.source_reference,
                is_computable=True
            )
        else:
            results[PreferenceCriterion.LIQUIDITY] = EvaluatedCriterionScore(
                criterion=PreferenceCriterion.LIQUIDITY,
                raw_metric_display="UNKNOWN",
                normalized_score=50.0,
                rationale="Static liquidity score mapping missing; default neutral assigned.",
                is_computable=True
            )

        # 3. TAX_BENEFIT (Static Analytical Registry)
        tax_map = STATIC_CRITERIA_REGISTRY.get((scheme_id, PreferenceCriterion.TAX_BENEFIT))
        if tax_map:
            results[PreferenceCriterion.TAX_BENEFIT] = EvaluatedCriterionScore(
                criterion=PreferenceCriterion.TAX_BENEFIT,
                raw_metric_display="80C Eligible" if factors.is_tax_saving_80c else "Taxable / Standard",
                normalized_score=tax_map.score,
                rationale=tax_map.rationale,
                provenance_ref=tax_map.source_reference,
                is_computable=True
            )
        else:
            results[PreferenceCriterion.TAX_BENEFIT] = EvaluatedCriterionScore(
                criterion=PreferenceCriterion.TAX_BENEFIT,
                raw_metric_display="UNKNOWN",
                normalized_score=20.0,
                rationale="Static tax score mapping missing; default standard assigned.",
                is_computable=True
            )

        # 4. PAYOUT (Dynamic Goal Alignment)
        results[PreferenceCriterion.PAYOUT] = cls.evaluate_payout(factors, goal)

        # 5. DURATION (Dynamic Proximity)
        results[PreferenceCriterion.DURATION] = cls.evaluate_duration(factors, goal)

        # 6. FLEXIBILITY (Static Analytical Registry)
        flex_map = STATIC_CRITERIA_REGISTRY.get((scheme_id, PreferenceCriterion.FLEXIBILITY))
        if flex_map:
            results[PreferenceCriterion.FLEXIBILITY] = EvaluatedCriterionScore(
                criterion=PreferenceCriterion.FLEXIBILITY,
                raw_metric_display=f"Score: {flex_map.score:.0f}",
                normalized_score=flex_map.score,
                rationale=flex_map.rationale,
                provenance_ref=flex_map.source_reference,
                is_computable=True
            )
        else:
            results[PreferenceCriterion.FLEXIBILITY] = EvaluatedCriterionScore(
                criterion=PreferenceCriterion.FLEXIBILITY,
                raw_metric_display="UNKNOWN",
                normalized_score=50.0,
                rationale="Static flexibility score mapping missing; default neutral assigned.",
                is_computable=True
            )

        # 7. SAFETY (Static Analytical Registry - 100% Sovereign)
        safe_map = STATIC_CRITERIA_REGISTRY.get((scheme_id, PreferenceCriterion.SAFETY))
        results[PreferenceCriterion.SAFETY] = EvaluatedCriterionScore(
            criterion=PreferenceCriterion.SAFETY,
            raw_metric_display="Sovereign Guarantee (GoI)",
            normalized_score=safe_map.score if safe_map else 100.0,
            rationale=safe_map.rationale if safe_map else SOVEREIGN_SAFETY_RATIONALE,
            provenance_ref="Government Savings Promotion Act 1873 / Consolidated Fund of India",
            is_computable=True
        )

        # 8. GOAL_ALIGNMENT (Dynamic Goal Match)
        results[PreferenceCriterion.GOAL_ALIGNMENT] = cls.evaluate_goal_alignment(factors, goal)

        return results
