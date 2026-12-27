"""
Dak Nivesh: Hard Eligibility Filter.
Deterministic, tri-state eligibility evaluation layer for postal schemes.
Strictly segregates citizen information from policy facts.
Outputs structured SchemeEligibilityResult (ELIGIBLE, INELIGIBLE, UNKNOWN).
NO ranking, NO scoring, NO LLM hallucination.
"""
from enum import Enum
import json
import logging
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional, List, Dict, Any, Union

from pydantic import BaseModel, Field

from schemas.pydantic.source_models import ProvenanceCitation
from schemas.pydantic.citizen_models import CitizenProfileDomain, CitizenProfileAttributes
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.knowledge.policy_state import PolicyQueryState, RuleResultStatus
from src.dak_nivesh.knowledge.rule_evaluator import DeterministicRuleEvaluator
from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile
from src.dak_nivesh.citizen_domain.belief_state import CitizenBeliefState, BeliefStatus

logger = logging.getLogger("dak_nivesh.citizen_domain.eligibility_filter")


class EligibilityStatus(str, Enum):
    ELIGIBLE = "ELIGIBLE"
    INELIGIBLE = "INELIGIBLE"
    UNKNOWN = "UNKNOWN"


class RuleEvaluationDetail(BaseModel):
    """Detailed result of a single evaluated statutory rule."""
    rule_code: str
    status: RuleResultStatus
    explanation: str
    missing_attributes: List[str] = Field(default_factory=list)
    provenance: Optional[ProvenanceCitation] = None


class SchemeEligibilityResult(BaseModel):
    """
    Structured outcome of deterministic eligibility filtering for a scheme.
    Guarantees full explainability and statutory citation.
    Preserves clear epistemic status: CONFIRMED ELIGIBLE, PROVISIONALLY ELIGIBLE, UNKNOWN, or INELIGIBLE.
    """
    scheme_id: str
    scheme_name: str
    category_id: Optional[str] = None
    status: EligibilityStatus
    is_provisionally_eligible: bool = Field(
        default=False,
        description="True if eligibility is provisional based on unverified assumptions (e.g. unspecified residency)"
    )
    requires_verification: bool = Field(
        default=False,
        description="True if statutory KYC or document verification is required before account opening"
    )
    reasons: List[str] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    invalid_information: List[str] = Field(default_factory=list)
    evaluated_rules: List[RuleEvaluationDetail] = Field(default_factory=list)
    provenance: List[ProvenanceCitation] = Field(default_factory=list)
    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    as_of_policy_date: date


class CandidatePoolResult(BaseModel):
    """
    Structured outcome of evaluating the complete 27-scheme candidate pool.
    Strictly partitions schemes into ELIGIBLE, INELIGIBLE, and UNKNOWN.
    Enforces true mandatory feasibility (statutory min/max amounts) when provided.
    Preserves truthful distinction between confirmed and provisional eligibility.
    """
    as_of_policy_date: date
    total_schemes_evaluated: int = 27
    candidate_pool: List[SchemeEligibilityResult] = Field(default_factory=list)
    eligible_schemes: List[SchemeEligibilityResult] = Field(default_factory=list)
    confirmed_eligible_schemes: List[SchemeEligibilityResult] = Field(default_factory=list)
    provisionally_eligible_schemes: List[SchemeEligibilityResult] = Field(default_factory=list)
    ineligible_schemes: List[SchemeEligibilityResult] = Field(default_factory=list)
    unknown_schemes: List[SchemeEligibilityResult] = Field(default_factory=list)
    infeasible_schemes: List[SchemeEligibilityResult] = Field(default_factory=list)
    all_schemes: List[SchemeEligibilityResult] = Field(default_factory=list)
    summary_reasons: Dict[str, str] = Field(default_factory=dict)


class EligibilityFilter:
    """
    Deterministic eligibility filtering engine.
    Takes citizen belief state and evaluates against active statutory rules.
    Operates strictly read-only on the policy knowledge base.
    """

    def __init__(
        self,
        repository: Optional[PolicyRepository] = None,
        engine: Optional[TemporalPolicyEngine] = None,
        schemes_master_path: Optional[Path] = None
    ):
        if repository is None and engine is None:
            raise ValueError("EligibilityFilter requires either a PolicyRepository or TemporalPolicyEngine")

        if engine is not None:
            self.engine = engine
            self.repository = engine.repository
        else:
            self.repository = repository
            self.engine = TemporalPolicyEngine(repository=repository)

        self.schemes_master_path = schemes_master_path or Path("data/seed_placeholders/schemes_master.json")
        self._schemes_cache: Dict[str, Dict[str, Any]] = self._load_schemes_master()

    def _load_schemes_master(self) -> Dict[str, Dict[str, Any]]:
        """Loads canonical 27 schemes metadata."""
        if self.schemes_master_path.exists():
            try:
                with open(self.schemes_master_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return {item["scheme_id"]: item for item in data}
            except Exception as e:
                logger.warning(f"Failed to load schemes master from {self.schemes_master_path}: {e}")
        return {}

    def _normalize_belief_state(
        self,
        citizen: Union[CitizenBeliefState, CitizenProfile, CitizenProfileDomain, Dict[str, Any]]
    ) -> CitizenBeliefState:
        """Converts any supported citizen context into a strongly validated CitizenBeliefState."""
        if isinstance(citizen, CitizenBeliefState):
            return citizen
        elif isinstance(citizen, CitizenProfile):
            return CitizenBeliefState.from_profile(citizen)
        elif isinstance(citizen, CitizenProfileDomain):
            return CitizenBeliefState.from_domain(citizen)
        elif isinstance(citizen, dict):
            return CitizenBeliefState.from_dict(citizen)
        else:
            raise TypeError(f"Unsupported citizen context type: {type(citizen).__name__}")

    def evaluate_scheme(
        self,
        citizen: Union[CitizenBeliefState, CitizenProfile, CitizenProfileDomain, Dict[str, Any]],
        scheme_id: str,
        as_of_date: date,
        investment_amount: Optional[float] = None,
        existing_investments: Optional[List[Any]] = None,
    ) -> SchemeEligibilityResult:
        """
        Evaluates a citizen's eligibility for a single scheme as of a specific date.
        Strictly deterministic, zero hallucination, Kleene tri-state logic.
        Enforces true mandatory feasibility (statutory min/max amounts) if supplied.
        """
        belief_state = self._normalize_belief_state(citizen)
        scheme_meta = self._schemes_cache.get(scheme_id, {})
        scheme_name = scheme_meta.get("name", scheme_id)
        category_id = scheme_meta.get("category_id")

        # 1. Discover all rule codes for this scheme in the repository
        registered_rule_codes = [
            r_code for (s_id, r_code) in self.repository._rules_by_code.keys()
            if s_id == scheme_id
        ]

        # 2. Evaluate active verified rules through TemporalPolicyEngine
        rule_eval_details: List[RuleEvaluationDetail] = []
        citations: List[ProvenanceCitation] = []
        all_missing_attrs: List[str] = []
        all_invalid_attrs: List[str] = []
        ineligible_reasons: List[str] = []
        unknown_reasons: List[str] = []

        for r_code in registered_rule_codes:
            query_res = self.engine.get_rule(scheme_id, r_code, as_of_date)
            if query_res.state == PolicyQueryState.FOUND and query_res.rule:
                rule_rec = query_res.rule
                prov = query_res.provenance
                if prov:
                    citations.append(prov)

                # Deterministic rule evaluation
                eval_res = DeterministicRuleEvaluator.evaluate_rule(
                    rule_record=rule_rec,
                    citizen_context=belief_state.get_evaluation_context(),
                    as_of_date=as_of_date,
                    provenance=prov
                )

                # Map missing attributes and check if any were actually INVALID
                missing_for_rule: List[str] = []
                for attr in eval_res.missing_attributes:
                    if belief_state.is_invalid(attr):
                        all_invalid_attrs.append(attr)
                    missing_for_rule.append(attr)
                    if attr not in all_missing_attrs:
                        all_missing_attrs.append(attr)

                rule_eval_details.append(RuleEvaluationDetail(
                    rule_code=r_code,
                    status=eval_res.result,
                    explanation=eval_res.explanation,
                    missing_attributes=missing_for_rule,
                    provenance=prov
                ))

                if eval_res.result == RuleResultStatus.FALSE:
                    ineligible_reasons.append(f"Failed [{r_code}]: {eval_res.explanation}")
                elif eval_res.result == RuleResultStatus.UNKNOWN:
                    unknown_reasons.append(f"Undetermined [{r_code}]: {eval_res.explanation}")

        # 3. Determine Scheme Status
        is_nri = belief_state.is_known("is_resident_indian") and belief_state.get("is_resident_indian") is False

        if rule_eval_details:
            # Scheme has statutory rules registered
            if is_nri and (scheme_id.startswith("PO_") or scheme_id.startswith("PLI_") or scheme_id.startswith("RPLI_")):
                nri_reason = "Non-Resident Indians (NRIs) are prohibited from opening new accounts/policies under Government Savings and Postal Life Insurance Rules."
                if nri_reason not in ineligible_reasons:
                    ineligible_reasons.append(nri_reason)

            # PLI occupation restriction (POLI Rules 2011 Rule 2)
            # Proposer must be government, defense, public sector, or accredited professional personnel.
            if scheme_id.startswith("PLI_"):
                if belief_state.is_known("occupation_category"):
                    occ = str(belief_state.get("occupation_category")).upper()
                    if occ in ["PRIVATE", "SELF_EMPLOYED", "FARMER", "OTHER"]:
                        occ_reason = f"Postal Life Insurance (PLI) is restricted to government, defense, public sector, and accredited professional personnel under POLI Rules 2011. Occupation '{occ}' is ineligible (Rural residents may apply for RPLI)."
                        if occ_reason not in ineligible_reasons:
                            ineligible_reasons.append(occ_reason)

            # Bal Jeevan Bima child requirement (POLI Rules 2011 Section 2 / RPLI Rules 2011)
            # Must have a living dependent child between 5 and 20 years of age.
            if scheme_id in ("PLI_BAL_JEEVAN_BIMA", "RPLI_BAL_JEEVAN_BIMA"):
                has_ch = belief_state.get("has_children") if belief_state.is_known("has_children") else None
                # Collect all known child ages
                declared_ages: List[int] = []
                for attr in ["child_age_years", "girl_child_age_years"]:
                    if belief_state.is_known(attr) and belief_state.get(attr) is not None:
                        declared_ages.append(int(belief_state.get(attr)))
                for attr in ["children_ages", "girl_children_ages"]:
                    if belief_state.is_known(attr) and belief_state.get(attr):
                        declared_ages.extend([int(a) for a in belief_state.get(attr)])
                declared_ages = list(dict.fromkeys(declared_ages))

                if has_ch is False:
                    no_child_reason = "Bal Jeevan Bima (Children Policy) requires an eligible child aged between 5 and 20 years. Citizen has explicitly declared having no children."
                    if no_child_reason not in ineligible_reasons:
                        ineligible_reasons.append(no_child_reason)
                elif declared_ages:
                    valid_child_ages = [a for a in declared_ages if 5 <= a <= 20]
                    if not valid_child_ages:
                        child_age_reason = (
                            f"Under Post Office Life Insurance Rules, Bal Jeevan Bima requires a child aged between 5 and 20 years. "
                            f"Declared child age(s) ({', '.join(map(str, declared_ages))}) fall outside this statutory range."
                        )
                        if child_age_reason not in ineligible_reasons:
                            ineligible_reasons.append(child_age_reason)
                else:
                    # Child information completely missing: do not treat as having qualifying child
                    missing_child_reason = "Bal Jeevan Bima is a Children Policy requiring a qualifying child aged between 5 and 20 years. Child information is unspecified."
                    if missing_child_reason not in unknown_reasons:
                        unknown_reasons.append(missing_child_reason)
                    if "child_age_years" not in all_missing_attrs:
                        all_missing_attrs.append("child_age_years")

            # Sukanya Samriddhi Account (SSA) beneficiary and guardian requirements
            if scheme_id == "PO_SSA":
                # Guardian must be adult >= 18 under Rule 3(1), SSA Rules 2019
                if belief_state.is_known("age_years"):
                    guardian_age = belief_state.get("age_years")
                    if guardian_age is not None and guardian_age < 18:
                        guardian_reason = (
                            f"Sukanya Samriddhi Account must be opened by a natural or legal guardian aged 18 or above "
                            f"(Rule 3(1), SSA Rules 2019). Applicant age {guardian_age} is a minor."
                        )
                        if guardian_reason not in ineligible_reasons:
                            ineligible_reasons.append(guardian_reason)

                # Check if citizen explicitly declared having no children or having no girl child
                has_ch = belief_state.get("has_children") if belief_state.is_known("has_children") else None
                has_gc = belief_state.get("has_girl_child") if belief_state.is_known("has_girl_child") else None

                if has_ch is False:
                    no_child_reason = (
                        "Sukanya Samriddhi Account requires an eligible girl child beneficiary aged 10 or below. "
                        "Citizen has explicitly declared having no children."
                    )
                    if no_child_reason not in ineligible_reasons:
                        ineligible_reasons.append(no_child_reason)
                elif has_gc is False:
                    no_girl_child_reason = (
                        "Sukanya Samriddhi Account requires an eligible girl child beneficiary aged 10 or below. "
                        "Citizen has explicitly declared having no girl child."
                    )
                    if no_girl_child_reason not in ineligible_reasons:
                        ineligible_reasons.append(no_girl_child_reason)

        else:
            # Scheme has NO scheme-specific restrictive AST rules registered
            # Under Government Savings Promotion General Rules, 2018 (G.S.R. 1213(E)):
            # General accounts can be opened by resident Indian citizens.
            if is_nri:
                ineligible_reasons.append("Non-Resident Indians (NRIs) are prohibited from opening new accounts under Government Savings Promotion General Rules, 2018.")

        # 4. Mandatory Feasibility Constraints (if information is explicitly supplied)
        if investment_amount is not None:
            min_dep = None
            for key in ["min_deposit_initial", "min_deposit_annual", "min_deposit_monthly", "min_deposit", "annual_premium_amount"]:
                p_res = self.engine.get_parameter(scheme_id, key, as_of_date)
                if p_res.state == PolicyQueryState.FOUND and p_res.value is not None:
                    min_dep = float(p_res.value)
                    break

            if min_dep is not None and investment_amount < min_dep:
                ineligible_reasons.append(
                    f"Investment amount INR {investment_amount:,.2f} is below mandatory statutory minimum deposit of INR {min_dep:,.2f}."
                )

            max_dep = None
            for key in ["max_deposit_limit", "max_deposit_single", "max_deposit_annual"]:
                p_res = self.engine.get_parameter(scheme_id, key, as_of_date)
                if p_res.state == PolicyQueryState.FOUND and p_res.value is not None:
                    max_dep = float(p_res.value)
                    break

            if max_dep is not None and investment_amount > max_dep:
                ineligible_reasons.append(
                    f"Investment amount INR {investment_amount:,.2f} exceeds mandatory statutory maximum ceiling of INR {max_dep:,.2f}."
                )

        if existing_investments:
            for inv in existing_investments:
                inv_scheme = (
                    getattr(inv, "scheme_code", None)
                    or getattr(inv, "scheme_id", None)
                    or (inv.get("scheme_code") if isinstance(inv, dict) else (inv.get("scheme_id") if isinstance(inv, dict) else None))
                )
                if inv_scheme and (inv_scheme == scheme_id or inv_scheme in scheme_id):
                    max_dep = None
                    for key in ["max_deposit_limit", "max_deposit_single", "max_deposit_annual"]:
                        p_res = self.engine.get_parameter(scheme_id, key, as_of_date)
                        if p_res.state == PolicyQueryState.FOUND and p_res.value is not None:
                            max_dep = float(p_res.value)
                            break
                    if max_dep is not None:
                        existing_bal = float(
                            getattr(inv, "cumulative_balance_inr", 0.0)
                            if hasattr(inv, "cumulative_balance_inr")
                            else (inv.get("cumulative_balance_inr", 0.0) if isinstance(inv, dict) else 0.0)
                        )
                        existing_annual = float(
                            getattr(inv, "existing_annual_deposit_inr", 0.0)
                            if hasattr(inv, "existing_annual_deposit_inr")
                            else (inv.get("existing_annual_deposit_inr", 0.0) if isinstance(inv, dict) else 0.0)
                        )
                        curr_existing = max(existing_bal, existing_annual)
                        new_amt = float(investment_amount or 0.0)
                        if curr_existing + new_amt > max_dep:
                            ineligible_reasons.append(
                                f"Total investment across existing deposits (INR {curr_existing:,.2f}) and proposed deposit (INR {new_amt:,.2f}) exceeds mandatory statutory ceiling of INR {max_dep:,.2f}."
                            )

        # 5. Determine Scheme Status and Epistemic Residency Classification
        is_residency_unspecified = (not belief_state.is_known("is_resident_indian")) or (belief_state.get("is_resident_indian") is None)
        is_domestic_only_scheme = scheme_id.startswith("PO_") or scheme_id.startswith("PLI_") or scheme_id.startswith("RPLI_")

        is_provisionally_eligible = False
        requires_verification = False

        if is_domestic_only_scheme:
            # Separate unknown reasons into residency vs non-residency (substantive)
            residency_unknown_reasons = [
                r for r in unknown_reasons if "RESIDENT_CITIZEN" in r or "is_resident_indian" in r
            ]
            substantive_unknown_reasons = [
                r for r in unknown_reasons if r not in residency_unknown_reasons
            ]

            if ineligible_reasons:
                final_status = EligibilityStatus.INELIGIBLE
                reasons = ineligible_reasons
            elif substantive_unknown_reasons:
                final_status = EligibilityStatus.UNKNOWN
                reasons = substantive_unknown_reasons + (residency_unknown_reasons if is_residency_unspecified else [])
            else:
                # Substantive statutory conditions satisfied
                final_status = EligibilityStatus.ELIGIBLE
                if is_residency_unspecified:
                    is_provisionally_eligible = True
                    requires_verification = True
                    reasons = [
                        "Provisional eligibility: Citizen residency is unspecified "
                        "(assumed resident Indian for initial screening; statutory KYC verification required before account opening)."
                    ]
                    if "is_resident_indian" not in all_missing_attrs:
                        all_missing_attrs.append("is_resident_indian")
                else:
                    is_provisionally_eligible = False
                    requires_verification = False
                    reasons = ["All statutory eligibility conditions confirmed."]
        else:
            # General / Social Security schemes
            if ineligible_reasons:
                final_status = EligibilityStatus.INELIGIBLE
                reasons = ineligible_reasons
            elif unknown_reasons:
                final_status = EligibilityStatus.UNKNOWN
                reasons = unknown_reasons
            else:
                final_status = EligibilityStatus.ELIGIBLE
                reasons = ["All statutory eligibility conditions confirmed."]

        # Deduplicate missing and invalid lists
        clean_missing = list(dict.fromkeys(all_missing_attrs))
        clean_invalid = list(dict.fromkeys(all_invalid_attrs))

        return SchemeEligibilityResult(
            scheme_id=scheme_id,
            scheme_name=scheme_name,
            category_id=category_id,
            status=final_status,
            is_provisionally_eligible=is_provisionally_eligible,
            requires_verification=requires_verification,
            reasons=reasons,
            missing_information=clean_missing,
            invalid_information=clean_invalid,
            evaluated_rules=rule_eval_details,
            provenance=citations,
            as_of_policy_date=as_of_date
        )

    def evaluate_all_schemes(
        self,
        citizen: Union[CitizenBeliefState, CitizenProfile, CitizenProfileDomain, Dict[str, Any]],
        as_of_date: date,
        investment_amount: Optional[float] = None,
        existing_investments: Optional[List[Any]] = None,
    ) -> List[SchemeEligibilityResult]:
        """
        Evaluates eligibility across all 27 canonical schemes.
        Guarantees deterministic order and consistent output.
        """
        belief_state = self._normalize_belief_state(citizen)
        results: List[SchemeEligibilityResult] = []

        # If cache is populated, iterate over canonical schemes in order
        if self._schemes_cache:
            scheme_ids = list(self._schemes_cache.keys())
        else:
            # Fallback to unique scheme IDs known in repository
            scheme_ids = sorted(list(set(s_id for (s_id, _) in self.repository._rules_by_code.keys())))

        for s_id in scheme_ids:
            res = self.evaluate_scheme(
                citizen=belief_state,
                scheme_id=s_id,
                as_of_date=as_of_date,
                investment_amount=investment_amount,
                existing_investments=existing_investments,
            )
            results.append(res)

        return results

    def evaluate_candidate_pool(
        self,
        citizen: Union[CitizenBeliefState, CitizenProfile, CitizenProfileDomain, Dict[str, Any]],
        as_of_date: Optional[date] = None,
        investment_amount: Optional[float] = None,
        existing_investments: Optional[List[Any]] = None,
    ) -> CandidatePoolResult:
        """
        Evaluates hard statutory eligibility and true mandatory feasibility across all 27 canonical schemes.
        Strictly partitions results into eligible_schemes, ineligible_schemes, and unknown_schemes.
        Guarantees zero suitability or preference filter contamination.
        """
        as_of = as_of_date or date.today()
        all_results = self.evaluate_all_schemes(
            citizen=citizen,
            as_of_date=as_of,
            investment_amount=investment_amount,
            existing_investments=existing_investments,
        )

        eligible: List[SchemeEligibilityResult] = []
        confirmed: List[SchemeEligibilityResult] = []
        provisional: List[SchemeEligibilityResult] = []
        ineligible: List[SchemeEligibilityResult] = []
        unknown: List[SchemeEligibilityResult] = []
        infeasible: List[SchemeEligibilityResult] = []
        summaries: Dict[str, str] = {}

        for res in all_results:
            summaries[res.scheme_id] = "; ".join(res.reasons) if res.reasons else res.status.value
            if res.status == EligibilityStatus.ELIGIBLE:
                eligible.append(res)
                if res.is_provisionally_eligible or res.requires_verification:
                    provisional.append(res)
                else:
                    confirmed.append(res)
            elif res.status == EligibilityStatus.INELIGIBLE:
                if any("mandatory statutory" in r for r in res.reasons) and not any(
                    "prohibited" in r or "Failed [" in r or "restricted" in r or "requires" in r
                    for r in res.reasons
                ):
                    infeasible.append(res)
                ineligible.append(res)
            else:
                unknown.append(res)

        infeasible_ids = {inf.scheme_id for inf in infeasible}
        candidate_pool = [s for s in eligible if s.scheme_id not in infeasible_ids]

        return CandidatePoolResult(
            as_of_policy_date=as_of,
            total_schemes_evaluated=len(all_results),
            candidate_pool=candidate_pool,
            eligible_schemes=eligible,
            confirmed_eligible_schemes=confirmed,
            provisionally_eligible_schemes=provisional,
            ineligible_schemes=ineligible,
            unknown_schemes=unknown,
            infeasible_schemes=infeasible,
            all_schemes=all_results,
            summary_reasons=summaries,
        )

    # Alias as requested in prompt section 9
    evaluate_all_27_schemes = evaluate_candidate_pool


def evaluate_all_27_schemes(
    citizen: Union[CitizenBeliefState, CitizenProfile, CitizenProfileDomain, Dict[str, Any]],
    as_of_date: Optional[date] = None,
    repository: Optional[PolicyRepository] = None,
    engine: Optional[TemporalPolicyEngine] = None,
    investment_amount: Optional[float] = None,
    existing_investments: Optional[List[Any]] = None,
) -> CandidatePoolResult:
    """
    Module-level convenience function to evaluate all 27 canonical schemes into a CandidatePoolResult.
    """
    filter_engine = EligibilityFilter(repository=repository, engine=engine)
    return filter_engine.evaluate_candidate_pool(
        citizen=citizen,
        as_of_date=as_of_date,
        investment_amount=investment_amount,
        existing_investments=existing_investments,
    )
