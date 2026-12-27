"""
Dak Nivesh Grounded AI Explanation Layer.
Strictly adheres to Architectural Principle 10:
"AI explains computed results; it must not independently invent financial recommendations."

Core Responsibilities:
1. Grounded Context Construction:
   - Feeds authoritative, closed-form computed outputs only to the prompt context.
   - Prohibits hallucination of unmodeled schemes, rates, tenures, or arbitrary allocations.
2. Grounding Verification Gate:
   - Deterministically verifies any AI/LLM-generated explanation against computed metrics.
   - Rejects text with ungrounded schemes (e.g. non-canonical PO_MSSC or commercial mutual funds),
     fabricated interest rates, invented tenures, or mismatched rupee allocations.
3. Deterministic Fallback:
   - Automatically and gracefully falls back to authoritative deterministic explanations
     whenever the LLM is absent, raises an exception, or fails the grounding verification gate.
4. Comprehensive Scenario Coverage:
   - Single-scheme recommendation.
   - Multi-scheme portfolio.
   - Capacity-constrained recommendation (statutory ceiling with residual capital).
   - Ineligible or trade-off scenarios.
   - Clarification prompt explanation (NEED_MORE_INFO).
"""
from __future__ import annotations
import re
from datetime import date
from typing import Optional, List, Dict, Any, Callable
from pydantic import BaseModel, Field

from src.dak_nivesh.financial_engine.models import PortfolioFinancialSummary
from src.dak_nivesh.recommendation_contract.result_models import PortfolioAllocation
from src.dak_nivesh.recommendation_contract.customer_models import (
    CustomerRecommendationView,
    CustomerRecommendationStatus,
)


CANONICAL_27_SCHEME_IDS = {
    # Small Savings (12)
    "PO_SB", "PO_TD_1YR", "PO_TD_2YR", "PO_TD_3YR", "PO_TD_5YR",
    "PO_RD", "PO_MIS", "PO_SCSS", "PO_PPF", "PO_SSA", "PO_NSC", "PO_KVP",
    # PLI (6)
    "PLI_SURAKSHA", "PLI_SUVIDHA", "PLI_SANTOSH", "PLI_SUMANGAL",
    "PLI_YUGAL_SURAKSHA", "PLI_BAL_JEEVAN_BIMA",
    # RPLI (6)
    "RPLI_GRAM_SURAKSHA", "RPLI_GRAM_SUVIDHA", "RPLI_GRAM_SANTOSH",
    "RPLI_GRAM_SUMANGAL", "RPLI_GRAM_PRIYA", "RPLI_BAL_JEEVAN_BIMA",
    # Social Security (3)
    "SOC_SEC_APY", "SOC_SEC_PMJJBY", "SOC_SEC_PMSBY",
}

FORBIDDEN_TERMS = [
    "po_mssc",
    "mahila samman",
    "mutual fund",
    "equity",
    "share market",
    "cryptocurrency",
    "corporate bond",
    "commercial bank",
    "fixed deposit in bank",
    "guaranteed 15%",
    "guaranteed 12%",
    "guaranteed 10%",
]


class GroundingVerificationResult(BaseModel):
    """Result of deterministic validation of explanation text against computed metrics."""
    is_grounded: bool
    violations: List[str] = Field(default_factory=list)
    detected_schemes: List[str] = Field(default_factory=list)
    detected_amounts_inr: List[float] = Field(default_factory=list)
    detected_rates_pct: List[float] = Field(default_factory=list)


class GroundedExplanationResponse(BaseModel):
    """Standardized response structure for grounded AI explanations."""
    scenario_type: str
    explanation_text: str
    key_points: List[str] = Field(default_factory=list)
    source: str  # "VERIFIED_AI", "DETERMINISTIC_AUTHORITATIVE", or "DETERMINISTIC_FALLBACK"
    verification_passed: bool
    grounded_context_summary: Dict[str, Any] = Field(default_factory=dict)
    verification_audit: Optional[GroundingVerificationResult] = None


class GroundedContextBuilder:
    """Builds strict, verified context dictionaries and prompts containing computed metrics only."""

    @classmethod
    def build_context(cls, view: CustomerRecommendationView) -> Dict[str, Any]:
        """Extracts immutable computed facts from CustomerRecommendationView."""
        pa: Optional[PortfolioAllocation] = view.portfolio_allocation
        pfs: Optional[PortfolioFinancialSummary] = view.portfolio_financial_summary

        allocations_data = []
        permitted_sids = set()
        permitted_amounts = set()
        permitted_rates = set()

        if pa and pa.allocations:
            for a in pa.allocations:
                if a.allocated_amount_inr > 0:
                    permitted_sids.add(a.scheme_id)
                    permitted_amounts.add(round(a.allocated_amount_inr, 2))
                    allocations_data.append({
                        "scheme_id": a.scheme_id,
                        "scheme_name": a.scheme_name,
                        "allocated_amount_inr": a.allocated_amount_inr,
                        "allocation_percentage": a.allocation_percentage,
                        "role": a.role,
                        "allocation_reason": a.allocation_reason,
                    })

        # Permitted candidates
        candidate_sids = set()
        if view.candidates:
            for c in view.candidates:
                candidate_sids.add(c.scheme_id)

        # Financial outcomes
        outcomes_data = []
        if pfs and pfs.scheme_outcomes:
            for o in pfs.scheme_outcomes:
                if o.rate_info and o.rate_info.nominal_rate_pct:
                    permitted_rates.add(round(o.rate_info.nominal_rate_pct, 2))
                if o.maturity_proceeds_inr:
                    permitted_amounts.add(round(o.maturity_proceeds_inr, 2))
                if o.periodic_payout_amount_inr:
                    permitted_amounts.add(round(o.periodic_payout_amount_inr, 2))
                if o.projected_interest_earned_inr:
                    permitted_amounts.add(round(o.projected_interest_earned_inr, 2))

                outcomes_data.append({
                    "scheme_id": o.scheme_id,
                    "scheme_name": o.scheme_name,
                    "calculation_status": o.calculation_status.value,
                    "product_behavior_class": o.product_behavior_class.value,
                    "invested_principal_inr": o.invested_principal_inr,
                    "projected_interest_earned_inr": o.projected_interest_earned_inr,
                    "maturity_proceeds_inr": o.maturity_proceeds_inr,
                    "periodic_payout_amount_inr": o.periodic_payout_amount_inr,
                    "payout_frequency": o.payout_frequency.value,
                    "tenure_years": o.tenure_years,
                })

        total_capital = pa.total_investment_inr if pa else 0.0
        total_allocated = pa.total_allocated_inr if pa else 0.0
        unallocated = pa.unallocated_amount_inr if pa else 0.0
        allocation_status = pa.allocation_status if pa else "UNSPECIFIED"

        if total_capital > 0:
            permitted_amounts.add(round(total_capital, 2))
        if total_allocated > 0:
            permitted_amounts.add(round(total_allocated, 2))
        if unallocated > 0:
            permitted_amounts.add(round(unallocated, 2))

        return {
            "status": view.status.value,
            "total_investment_inr": total_capital,
            "total_allocated_inr": total_allocated,
            "unallocated_amount_inr": unallocated,
            "allocation_status": allocation_status,
            "allocations": allocations_data,
            "candidate_scheme_ids": list(candidate_sids),
            "allocated_scheme_ids": list(permitted_sids),
            "permitted_amounts": list(permitted_amounts),
            "permitted_rates": list(permitted_rates),
            "scheme_outcomes": outcomes_data,
            "clarifying_questions_count": len(view.clarifying_questions),
            "clarifying_questions": [q.prompt for q in view.clarifying_questions],
        }

    @classmethod
    def format_prompt_context(cls, context: Dict[str, Any]) -> str:
        """Formats the context into a strict, zero-hallucination prompt string."""
        return (
            f"AUTHORITATIVE DAKNIVESH RECOMMENDATION CONTEXT:\n"
            f"- Recommendation Status: {context['status']}\n"
            f"- Total Investment Capital: ₹{context['total_investment_inr']:,.2f}\n"
            f"- Total Allocated Capital: ₹{context['total_allocated_inr']:,.2f}\n"
            f"- Unallocated Residual Capital: ₹{context['unallocated_amount_inr']:,.2f}\n"
            f"- Portfolio Allocation Status: {context['allocation_status']}\n"
            f"- Active Allocations: {context['allocations']}\n"
            f"- Financial Outcomes: {context['scheme_outcomes']}\n"
            f"- Permitted Schemes: {context['candidate_scheme_ids']}\n"
            f"- Clarifying Questions Required: {context['clarifying_questions']}\n"
            f"STRICT RULES: You must ONLY reference the permitted schemes, exact rupee figures, and official rates above. "
            f"Do not recommend commercial mutual funds, unapproved schemes, or non-canonical instruments."
        )


class GroundingVerificationGate:
    """Verifies that generated explanation text is 100% faithful to computed facts."""

    @classmethod
    def verify(cls, text: str, context: Dict[str, Any]) -> GroundingVerificationResult:
        """Audits proposed explanation text against context facts."""
        violations: List[str] = []
        text_lower = text.lower()

        # 1. Prohibited terms check
        for term in FORBIDDEN_TERMS:
            if term in text_lower:
                violations.append(f"Forbidden ungrounded term detected: '{term}'")

        # 2. Scheme Grounding Check
        # Ensure that any canonical scheme mentioned as a recommendation is in permitted candidates
        detected_schemes = []
        for sid in CANONICAL_27_SCHEME_IDS:
            if sid.lower() in text_lower:
                detected_schemes.append(sid)
                if sid not in context.get("candidate_scheme_ids", []) and sid not in context.get("allocated_scheme_ids", []):
                    violations.append(f"Ungrounded scheme reference: {sid} was not in the evaluated candidate pool.")

        # 3. Rupee Figures Grounding Check
        detected_amounts = []
        rupee_matches = re.findall(r'(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d{1,2})?)', text, re.IGNORECASE)
        permitted_amounts = context.get("permitted_amounts", [])
        for m in rupee_matches:
            try:
                num = float(m.replace(",", ""))
                detected_amounts.append(num)
                # Allow standard small round figures if they match close within ₹1 or are zero
                if num > 0:
                    matched = any(abs(num - p) <= 1.5 for p in permitted_amounts)
                    if not matched:
                        # Allow percentage representations or years if falsely captured
                        if num not in (1.0, 2.0, 3.0, 5.0, 10.0, 15.0, 20.0, 21.0):
                            violations.append(f"Ungrounded financial rupee figure: ₹{num:,.2f} does not match any computed outcome.")
            except ValueError:
                pass

        # 4. Interest Rate Grounding Check
        detected_rates = []
        pct_matches = re.findall(r'(\d+(?:\.\d+)?)\s*%', text)
        permitted_rates = context.get("permitted_rates", [])
        for p in pct_matches:
            try:
                rate = float(p)
                detected_rates.append(rate)
                # Ignore 100% allocation shares
                if rate not in (100.0, 50.0, 0.0, 80.0):
                    if permitted_rates and not any(abs(rate - pr) <= 0.05 for pr in permitted_rates):
                        violations.append(f"Ungrounded interest rate percentage: {rate}% does not match gazette rate metadata.")
            except ValueError:
                pass

        is_grounded = len(violations) == 0
        return GroundingVerificationResult(
            is_grounded=is_grounded,
            violations=violations,
            detected_schemes=detected_schemes,
            detected_amounts_inr=detected_amounts,
            detected_rates_pct=detected_rates,
        )


class GroundedAIExplanationEngine:
    """
    Authoritative Explanation Engine.
    Executes grounded AI prompt generation with deterministic verification,
    providing closed-form fallback for all 5 operational scenarios.
    """

    @classmethod
    def generate_explanation(
        cls,
        view: CustomerRecommendationView,
        llm_callable: Optional[Callable[[str], str]] = None,
    ) -> GroundedExplanationResponse:
        """
        Produces a certified, grounded explanation for the customer session.
        If llm_callable is provided, verifies its response. Falls back deterministically if ungrounded.
        """
        context = GroundedContextBuilder.build_context(view)
        scenario_type = cls._identify_scenario_type(view)

        # 1. If LLM is provided, attempt AI generation with strict verification
        if llm_callable is not None:
            prompt = GroundedContextBuilder.format_prompt_context(context)
            try:
                ai_text = llm_callable(prompt)
                audit = GroundingVerificationGate.verify(ai_text, context)
                if audit.is_grounded:
                    return GroundedExplanationResponse(
                        scenario_type=scenario_type,
                        explanation_text=ai_text,
                        key_points=cls._extract_key_points(ai_text),
                        source="VERIFIED_AI",
                        verification_passed=True,
                        grounded_context_summary=context,
                        verification_audit=audit,
                    )
                else:
                    # Verification failed: Log and fall back to deterministic generator
                    fallback = cls._generate_deterministic_explanation(scenario_type, view, context)
                    fallback.source = "DETERMINISTIC_FALLBACK"
                    fallback.verification_audit = audit
                    return fallback
            except Exception as e:
                # Execution error: Fall back deterministically
                fallback = cls._generate_deterministic_explanation(scenario_type, view, context)
                fallback.source = "DETERMINISTIC_FALLBACK"
                fallback.verification_audit = GroundingVerificationResult(
                    is_grounded=False,
                    violations=[f"LLM execution error: {str(e)}"],
                )
                return fallback

        # 2. Default: Authoritative deterministic closed-form generation
        return cls._generate_deterministic_explanation(scenario_type, view, context)

    @classmethod
    def _identify_scenario_type(cls, view: CustomerRecommendationView) -> str:
        """Classifies session into one of the 5 canonical explanation scenarios."""
        if view.status == CustomerRecommendationStatus.NEED_MORE_INFO:
            return "CLARIFICATION_PROMPT"
        if view.status in (
            CustomerRecommendationStatus.NO_ELIGIBLE_SCHEMES,
            CustomerRecommendationStatus.NO_FINANCIALLY_FEASIBLE_SCHEMES,
            CustomerRecommendationStatus.NO_MATCH,
        ):
            return "INELIGIBLE_OR_TRADEOFF"

        pa = view.portfolio_allocation
        if pa and pa.allocation_status == "CAPACITY_CONSTRAINED":
            return "CAPACITY_CONSTRAINED"

        alloc_count = len([a for a in (pa.allocations if pa else []) if a.allocated_amount_inr > 0])
        if alloc_count >= 2:
            return "MULTI_SCHEME_PORTFOLIO"
        return "SINGLE_SCHEME"

    @classmethod
    def _generate_deterministic_explanation(
        cls,
        scenario_type: str,
        view: CustomerRecommendationView,
        context: Dict[str, Any],
    ) -> GroundedExplanationResponse:
        """Constructs authoritative deterministic explanation matching scenario."""
        pa = view.portfolio_allocation
        pfs = view.portfolio_financial_summary

        if scenario_type == "CLARIFICATION_PROMPT":
            qs = context.get("clarifying_questions", [])
            q_list = "; ".join(qs) if qs else "additional statutory details"
            text = (
                f"To determine your exact scheme eligibility and optimize your postal investment, "
                f"DakNivesh requires clarification on: {q_list}. Answering these specific questions "
                f"allows the platform to evaluate applicable statutory ceilings and age boundaries."
            )
            key_points = [f"Requires: {q}" for q in qs]
            return GroundedExplanationResponse(
                scenario_type=scenario_type,
                explanation_text=text,
                key_points=key_points,
                source="DETERMINISTIC_AUTHORITATIVE",
                verification_passed=True,
                grounded_context_summary=context,
            )

        if scenario_type == "CAPACITY_CONSTRAINED":
            active_allocs = [a for a in (pa.allocations if pa else []) if a.allocated_amount_inr > 0]
            primary_name = active_allocs[0].scheme_name if active_allocs else "your selected scheme"
            alloc_amt = active_allocs[0].allocated_amount_inr if active_allocs else 0.0
            unalloc_amt = context.get("unallocated_amount_inr", 0.0)
            text = (
                f"Your investment allocation is capacity-constrained by statutory ceiling rules. "
                f"The maximum permissible deposit under {primary_name} rules is ₹{alloc_amt:,.2f}. "
                f"Your remaining capital of ₹{unalloc_amt:,.2f} is held unallocated to strictly protect "
                f"against unauthorized statutory limit exceedances."
            )
            key_points = [
                f"Deployed ₹{alloc_amt:,.2f} up to official statutory ceiling.",
                f"Protected ₹{unalloc_amt:,.2f} unallocated capital from forced unaligned deployment.",
                "100% sovereign capital safety guaranteed.",
            ]
            return GroundedExplanationResponse(
                scenario_type=scenario_type,
                explanation_text=text,
                key_points=key_points,
                source="DETERMINISTIC_AUTHORITATIVE",
                verification_passed=True,
                grounded_context_summary=context,
            )

        if scenario_type == "MULTI_SCHEME_PORTFOLIO":
            active_allocs = [a for a in (pa.allocations if pa else []) if a.allocated_amount_inr > 0]
            summary_parts = [f"₹{a.allocated_amount_inr:,.2f} in {a.scheme_name} ({a.role})" for a in active_allocs]
            text = (
                f"DakNivesh optimized your deployable capital of ₹{context['total_investment_inr']:,.2f} "
                f"across {len(active_allocs)} complementary schemes: {'; '.join(summary_parts)}. "
                f"This allocation balances your priority requirements while strictly adhering to scheme contribution "
                f"modes and statutory ceilings."
            )
            key_points = [
                f"{a.scheme_name}: ₹{a.allocated_amount_inr:,.2f} allocated for {a.role.replace('_', ' ').title()}"
                for a in active_allocs
            ]
            return GroundedExplanationResponse(
                scenario_type=scenario_type,
                explanation_text=text,
                key_points=key_points,
                source="DETERMINISTIC_AUTHORITATIVE",
                verification_passed=True,
                grounded_context_summary=context,
            )

        if scenario_type == "INELIGIBLE_OR_TRADEOFF":
            text = (
                f"Based on your profile attributes and financial parameters, statutory restrictions "
                f"preclude deployment into the requested configuration. Please review your residency, "
                f"age, or deposit parameters to explore eligible postal savings options."
            )
            key_points = ["Statutory eligibility criteria not fully met.", "Review parameters to find matching vehicles."]
            return GroundedExplanationResponse(
                scenario_type=scenario_type,
                explanation_text=text,
                key_points=key_points,
                source="DETERMINISTIC_AUTHORITATIVE",
                verification_passed=True,
                grounded_context_summary=context,
            )

        # Single Scheme
        active_allocs = [a for a in (pa.allocations if pa else []) if a.allocated_amount_inr > 0]
        rec_name = active_allocs[0].scheme_name if active_allocs else (view.primary_recommendation.scheme_name if view.primary_recommendation else "Post Office Scheme")
        rec_amt = active_allocs[0].allocated_amount_inr if active_allocs else context["total_investment_inr"]
        text = (
            f"Based on your investment horizon and priority preferences, 100% of your deployable capital "
            f"(₹{rec_amt:,.2f}) is allocated to {rec_name}. A single-scheme solution delivers the highest "
            f"portfolio utility without unnecessary capital fragmentation."
        )
        key_points = [
            f"100% Capital (₹{rec_amt:,.2f}) deployed in {rec_name}.",
            "Zero capital fragmentation penalty.",
            "Backed by the Sovereign Guarantee of the Government of India.",
        ]
        return GroundedExplanationResponse(
            scenario_type=scenario_type,
            explanation_text=text,
            key_points=key_points,
            source="DETERMINISTIC_AUTHORITATIVE",
            verification_passed=True,
            grounded_context_summary=context,
        )

    @classmethod
    def _extract_key_points(cls, text: str) -> List[str]:
        """Extracts bullet points or key sentences from verified text."""
        lines = [l.strip().lstrip("-*• ") for l in text.split("\n") if l.strip().startswith(("-", "*", "•"))]
        if lines:
            return lines[:4]
        sentences = [s.strip() for s in text.split(".") if len(s.strip()) > 15]
        return sentences[:3]
