"""
DakNivesh - Financial Feasibility Engine (Phase 2.4)

Coordinates scheme-specific financial feasibility and headroom evaluation across
the 27 canonical postal schemes.
Strictly respects statutory candidate boundaries: statutorily ineligible schemes
are NEVER marked feasible.
"""

from typing import Dict, List, Optional, Union, Set
from pydantic import BaseModel

from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile
from src.dak_nivesh.citizen_domain.goals import CitizenGoal
from src.dak_nivesh.citizen_domain.citizen_financial_profile import CitizenFinancialProfile
from src.dak_nivesh.citizen_domain.financial_model import (
    CANONICAL_FINANCIAL_PROFILES,
    SchemeFinancialProfile,
    ProductType,
    ProductFamily,
)
from src.dak_nivesh.citizen_domain.eligibility_filter import CandidatePoolResult
from src.dak_nivesh.financial_feasibility.models import (
    FinancialFeasibilityStatus,
    FeasibilityReasonCode,
    SchemeFinancialFeasibility,
    FeasibilityEvaluationReport,
)
from src.dak_nivesh.financial_feasibility.evaluators import (
    evaluate_deposit_scheme,
    evaluate_recurring_scheme,
    evaluate_provident_fund_scheme,
    evaluate_insurance_scheme,
    evaluate_pension_scheme,
    evaluate_social_security_insurance,
)


class FinancialFeasibilityEngine:
    """
    Evaluates financial feasibility, statutory deposit caps, and headroom for postal schemes.
    Does NOT perform MCDM/TOPSIS ranking.
    Does NOT perform multi-scheme portfolio allocation.
    """

    def __init__(self, profiles: Optional[Dict[str, SchemeFinancialProfile]] = None):
        self._profiles = profiles or CANONICAL_FINANCIAL_PROFILES

    def evaluate_scheme(
        self,
        scheme_id: str,
        citizen: CitizenProfile,
        financial_profile: Optional[CitizenFinancialProfile] = None,
        goal: Optional[CitizenGoal] = None,
        is_statutorily_eligible: bool = True,
    ) -> SchemeFinancialFeasibility:
        """
        Evaluates financial feasibility and remaining headroom for a single scheme.
        If is_statutorily_eligible is False, the scheme is immediately returned as INFEASIBLE.
        """
        if scheme_id not in self._profiles:
            raise KeyError(f"Unrecognized canonical scheme_id '{scheme_id}'.")

        # 1. Statutory eligibility gate: ineligible schemes cannot be financially feasible
        if not is_statutorily_eligible:
            return SchemeFinancialFeasibility(
                scheme_id=scheme_id,
                status=FinancialFeasibilityStatus.INFEASIBLE,
                reason_codes=[FeasibilityReasonCode.STATUTORILY_INELIGIBLE],
                human_readable_reason=(
                    f"Scheme {scheme_id} is statutorily ineligible under postal rules and "
                    f"cannot be evaluated for financial feasibility."
                ),
                is_statutorily_eligible=False,
            )

        scheme = self._profiles[scheme_id]

        # 2. Dispatch to product-type-aware evaluator
        if scheme.product_type == ProductType.RECURRING_DEPOSIT:
            res = evaluate_recurring_scheme(scheme, citizen, financial_profile, goal)
        elif scheme.product_type == ProductType.PROVIDENT_FUND:
            res = evaluate_provident_fund_scheme(scheme, citizen, financial_profile, goal)
        elif (
            scheme.product_type in (ProductType.LIFE_INSURANCE, ProductType.ACCIDENT_INSURANCE)
            and scheme.family in (ProductFamily.POSTAL_LIFE_INSURANCE, ProductFamily.RURAL_POSTAL_LIFE_INSURANCE)
        ):
            res = evaluate_insurance_scheme(scheme, citizen, financial_profile, goal)
        elif scheme.product_type == ProductType.PENSION:
            res = evaluate_pension_scheme(scheme, citizen, financial_profile, goal)
        elif (
            scheme.product_type in (ProductType.SOCIAL_SECURITY_INSURANCE, ProductType.ACCIDENT_INSURANCE)
            and scheme.family == ProductFamily.SOCIAL_SECURITY
        ):
            res = evaluate_social_security_insurance(scheme, citizen, financial_profile, goal)
        else:
            # Term deposits, savings deposits, certificates, MIS, SCSS
            res = evaluate_deposit_scheme(scheme, citizen, financial_profile, goal)

        res.is_statutorily_eligible = True
        return res

    def evaluate_candidate_pool(
        self,
        candidate_schemes: Optional[Union[CandidatePoolResult, List[str], Dict[str, bool]]] = None,
        citizen: Optional[CitizenProfile] = None,
        financial_profile: Optional[CitizenFinancialProfile] = None,
        goal: Optional[CitizenGoal] = None,
    ) -> FeasibilityEvaluationReport:
        """
        Evaluates financial feasibility for all schemes in the candidate pool.
        """
        cit = citizen or CitizenProfile()
        eligible_set: Set[str] = set()
        ineligible_set: Set[str] = set()

        if candidate_schemes is None:
            # All 27 canonical schemes considered eligible by default
            eligible_set = set(self._profiles.keys())
        elif isinstance(candidate_schemes, CandidatePoolResult):
            eligible_set = {s.scheme_id for s in candidate_schemes.eligible_schemes}
            ineligible_set = {s.scheme_id for s in candidate_schemes.ineligible_schemes}
            # Undetermined schemes are evaluated as statutorily eligible for feasibility investigation
            eligible_set.update(s.scheme_id for s in candidate_schemes.unknown_schemes)
        elif isinstance(candidate_schemes, dict):
            for sid, is_el in candidate_schemes.items():
                if is_el:
                    eligible_set.add(sid)
                else:
                    ineligible_set.add(sid)
        elif isinstance(candidate_schemes, list):
            eligible_set = set(candidate_schemes)

        all_target_schemes = list(eligible_set | ineligible_set)
        if not all_target_schemes:
            all_target_schemes = list(self._profiles.keys())

        results: Dict[str, SchemeFinancialFeasibility] = {}
        for sid in all_target_schemes:
            if sid not in self._profiles:
                continue
            is_el = sid in eligible_set
            res = self.evaluate_scheme(
                scheme_id=sid,
                citizen=cit,
                financial_profile=financial_profile,
                goal=goal,
                is_statutorily_eligible=is_el,
            )
            results[sid] = res

        return FeasibilityEvaluationReport(
            results=results,
            evaluated_schemes_count=len(results),
            feasible_count=sum(1 for r in results.values() if r.status == FinancialFeasibilityStatus.FEASIBLE),
            infeasible_count=sum(1 for r in results.values() if r.status == FinancialFeasibilityStatus.INFEASIBLE),
            unknown_count=sum(1 for r in results.values() if r.status == FinancialFeasibilityStatus.UNKNOWN),
            not_modeled_count=sum(1 for r in results.values() if r.status == FinancialFeasibilityStatus.NOT_MODELED),
        )
