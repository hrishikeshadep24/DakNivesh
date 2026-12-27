"""
DakNivesh - Adaptive Question Registry (Phase 2.3)

Central registry of all candidate clarification questions.
Every question has:
- Plain-language citizen text (no internal attribute names)
- Explicit relevance condition
- Answered detection
- Safe answer validation and application
- Priority classification (Statutory Eligibility > Feasibility > Suitability > Explanation)
"""

from typing import Optional, List, Dict, Any, Callable, Tuple, Union
import math

from src.dak_nivesh.adaptive_engine.models import (
    AdaptiveQuestion,
    QuestionPriority,
    AnswerType,
    QuestionChoice,
)
from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile
from src.dak_nivesh.citizen_domain.goals import (
    CitizenGoal,
    GoalCategory,
    LiquidityRequirement,
)
from src.dak_nivesh.citizen_domain.citizen_financial_profile import (
    CitizenFinancialProfile,
    ExistingHolding,
    ExistingHoldingSource,
    RegularIncomeRequirement,
)
from src.dak_nivesh.citizen_domain.eligibility_filter import (
    CandidatePoolResult,
    EligibilityStatus,
)


class QuestionDefinition:
    """Encapsulates metadata, relevance predicates, and answer application for a question."""

    def __init__(
        self,
        question: AdaptiveQuestion,
        is_relevant_fn: Callable[[CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile], Optional[CandidatePoolResult]], bool],
        is_answered_fn: Callable[[CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile]], bool],
        apply_answer_fn: Callable[[Any, CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile]], Tuple[CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile]]],
    ):
        self.question = question
        self.is_relevant = is_relevant_fn
        self.is_answered = is_answered_fn
        self.apply_answer = apply_answer_fn


# ==============================================================================
# QUESTION DEFINITIONS
# ==============================================================================

# ------------------------------------------------------------------------------
# 1. Q_HAS_CHILDREN: High-level child status prerequisite
# ------------------------------------------------------------------------------
def _is_relevant_has_children(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
    cand_pool: Optional[CandidatePoolResult],
) -> bool:
    if profile.has_children is not None:
        return False
    # If citizen is minor, guardian cannot have child accounts under rules
    if profile.age_years is not None and profile.age_years < 18:
        return False
    # Relevant if child-related schemes (SSA or Bal Jeevan Bima) are in undetermined set
    # or if goal specifically indicates child welfare
    if goal and goal.primary_goal in (GoalCategory.CHILD_EDUCATION, GoalCategory.CHILD_MARRIAGE):
        return True
    if cand_pool:
        undet_ids = {s.scheme_id for s in cand_pool.unknown_schemes}
        if {"PO_SSA", "PLI_BAL_JEEVAN_BIMA", "RPLI_BAL_JEEVAN_BIMA"} & undet_ids:
            return True
    return False

def _is_answered_has_children(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> bool:
    return profile.has_children is not None

def _apply_has_children(
    answer: Any,
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> Tuple[CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile]]:
    val: bool
    if isinstance(answer, bool):
        val = answer
    elif isinstance(answer, str):
        clean = answer.strip().upper()
        if clean in ("YES", "TRUE", "Y", "1"):
            val = True
        elif clean in ("NO", "FALSE", "N", "0"):
            val = False
        else:
            raise ValueError(f"Invalid boolean answer '{answer}' for has_children.")
    else:
        raise ValueError(f"Invalid answer type '{type(answer).__name__}' for has_children.")
    new_profile = profile.model_copy(update={"has_children": val})
    return new_profile, goal, fin_profile


# ------------------------------------------------------------------------------
# ------------------------------------------------------------------------------
# 2a. Q_SSA_HAS_GIRL_CHILD: Daughter prerequisite for Sukanya Samriddhi Account
# ------------------------------------------------------------------------------
def _is_relevant_ssa_has_girl_child(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
    cand_pool: Optional[CandidatePoolResult],
) -> bool:
    # If already answered, skip
    if profile.has_girl_child is not None:
        return False
    # Suppressed if user explicitly declared having no children
    if profile.has_children is False:
        return False
    # Guardian must be adult >= 18
    if profile.age_years is not None and profile.age_years < 18:
        return False
    # Relevant if citizen declared having children or goal indicates child welfare
    if profile.has_children is True:
        return True
    if goal and goal.primary_goal in (GoalCategory.CHILD_EDUCATION, GoalCategory.CHILD_MARRIAGE):
        return True
    if cand_pool:
        undet_ids = {s.scheme_id for s in cand_pool.unknown_schemes}
        if "PO_SSA" in undet_ids:
            return True
    return False

def _is_answered_ssa_has_girl_child(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> bool:
    return profile.has_girl_child is not None

def _apply_ssa_has_girl_child(
    answer: Any,
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> Tuple[CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile]]:
    val: bool
    if isinstance(answer, bool):
        val = answer
    elif isinstance(answer, str):
        clean = answer.strip().upper()
        if clean in ("YES", "TRUE", "Y", "1"):
            val = True
        elif clean in ("NO", "FALSE", "N", "0"):
            val = False
        else:
            raise ValueError(f"Invalid boolean answer '{answer}' for has_girl_child.")
    else:
        raise ValueError(f"Invalid answer type '{type(answer).__name__}' for has_girl_child.")

    updates: Dict[str, Any] = {"has_girl_child": val}
    if val:
        updates["has_children"] = True
    else:
        updates["girl_child_age_years"] = None
        updates["girl_children_ages"] = []
    new_profile = profile.model_copy(update=updates)
    return new_profile, goal, fin_profile


# ------------------------------------------------------------------------------
# 2b. Q_SSA_GIRL_CHILD_AGE: Daughter age for Sukanya Samriddhi Account
# ------------------------------------------------------------------------------
def _is_relevant_ssa_girl_child_age(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
    cand_pool: Optional[CandidatePoolResult],
) -> bool:
    # NEVER relevant if user explicitly declared having no children OR no girl child
    if profile.has_children is False or profile.has_girl_child is False:
        return False
    # Conditionally relevant ONLY if has_girl_child is True!
    # If has_girl_child is None (unknown), ask Q_SSA_HAS_GIRL_CHILD first!
    if profile.has_girl_child is not True:
        return False
    # Suppressed if girl child age is already known
    if profile.girl_child_age_years is not None or bool(profile.girl_children_ages):
        return False
    # Guardian must be adult >= 18
    if profile.age_years is not None and profile.age_years < 18:
        return False
    # If candidate pool is evaluated and SSA is confirmed ineligible, age is irrelevant
    if cand_pool and any(s.scheme_id == "PO_SSA" for s in cand_pool.ineligible_schemes):
        return False
    return True

def _is_answered_ssa_girl_child_age(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> bool:
    return profile.girl_child_age_years is not None or bool(profile.girl_children_ages)

def _apply_ssa_girl_child_age(
    answer: Any,
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> Tuple[CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile]]:
    try:
        val = int(answer)
    except (ValueError, TypeError):
        raise ValueError(f"Girl child age must be an integer, got '{answer}'")
    if val < 0 or val > 120:
        raise ValueError(f"Girl child age {val} is outside valid human age range (0-120).")
    new_profile = profile.model_copy(
        update={
            "girl_child_age_years": val,
            "has_girl_child": True,
            "has_children": True,
        }
    )
    return new_profile, goal, fin_profile


# ------------------------------------------------------------------------------
# 3. Q_SCSS_RETIREMENT_STATUS: VRS / Superannuation edge case for age 55-59
# ------------------------------------------------------------------------------
def _is_relevant_scss_retirement(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
    cand_pool: Optional[CandidatePoolResult],
) -> bool:
    if profile.is_retired_vrs_superannuation_55_plus is not None:
        return False
    # If age is unknown, this question cannot be determined relevant yet
    if profile.age_years is None:
        return False
    # Clearly age-eligible seniors (>= 60) qualify directly without retirement questions!
    if profile.age_years >= 60:
        return False
    # Under 50 cannot qualify for SCSS under any condition
    if profile.age_years < 50:
        return False
    # If employment sector is known and citizen is NOT retired, VRS is irrelevant
    if profile.occupation_category is not None:
        occ = str(profile.occupation_category).upper()
        if occ not in ("RETIRED", "OTHER", "UNKNOWN"):
            return False
    # Age 55 to 59: SCSS specifically requires retirement on superannuation/VRS
    if 55 <= profile.age_years < 60:
        if cand_pool:
            undet_ids = {s.scheme_id for s in cand_pool.unknown_schemes}
            if "PO_SCSS" in undet_ids:
                return True
        return True
    return False

def _is_answered_scss_retirement(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> bool:
    return profile.is_retired_vrs_superannuation_55_plus is not None

def _apply_scss_retirement(
    answer: Any,
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> Tuple[CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile]]:
    val: Union[bool, str]
    if isinstance(answer, bool):
        val = answer
    elif isinstance(answer, str):
        clean = answer.strip().upper()
        if clean in ("YES", "TRUE", "Y", "1"):
            val = True
        elif clean in ("NO", "FALSE", "N", "0"):
            val = False
        elif clean in ("NOT_SURE", "UNKNOWN", "NOT SURE", "EITHER"):
            val = "NOT_SURE"
        else:
            raise ValueError(f"Invalid boolean answer '{answer}' for is_retired_vrs_superannuation_55_plus.")
    elif answer is None:
        val = "NOT_SURE"
    else:
        raise ValueError(f"Invalid answer type '{type(answer).__name__}' for is_retired_vrs_superannuation_55_plus.")
    new_profile = profile.model_copy(update={"is_retired_vrs_superannuation_55_plus": val})
    return new_profile, goal, fin_profile


# ------------------------------------------------------------------------------
# 3b. Q_SCSS_DEFENSE_RETIREMENT: Defense service retirement edge case for age 50-59
# ------------------------------------------------------------------------------
def _is_relevant_scss_defense(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
    cand_pool: Optional[CandidatePoolResult],
) -> bool:
    if profile.is_retired_defense_50_plus is not None:
        return False
    if profile.age_years is None:
        return False
    if profile.age_years >= 60 or profile.age_years < 50:
        return False
    if profile.occupation_category is not None:
        occ = str(profile.occupation_category).upper()
        if occ not in ("RETIRED", "DEFENSE", "OTHER", "UNKNOWN"):
            return False
    if 50 <= profile.age_years < 60:
        if cand_pool:
            undet_ids = {s.scheme_id for s in cand_pool.unknown_schemes}
            if "PO_SCSS" in undet_ids:
                return True
        return True
    return False

def _is_answered_scss_defense(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> bool:
    return profile.is_retired_defense_50_plus is not None

def _apply_scss_defense(
    answer: Any,
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> Tuple[CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile]]:
    val: Union[bool, str]
    if isinstance(answer, bool):
        val = answer
    elif isinstance(answer, str):
        clean = answer.strip().upper()
        if clean in ("YES", "TRUE", "Y", "1"):
            val = True
        elif clean in ("NO", "FALSE", "N", "0"):
            val = False
        elif clean in ("NOT_SURE", "UNKNOWN", "NOT SURE", "EITHER"):
            val = "NOT_SURE"
        else:
            raise ValueError(f"Invalid boolean answer '{answer}' for is_retired_defense_50_plus.")
    elif answer is None:
        val = "NOT_SURE"
    else:
        raise ValueError(f"Invalid answer type '{type(answer).__name__}' for is_retired_defense_50_plus.")
    new_profile = profile.model_copy(update={"is_retired_defense_50_plus": val})
    return new_profile, goal, fin_profile


# ------------------------------------------------------------------------------
# 4. Q_PLI_OCCUPATION: Occupation category for Postal Life Insurance eligibility
# ------------------------------------------------------------------------------
def _is_relevant_pli_occupation(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
    cand_pool: Optional[CandidatePoolResult],
) -> bool:
    if profile.occupation_category is not None:
        return False
    # Prohibited for NRIs
    if profile.is_resident_indian is False:
        return False
    # Outside PLI age entry limits (19 to 55)
    if profile.age_years is not None and (profile.age_years < 19 or profile.age_years > 55):
        return False
    # Relevant if any PLI scheme is in undetermined schemes
    if cand_pool:
        undet_pli = [s for s in cand_pool.unknown_schemes if s.scheme_id.startswith("PLI_")]
        if undet_pli:
            return True
    # If goal is life insurance or retirement or wealth growth
    if goal and goal.primary_goal in (GoalCategory.LIFE_INSURANCE, GoalCategory.RETIREMENT, GoalCategory.WEALTH_GROWTH):
        return True
    return False

def _is_answered_pli_occupation(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> bool:
    return profile.occupation_category is not None

def _apply_pli_occupation(
    answer: Any,
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> Tuple[CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile]]:
    if not isinstance(answer, str):
        raise ValueError(f"Occupation must be a string, got {type(answer).__name__}")
    clean = answer.strip().upper()
    valid_categories = {
        "GOVERNMENT", "DEFENSE", "PSU", "PRIVATE",
        "PROFESSIONAL", "SELF_EMPLOYED", "FARMER", "OTHER"
    }
    if clean not in valid_categories:
        raise ValueError(f"Invalid occupation '{answer}'. Must be one of: {sorted(valid_categories)}")
    new_profile = profile.model_copy(update={"occupation_category": clean})
    return new_profile, goal, fin_profile


# ------------------------------------------------------------------------------
# 5. Q_PLI_BAL_JEEVAN_CHILD_AGE: Child age for Bal Jeevan Bima (5 to 20 years)
# ------------------------------------------------------------------------------
def _is_relevant_bal_jeevan_child_age(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
    cand_pool: Optional[CandidatePoolResult],
) -> bool:
    if profile.has_children is False:
        return False
    if profile.child_age_years is not None or bool(profile.children_ages):
        return False
    if cand_pool:
        undet_bj = [
            s for s in cand_pool.unknown_schemes
            if s.scheme_id in ("PLI_BAL_JEEVAN_BIMA", "RPLI_BAL_JEEVAN_BIMA")
        ]
        if undet_bj:
            return True
    return False

def _is_answered_bal_jeevan_child_age(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> bool:
    return profile.child_age_years is not None or bool(profile.children_ages)

def _apply_bal_jeevan_child_age(
    answer: Any,
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> Tuple[CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile]]:
    try:
        val = int(answer)
    except (ValueError, TypeError):
        raise ValueError(f"Child age must be an integer, got '{answer}'")
    if val < 0 or val > 120:
        raise ValueError(f"Child age {val} is outside valid human age range (0-120).")
    new_profile = profile.model_copy(
        update={"child_age_years": val, "has_children": True}
    )
    return new_profile, goal, fin_profile


# ------------------------------------------------------------------------------
# 6. Q_APY_TAX_STATUS: Income tax payer status for Atal Pension Yojana
# ------------------------------------------------------------------------------
def _is_relevant_apy_tax_status(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
    cand_pool: Optional[CandidatePoolResult],
) -> bool:
    if profile.is_income_tax_payer is not None:
        return False
    # If age is known and > 40 or < 18, APY is impossible due to statutory age rules!
    # Do NOT ask tax question when age itself already excludes APY.
    if profile.age_years is not None and (profile.age_years < 18 or profile.age_years > 40):
        return False
    if cand_pool:
        undet_ids = {s.scheme_id for s in cand_pool.unknown_schemes}
        if "SOC_SEC_APY" in undet_ids:
            return True
    if goal and goal.primary_goal in (GoalCategory.PENSION, GoalCategory.RETIREMENT):
        return True
    return False

def _is_answered_apy_tax_status(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> bool:
    return profile.is_income_tax_payer is not None

def _apply_apy_tax_status(
    answer: Any,
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> Tuple[CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile]]:
    val: bool
    if isinstance(answer, bool):
        val = answer
    elif isinstance(answer, str):
        clean = answer.strip().upper()
        if clean in ("YES", "TRUE", "Y", "1"):
            val = True
        elif clean in ("NO", "FALSE", "N", "0"):
            val = False
        else:
            raise ValueError(f"Invalid boolean answer '{answer}' for tax status.")
    else:
        raise ValueError(f"Invalid answer type '{type(answer).__name__}' for tax status.")
    new_profile = profile.model_copy(update={"is_income_tax_payer": val})
    return new_profile, goal, fin_profile


# ------------------------------------------------------------------------------
# 7. Q_INVESTMENT_AMOUNT: Planned lump-sum capital
# ------------------------------------------------------------------------------
def _is_relevant_investment_amount(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
    cand_pool: Optional[CandidatePoolResult],
) -> bool:
    # Already known in financial profile or goal
    if fin_profile and fin_profile.available_lump_sum_inr is not None:
        return False
    if goal and (goal.approximate_investment_amount is not None or goal.lump_sum_investment_inr is not None):
        return False
    return True

def _is_answered_investment_amount(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> bool:
    if fin_profile and fin_profile.available_lump_sum_inr is not None:
        return True
    if goal and (goal.approximate_investment_amount is not None or goal.lump_sum_investment_inr is not None):
        return True
    return False

def _apply_investment_amount(
    answer: Any,
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> Tuple[CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile]]:
    try:
        val = float(answer)
    except (ValueError, TypeError):
        raise ValueError(f"Investment amount must be a number, got '{answer}'")
    if not math.isfinite(val) or val < 0.0:
        raise ValueError(f"Investment amount must be a non-negative finite number, got {val}")
    
    current_fin = fin_profile or CitizenFinancialProfile()
    new_fin = current_fin.model_copy(update={"available_lump_sum_inr": val})
    new_goal = goal
    if new_goal is not None:
        new_goal = new_goal.model_copy(update={"approximate_investment_amount": val})
    return profile, new_goal, new_fin


# ------------------------------------------------------------------------------
# 8. Q_INTENDED_POSTAL_ALLOCATION: Postal allocation intent vs available capital
# ------------------------------------------------------------------------------
def _is_relevant_intended_postal_allocation(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
    cand_pool: Optional[CandidatePoolResult],
) -> bool:
    if not fin_profile:
        return False
    if fin_profile.available_lump_sum_inr is None:
        return False
    if fin_profile.intended_postal_allocation_inr is not None:
        return False
    # Relevant as an optional allocation intent refinement when available capital is known
    return True

def _is_answered_intended_postal_allocation(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> bool:
    return fin_profile is not None and fin_profile.intended_postal_allocation_inr is not None

def _apply_intended_postal_allocation(
    answer: Any,
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> Tuple[CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile]]:
    try:
        val = float(answer)
    except (ValueError, TypeError):
        raise ValueError(f"Intended allocation must be a number, got '{answer}'")
    if not math.isfinite(val) or val < 0.0:
        raise ValueError(f"Intended allocation must be a non-negative finite number, got {val}")
    current_fin = fin_profile or CitizenFinancialProfile()
    if current_fin.available_lump_sum_inr is not None and val > current_fin.available_lump_sum_inr:
        raise ValueError(
            f"Intended postal allocation (INR {val:,.2f}) cannot exceed available lump-sum capital (INR {current_fin.available_lump_sum_inr:,.2f})."
        )
    new_fin = current_fin.model_copy(update={"intended_postal_allocation_inr": val})
    return profile, goal, new_fin


# ------------------------------------------------------------------------------
# 9. Q_MONTHLY_CAPACITY: Monthly recurring contribution capacity
# ------------------------------------------------------------------------------
def _is_relevant_monthly_capacity(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
    cand_pool: Optional[CandidatePoolResult],
) -> bool:
    if fin_profile and fin_profile.monthly_contribution_capacity_inr is not None:
        return False
    if goal and goal.monthly_investment_inr is not None:
        return False
    # Relevant when remaining candidate products or future decision stages could materially
    # depend on recurring contribution capacity (e.g. PO_RD, SOC_SEC_APY).
    # Does NOT suppress merely because lump-sum capital is known.
    if cand_pool:
        el_ids = {s.scheme_id for s in cand_pool.eligible_schemes}
        if {"PO_RD", "SOC_SEC_APY"} & el_ids:
            return True
    return False

def _is_answered_monthly_capacity(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> bool:
    if fin_profile and fin_profile.monthly_contribution_capacity_inr is not None:
        return True
    if goal and goal.monthly_investment_inr is not None:
        return True
    return False

def _apply_monthly_capacity(
    answer: Any,
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> Tuple[CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile]]:
    try:
        val = float(answer)
    except (ValueError, TypeError):
        raise ValueError(f"Monthly contribution must be a number, got '{answer}'")
    if not math.isfinite(val) or val < 0.0:
        raise ValueError(f"Monthly contribution must be non-negative and finite, got {val}")
    current_fin = fin_profile or CitizenFinancialProfile()
    new_fin = current_fin.model_copy(update={"monthly_contribution_capacity_inr": val})
    new_goal = goal
    if new_goal is not None:
        new_goal = new_goal.model_copy(update={"monthly_investment_inr": val})
    return profile, new_goal, new_fin


# ------------------------------------------------------------------------------
# 10. Q_REGULAR_INCOME_REQUIREMENT: Periodic income vs maturity compounding
# ------------------------------------------------------------------------------
def _is_relevant_regular_income(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
    cand_pool: Optional[CandidatePoolResult],
) -> bool:
    if fin_profile and fin_profile.regular_income_requirement != RegularIncomeRequirement.UNKNOWN:
        return False
    if goal and goal.regular_income_desired is not None:
        return False
    # Relevant when regular income products (PO_MIS, PO_SCSS) are eligible or goal is regular income / retirement
    if goal and goal.primary_goal in (GoalCategory.REGULAR_INCOME, GoalCategory.RETIREMENT):
        return True
    if cand_pool:
        el_ids = {s.scheme_id for s in cand_pool.eligible_schemes}
        if {"PO_MIS", "PO_SCSS"} & el_ids:
            return True
    return False

def _is_answered_regular_income(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> bool:
    if fin_profile and fin_profile.regular_income_requirement != RegularIncomeRequirement.UNKNOWN:
        return True
    if goal and goal.regular_income_desired is not None:
        return True
    return False

def _apply_regular_income(
    answer: Any,
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> Tuple[CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile]]:
    req: RegularIncomeRequirement
    bool_val: Optional[bool] = None
    if isinstance(answer, bool):
        req = RegularIncomeRequirement.YES if answer else RegularIncomeRequirement.NO
        bool_val = answer
    elif isinstance(answer, RegularIncomeRequirement):
        req = answer
        bool_val = True if answer == RegularIncomeRequirement.YES else (False if answer == RegularIncomeRequirement.NO else None)
    elif isinstance(answer, str):
        clean = answer.strip().upper()
        if clean in ("YES", "Y", "TRUE", "1"):
            req = RegularIncomeRequirement.YES
            bool_val = True
        elif clean in ("NO", "N", "FALSE", "0"):
            req = RegularIncomeRequirement.NO
            bool_val = False
        elif clean in ("UNKNOWN", "NOT_SURE", "EITHER"):
            req = RegularIncomeRequirement.UNKNOWN
            bool_val = None
        else:
            raise ValueError(f"Invalid answer '{answer}' for regular income requirement.")
    else:
        raise ValueError(f"Invalid answer type '{type(answer).__name__}' for regular income requirement.")

    current_fin = fin_profile or CitizenFinancialProfile()
    new_fin = current_fin.model_copy(update={"regular_income_requirement": req})
    new_goal = goal
    if new_goal is not None and bool_val is not None:
        new_goal = new_goal.model_copy(update={"regular_income_desired": bool_val})
    return profile, new_goal, new_fin


# ------------------------------------------------------------------------------
# 11. Q_LIQUIDITY_REQUIREMENT: Fund accessibility before maturity
# ------------------------------------------------------------------------------
def _is_relevant_liquidity(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
    cand_pool: Optional[CandidatePoolResult],
) -> bool:
    if fin_profile and fin_profile.liquidity_requirement != LiquidityRequirement.UNKNOWN:
        return False
    if goal and goal.required_liquidity is not None and goal.required_liquidity != LiquidityRequirement.UNKNOWN:
        return False
    return True

def _is_answered_liquidity(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> bool:
    if fin_profile and fin_profile.liquidity_requirement != LiquidityRequirement.UNKNOWN:
        return True
    if goal and goal.required_liquidity is not None and goal.required_liquidity != LiquidityRequirement.UNKNOWN:
        return True
    return False

def _apply_liquidity(
    answer: Any,
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> Tuple[CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile]]:
    req: LiquidityRequirement
    if isinstance(answer, LiquidityRequirement):
        req = answer
    elif isinstance(answer, str):
        clean = answer.strip().upper()
        try:
            req = LiquidityRequirement(clean)
        except ValueError:
            raise ValueError(f"Invalid liquidity answer '{answer}'. Allowed: {[l.value for l in LiquidityRequirement]}")
    else:
        raise ValueError(f"Invalid answer type '{type(answer).__name__}' for liquidity requirement.")

    current_fin = fin_profile or CitizenFinancialProfile()
    new_fin = current_fin.model_copy(update={"liquidity_requirement": req})
    new_goal = goal
    if new_goal is not None:
        new_goal = new_goal.model_copy(update={"required_liquidity": req})
    return profile, new_goal, new_fin


# ------------------------------------------------------------------------------
# 12. Q_EXISTING_POSTAL_HOLDINGS: Existing accounts for aggregate caps
# ------------------------------------------------------------------------------
def _is_relevant_existing_holdings(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
    cand_pool: Optional[CandidatePoolResult],
) -> bool:
    if fin_profile and (bool(fin_profile.existing_holdings) or (fin_profile.notes and "no_existing_holdings" in fin_profile.notes)):
        return False

    # Relevant when remaining candidate products have aggregate account ceilings (e.g. SCSS, MIS, PPF, SSA).
    # Does NOT compute remaining headroom or determine scheme feasibility (Phase 2.4 responsibility).
    if cand_pool:
        el_ids = {s.scheme_id for s in cand_pool.eligible_schemes}
        if {"PO_SCSS", "PO_MIS", "PO_PPF", "PO_SSA"} & el_ids:
            return True
    return False

def _is_answered_existing_holdings(
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> bool:
    return bool(fin_profile and (bool(fin_profile.existing_holdings) or (fin_profile.notes and "no_existing_holdings" in fin_profile.notes)))

def _apply_existing_holdings(
    answer: Any,
    profile: CitizenProfile,
    goal: Optional[CitizenGoal],
    fin_profile: Optional[CitizenFinancialProfile],
) -> Tuple[CitizenProfile, Optional[CitizenGoal], Optional[CitizenFinancialProfile]]:
    current_fin = fin_profile or CitizenFinancialProfile()
    if isinstance(answer, bool):
        if not answer:
            # Citizen confirms no existing holdings
            notes = (current_fin.notes or "") + " [no_existing_holdings]"
            new_fin = current_fin.model_copy(update={"notes": notes.strip()})
            return profile, goal, new_fin
        else:
            # Confirmed yes; placeholder notes to be detailed in subsequent steps
            notes = (current_fin.notes or "") + " [has_existing_holdings]"
            new_fin = current_fin.model_copy(update={"notes": notes.strip()})
            return profile, goal, new_fin
    elif isinstance(answer, str):
        clean = answer.strip().upper()
        if clean in ("NO", "FALSE", "N", "0"):
            notes = (current_fin.notes or "") + " [no_existing_holdings]"
            new_fin = current_fin.model_copy(update={"notes": notes.strip()})
            return profile, goal, new_fin
        elif clean in ("YES", "TRUE", "Y", "1"):
            notes = (current_fin.notes or "") + " [has_existing_holdings]"
            new_fin = current_fin.model_copy(update={"notes": notes.strip()})
            return profile, goal, new_fin
        else:
            raise ValueError(f"Invalid answer '{answer}' for existing holdings.")
    else:
        raise ValueError(f"Invalid answer type '{type(answer).__name__}' for existing holdings.")


# ==============================================================================
# CANONICAL QUESTION REGISTRY DICTIONARY
# ==============================================================================

CANONICAL_QUESTIONS: Dict[str, QuestionDefinition] = {
    # --------------------------------------------------------------------------
    # PRIORITY 1: STATUTORY ELIGIBILITY
    # --------------------------------------------------------------------------
    "Q_HAS_CHILDREN": QuestionDefinition(
        question=AdaptiveQuestion(
            question_id="Q_HAS_CHILDREN",
            citizen_text="Do you have any children?",
            help_text="Certain schemes like Sukanya Samriddhi Account (for girl children under 10) and Bal Jeevan Bima (for children aged 5-20) are specifically designed for child welfare.",
            answer_type=AnswerType.CHOICE,
            choices=[
                QuestionChoice(label="Yes", value=True),
                QuestionChoice(label="No", value=False),
            ],
            target_model="profile",
            target_field="has_children",
            priority=QuestionPriority.STATUTORY_ELIGIBILITY,
            affected_schemes=["PO_SSA", "PLI_BAL_JEEVAN_BIMA", "RPLI_BAL_JEEVAN_BIMA"],
            affects_eligibility=True,
        ),
        is_relevant_fn=_is_relevant_has_children,
        is_answered_fn=_is_answered_has_children,
        apply_answer_fn=_apply_has_children,
    ),

    "Q_SSA_HAS_GIRL_CHILD": QuestionDefinition(
        question=AdaptiveQuestion(
            question_id="Q_SSA_HAS_GIRL_CHILD",
            citizen_text="Do you have a daughter (girl child)?",
            help_text="Sukanya Samriddhi Account can be opened for an eligible girl child from birth up to 10 years of age.",
            answer_type=AnswerType.CHOICE,
            choices=[
                QuestionChoice(label="Yes, I have a daughter", value=True),
                QuestionChoice(label="No", value=False),
            ],
            target_model="profile",
            target_field="has_girl_child",
            priority=QuestionPriority.STATUTORY_ELIGIBILITY,
            affected_schemes=["PO_SSA"],
            affects_eligibility=True,
        ),
        is_relevant_fn=_is_relevant_ssa_has_girl_child,
        is_answered_fn=_is_answered_ssa_has_girl_child,
        apply_answer_fn=_apply_ssa_has_girl_child,
    ),

    "Q_SSA_GIRL_CHILD_AGE": QuestionDefinition(
        question=AdaptiveQuestion(
            question_id="Q_SSA_GIRL_CHILD_AGE",
            citizen_text="How old is your daughter (girl child beneficiary)?",
            help_text="Sukanya Samriddhi Account can be opened for a girl child from birth up to 10 years of age.",
            answer_type=AnswerType.INTEGER,
            target_model="profile",
            target_field="girl_child_age_years",
            priority=QuestionPriority.STATUTORY_ELIGIBILITY,
            affected_schemes=["PO_SSA"],
            affects_eligibility=True,
        ),
        is_relevant_fn=_is_relevant_ssa_girl_child_age,
        is_answered_fn=_is_answered_ssa_girl_child_age,
        apply_answer_fn=_apply_ssa_girl_child_age,
    ),

    "Q_SCSS_RETIREMENT_STATUS": QuestionDefinition(
        question=AdaptiveQuestion(
            question_id="Q_SCSS_RETIREMENT_STATUS",
            citizen_text="Did you retire through superannuation or VRS?",
            help_text="Senior Citizens' Savings Scheme allows early entry between ages 55 and 59 for individuals who have officially retired on VRS or superannuation.",
            answer_type=AnswerType.CHOICE,
            choices=[
                QuestionChoice(label="Yes", value=True),
                QuestionChoice(label="No", value=False),
                QuestionChoice(label="Not sure", value="NOT_SURE"),
            ],
            target_model="profile",
            target_field="is_retired_vrs_superannuation_55_plus",
            priority=QuestionPriority.STATUTORY_ELIGIBILITY,
            affected_schemes=["PO_SCSS"],
            affects_eligibility=True,
        ),
        is_relevant_fn=_is_relevant_scss_retirement,
        is_answered_fn=_is_answered_scss_retirement,
        apply_answer_fn=_apply_scss_retirement,
    ),

    "Q_SCSS_DEFENSE_RETIREMENT": QuestionDefinition(
        question=AdaptiveQuestion(
            question_id="Q_SCSS_DEFENSE_RETIREMENT",
            citizen_text="Did you retire from Defence service?",
            help_text="Senior Citizens' Savings Scheme allows early entry between ages 50 and 59 for retired defense personnel.",
            answer_type=AnswerType.CHOICE,
            choices=[
                QuestionChoice(label="Yes", value=True),
                QuestionChoice(label="No", value=False),
                QuestionChoice(label="Not sure", value="NOT_SURE"),
            ],
            target_model="profile",
            target_field="is_retired_defense_50_plus",
            priority=QuestionPriority.STATUTORY_ELIGIBILITY,
            affected_schemes=["PO_SCSS"],
            affects_eligibility=True,
        ),
        is_relevant_fn=_is_relevant_scss_defense,
        is_answered_fn=_is_answered_scss_defense,
        apply_answer_fn=_apply_scss_defense,
    ),

    "Q_PLI_OCCUPATION": QuestionDefinition(
        question=AdaptiveQuestion(
            question_id="Q_PLI_OCCUPATION",
            citizen_text="What best describes your current occupation?",
            help_text="Postal Life Insurance (PLI) is open to government employees, defense personnel, PSU staff, and recognized professionals.",
            answer_type=AnswerType.CHOICE,
            choices=[
                QuestionChoice(label="Government Employee", value="GOVERNMENT"),
                QuestionChoice(label="Defense / Armed Forces Personnel", value="DEFENSE"),
                QuestionChoice(label="Public Sector Undertaking (PSU)", value="PSU"),
                QuestionChoice(label="Recognized Professional (Doctor, Engineer, CA, Lawyer, etc.)", value="PROFESSIONAL"),
                QuestionChoice(label="Private Sector Employee", value="PRIVATE"),
                QuestionChoice(label="Self-Employed / Business Owner", value="SELF_EMPLOYED"),
                QuestionChoice(label="Farmer / Agricultural Worker", value="FARMER"),
                QuestionChoice(label="Other", value="OTHER"),
            ],
            target_model="profile",
            target_field="occupation_category",
            priority=QuestionPriority.STATUTORY_ELIGIBILITY,
            affected_schemes=["PLI_SURAKSHA", "PLI_SUVIDHA", "PLI_SANTOSH", "PLI_SUMANGAL", "PLI_YUGAL_SURAKSHA", "PLI_BAL_JEEVAN_BIMA"],
            affects_eligibility=True,
        ),
        is_relevant_fn=_is_relevant_pli_occupation,
        is_answered_fn=_is_answered_pli_occupation,
        apply_answer_fn=_apply_pli_occupation,
    ),

    "Q_PLI_BAL_JEEVAN_CHILD_AGE": QuestionDefinition(
        question=AdaptiveQuestion(
            question_id="Q_PLI_BAL_JEEVAN_CHILD_AGE",
            citizen_text="What is the age of your child for the Children Policy (Bal Jeevan Bima)?",
            help_text="Bal Jeevan Bima provides life insurance coverage for dependent children between 5 and 20 years of age.",
            answer_type=AnswerType.INTEGER,
            target_model="profile",
            target_field="child_age_years",
            priority=QuestionPriority.STATUTORY_ELIGIBILITY,
            affected_schemes=["PLI_BAL_JEEVAN_BIMA", "RPLI_BAL_JEEVAN_BIMA"],
            affects_eligibility=True,
        ),
        is_relevant_fn=_is_relevant_bal_jeevan_child_age,
        is_answered_fn=_is_answered_bal_jeevan_child_age,
        apply_answer_fn=_apply_bal_jeevan_child_age,
    ),

    "Q_APY_TAX_STATUS": QuestionDefinition(
        question=AdaptiveQuestion(
            question_id="Q_APY_TAX_STATUS",
            citizen_text="Are you an income tax payer?",
            help_text="Under Government of India rules effective 1st October 2022, citizens who are income tax assessees are not eligible to open new Atal Pension Yojana accounts.",
            answer_type=AnswerType.CHOICE,
            choices=[
                QuestionChoice(label="Yes, I pay income tax", value=True),
                QuestionChoice(label="No, I am not an income tax payer", value=False),
            ],
            target_model="profile",
            target_field="is_income_tax_payer",
            priority=QuestionPriority.STATUTORY_ELIGIBILITY,
            affected_schemes=["SOC_SEC_APY"],
            affects_eligibility=True,
        ),
        is_relevant_fn=_is_relevant_apy_tax_status,
        is_answered_fn=_is_answered_apy_tax_status,
        apply_answer_fn=_apply_apy_tax_status,
    ),

    # --------------------------------------------------------------------------
    # PRIORITY 2: MANDATORY FINANCIAL FEASIBILITY
    # --------------------------------------------------------------------------
    "Q_INVESTMENT_AMOUNT": QuestionDefinition(
        question=AdaptiveQuestion(
            question_id="Q_INVESTMENT_AMOUNT",
            citizen_text="Approximately how much lump-sum capital are you looking to invest?",
            help_text="Knowing your planned deposit amount helps check statutory minimums and maximums across schemes.",
            answer_type=AnswerType.CURRENCY,
            target_model="financial_profile",
            target_field="available_lump_sum_inr",
            priority=QuestionPriority.FINANCIAL_CAPACITY,
            affects_feasibility=True,
        ),
        is_relevant_fn=_is_relevant_investment_amount,
        is_answered_fn=_is_answered_investment_amount,
        apply_answer_fn=_apply_investment_amount,
    ),

    "Q_MONTHLY_CAPACITY": QuestionDefinition(
        question=AdaptiveQuestion(
            question_id="Q_MONTHLY_CAPACITY",
            citizen_text="How much can you comfortably invest on a recurring monthly basis?",
            help_text="Recurring deposit (RD) and pension schemes (APY) require fixed periodic monthly installments.",
            answer_type=AnswerType.CURRENCY,
            target_model="financial_profile",
            target_field="monthly_contribution_capacity_inr",
            priority=QuestionPriority.FINANCIAL_CAPACITY,
            affected_schemes=["PO_RD", "SOC_SEC_APY"],
            affects_feasibility=True,
        ),
        is_relevant_fn=_is_relevant_monthly_capacity,
        is_answered_fn=_is_answered_monthly_capacity,
        apply_answer_fn=_apply_monthly_capacity,
    ),

    "Q_EXISTING_POSTAL_HOLDINGS": QuestionDefinition(
        question=AdaptiveQuestion(
            question_id="Q_EXISTING_POSTAL_HOLDINGS",
            citizen_text="Do you already have money invested in any Post Office savings schemes?",
            help_text="Certain schemes like SCSS (₹30 Lakh limit) and PPF (₹1.5 Lakh/year limit) enforce statutory maximums across all your Post Office accounts.",
            answer_type=AnswerType.CHOICE,
            choices=[
                QuestionChoice(label="Yes, I have existing accounts", value=True),
                QuestionChoice(label="No, I do not have any existing accounts", value=False),
            ],
            target_model="financial_profile",
            target_field="existing_holdings",
            priority=QuestionPriority.FINANCIAL_CAPACITY,
            affected_schemes=["PO_SCSS", "PO_MIS", "PO_PPF", "PO_SSA"],
            affects_feasibility=True,
        ),
        is_relevant_fn=_is_relevant_existing_holdings,
        is_answered_fn=_is_answered_existing_holdings,
        apply_answer_fn=_apply_existing_holdings,
    ),

    # --------------------------------------------------------------------------
    # PRIORITY 4: OPTIONAL REFINEMENT & ALLOCATION INTENT
    # --------------------------------------------------------------------------
    "Q_INTENDED_POSTAL_ALLOCATION": QuestionDefinition(
        question=AdaptiveQuestion(
            question_id="Q_INTENDED_POSTAL_ALLOCATION",
            citizen_text="How much of this available capital would you like to consider investing through Post Office schemes?",
            help_text="If you want to allocate only a portion of your total available money to Post Office savings, specify that amount here.",
            answer_type=AnswerType.CURRENCY,
            target_model="financial_profile",
            target_field="intended_postal_allocation_inr",
            priority=QuestionPriority.OPTIONAL_REFINEMENT,
            affects_feasibility=False,
            is_optional=True,
        ),
        is_relevant_fn=_is_relevant_intended_postal_allocation,
        is_answered_fn=_is_answered_intended_postal_allocation,
        apply_answer_fn=_apply_intended_postal_allocation,
    ),

    # --------------------------------------------------------------------------
    # PRIORITY 3: SUITABILITY & RANKING
    # --------------------------------------------------------------------------
    "Q_REGULAR_INCOME_REQUIREMENT": QuestionDefinition(
        question=AdaptiveQuestion(
            question_id="Q_REGULAR_INCOME_REQUIREMENT",
            citizen_text="Do you need regular periodic income or payout from your investment?",
            help_text="Schemes like Monthly Income Scheme (MIS) and Senior Citizens' Savings Scheme (SCSS) pay out interest monthly or quarterly, whereas others compound until maturity.",
            answer_type=AnswerType.CHOICE,
            choices=[
                QuestionChoice(label="Yes, I need regular income payouts", value="YES"),
                QuestionChoice(label="No, lump sum at maturity is preferred", value="NO"),
                QuestionChoice(label="Not sure / Either is acceptable", value="UNKNOWN"),
            ],
            target_model="financial_profile",
            target_field="regular_income_requirement",
            priority=QuestionPriority.SUITABILITY_RANKING,
            affected_schemes=["PO_MIS", "PO_SCSS"],
            affects_ranking=True,
        ),
        is_relevant_fn=_is_relevant_regular_income,
        is_answered_fn=_is_answered_regular_income,
        apply_answer_fn=_apply_regular_income,
    ),

    "Q_LIQUIDITY_REQUIREMENT": QuestionDefinition(
        question=AdaptiveQuestion(
            question_id="Q_LIQUIDITY_REQUIREMENT",
            citizen_text="How important is it for you to be able to access or withdraw your money before maturity?",
            help_text="Some Post Office schemes allow early withdrawal or loans (high/medium liquidity), while others have strict lock-in periods (low liquidity).",
            answer_type=AnswerType.CHOICE,
            choices=[
                QuestionChoice(label="High - I may need access anytime", value="HIGH"),
                QuestionChoice(label="Medium - Occasional access or loan facility is sufficient", value="MEDIUM"),
                QuestionChoice(label="Low - I can comfortably lock in for the full tenure", value="LOW"),
            ],
            target_model="financial_profile",
            target_field="liquidity_requirement",
            priority=QuestionPriority.SUITABILITY_RANKING,
            affects_ranking=True,
        ),
        is_relevant_fn=_is_relevant_liquidity,
        is_answered_fn=_is_answered_liquidity,
        apply_answer_fn=_apply_liquidity,
    ),
}
