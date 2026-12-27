"""
Dak Nivesh Candidate Selection Engine.
Selects a principled candidate set of 1 -> N schemes from TOPSIS-ranked suitable schemes.

Strictly guarantees:
1. No forced single winner: returns 1 to N candidates based on capacity and complementarity.
2. Principled triggers:
   - Statutory capacity saturation (when top scheme is capped, e.g. SSA/PPF annual ceiling)
   - Conflicting requirements (balancing high-yield long-term lock-in with liquidity access)
   - High-scoring complements with distinct portfolio roles
3. No user allocation: user is never asked to divide money or pick schemes.
4. Exposes allocation-ready metadata (statutory constraints, complementary characteristics, capacity).
"""
import logging
from typing import Dict, List, Optional, Any, Set

from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile
from src.dak_nivesh.citizen_domain.goals import (
    CitizenGoal,
    GoalCategory,
    LiquidityRequirement,
    TimeHorizon,
)
from src.dak_nivesh.citizen_domain.preferences import CitizenPreferences, PreferenceCriterion
from src.dak_nivesh.citizen_domain.citizen_financial_profile import CitizenFinancialProfile
from src.dak_nivesh.citizen_domain.scheme_factors import (
    SchemeSuitabilityFactors,
    SchemeLiquidityLevel,
    PayoutNature,
    is_scheme_horizon_feasible,
    is_lump_sum_compatible,
)
from src.dak_nivesh.citizen_domain.suitability import SuitabilityStatus
from src.dak_nivesh.scoring.scoring_models import ScoredSchemeRecommendation
from src.dak_nivesh.recommendation_contract.result_models import RecommendedCandidate

logger = logging.getLogger("dak_nivesh.recommendation_contract.candidate_selector")


class CandidateSelector:
    """
    Principled candidate selection engine.
    Filters and selects 1 to N schemes that can meaningfully contribute to the final plan.
    """

    @staticmethod
    def build_all_feasible_candidates(
        ranked_schemes: List[ScoredSchemeRecommendation],
        total_amount: float,
        factors_by_scheme: Dict[str, SchemeSuitabilityFactors],
        goal: Optional[CitizenGoal] = None,
    ) -> List[RecommendedCandidate]:
        """
        Builds RecommendedCandidate objects for the COMPLETE feasible lump-sum universe.
        Zero arbitrary top-N truncation or role-based filtering before portfolio optimization.
        """
        if not ranked_schemes:
            return []

        max_h = goal.get_max_required_horizon_years() if goal else None
        feasible_schemes = [
            s for s in ranked_schemes
            if is_lump_sum_compatible(s.scheme_id, factors_by_scheme.get(s.scheme_id))
            and (max_h is None or is_scheme_horizon_feasible(factors_by_scheme.get(s.scheme_id), max_h))
        ]

        candidates: List[RecommendedCandidate] = []
        for idx, s in enumerate(feasible_schemes, start=1):
            f = factors_by_scheme.get(s.scheme_id)
            rate = f.interest_rate_nominal if f else None
            rate_display = f"{rate:.2f}% p.a." if rate is not None else "Statutory Rate"
            max_dep = f.max_investment_inr if f else None
            is_capped = bool(max_dep is not None and total_amount > 0 and total_amount > max_dep)

            crit_scores = {
                c.value: round(item.normalized_score, 2)
                for c, item in s.criterion_breakdown.items()
            } if hasattr(s, "criterion_breakdown") and s.criterion_breakdown else {}

            role = "CORE_PORTFOLIO"
            if any("[HORIZON]" in to for to in s.trade_offs):
                if any("80C" in to or "tax" in to.lower() for to in s.trade_offs):
                    role = "TAX_SAVING_TRADEOFF"
                elif any("regular income" in to.lower() or "payout" in to.lower() for to in s.trade_offs):
                    role = "REGULAR_PAYOUT_TRADEOFF"
                else:
                    role = "DURATION_TRADEOFF"
            elif any("[TAX_BENEFIT]" in to or "[REGULAR_INCOME]" in to or "[DURATION]" in to for to in s.trade_offs):
                role = "HORIZON_MATCH"
            elif f and f.has_regular_income:
                role = "REGULAR_PAYOUT"
            elif f and (f.interest_rate_nominal or 0.0) >= 7.5:
                role = "PRIMARY_GROWTH"

            rec_candidate = RecommendedCandidate(
                scheme_id=s.scheme_id,
                scheme_name=s.scheme_name,
                category_id=s.category_id,
                match_score=round(s.final_score, 2),
                rank=idx,
                role=role,
                suitability_status=s.suitability_status,
                suitability_reasons=s.suitability_reasons,
                criteria_scores=crit_scores,
                positive_drivers=s.positive_drivers,
                trade_offs=s.trade_offs,
                statutory_constraints={
                    "min_investment_inr": f.min_investment_inr if f else None,
                    "max_investment_inr": max_dep,
                    "statutory_tenure_years": f.statutory_tenure_years if f else None,
                    "lock_in_years": f.lock_in_years if f else None,
                    "is_tax_saving_80c": f.is_tax_saving_80c if f else False,
                },
                complementary_characteristics={
                    "interest_rate_nominal": rate,
                    "interest_rate_display": rate_display,
                    "liquidity_level": f.liquidity_level.value if f else "MEDIUM",
                    "payout_nature": f.payout_nature.value if f else "LUMP_SUM_MATURITY",
                    "has_regular_income": f.has_regular_income if f else False,
                },
                allocation_capacity={
                    "maximum_allocatable_amount_inr": s.maximum_allocatable_amount_inr or (min(total_amount, max_dep) if max_dep and total_amount > 0 else total_amount),
                    "remaining_headroom_inr": s.remaining_headroom_inr or max_dep,
                    "is_statutorily_capped": is_capped,
                    "financial_explanation": s.financial_explanation or (f"Statutory ceiling: INR {max_dep:,.2f}" if max_dep else "No statutory upper ceiling."),
                },
                why_included=f"Eligible, horizon-feasible sovereign vehicle offering {rate_display}.",
            )
            candidates.append(rec_candidate)

        return candidates


    @staticmethod
    def select_candidates(
        ranked_schemes: List[ScoredSchemeRecommendation],
        citizen: CitizenProfile,
        goal: Optional[CitizenGoal],
        preferences: Optional[CitizenPreferences],
        financial_profile: Optional[CitizenFinancialProfile],
        factors_by_scheme: Dict[str, SchemeSuitabilityFactors],
        max_candidates: int = 4,
    ) -> List[RecommendedCandidate]:
        """
        Selects 1 to N schemes from ranked_schemes.
        """
        if not ranked_schemes:
            return []

        # Enforce Hard Required Horizon / Need-by Date Feasibility upfront:
        # A scheme whose contractual maturity, lock-in, or duration rules exceed
        # the user's maximum required horizon is HARD-INFEASIBLE for portfolio construction.
        max_h = goal.get_max_required_horizon_years() if goal else None
        if max_h is not None:
            ranked_schemes = [
                s for s in ranked_schemes
                if is_scheme_horizon_feasible(factors_by_scheme.get(s.scheme_id), max_h)
            ]
        if not ranked_schemes:
            return []

        # 1. Determine available investment amount
        total_amount = 0.0
        if financial_profile and financial_profile.available_lump_sum_inr is not None:
            total_amount = float(financial_profile.available_lump_sum_inr)
        elif goal and goal.approximate_investment_amount is not None:
            total_amount = float(goal.approximate_investment_amount)
        elif goal and goal.lump_sum_investment_inr is not None:
            total_amount = float(goal.lump_sum_investment_inr)

        # Enforce lump-sum product compatibility when deploying positive capital:
        if total_amount > 0:
            ranked_schemes = [
                s for s in ranked_schemes
                if is_lump_sum_compatible(s.scheme_id, factors_by_scheme.get(s.scheme_id))
            ]
        if not ranked_schemes:
            return []

        # 2. Extract citizen needs/context
        req_liquidity = goal.required_liquidity if goal else None
        target_horizon = goal.target_horizon if goal else None

        selected_needs: Set[str] = set()
        if preferences and preferences.selected_needs:
            selected_needs = {n.lower() for n in preferences.selected_needs}
        if preferences and preferences.priority_order:
            selected_needs.update({p.lower() for p in preferences.priority_order})

        has_p_order = bool(preferences and preferences.priority_order)
        has_liq_in_order = any(p.lower() in ("easy_access", "liquidity", "emergency", "access") for p in (preferences.priority_order if preferences and preferences.priority_order else []))
        if has_p_order and not has_liq_in_order and req_liquidity != LiquidityRequirement.HIGH:
            needs_liquidity = False
        else:
            needs_liquidity = (
                req_liquidity in (LiquidityRequirement.HIGH, LiquidityRequirement.MEDIUM)
                or "liquidity" in selected_needs
                or "easy_access" in selected_needs
            )
        needs_regular_income = (
            "regular_income" in selected_needs
            or "income" in selected_needs
            or (goal and goal.primary_goal == GoalCategory.REGULAR_INCOME)
        )

        # 3. Base candidate selection: Start with #1 ranked scheme
        s1 = ranked_schemes[0]
        f1 = factors_by_scheme.get(s1.scheme_id)

        # Filter out schemes with negligible scores (score < 25.0)
        viable_schemes = [s for s in ranked_schemes if s.final_score >= 25.0]
        if not viable_schemes:
            viable_schemes = [s1]

        selected_schemes: List[ScoredSchemeRecommendation] = [viable_schemes[0]]
        selected_ids: Set[str] = {viable_schemes[0].scheme_id}
        assigned_roles: Dict[str, str] = {}

        is_long_horizon = (
            goal is not None
            and (
                goal.target_horizon in (TimeHorizon.LONG_TERM, TimeHorizon.MEDIUM_TERM)
                or (goal.target_horizon_years is not None and goal.target_horizon_years >= 3)
            )
        )
        if f1 and f1.liquidity_level == SchemeLiquidityLevel.HIGH and is_long_horizon:
            # On-demand account acts as portfolio liquidity buffer rather than long-term growth anchor
            assigned_roles[s1.scheme_id] = "LIQUIDITY_BUFFER"
            growth_candidates = [
                s for s in viable_schemes
                if s.scheme_id not in selected_ids
                and factors_by_scheme.get(s.scheme_id)
                and factors_by_scheme[s.scheme_id].liquidity_level != SchemeLiquidityLevel.HIGH
            ]
            if growth_candidates:
                primary_growth = growth_candidates[0]
                selected_schemes.insert(0, primary_growth)
                selected_ids.add(primary_growth.scheme_id)
                assigned_roles[primary_growth.scheme_id] = "PRIMARY_GROWTH"
                s1 = primary_growth
                f1 = factors_by_scheme.get(s1.scheme_id)
        else:
            # Assign initial role to #1 scheme
            if f1 and f1.has_regular_income:
                assigned_roles[s1.scheme_id] = "REGULAR_PAYOUT"
            elif f1 and (f1.interest_rate_nominal or 0.0) >= 7.5:
                assigned_roles[s1.scheme_id] = "PRIMARY_GROWTH"
            else:
                assigned_roles[s1.scheme_id] = "CORE_PORTFOLIO"

        # 4. Check Triggers for Multi-Scheme Selection (1 -> N)

        # Trigger A: Statutory Capacity Saturation
        # If the top scheme has a statutory limit lower than total_amount, additional capacity is required
        c1_limit = f1.max_investment_inr if f1 else None
        capacity_deficit = (
            total_amount > 0 and c1_limit is not None and total_amount > c1_limit
        )

        if capacity_deficit:
            # Scheme 1 cannot absorb all capital. Find best scheme(s) capable of absorbing remaining capital.
            absorption_candidates = []
            for cand in ranked_schemes[1:]:
                if cand.scheme_id in selected_ids:
                    continue
                if CandidateSelector._is_redundant(cand.scheme_id, selected_ids):
                    continue
                f_cand = factors_by_scheme.get(cand.scheme_id)
                cand_limit = f_cand.max_investment_inr if f_cand else None
                if cand_limit is not None and cand_limit <= 0:
                    continue  # Saturated / no headroom
                absorption_candidates.append((cand, f_cand, cand_limit))

            # If user prioritized higher returns, prefer highest nominal yield among absorption schemes
            if "higher_returns" in selected_needs or "returns" in selected_needs:
                absorption_candidates.sort(
                    key=lambda item: (
                        -(item[1].interest_rate_nominal or 0.0) if item[1] else 0.0,
                        -item[0].final_score
                    )
                )

            cum_absorbed = 0.0
            deficit_to_absorb = total_amount - c1_limit
            for cand, f_cand, cand_limit in absorption_candidates:
                selected_schemes.append(cand)
                selected_ids.add(cand.scheme_id)
                assigned_roles[cand.scheme_id] = "CAPITAL_ABSORPTION"

                if cand_limit is None:
                    break
                cum_absorbed += cand_limit
                if cum_absorbed >= deficit_to_absorb:
                    break
                if len(selected_schemes) >= max_candidates:
                    break

        # Trigger B: Conflicting Needs / Liquidity Buffer
        # If citizen needs liquidity access, check if buffer is required:
        # 1. High liquidity / easy access requires pure HIGH liquidity (PO_SB)
        # 2. General liquidity requirement requires buffer if all selected are LOW liquidity
        has_high_liquidity = any(
            factors_by_scheme.get(s.scheme_id) is not None
            and factors_by_scheme[s.scheme_id].liquidity_level == SchemeLiquidityLevel.HIGH
            for s in selected_schemes
        )
        needs_high_liq_buffer = (
            (req_liquidity == LiquidityRequirement.HIGH or "easy_access" in selected_needs)
            and not has_high_liquidity
        )
        all_low_liquidity = all(
            factors_by_scheme.get(s.scheme_id) is None
            or factors_by_scheme[s.scheme_id].liquidity_level == SchemeLiquidityLevel.LOW
            for s in selected_schemes
        )
        trigger_b_needed = needs_high_liq_buffer or (needs_liquidity and all_low_liquidity)
        if trigger_b_needed and len(selected_schemes) < max_candidates:
            # Prioritize pure HIGH liquidity (on-demand savings account PO_SB) first;
            # fall back to MEDIUM only if no HIGH liquidity candidate exists
            high_liq = [
                cand for cand in ranked_schemes
                if cand.scheme_id not in selected_ids
                and factors_by_scheme.get(cand.scheme_id)
                and factors_by_scheme[cand.scheme_id].liquidity_level == SchemeLiquidityLevel.HIGH
                and not CandidateSelector._is_redundant(cand.scheme_id, selected_ids)
            ]
            med_liq = [
                cand for cand in ranked_schemes
                if cand.scheme_id not in selected_ids
                and factors_by_scheme.get(cand.scheme_id)
                and factors_by_scheme[cand.scheme_id].liquidity_level == SchemeLiquidityLevel.MEDIUM
                and not CandidateSelector._is_redundant(cand.scheme_id, selected_ids)
            ]
            liq_pick = high_liq[0] if high_liq else (med_liq[0] if med_liq else None)
            if liq_pick is not None:
                selected_schemes.append(liq_pick)
                selected_ids.add(liq_pick.scheme_id)
                assigned_roles[liq_pick.scheme_id] = "LIQUIDITY_BUFFER"

        # Trigger C: Regular Income Complement
        all_lump_sum = all(
            factors_by_scheme.get(s.scheme_id) is None
            or not factors_by_scheme[s.scheme_id].has_regular_income
            for s in selected_schemes
        )
        if needs_regular_income and all_lump_sum and len(selected_schemes) < max_candidates:
            for cand in ranked_schemes:
                if cand.scheme_id in selected_ids:
                    continue
                f_cand = factors_by_scheme.get(cand.scheme_id)
                if f_cand and f_cand.has_regular_income:
                    selected_schemes.append(cand)
                    selected_ids.add(cand.scheme_id)
                    assigned_roles[cand.scheme_id] = "REGULAR_PAYOUT"
                    break

        # Check if schemes were tagged with trade-offs in recommendation_engine
        for s in ranked_schemes:
            if any("[HORIZON]" in to for to in s.trade_offs):
                if any("80C" in to or "tax" in to.lower() for to in s.trade_offs):
                    assigned_roles[s.scheme_id] = "TAX_SAVING_TRADEOFF"
                elif any("regular income" in to.lower() or "payout" in to.lower() for to in s.trade_offs):
                    assigned_roles[s.scheme_id] = "REGULAR_PAYOUT_TRADEOFF"
                else:
                    assigned_roles[s.scheme_id] = "DURATION_TRADEOFF"
            elif any("[TAX_BENEFIT]" in to or "[REGULAR_INCOME]" in to or "[DURATION]" in to for to in s.trade_offs):
                assigned_roles[s.scheme_id] = "HORIZON_MATCH"

        # Trigger D: Trade-off or Complement Inclusion
        if len(selected_schemes) == 1 and len(viable_schemes) > 1:
            s2 = viable_schemes[1]
            is_tradeoff_pair = "TRADEOFF" in assigned_roles.get(s2.scheme_id, "")
            if is_tradeoff_pair:
                selected_schemes.append(s2)
                selected_ids.add(s2.scheme_id)
                if s2.scheme_id not in assigned_roles:
                    assigned_roles[s2.scheme_id] = "DURATION_TRADEOFF"
            # Only add a 2nd scheme under score margin if there is a genuine structural reason
            # (e.g. capacity deficit, liquidity need, or payout need). Do NOT force diversification
            # when s1 has full capacity and satisfies all criteria.
            elif capacity_deficit or needs_liquidity or needs_regular_income:
                if (s1.final_score - s2.final_score) <= 6.0:
                    if not CandidateSelector._is_redundant(s2.scheme_id, selected_ids):
                        selected_schemes.append(s2)
                        selected_ids.add(s2.scheme_id)
                        assigned_roles[s2.scheme_id] = "CORE_PORTFOLIO"

        # Trigger E: Recurring Monthly Contribution Capacity Complement
        has_monthly_capacity = (
            financial_profile is not None
            and financial_profile.monthly_contribution_capacity_inr is not None
            and financial_profile.monthly_contribution_capacity_inr > 0
        )
        if has_monthly_capacity and "PO_RD" not in selected_ids and len(selected_schemes) < max_candidates:
            for cand in ranked_schemes:
                if cand.scheme_id == "PO_RD":
                    selected_schemes.append(cand)
                    selected_ids.add("PO_RD")
                    assigned_roles["PO_RD"] = "MONTHLY_RECURRING"
                    break

        # 5. Build RecommendedCandidate objects with full allocation-ready metadata
        candidates: List[RecommendedCandidate] = []
        for idx, s in enumerate(selected_schemes, start=1):
            f = factors_by_scheme.get(s.scheme_id)
            role = assigned_roles.get(s.scheme_id, "CORE_PORTFOLIO")

            rate = f.interest_rate_nominal if f else None
            rate_display = f"{rate:.2f}% p.a." if rate is not None else "Statutory Rate"

            max_dep = f.max_investment_inr if f else None
            is_capped = bool(max_dep is not None and total_amount > 0 and total_amount > max_dep)

            # Build criteria score dictionary
            crit_scores = {
                c.value: round(item.normalized_score, 2)
                for c, item in s.criterion_breakdown.items()
            }

            # Generate grounded citizen-facing why_included rationale
            why_inc = CandidateSelector._generate_why_included(
                scheme_id=s.scheme_id,
                scheme_name=s.scheme_name,
                role=role,
                match_score=s.final_score,
                rate_display=rate_display,
                is_capped=is_capped,
                max_dep=max_dep,
                total_amount=total_amount,
                factors=f
            )

            rec_candidate = RecommendedCandidate(
                scheme_id=s.scheme_id,
                scheme_name=s.scheme_name,
                category_id=s.category_id,
                match_score=round(s.final_score, 2),
                rank=idx,
                role=role,
                suitability_status=s.suitability_status,
                suitability_reasons=s.suitability_reasons,
                criteria_scores=crit_scores,
                positive_drivers=s.positive_drivers,
                trade_offs=s.trade_offs,
                statutory_constraints={
                    "min_investment_inr": f.min_investment_inr if f else None,
                    "max_investment_inr": max_dep,
                    "statutory_tenure_years": f.statutory_tenure_years if f else None,
                    "lock_in_years": f.lock_in_years if f else None,
                    "is_tax_saving_80c": f.is_tax_saving_80c if f else False,
                },
                complementary_characteristics={
                    "interest_rate_nominal": rate,
                    "interest_rate_display": rate_display,
                    "liquidity_level": f.liquidity_level.value if f else "MEDIUM",
                    "payout_nature": f.payout_nature.value if f else "LUMP_SUM_MATURITY",
                    "has_regular_income": f.has_regular_income if f else False,
                },
                allocation_capacity={
                    "maximum_allocatable_amount_inr": s.maximum_allocatable_amount_inr or (min(total_amount, max_dep) if max_dep and total_amount > 0 else total_amount),
                    "remaining_headroom_inr": s.remaining_headroom_inr or max_dep,
                    "is_statutorily_capped": is_capped,
                    "financial_explanation": s.financial_explanation or (f"Statutory ceiling: INR {max_dep:,.2f}" if max_dep else "No statutory upper ceiling."),
                },
                why_included=why_inc,
            )
            candidates.append(rec_candidate)

        return candidates

    @staticmethod
    def _is_redundant(scheme_id: str, existing_ids: Set[str]) -> bool:
        """Avoids adding multiple variants of the same product type (e.g. 1yr, 2yr, 3yr TD)."""
        if scheme_id.startswith("PO_TD_"):
            return any(eid.startswith("PO_TD_") for eid in existing_ids)
        if scheme_id.startswith("PLI_") and any(eid.startswith("PLI_") for eid in existing_ids):
            return True
        if scheme_id.startswith("RPLI_") and any(eid.startswith("RPLI_") for eid in existing_ids):
            return True
        return False

    @staticmethod
    def _generate_why_included(
        scheme_id: str,
        scheme_name: str,
        role: str,
        match_score: float,
        rate_display: str,
        is_capped: bool,
        max_dep: Optional[float],
        total_amount: float,
        factors: Optional[SchemeSuitabilityFactors]
    ) -> str:
        if role == "PRIMARY_GROWTH":
            cap_note = f" (statutory annual ceiling of ₹{max_dep:,.0f} applies)" if is_capped and max_dep else ""
            return f"Top-ranked growth vehicle delivering {rate_display} with sovereign capital safety{cap_note}."
        elif role == "CAPITAL_ABSORPTION":
            ceiling_str = f"up to ₹{max_dep:,.0f}" if max_dep else "with no upper statutory limit"
            return f"Selected to absorb remaining investment capital {ceiling_str} while preserving high returns."
        elif role == "LIQUIDITY_BUFFER":
            return f"Provides accessible liquidity and shorter lock-in to meet your potential intermediate cash needs."
        elif role == "REGULAR_PAYOUT":
            return f"Provides guaranteed periodic monthly/quarterly payouts to satisfy your regular income preference."
        elif role == "TAX_EFFICIENCY":
            return f"Selected for Section 80C tax deduction and tax-free interest under Section 10."
        else:
            return f"High-suitability postal investment matching your profile priorities and duration comfort."
