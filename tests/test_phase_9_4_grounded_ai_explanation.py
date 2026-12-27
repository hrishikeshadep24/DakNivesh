"""
Phase 9.4: Grounded AI Explanation Layer Regression Suite.
Verifies:
1. Authoritative computed outputs context construction.
2. Rejection of ungrounded schemes (including non-canonical PO_MSSC).
3. Rejection of ungrounded rupee figures and interest rates.
4. Seamless deterministic fallback when LLM is unavailable or fails verification.
5. All 5 major operational scenarios:
   - Single-scheme recommendation
   - Multi-scheme portfolio
   - Capacity-constrained recommendation
   - Ineligible or trade-off scenarios
   - Clarification prompt explanation (NEED_MORE_INFO)
"""
import pytest
from datetime import date
from typing import Dict, Any

from src.dak_nivesh.recommendation_contract.grounded_ai_explanation import (
    GroundedAIExplanationEngine,
    GroundedContextBuilder,
    GroundingVerificationGate,
    GroundedExplanationResponse,
)
from src.dak_nivesh.recommendation_contract.result_models import (
    PortfolioAllocation,
    SchemeAllocation,
)
from src.dak_nivesh.recommendation_contract.customer_models import (
    CustomerRecommendationView,
    CustomerRecommendationStatus,
    PrimaryRecommendationCard,
    ClarifyingQuestion,
)
from src.dak_nivesh.financial_engine.models import (
    PortfolioFinancialSummary,
    SchemeFinancialOutcome,
    FinancialCalculationStatus,
    ProductBehaviorClass,
    PayoutFrequency,
    RateMetadata,
)


def _make_dummy_view(
    status: CustomerRecommendationStatus = CustomerRecommendationStatus.RECOMMEND,
    allocations: list[SchemeAllocation] = None,
    allocation_status: str = "FULLY_ALLOCATED",
    total_capital: float = 100000.0,
    unallocated: float = 0.0,
    clarifying_questions: list[ClarifyingQuestion] = None,
) -> CustomerRecommendationView:
    allocs = allocations or [
        SchemeAllocation(
            scheme_id="PO_NSC",
            scheme_name="National Savings Certificate",
            role="PRIMARY_GROWTH",
            allocated_amount_inr=total_capital,
            allocation_percentage=100.0,
            topsis_score=0.9,
            allocation_reason="Primary compounding vehicle",
        )
    ]
    pa = PortfolioAllocation(
        total_investment_inr=total_capital,
        total_allocated_inr=total_capital - unallocated,
        unallocated_amount_inr=unallocated,
        allocation_status=allocation_status,
        allocation_method="CONSTRAINED_OPTIMIZATION",
        allocation_explanation="Test allocation",
        allocations=allocs,
    )
    pfs = PortfolioFinancialSummary(
        total_investment_inr=total_capital - unallocated,
        total_projected_interest_inr=44903.0,
        total_outcome_value_inr=144903.0,
        total_periodic_income_per_month_inr=0.0,
        total_periodic_income_per_quarter_inr=0.0,
        schemes_count=len(allocs),
        scheme_outcomes=[
            SchemeFinancialOutcome(
                scheme_id="PO_NSC",
                scheme_name="National Savings Certificate",
                role_in_plan="PRIMARY_GROWTH",
                allocated_amount_inr=total_capital - unallocated,
                investment_date=date(2025, 1, 1),
                invested_principal_inr=total_capital - unallocated,
                maturity_proceeds_inr=144903.0,
                calculation_status=FinancialCalculationStatus.CALCULATED,
                product_behavior_class=ProductBehaviorClass.LUMP_SUM_ACCUMULATION,
                rate_info=RateMetadata(
                    nominal_rate_pct=7.7,
                    rate_pct=7.7,
                    rate_type="FIXED_SOVEREIGN",
                    compounding_frequency="ANNUAL",
                    payout_frequency="AT_MATURITY",
                ),
            )
        ],
    )
    primary_card = PrimaryRecommendationCard(
        scheme_id=allocs[0].scheme_id,
        scheme_name=allocs[0].scheme_name,
        match_score=90.0,
        summary_headline="High compounding sovereign yield",
        why_recommended=["High yield", "Sovereign guarantee"],
        key_characteristics=[],
        trade_offs_to_consider=["5-year lock-in"],
        statutory_eligibility_note="All statutory eligibility conditions confirmed.",
    )
    return CustomerRecommendationView(
        session_id="test-session-123",
        evaluated_at="2025-01-01T10:00:00",
        as_of_policy_date=date(2025, 1, 1),
        status=status,
        portfolio_allocation=pa,
        portfolio_financial_summary=pfs,
        primary_recommendation=primary_card,
        clarifying_questions=clarifying_questions or [],
    )


# ==============================================================================
# 1. Grounded Context Construction Verification
# ==============================================================================

def test_grounded_context_contains_authoritative_metrics_only():
    """Verify that context builder extracts only computed outputs and sets up bounds."""
    view = _make_dummy_view(total_capital=500000.0)
    context = GroundedContextBuilder.build_context(view)

    assert context["total_investment_inr"] == 500000.0
    assert context["total_allocated_inr"] == 500000.0
    assert context["unallocated_amount_inr"] == 0.0
    assert "PO_NSC" in context["allocated_scheme_ids"]
    assert 7.7 in context["permitted_rates"]
    assert 500000.0 in context["permitted_amounts"]

    prompt = GroundedContextBuilder.format_prompt_context(context)
    assert "PO_NSC" in prompt
    assert "₹500,000.00" in prompt
    assert "STRICT RULES" in prompt


# ==============================================================================
# 2. Grounding Verification Gate
# ==============================================================================

def test_verification_gate_rejects_forbidden_non_canonical_terms():
    """Rejects explanations referencing commercial banks, equity, or non-canonical PO_MSSC."""
    view = _make_dummy_view()
    context = GroundedContextBuilder.build_context(view)

    # 1. Non-canonical PO_MSSC
    res_mssc = GroundingVerificationGate.verify(
        "We recommend deploying ₹100,000 into Mahila Samman PO_MSSC for returns.",
        context,
    )
    assert not res_mssc.is_grounded
    assert any("po_mssc" in v.lower() for v in res_mssc.violations)

    # 2. Commercial mutual funds
    res_mf = GroundingVerificationGate.verify(
        "Consider splitting your capital into an equity mutual fund for 15% return.",
        context,
    )
    assert not res_mf.is_grounded
    assert any("mutual fund" in v for v in res_mf.violations)


def test_verification_gate_rejects_ungrounded_rupee_figures():
    """Rejects explanations that hallucinate arbitrary rupee allocations not in context."""
    view = _make_dummy_view(total_capital=100000.0)
    context = GroundedContextBuilder.build_context(view)

    res_hallucinated = GroundingVerificationGate.verify(
        "You should invest ₹75,000 in NSC and keep ₹25,000 in cash.",
        context,
    )
    assert not res_hallucinated.is_grounded
    assert any("₹75,000" in v or "75000" in v for v in res_hallucinated.violations)


def test_verification_gate_rejects_invented_rates():
    """Rejects explanations citing hallucinated interest rates."""
    view = _make_dummy_view(total_capital=100000.0)
    context = GroundedContextBuilder.build_context(view)

    res_fake_rate = GroundingVerificationGate.verify(
        "NSC offers an attractive return of 9.5% per annum.",
        context,
    )
    assert not res_fake_rate.is_grounded
    assert any("9.5%" in v for v in res_fake_rate.violations)


def test_verification_gate_accepts_grounded_text():
    """Accepts explanations strictly adhering to context schemes, amounts, and rates."""
    view = _make_dummy_view(total_capital=100000.0)
    context = GroundedContextBuilder.build_context(view)

    res_valid = GroundingVerificationGate.verify(
        "Based on your profile, 100% of your ₹100,000 investment is allocated to "
        "National Savings Certificate (PO_NSC) at the gazette rate of 7.7% p.a.",
        context,
    )
    assert res_valid.is_grounded
    assert len(res_valid.violations) == 0


# ==============================================================================
# 3. Deterministic Fallback on LLM Failure or Hallucination
# ==============================================================================

def test_engine_falls_back_when_llm_hallucinates():
    """When LLM hallucinates an ungrounded scheme, engine falls back cleanly."""
    view = _make_dummy_view(total_capital=100000.0)

    def hallucinating_llm(prompt: str) -> str:
        return "I recommend investing in commercial mutual funds for superior returns."

    resp = GroundedAIExplanationEngine.generate_explanation(view, llm_callable=hallucinating_llm)
    assert resp.source == "DETERMINISTIC_FALLBACK"
    assert resp.verification_passed is True
    assert "National Savings Certificate" in resp.explanation_text
    assert "mutual funds" not in resp.explanation_text.lower()


def test_engine_falls_back_when_llm_raises_exception():
    """When LLM connection fails or throws, engine falls back gracefully."""
    view = _make_dummy_view(total_capital=100000.0)

    def failing_llm(prompt: str) -> str:
        raise ConnectionError("API connection timeout")

    resp = GroundedAIExplanationEngine.generate_explanation(view, llm_callable=failing_llm)
    assert resp.source == "DETERMINISTIC_FALLBACK"
    assert resp.verification_passed is True
    assert "National Savings Certificate" in resp.explanation_text


# ==============================================================================
# 4. Scenario Coverage
# ==============================================================================

def test_scenario_single_scheme_explanation():
    """Verifies single-scheme scenario explanation."""
    view = _make_dummy_view(total_capital=200000.0)
    resp = GroundedAIExplanationEngine.generate_explanation(view)

    assert resp.scenario_type == "SINGLE_SCHEME"
    assert resp.source == "DETERMINISTIC_AUTHORITATIVE"
    assert "₹200,000.00" in resp.explanation_text
    assert "National Savings Certificate" in resp.explanation_text


def test_scenario_multi_scheme_portfolio_explanation():
    """Verifies multi-scheme scenario explanation."""
    alloc1 = SchemeAllocation(
        scheme_id="PO_PPF",
        scheme_name="Public Provident Fund",
        role="TAX_EFFICIENCY",
        allocated_amount_inr=150000.0,
        allocation_percentage=15.0,
        topsis_score=0.92,
        allocation_reason="Tax saving",
    )
    alloc2 = SchemeAllocation(
        scheme_id="PO_NSC",
        scheme_name="National Savings Certificate",
        role="CAPITAL_ABSORPTION",
        allocated_amount_inr=850000.0,
        allocation_percentage=85.0,
        topsis_score=0.88,
        allocation_reason="Capital absorption",
    )
    view = _make_dummy_view(
        allocations=[alloc1, alloc2],
        total_capital=1000000.0,
    )
    resp = GroundedAIExplanationEngine.generate_explanation(view)

    assert resp.scenario_type == "MULTI_SCHEME_PORTFOLIO"
    assert "Public Provident Fund" in resp.explanation_text
    assert "National Savings Certificate" in resp.explanation_text
    assert "₹1,000,000.00" in resp.explanation_text


def test_scenario_capacity_constrained_explanation():
    """Verifies capacity-constrained scenario with residual unallocated capital."""
    alloc_mis = SchemeAllocation(
        scheme_id="PO_MIS",
        scheme_name="Monthly Income Scheme",
        role="REGULAR_PAYOUT",
        allocated_amount_inr=900000.0,
        allocation_percentage=60.0,
        topsis_score=0.95,
        allocation_reason="Monthly income",
    )
    view = _make_dummy_view(
        allocations=[alloc_mis],
        allocation_status="CAPACITY_CONSTRAINED",
        total_capital=1500000.0,
        unallocated=600000.0,
    )
    resp = GroundedAIExplanationEngine.generate_explanation(view)

    assert resp.scenario_type == "CAPACITY_CONSTRAINED"
    assert "capacity-constrained" in resp.explanation_text
    assert "₹900,000.00" in resp.explanation_text
    assert "₹600,000.00" in resp.explanation_text


def test_scenario_clarification_prompt_explanation():
    """Verifies clarification prompt (NEED_MORE_INFO) scenario explanation."""
    q = ClarifyingQuestion(
        id="Q_SSA_HAS_GIRL_CHILD",
        prompt="Do you have a daughter (girl child)?",
        input_type="yes_no",
        target_field="has_girl_child",
        target_model="profile",
    )
    view = _make_dummy_view(
        status=CustomerRecommendationStatus.NEED_MORE_INFO,
        clarifying_questions=[q],
    )
    resp = GroundedAIExplanationEngine.generate_explanation(view)

    assert resp.scenario_type == "CLARIFICATION_PROMPT"
    assert "Do you have a daughter (girl child)?" in resp.explanation_text
