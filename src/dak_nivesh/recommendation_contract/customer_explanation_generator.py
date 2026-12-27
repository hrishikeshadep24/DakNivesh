"""
Dak Nivesh Customer Explanation Generator.
Transforms internal RecommendationSessionResult into citizen-understandable,
grounded, and legally accurate customer explanations.

Strict rules:
- Zero fabrication: Every reason traces to actual evaluated criteria, suitability factors, or policy facts.
- Zero LLM: All statements are built using deterministic formatting logic.
- Exactly ONE primary recommendation with structured rationales.
- Suitable alternatives are strictly marked as secondary with clear trade-off distinctions.
- Never expose internal research terminology (AHP, TOPSIS, eigenvalues, Spearman rho, closeness coefficients).
- Unmet criteria or missing facts produce transparent prompts, never assumptions.
"""
import re
from datetime import date
from typing import Optional, List, Dict, Any

from schemas.pydantic.common import DecisionState
from src.dak_nivesh.citizen_domain.preferences import PreferenceCriterion
from src.dak_nivesh.citizen_domain.scheme_factors import (
    SchemeSuitabilityFactors,
    SchemeSuitabilityRegistry,
    PayoutNature,
    SchemeLiquidityLevel,
)
from src.dak_nivesh.citizen_domain.goals import CitizenGoal
from src.dak_nivesh.recommendation_contract.result_models import (
    RecommendationSessionResult,
    ScoredSchemeRecommendation,
)
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.recommendation_contract.customer_models import (
    CustomerRecommendationStatus,
    KeyCharacteristic,
    PrimaryRecommendationCard,
    SecondaryAlternativeCard,
    ExcludedSchemeSummary,
    CustomerRecommendationView,
    ClarifyingQuestion,
    ClarifyingQuestionChoice,
)

# Friendly mapping for question attributes to natural citizen questions
ATTRIBUTE_QUESTION_MAP: Dict[str, str] = {
    "age_years": "What is your age in completed years?",
    "gender": "What is your gender (Male/Female/Transgender)?",
    "pincode": "What is your 6-digit residential PIN code?",
    "is_rural_resident": "Do you reside in a rural area served by a Branch Post Office?",
    "is_resident_indian": "Are you a resident citizen of India?",
    "is_income_tax_payer": "Do you pay income tax under the Income Tax Act?",
    "is_retired_vrs_superannuation_55_plus": "Did you retire through superannuation or VRS?",
    "is_retired_defense_50_plus": "Did you retire from Defence service?",
    "has_girl_child": "Do you have a daughter (girl child)?",
    "girl_child_age_years": "What is the age of your girl child beneficiary?",
    "occupation_category": "What is your occupation (Government, Defense, Professional, Private, Self-Employed)?",
    "annual_income_inr": "What is your approximate annual income in INR?",
    "horizon_years": "What is your planned investment horizon (in years)?",
    "time_horizon": "What is your preferred investment duration (Short-Term, Medium-Term, or Long-Term)?",
    "liquidity_requirement": "How important is early access to your funds before maturity?",
    "primary_goal": "What is your primary financial goal (e.g. Regular Income, Retirement, Wealth Growth)?",
    "preferred_duration_years": "What is your preferred investment tenure in years?",
    "preferences": "Do you have specific priorities regarding safety, returns, liquidity, or tax benefits?",
    "girl_children_ages": "What are the ages of your girl child beneficiaries?",
    "has_children": "Do you have any dependent children?",
    "child_age_years": "What is the age of your dependent child?",
    "target_horizon": "What is your target investment duration (Short-Term, Medium-Term, or Long-Term)?",
    "approximate_investment_amount": "Approximately how much money do you intend to invest?",
}

# Plain-English descriptions for payout natures
PAYOUT_DISPLAY_MAP: Dict[PayoutNature, str] = {
    PayoutNature.REGULAR_MONTHLY: "Monthly interest payout to savings account",
    PayoutNature.REGULAR_QUARTERLY: "Quarterly interest credit (payable April, July, October, January)",
    PayoutNature.LUMP_SUM_MATURITY: "Full principal with compounded returns at maturity",
    PayoutNature.ON_DEMAND: "Anytime withdrawal on demand",
    PayoutNature.PERIODIC_SURVIVAL: "Periodic survival benefits + lump sum maturity",
    PayoutNature.UNKNOWN: "Standard statutory maturity terms",
}

# Plain-English descriptions for liquidity levels
LIQUIDITY_DISPLAY_MAP: Dict[SchemeLiquidityLevel, str] = {
    SchemeLiquidityLevel.HIGH: "High (flexible withdrawal on demand)",
    SchemeLiquidityLevel.MEDIUM: "Moderate (premature closure or loan facility available after specified tenure)",
    SchemeLiquidityLevel.LOW: "Restricted (mandatory lock-in period with statutory exit provisions)",
    SchemeLiquidityLevel.UNKNOWN: "Subject to scheme rules",
}


def _clean_customer_driver(driver: str) -> str:
    """Cleans raw scorer strings into polished, citizen-friendly language."""
    # Remove internal score and weight brackets e.g. (Score: 100/100, Weight: 100.0%)
    cleaned = re.sub(r'\s*\([Ss]core:[^)]*\)', '', driver)
    # Remove criteria prefix tags across all 8 statutory and preference criteria
    cleaned = re.sub(r'^(?:SAFETY|RETURN|LIQUIDITY|TAX_BENEFIT|PAYOUT|DURATION|FLEXIBILITY|GOAL_ALIGNMENT):\s*', '', cleaned)
    # Strip sub-category prefixes
    cleaned = re.sub(r'^(?:Multi-Purpose|Dedicated|Primary|Secondary):\s*', '', cleaned)
    # Replace internal jargon
    cleaned = cleaned.replace('(GoI)', 'Government of India')
    if 'Sovereign Guarantee' in cleaned:
        return 'Backed by Sovereign Guarantee of the Government of India'
    if 'Scheme satisfies all evaluated goal' in cleaned:
        return 'Fully satisfies statutory eligibility and tenure criteria for your profile'
    return cleaned.strip()


def _clean_secondary_tradeoff(trade_off_raw: str, score_diff: float) -> str:
    """Formats secondary alternative distinguishing trade-offs into plain language."""
    # Clean score markers if present
    cleaned = re.sub(r'\s*\([Ss]core:[^)]*\)', '', trade_off_raw)
    cleaned = cleaned.replace("Low LIQUIDITY: LOW", "strict statutory lock-in period")
    cleaned = cleaned.replace("Low TAX_BENEFIT: Taxable / Standard", "standard taxable interest without Section 80C deduction")
    cleaned = cleaned.replace("Low RETURN: N/A (Pure Protection)", "protection-focused life cover rather than high investment yield")
    cleaned = re.sub(r'^Low\s+(?:SAFETY|RETURN|LIQUIDITY|TAX_BENEFIT|PAYOUT|DURATION|FLEXIBILITY|GOAL_ALIGNMENT):\s*', 'lower ', cleaned)
    cleaned = re.sub(r'^(?:SAFETY|RETURN|LIQUIDITY|TAX_BENEFIT|PAYOUT|DURATION|FLEXIBILITY|GOAL_ALIGNMENT):\s*', '', cleaned)
    return f"Ranked secondary ({score_diff} points behind primary) due to: {cleaned.strip()}."


class CustomerExplanationGenerator:
    """
    Deterministic explanation builder for customer-facing recommendation views.
    Consumes verified policy data and mathematical recommendation results.
    """

    @classmethod
    def generate_view(
        cls,
        result: RecommendationSessionResult,
        engine: TemporalPolicyEngine,
        goal: Optional[CitizenGoal] = None,
        max_secondary_alternatives: int = 3,
    ) -> CustomerRecommendationView:
        """
        Builds a CustomerRecommendationView from a RecommendationSessionResult.
        """
        as_of = result.as_of_policy_date
        total_eligible = len(result.decision_trace.get("counts", {}).get("eligible", [])) if isinstance(result.decision_trace.get("counts", {}).get("eligible"), list) else result.decision_trace.get("counts", {}).get("eligible", len(result.ranked_recommendations) + len(result.unsuitable_alternatives))
        total_suitable = len(result.ranked_recommendations)
        total_ineligible = len(result.ineligible_schemes)

        # 1. Determine Customer Status
        if result.decision_state == DecisionState.ASK:
            # Check if all statutory postal savings schemes are ineligible due to residency
            # Non-residents (NRIs) are statutorily ineligible for Indian Post Office small savings schemes.
            all_ineligible_are_residency = any(
                any("non-resident" in r.lower() or "resident" in r.lower() for r in er.reasons)
                for er in result.ineligible_schemes
            )
            has_no_ranked = len(result.ranked_recommendations) == 0
            only_indeterminate_are_rural_or_apy = (
                len(result.indeterminate_schemes) > 0 and
                all(s.scheme_id.startswith("RPLI_") or s.scheme_id == "SOC_SEC_APY" for s in result.indeterminate_schemes)
            )
            if has_no_ranked and all_ineligible_are_residency and only_indeterminate_are_rural_or_apy:
                status = CustomerRecommendationStatus.NO_ELIGIBLE_SCHEMES
            else:
                status = CustomerRecommendationStatus.NEED_MORE_INFO
        elif result.decision_state == DecisionState.NO_ELIGIBLE_SCHEMES:
            status = CustomerRecommendationStatus.NO_ELIGIBLE_SCHEMES
        elif result.decision_state == DecisionState.NO_FINANCIALLY_FEASIBLE_SCHEMES:
            status = CustomerRecommendationStatus.NO_FINANCIALLY_FEASIBLE_SCHEMES
        elif result.decision_state == DecisionState.ELIGIBLE_WITH_TRADEOFFS:
            status = CustomerRecommendationStatus.ELIGIBLE_WITH_TRADEOFFS
        elif not result.ranked_recommendations:
            eligible_cnt = result.decision_trace.get("counts", {}).get("eligible", 0)
            if eligible_cnt == 0:
                status = CustomerRecommendationStatus.NO_ELIGIBLE_SCHEMES
            else:
                status = CustomerRecommendationStatus.NO_FINANCIALLY_FEASIBLE_SCHEMES
        else:
            status = CustomerRecommendationStatus.RECOMMEND

        # 2. Build Clarifying Questions if NEED_MORE_INFO
        clarifying_questions: List[ClarifyingQuestion] = []
        if status == CustomerRecommendationStatus.NEED_MORE_INFO:
            if result.missing_critical_questions:
                # Present strictly ONE single highest-value question at a time
                first_q = result.missing_critical_questions[0]
                clarifying_questions.append(cls._build_clarifying_question(first_q))

        # 3. Build Primary Recommendation Card (if status == RECOMMEND or ELIGIBLE_WITH_TRADEOFFS)
        primary_card: Optional[PrimaryRecommendationCard] = None
        secondary_cards: List[SecondaryAlternativeCard] = []

        if status in (CustomerRecommendationStatus.RECOMMEND, CustomerRecommendationStatus.ELIGIBLE_WITH_TRADEOFFS) and result.ranked_recommendations:
            top_rec = result.ranked_recommendations[0]
            top_factors = SchemeSuitabilityRegistry.get_factors(
                scheme_id=top_rec.scheme_id,
                scheme_name=top_rec.scheme_name,
                engine=engine,
                as_of_date=as_of
            )
            primary_card = cls._build_primary_card(top_rec, top_factors, goal, as_of)
            if status == CustomerRecommendationStatus.ELIGIBLE_WITH_TRADEOFFS:
                g_text = goal.primary_goal.value.replace("_", " ").title() if goal and goal.primary_goal else "financial objectives"
                primary_card.summary_headline = f"Best Fit for your {g_text} (with Trade-Offs)"

            # 4. Build Secondary Alternatives
            for alt_rec in result.ranked_recommendations[1: 1 + max_secondary_alternatives]:
                alt_factors = SchemeSuitabilityRegistry.get_factors(
                    scheme_id=alt_rec.scheme_id,
                    scheme_name=alt_rec.scheme_name,
                    engine=engine,
                    as_of_date=as_of
                )
                secondary_cards.append(cls._build_secondary_card(alt_rec, alt_factors, top_rec))

        # 5. Financial Outcomes resolution (allocation outcomes and candidate indicative outcomes)
        financial_outcomes: List[Any] = []
        existing_sids = set()
        if result.portfolio_financial_summary and getattr(result.portfolio_financial_summary, "scheme_outcomes", None):
            financial_outcomes = list(result.portfolio_financial_summary.scheme_outcomes)
            existing_sids = {o.scheme_id for o in financial_outcomes}

        if result.candidates:
            from src.dak_nivesh.financial_engine.calculators import CALCULATOR_REGISTRY
            from src.dak_nivesh.financial_engine.parameters import resolve_scheme_rate
            inv_date = as_of
            total_cap = 0.0
            if result.portfolio_allocation and result.portfolio_allocation.total_investment_inr > 0:
                total_cap = float(result.portfolio_allocation.total_investment_inr)
            elif goal and getattr(goal, "approximate_investment_amount", None):
                total_cap = float(goal.approximate_investment_amount)
            elif goal and getattr(goal, "lump_sum_investment_inr", None):
                total_cap = float(goal.lump_sum_investment_inr)

            for c in result.candidates:
                if c.scheme_id in existing_sids:
                    continue
                calc = CALCULATOR_REGISTRY.get(c.scheme_id)
                if not calc:
                    continue
                indicative_amount = 0.0
                if c.allocated_amount_inr and c.allocated_amount_inr > 0:
                    indicative_amount = float(c.allocated_amount_inr)
                elif c.allocation_capacity and c.allocation_capacity.get("maximum_allocatable_amount_inr"):
                    indicative_amount = float(c.allocation_capacity["maximum_allocatable_amount_inr"])
                elif total_cap > 0:
                    indicative_amount = total_cap

                if indicative_amount <= 0.0:
                    continue

                try:
                    rate_info = resolve_scheme_rate(c.scheme_id, temporal_engine=engine, as_of_date=as_of)
                    outcome = calc.calculate(
                        scheme_id=c.scheme_id,
                        scheme_name=c.scheme_name,
                        allocated_amount_inr=indicative_amount,
                        role=c.role,
                        investment_date=inv_date,
                        rate_metadata=rate_info,
                    )
                    financial_outcomes.append(outcome)
                    existing_sids.add(c.scheme_id)
                except Exception as ex:
                    pass

        return CustomerRecommendationView(
            session_id=result.session_id,
            evaluated_at=result.evaluated_at,
            as_of_policy_date=as_of,
            status=status,
            candidates=result.candidates,
            portfolio_allocation=result.portfolio_allocation,
            is_capacity_mode=result.is_capacity_mode,
            portfolio_financial_summary=result.portfolio_financial_summary,
            financial_outcomes=financial_outcomes,
            primary_recommendation=primary_card,
            secondary_alternatives=secondary_cards,
            eligible_schemes_count=total_eligible,
            suitable_schemes_count=total_suitable,
            excluded_schemes_count=total_ineligible + len(result.unsuitable_alternatives),
            clarifying_questions=clarifying_questions,
        )

    @classmethod
    def _build_primary_card(
        cls,
        rec: ScoredSchemeRecommendation,
        factors: SchemeSuitabilityFactors,
        goal: Optional[CitizenGoal],
        as_of_date: date
    ) -> PrimaryRecommendationCard:
        """Constructs the primary recommendation card with grounded rationales."""
        # Summary headline based on goal and scheme
        goal_text = goal.primary_goal.value.replace("_", " ").title() if goal and goal.primary_goal else "financial objectives"
        if factors.scheme_id.startswith("PO_"):
            backing_text = "Sovereign Government of India backing"
        elif factors.scheme_id.startswith("PLI_") or factors.scheme_id.startswith("RPLI_"):
            backing_text = "Department of Posts Life Insurance Fund backing"
        else:
            backing_text = "Government of India welfare scheme backing"
        headline = f"Ranked #1 for your {goal_text} with {backing_text}"

        # Why recommended reasons: derived from positive drivers and top weighted criteria
        reasons: List[str] = []
        if rec.positive_drivers:
            for driver in rec.positive_drivers[:3]:
                # Polish driver text for customer readability
                clean_driver = _clean_customer_driver(driver)
                if clean_driver and clean_driver not in reasons:
                    reasons.append(clean_driver)

        # Ensure goal suitability reasons are included
        for s_reason in rec.suitability_reasons[:2]:
            clean_s_reason = _clean_customer_driver(s_reason)
            if clean_s_reason and clean_s_reason not in reasons:
                reasons.append(clean_s_reason)

        if not reasons:
            reasons.append(f"Statutorily eligible and fully aligns with stated {goal_text}.")

        # Key characteristics
        key_chars: List[KeyCharacteristic] = []
        if factors.interest_rate_nominal is not None:
            key_chars.append(KeyCharacteristic(
                label="Current Interest Rate",
                value=f"{factors.interest_rate_nominal:.2f}% p.a.",
                detail=f"Notified by Gazette of India valid as of {as_of_date.strftime('%d-%b-%Y')}"
            ))
        elif factors.annual_bonus_per_thousand_sa is not None:
            key_chars.append(KeyCharacteristic(
                label="Declared Annual Bonus",
                value=f"₹{factors.annual_bonus_per_thousand_sa:.0f} per ₹1,000 SA",
                detail="Declared by Directorate of Postal Life Insurance"
            ))

        if factors.statutory_tenure_years is not None:
            key_chars.append(KeyCharacteristic(
                label="Statutory Tenure",
                value=f"{factors.statutory_tenure_years:g} Years",
                detail="Statutory scheme duration"
            ))

        payout_display = PAYOUT_DISPLAY_MAP.get(factors.payout_nature, "Standard maturity payment")
        key_chars.append(KeyCharacteristic(
            label="Income & Payout",
            value=payout_display,
            detail="Credited directly to linked savings account" if factors.has_regular_income else "Accumulated till maturity"
        ))

        if factors.is_tax_saving_80c is True:
            key_chars.append(KeyCharacteristic(
                label="Tax Benefits",
                value="Section 80C Eligible",
                detail="Deduction up to ₹1.5 Lakh under Old Tax Regime"
            ))
        elif factors.is_tax_saving_80c is False:
            key_chars.append(KeyCharacteristic(
                label="Tax Status",
                value="Standard Tax Treatment",
                detail="Interest may be taxable as per applicable slab rates"
            ))

        if factors.scheme_id.startswith("PO_"):
            key_chars.append(KeyCharacteristic(
                label="Safety Guarantee",
                value="100% Sovereign Guarantee",
                detail="Backed by the Consolidated Fund of India (Union Government)"
            ))
            backing_note = "Backed by the Sovereign Guarantee of the Government of India."
        elif factors.scheme_id.startswith("PLI_") or factors.scheme_id.startswith("RPLI_"):
            key_chars.append(KeyCharacteristic(
                label="Security & Backing",
                value="Postal Life Insurance Fund",
                detail="Administered by the Department of Posts, Government of India"
            ))
            backing_note = "Administered under statutory Post Office Life Insurance Rules."
        else:
            key_chars.append(KeyCharacteristic(
                label="Scheme Backing",
                value="Central Welfare Program",
                detail="Administered through public financial and insurance institutions"
            ))
            backing_note = "Administered under Government of India statutory scheme guidelines."

        # Trade-offs to consider
        trade_offs: List[str] = []
        if rec.trade_offs:
            for to in rec.trade_offs:
                clean_to = _clean_customer_driver(to)
                clean_to = clean_to.replace("Low LIQUIDITY: LOW", "Strict statutory lock-in period with low liquidity")
                clean_to = clean_to.replace("Low TAX_BENEFIT: Taxable / Standard", "Standard taxable interest without Section 80C deduction")
                clean_to = clean_to.replace("Low RETURN: N/A (Pure Protection)", "Protection-focused life cover rather than high investment yield")
                clean_to = re.sub(r'^(?:Low\s+)?(?:SAFETY|RETURN|LIQUIDITY|TAX_BENEFIT|PAYOUT|DURATION|FLEXIBILITY|GOAL_ALIGNMENT):\s*', '', clean_to)
                if clean_to and clean_to not in trade_offs:
                    trade_offs.append(clean_to)

        if factors.lock_in_years and factors.lock_in_years > 0:
            lock_msg = f"Mandatory lock-in period of {factors.lock_in_years:g} year(s) before premature withdrawal is permitted."
            if lock_msg not in trade_offs:
                trade_offs.append(lock_msg)

        if not trade_offs:
            trade_offs.append("Subject to general Post Office savings account operational rules and documentation.")

        # Statutory eligibility note
        eligibility_note = (
            f"You satisfy all statutory criteria for {rec.scheme_name}. {backing_note}"
        )

        return PrimaryRecommendationCard(
            scheme_id=rec.scheme_id,
            scheme_name=rec.scheme_name,
            category_id=rec.category_id,
            match_score=round(rec.final_score, 1),
            summary_headline=headline,
            why_recommended=reasons,
            key_characteristics=key_chars,
            trade_offs_to_consider=trade_offs,
            statutory_eligibility_note=eligibility_note,
        )

    @classmethod
    def _build_secondary_card(
        cls,
        rec: ScoredSchemeRecommendation,
        factors: SchemeSuitabilityFactors,
        primary_rec: ScoredSchemeRecommendation,
    ) -> SecondaryAlternativeCard:
        """Constructs a secondary alternative card with trade-off comparison."""
        # Relative fit
        payout_text = PAYOUT_DISPLAY_MAP.get(factors.payout_nature, "lump-sum payment")
        if factors.interest_rate_nominal is not None:
            rate_str = f" offering {factors.interest_rate_nominal:.2f}% p.a."
        elif factors.annual_bonus_per_thousand_sa is not None:
            rate_str = f" offering declared annual bonus of ₹{factors.annual_bonus_per_thousand_sa:.0f} per ₹1,000 SA"
        else:
            rate_str = ""
        fit_summary = f"Suitable alternative{rate_str} with {payout_text.lower()}."

        # Distinguishing trade-off relative to primary
        score_diff = round(primary_rec.final_score - rec.final_score, 1)
        if rec.trade_offs:
            distinguishing_trade_off = _clean_secondary_tradeoff(rec.trade_offs[0], score_diff)
        elif factors.lock_in_years and factors.lock_in_years > 1.0:
            distinguishing_trade_off = (
                f"Ranked secondary due to a longer statutory commitment period ({factors.lock_in_years:g} years lock-in)."
            )
        else:
            distinguishing_trade_off = (
                f"Ranked secondary ({score_diff} points behind primary) based on citizen preference weighting across return, liquidity, and duration."
            )

        return SecondaryAlternativeCard(
            scheme_id=rec.scheme_id,
            scheme_name=rec.scheme_name,
            match_score=round(rec.final_score, 1),
            relative_fit=fit_summary,
            distinguishing_trade_off=distinguishing_trade_off,
        )

    @classmethod
    def _build_clarifying_question(cls, q_raw: str) -> ClarifyingQuestion:
        """Constructs a citizen-facing structured ClarifyingQuestion with rich input metadata."""
        if q_raw in ("has_girl_child", "Q_SSA_HAS_GIRL_CHILD"):
            return ClarifyingQuestion(
                id="Q_SSA_HAS_GIRL_CHILD",
                prompt="Do you have a daughter (girl child)?",
                input_type="yes_no",
                options=[
                    ClarifyingQuestionChoice(label="Yes, I have a daughter", value=True),
                    ClarifyingQuestionChoice(label="No", value=False),
                ],
                help_text="Sukanya Samriddhi Account (SSA) can be opened for an eligible girl child under 10 years of age.",
                target_field="has_girl_child",
                target_model="profile",
            )
        elif q_raw in ("girl_child_age_years", "girl_children_ages", "Q_SSA_GIRL_CHILD_AGE"):
            return ClarifyingQuestion(
                id="Q_SSA_GIRL_CHILD_AGE",
                prompt="How old is your daughter (girl child beneficiary)?",
                input_type="number",
                options=[],
                help_text="Sukanya Samriddhi Account can be opened for a girl child from birth up to 10 years of age.",
                target_field="girl_child_age_years",
                target_model="profile",
            )
        elif q_raw in ("is_retired_vrs_superannuation_55_plus", "Q_SCSS_RETIREMENT_STATUS"):
            return ClarifyingQuestion(
                id="Q_SCSS_RETIREMENT_STATUS",
                prompt="Did you retire through superannuation or VRS?",
                input_type="yes_no",
                options=[
                    ClarifyingQuestionChoice(label="Yes", value=True),
                    ClarifyingQuestionChoice(label="No", value=False),
                    ClarifyingQuestionChoice(label="Not sure", value="NOT_SURE"),
                ],
                help_text="Senior Citizens' Savings Scheme allows early entry between ages 55 and 59 for individuals who retired on VRS or superannuation.",
                target_field="is_retired_vrs_superannuation_55_plus",
                target_model="profile",
            )
        elif q_raw in ("is_retired_defense_50_plus", "Q_SCSS_DEFENSE_RETIREMENT"):
            return ClarifyingQuestion(
                id="Q_SCSS_DEFENSE_RETIREMENT",
                prompt="Did you retire from Defence service?",
                input_type="yes_no",
                options=[
                    ClarifyingQuestionChoice(label="Yes", value=True),
                    ClarifyingQuestionChoice(label="No", value=False),
                    ClarifyingQuestionChoice(label="Not sure", value="NOT_SURE"),
                ],
                help_text="Senior Citizens' Savings Scheme allows early entry between ages 50 and 59 for retired defense personnel.",
                target_field="is_retired_defense_50_plus",
                target_model="profile",
            )
        elif q_raw in ("preferred_duration_years", "target_horizon", "time_horizon", "horizon_years"):
            return ClarifyingQuestion(
                id="Q_INVESTMENT_HORIZON",
                prompt="What is your preferred investment tenure / duration?",
                input_type="select",
                options=[
                    ClarifyingQuestionChoice(label="1–3 years", value="1_TO_3_YEARS", description="Short-term savings with minimal lock-in"),
                    ClarifyingQuestionChoice(label="3–5 years", value="3_TO_5_YEARS", description="Medium-term like NSC, 5-year TD, or KVP"),
                    ClarifyingQuestionChoice(label="5–10 years", value="5_TO_10_YEARS", description="Extended growth and compounding"),
                    ClarifyingQuestionChoice(label="10+ years", value="10_PLUS_YEARS", description="Long-term corpus for retirement or child future"),
                ],
                help_text="Select your intended investment horizon for maximum compounding.",
                target_field="target_horizon",
                target_model="goal",
            )
        elif q_raw == "age_years":
            return ClarifyingQuestion(
                id="Q_CITIZEN_AGE",
                prompt="What is your age in completed years?",
                input_type="number",
                options=[],
                help_text="Age is a fundamental statutory prerequisite across Indian small savings schemes.",
                target_field="age_years",
                target_model="profile",
            )
        elif q_raw == "has_children":
            return ClarifyingQuestion(
                id="Q_HAS_CHILDREN",
                prompt="Do you have any dependent children?",
                input_type="yes_no",
                options=[
                    ClarifyingQuestionChoice(label="Yes", value=True),
                    ClarifyingQuestionChoice(label="No", value=False),
                ],
                help_text="Certain schemes like Sukanya Samriddhi Account and Bal Jeevan Bima require dependent children.",
                target_field="has_children",
                target_model="profile",
            )
        elif q_raw in ("child_age_years", "children_ages"):
            return ClarifyingQuestion(
                id="Q_PLI_BAL_JEEVAN_CHILD_AGE",
                prompt="What is the age of your dependent child?",
                input_type="number",
                options=[],
                help_text="Bal Jeevan Bima provides life insurance coverage for dependent children between 5 and 20 years of age.",
                target_field="child_age_years",
                target_model="profile",
            )
        elif q_raw in ("approximate_investment_amount", "lump_sum_investment_inr"):
            return ClarifyingQuestion(
                id="Q_INVESTMENT_AMOUNT",
                prompt="Approximately how much money do you intend to invest?",
                input_type="number",
                options=[],
                help_text="Used to check statutory deposit limits and compute exact portfolio growth.",
                target_field="approximate_investment_amount",
                target_model="goal",
            )
        elif q_raw in ("liquidity_requirement", "required_liquidity"):
            return ClarifyingQuestion(
                id="Q_LIQUIDITY_REQUIREMENT",
                prompt="How soon might you need access to this money?",
                input_type="select",
                options=[
                    ClarifyingQuestionChoice(label="I may need access soon", value="HIGH", description="High flexibility on demand"),
                    ClarifyingQuestionChoice(label="I can wait a few years", value="MEDIUM", description="Moderate lock-in is fine"),
                    ClarifyingQuestionChoice(label="I don't expect to need this money soon", value="LOW", description="Full lock-in for highest yield"),
                ],
                help_text="Determines tolerance for statutory lock-in periods.",
                target_field="required_liquidity",
                target_model="goal",
            )
        elif q_raw == "gender":
            return ClarifyingQuestion(
                id="Q_CITIZEN_GENDER",
                prompt="What is your gender? (Optional)",
                input_type="select",
                options=[
                    ClarifyingQuestionChoice(label="Male", value="MALE"),
                    ClarifyingQuestionChoice(label="Female", value="FEMALE"),
                    ClarifyingQuestionChoice(label="Prefer not to say", value="PREFER_NOT_TO_SAY"),
                ],
                help_text="Optional context for demographic records.",
                target_field="gender",
                target_model="profile",
            )
        else:
            friendly = ATTRIBUTE_QUESTION_MAP.get(q_raw, q_raw)
            input_type = "yes_no" if (q_raw.startswith("is_") or q_raw.startswith("has_")) else "text"
            opts = [ClarifyingQuestionChoice(label="Yes", value=True), ClarifyingQuestionChoice(label="No", value=False)] if input_type == "yes_no" else []
            clean_id = "Q_" + re.sub(r'[^A-Z0-9_]', '_', q_raw.upper())
            return ClarifyingQuestion(
                id=clean_id,
                prompt=friendly,
                input_type=input_type,
                options=opts,
                target_field=q_raw,
                target_model="profile",
            )
