"""
Dak Nivesh Generalized Portfolio Allocation Engine.

Solves the constrained multi-scheme portfolio optimization problem for 1 to N candidate schemes:
    Choose allocation amounts x_i (INR)
    such that:
        1. Exact Capital Conservation: Sum(x_i) <= available_capital
        2. Statutory Ceilings: x_i <= MaxDeposit_i (e.g., SSA/PPF annual cap of ₹1,50,000)
        3. Statutory Floor: x_i >= MinDeposit_i (if x_i > 0)
        4. Statutory Denomination / Multiple: x_i % Multiple_i == 0
        5. Objective Optimization: Maximizes portfolio utility V(P) balancing suitability,
           return yield, tax coverage, liquidity coverage, income coverage, goal alignment,
           capital deployment efficiency, and functional complementarity vs. fragmentation friction.
        6. Marginal Value Gate: Adds secondary/tertiary schemes only when they provide positive
           net marginal value over single/pair structures.
        7. Dynamic Role Assignment: Machine-readable roles derived from actual contribution.
"""

import math
import logging
from typing import Dict, List, Optional, Any, Set, Tuple

from src.dak_nivesh.citizen_domain.goals import CitizenGoal, LiquidityRequirement, TimeHorizon, GoalCategory
from src.dak_nivesh.citizen_domain.preferences import CitizenPreferences, PreferenceCriterion
from src.dak_nivesh.citizen_domain.citizen_financial_profile import CitizenFinancialProfile
from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile
from src.dak_nivesh.citizen_domain.portfolio_requirements import PortfolioRequirements
from src.dak_nivesh.citizen_domain.scheme_factors import (
    SchemeSuitabilityFactors,
    SchemeLiquidityLevel,
    is_scheme_horizon_feasible,
    is_lump_sum_compatible,
)
from src.dak_nivesh.recommendation_contract.result_models import (
    RecommendedCandidate,
    SchemeAllocation,
    PortfolioAllocation,
)

logger = logging.getLogger("dak_nivesh.recommendation_contract.portfolio_allocator")

# Documented operational fragmentation penalty rate per additional scheme beyond 1.
# Reflects administrative friction, multiple passbook maintenance, and paperwork overhead
# for Indian citizens. Holding K active schemes incurs a penalty of (K - 1) * FRAGMENTATION_PENALTY_RATE.
FRAGMENTATION_PENALTY_RATE: float = 0.005

# Standard statutory deposit multiples by canonical scheme
STATUTORY_DEPOSIT_MULTIPLES: Dict[str, float] = {
    "PO_SSA": 50.0,
    "PO_PPF": 50.0,
    "PO_NSC": 100.0,
    "PO_NSC_VIII": 100.0,
    "PO_KVP": 1000.0,
    "PO_MIS": 1000.0,
    "PO_SCSS": 1000.0,
    "PO_TD_1YR": 100.0,
    "PO_TD_2YR": 100.0,
    "PO_TD_3YR": 100.0,
    "PO_TD_5YR": 100.0,
    "PO_RD": 10.0,
    "PO_SB": 500.0,
}

# Statutory minimums fallback
STATUTORY_MINIMUMS: Dict[str, float] = {
    "PO_SSA": 250.0,
    "PO_PPF": 500.0,
    "PO_NSC": 1000.0,
    "PO_NSC_VIII": 1000.0,
    "PO_KVP": 1000.0,
    "PO_MIS": 1000.0,
    "PO_SCSS": 1000.0,
    "PO_TD_1YR": 1000.0,
    "PO_TD_2YR": 1000.0,
    "PO_TD_3YR": 1000.0,
    "PO_TD_5YR": 1000.0,
    "PO_RD": 100.0,
    "PO_SB": 500.0,
}


class DakNiveshLiquidityPolicy:
    """
    Transparent, documented policy translating qualitative access requirements
    into mathematically defensible target ranges.
    """
    POLICY_GUIDELINES: Dict[LiquidityRequirement, Dict[str, Any]] = {
        LiquidityRequirement.LOW: {
            "name": "Long-Term Wealth Accumulation (No Anticipated Early Liquidity)",
            "min_ratio": 0.00,
            "max_ratio": 0.00,
            "default_ratio": 0.00,
            "description": "User stated no expectation of needing funds early; 100% of capital directed to long-term compounding.",
        },
        LiquidityRequirement.MEDIUM: {
            "name": "Balanced Liquidity Reserve (Potential Intermediate Need)",
            "min_ratio": 0.05,
            "max_ratio": 0.25,
            "default_ratio": 0.15,
            "description": "User may need some money along the way; liquidity reserve is targeted between 5% and 25% based on priority ranking.",
        },
        LiquidityRequirement.HIGH: {
            "name": "High Liquidity Buffer (Immediate / Near-Term Accessibility)",
            "min_ratio": 0.20,
            "max_ratio": 0.50,
            "default_ratio": 0.35,
            "description": "User anticipates needing substantial funds soon; liquidity reserve is targeted between 20% and 50% based on priority ranking.",
        },
    }

    @classmethod
    def resolve_target_ratio(
        cls,
        goal: Optional[CitizenGoal],
        preferences: Optional[CitizenPreferences],
    ) -> Tuple[float, Dict[str, Any]]:
        req = goal.required_liquidity if goal else None
        policy_meta = cls.POLICY_GUIDELINES.get(
            req,
            {
                "name": "Default Moderate Liquidity Reserve",
                "min_ratio": 0.05,
                "max_ratio": 0.20,
                "default_ratio": 0.10,
                "description": "Unspecified liquidity requirement; neutral reserve targeted at 10%.",
            }
        )

        min_r = policy_meta["min_ratio"]
        max_r = policy_meta["max_ratio"]

        if min_r == max_r:
            target_ratio = min_r
            norm_weight = 0.0
        else:
            norm_weight = cls._extract_access_weight(preferences)
            target_ratio = min_r + ((max_r - min_r) * norm_weight)

        target_ratio = round(target_ratio, 4)
        audit_details = {
            "stated_access_requirement": req.value if req else "UNSPECIFIED",
            "policy_rule_name": policy_meta["name"],
            "policy_range": f"{min_r * 100:.1f}% - {max_r * 100:.1f}%",
            "priority_weight_access": round(norm_weight, 4),
            "resolved_target_percentage": round(target_ratio * 100.0, 2),
            "policy_rationale": policy_meta["description"],
        }
        return target_ratio, audit_details

    @classmethod
    def _extract_access_weight(cls, preferences: Optional[CitizenPreferences]) -> float:
        if not preferences:
            return 0.50

        if preferences.priority_order:
            order = [p.lower() for p in preferences.priority_order]
            target_idx = None
            for idx, p in enumerate(order):
                if p in ("easy_access", "liquidity", "access", "emergency"):
                    target_idx = idx
                    break

            if target_idx is not None:
                RANK_WEIGHTS = [0.80, 0.60, 0.425, 0.25, 0.15]
                return RANK_WEIGHTS[min(target_idx, len(RANK_WEIGHTS) - 1)]

        if preferences.liquidity_priority is not None:
            return min(1.0, max(0.0, preferences.liquidity_priority / 100.0))

        return 0.50


class PortfolioAllocator:
    """
    Deterministic, rule-grounded constrained portfolio allocator for DakNivesh.
    Evaluates complete feasible universe of singles, pairs, and triples.
    """

    @classmethod
    def allocate(
        cls,
        candidates: List[RecommendedCandidate],
        total_capital: float,
        goal: Optional[CitizenGoal] = None,
        preferences: Optional[CitizenPreferences] = None,
        financial_profile: Optional[CitizenFinancialProfile] = None,
        factors_by_scheme: Optional[Dict[str, SchemeSuitabilityFactors]] = None,
        citizen: Optional[CitizenProfile] = None,
    ) -> PortfolioAllocation:
        factors_map = factors_by_scheme or {}

        if total_capital <= 0.0:
            return PortfolioAllocation(
                total_investment_inr=total_capital,
                total_allocated_inr=0.0,
                unallocated_amount_inr=0.0,
                allocation_status="ZERO_CAPITAL",
                allocation_method="CONSTRAINED_PORTFOLIO_OPTIMIZATION",
                allocation_explanation="No available investment capital specified to allocate.",
                allocations=[],
                policy_assumptions={},
                audit_notes=["Total capital <= 0; allocation aborted."],
            )

        # Enforce Hard Required Horizon & Lump-Sum Contribution-Mode Compatibility upfront:
        # A scheme whose contractual maturity, statutory lock-in, or duration rules exceed
        # the user's required horizon, or which requires recurring monthly contributions /
        # insurance premiums (RD, PLI, APY), is strictly excluded from lump-sum portfolio allocation.
        max_h = goal.get_max_required_horizon_years() if goal else None
        feasible_candidates = [
            c for c in candidates
            if is_lump_sum_compatible(c.scheme_id, factors_map.get(c.scheme_id))
            and (max_h is None or is_scheme_horizon_feasible(factors_map.get(c.scheme_id), max_h))
        ]

        if not feasible_candidates:
            return PortfolioAllocation(
                total_investment_inr=total_capital,
                total_allocated_inr=0.0,
                unallocated_amount_inr=total_capital,
                allocation_status="NO_CANDIDATES",
                allocation_method="CONSTRAINED_PORTFOLIO_OPTIMIZATION",
                allocation_explanation=f"No eligible candidates available to allocate ₹{total_capital:,.2f}.",
                allocations=[],
                policy_assumptions={},
                audit_notes=["No suitable candidates passed candidate selection stage."],
            )

        # Derive Domain-Level Portfolio Requirements
        req = PortfolioRequirements.from_inputs(
            total_capital=total_capital,
            citizen=citizen,
            goal=goal,
            preferences=preferences,
            financial_profile=financial_profile,
        )

        target_ratio, policy_meta = DakNiveshLiquidityPolicy.resolve_target_ratio(goal, preferences)
        if not req.has_liquidity_requirement:
            target_ratio = 0.0

        # ----------------------------------------------------------------------
        # Search Complete Feasible Universe:
        # 1. Evaluate all Feasible Singles (P1)
        # 2. Evaluate all Feasible Pairs (P2)
        # 3. Evaluate all Feasible Triples (P3)
        # ----------------------------------------------------------------------

        # 1. Singles
        best_p1: Optional[PortfolioAllocation] = None
        best_v1: float = -999999.0
        best_audit1: Dict[str, Any] = {}

        for c in feasible_candidates:
            p_s, v_s, a_s = cls._build_single_scheme_allocation(
                c, total_capital, req, factors_map, policy_meta,
                goal=goal, preferences=preferences, financial_profile=financial_profile, citizen=citizen
            )
            if v_s > best_v1:
                best_v1 = v_s
                best_p1 = p_s
                best_audit1 = a_s

        # 2. Pairs
        best_p2: Optional[PortfolioAllocation] = None
        best_v2: float = -999999.0
        best_audit2: Dict[str, Any] = {}

        num_cands = len(feasible_candidates)
        for i in range(num_cands):
            for j in range(i + 1, num_cands):
                c1 = feasible_candidates[i]
                c2 = feasible_candidates[j]
                if cls._is_redundant_pair(c1.scheme_id, c2.scheme_id):
                    continue

                res2 = cls._build_two_scheme_allocation(
                    c1, c2, total_capital, req, factors_map, policy_meta,
                    goal=goal, preferences=preferences, financial_profile=financial_profile, citizen=citizen
                )
                if res2 is not None:
                    p2, v2, a2 = res2
                    if v2 > best_v2:
                        best_v2 = v2
                        best_p2 = p2
                        best_audit2 = a2

        # 3. Triples
        best_p3: Optional[PortfolioAllocation] = None
        best_v3: float = -999999.0
        best_audit3: Dict[str, Any] = {}

        for i in range(num_cands):
            for j in range(i + 1, num_cands):
                for k in range(j + 1, num_cands):
                    c1 = feasible_candidates[i]
                    c2 = feasible_candidates[j]
                    c3 = feasible_candidates[k]
                    if cls._is_redundant_triple(c1.scheme_id, c2.scheme_id, c3.scheme_id):
                        continue

                    res3 = cls._build_three_scheme_allocation(
                        c1, c2, c3, total_capital, req, factors_map, policy_meta,
                        goal=goal, preferences=preferences, financial_profile=financial_profile, citizen=citizen
                    )
                    if res3 is not None:
                        p3, v3, a3 = res3
                        if v3 > best_v3:
                            best_v3 = v3
                            best_p3 = p3
                            best_audit3 = a3

        # ----------------------------------------------------------------------
        # Formal Marginal Value Decision Gate:
        # Compare Best Single (P1*) vs Best Pair (P2*) vs Best Triple (P3*)
        # ΔV2 = V(P2*) - V(P1*)
        # ΔV3 = V(P3*) - V(P2*)
        # ----------------------------------------------------------------------
        delta_v2 = (best_v2 - best_v1) if (best_p2 and best_p1) else -999.0
        delta_v3 = (best_v3 - best_v2) if (best_p3 and best_p2) else -999.0

        # Multi-scheme selection is ONLY justified if it provides net positive marginal utility
        if best_p2 is not None and delta_v2 > 0.0:
            if best_p3 is not None and best_v3 > best_v1 and delta_v3 > 0.0:
                winner_mode = "THREE_SCHEME"
                winner_v = best_v3
                winner_portfolio = best_p3
                winner_audit = best_audit3
            else:
                winner_mode = "TWO_SCHEME"
                winner_v = best_v2
                winner_portfolio = best_p2
                winner_audit = best_audit2
        else:
            winner_mode = "SINGLE"
            winner_v = best_v1
            winner_portfolio = best_p1
            winner_audit = best_audit1

        comp_summary = (
            f"Formal Portfolio Comparison: "
            f"Single V={best_v1:.4f} (best: {best_p1.allocations[0].scheme_name if best_p1 else 'N/A'}), "
            f"Two-Scheme V={best_v2:.4f} (ΔV2={delta_v2:+.4f}), "
            f"Three-Scheme V={best_v3:.4f} (ΔV3={delta_v3:+.4f}). Winner: {winner_mode}."
        )
        winner_portfolio.audit_notes.insert(0, comp_summary)

        # Attach comprehensive Phase 9.1 optimization diagnostics
        diagnostics = {
            "feasible_candidate_universe": [c.scheme_id for c in feasible_candidates],
            "best_single": {
                "schemes": [a.scheme_id for a in best_p1.allocations] if best_p1 else [],
                "utility": round(best_v1, 4),
                "allocations": {a.scheme_id: a.allocated_amount_inr for a in best_p1.allocations} if best_p1 else {},
            },
            "best_pair": {
                "schemes": [a.scheme_id for a in best_p2.allocations] if best_p2 else [],
                "utility": round(best_v2, 4) if best_p2 else None,
                "marginal_value_over_single": round(delta_v2, 4) if (best_p2 and best_p1) else None,
                "allocations": {a.scheme_id: a.allocated_amount_inr for a in best_p2.allocations} if best_p2 else {},
            },
            "best_triple": {
                "schemes": [a.scheme_id for a in best_p3.allocations] if best_p3 else [],
                "utility": round(best_v3, 4) if best_p3 else None,
                "marginal_value_over_pair": round(delta_v3, 4) if (best_p3 and best_p2) else None,
                "allocations": {a.scheme_id: a.allocated_amount_inr for a in best_p3.allocations} if best_p3 else {},
            },
            "winner_mode": winner_mode,
            "winner_utility": round(winner_v, 4),
            "requirement_coverage": winner_audit.get("requirement_coverage", {}),
            "unmet_requirements": winner_audit.get("unmet_requirements", []),
            "residual_capital_inr": winner_portfolio.unallocated_amount_inr,
            "fragmentation_penalty": winner_audit.get("P_frag", 0.0),
        }
        winner_portfolio.policy_assumptions["portfolio_optimization_diagnostics"] = diagnostics
        return winner_portfolio

    # -------------------------------------------------------------------------
    # Redundancy Checks
    # -------------------------------------------------------------------------

    @staticmethod
    def _is_redundant_pair(sid1: str, sid2: str) -> bool:
        if sid1 == sid2:
            return True
        if sid1.startswith("PO_TD_") and sid2.startswith("PO_TD_"):
            return True
        if sid1.startswith("PLI_") and sid2.startswith("PLI_"):
            return True
        if sid1.startswith("RPLI_") and sid2.startswith("RPLI_"):
            return True
        return False

    @staticmethod
    def _is_redundant_triple(sid1: str, sid2: str, sid3: str) -> bool:
        ids = [sid1, sid2, sid3]
        if len(set(ids)) < 3:
            return True
        td_count = sum(1 for sid in ids if sid.startswith("PO_TD_"))
        if td_count > 1:
            return True
        pli_count = sum(1 for sid in ids if sid.startswith("PLI_") or sid.startswith("RPLI_"))
        if pli_count > 1:
            return True
        return False

    # -------------------------------------------------------------------------
    # Sizing Engines
    # -------------------------------------------------------------------------

    @classmethod
    def _build_single_scheme_allocation(
        cls,
        cand: RecommendedCandidate,
        total_capital: float,
        req: Optional[PortfolioRequirements] = None,
        factors_map: Optional[Dict[str, SchemeSuitabilityFactors]] = None,
        policy_meta: Optional[Dict[str, Any]] = None,
        *,
        goal: Optional[CitizenGoal] = None,
        preferences: Optional[CitizenPreferences] = None,
        financial_profile: Optional[CitizenFinancialProfile] = None,
        citizen: Optional[CitizenProfile] = None,
        **kwargs: Any,
    ) -> Tuple[PortfolioAllocation, float, Dict[str, Any]]:
        if factors_map is None:
            factors_map = {}
        if req is None:
            req = PortfolioRequirements.from_inputs(
                total_capital=total_capital,
                citizen=citizen,
                goal=goal,
                preferences=preferences,
                financial_profile=financial_profile,
            )
        if policy_meta is None:
            _, policy_meta = DakNiveshLiquidityPolicy.resolve_target_ratio(goal, preferences)

        max_limit = cls._get_max_limit(cand, factors_map, financial_profile=financial_profile)
        min_dep = cls._get_min_deposit(cand, factors_map)
        multiple = cls._get_multiple(cand.scheme_id)

        f = factors_map.get(cand.scheme_id)
        nom_rate = (f.interest_rate_nominal if f else None) or 7.5
        rate_str = f"{nom_rate:.2f}% p.a."

        if max_limit is not None and total_capital > max_limit:
            allocated = math.floor(max_limit / multiple) * multiple
            unallocated = round(total_capital - allocated, 2)
            constraints = [f"STATUTORY_CEILING: ₹{max_limit:,.0f}", f"DEPOSIT_MULTIPLE: ₹{multiple:,.0f}"]
            if min_dep > 0:
                constraints.append(f"STATUTORY_MINIMUM: ₹{min_dep:,.0f}")
            reason = (
                f"Allocated statutory annual maximum deposit of ₹{allocated:,.0f} to {cand.scheme_name}. "
                f"Remaining ₹{unallocated:,.0f} cannot be accommodated due to statutory ceiling."
            )
            limiting = f"Statutory ceiling of ₹{max_limit:,.0f}"
            trade_off = "Surplus capital unallocated because single scheme hit statutory limit"
            status = "CAPACITY_CONSTRAINED"
        else:
            allocated = math.floor(total_capital / multiple) * multiple
            unallocated = round(total_capital - allocated, 2)
            constraints = [f"DEPOSIT_MULTIPLE: ₹{multiple:,.0f}"]
            if max_limit is not None:
                constraints.append(f"STATUTORY_CEILING: ₹{max_limit:,.0f}")
            if min_dep > 0:
                constraints.append(f"STATUTORY_MINIMUM: ₹{min_dep:,.0f}")
            reason = (
                f"Single-scheme portfolio chosen: 100% of capital (₹{allocated:,.0f}) is allocated to {cand.scheme_name}. "
                f"This sovereign vehicle accommodates your entire investment within statutory ceilings, "
                f"delivering {rate_str} without yield dilution or artificial portfolio fragmentation."
            )
            limiting = "None (capital fully accommodated within scheme limits)"
            trade_off = "Surplus diversification avoided as single vehicle fully satisfies investment criteria"
            status = "FULLY_ALLOCATED" if unallocated == 0.0 else "PARTIALLY_ALLOCATED"

        role = cls._derive_allocation_role(cand.scheme_id, allocated, total_capital, req, factors_map)

        scheme_alloc = SchemeAllocation(
            scheme_id=cand.scheme_id,
            scheme_name=cand.scheme_name,
            role=role,
            allocated_amount_inr=allocated,
            allocation_percentage=round((allocated / total_capital) * 100.0, 2) if total_capital > 0 else 0.0,
            topsis_score=round(cand.match_score / 100.0, 4),
            allocation_reason=reason,
            constraints_applied=constraints,
            primary_driver=f"Single optimal sovereign vehicle delivering {rate_str} without diversification penalty",
            limiting_factor=limiting,
            trade_off_considered=trade_off,
        )

        v_score, audit_m = cls._evaluate_portfolio_objective(
            [scheme_alloc], total_capital, req, factors_map
        )

        port = PortfolioAllocation(
            total_investment_inr=total_capital,
            total_allocated_inr=allocated,
            unallocated_amount_inr=unallocated,
            allocation_status=status,
            allocation_method="CONSTRAINED_PORTFOLIO_OPTIMIZATION",
            allocation_explanation=reason,
            allocations=[scheme_alloc],
            policy_assumptions=policy_meta or {},
            audit_notes=[
                f"Single-scheme candidate: {cand.scheme_id} evaluated with V={v_score:.4f} (allocated ₹{allocated:,.0f}, unallocated ₹{unallocated:,.0f})."
            ],
        )
        return port, v_score, audit_m

    @classmethod
    def _build_two_scheme_allocation(
        cls,
        c1: RecommendedCandidate,
        c2: RecommendedCandidate,
        total_capital: float,
        req: Optional[PortfolioRequirements] = None,
        factors_map: Optional[Dict[str, SchemeSuitabilityFactors]] = None,
        policy_meta: Optional[Dict[str, Any]] = None,
        *,
        goal: Optional[CitizenGoal] = None,
        preferences: Optional[CitizenPreferences] = None,
        financial_profile: Optional[CitizenFinancialProfile] = None,
        citizen: Optional[CitizenProfile] = None,
        **kwargs: Any,
    ) -> Optional[Tuple[PortfolioAllocation, float, Dict[str, Any]]]:
        if total_capital <= 0.0:
            return None

        if factors_map is None:
            factors_map = {}
        if req is None:
            req = PortfolioRequirements.from_inputs(
                total_capital=total_capital,
                citizen=citizen,
                goal=goal,
                preferences=preferences,
                financial_profile=financial_profile,
            )
        if policy_meta is None:
            _, policy_meta = DakNiveshLiquidityPolicy.resolve_target_ratio(goal, preferences)

        allocated_by_id: Dict[str, float] = {c1.scheme_id: 0.0, c2.scheme_id: 0.0}
        constraints_by_id: Dict[str, List[str]] = {c1.scheme_id: [], c2.scheme_id: []}
        reasons_by_id: Dict[str, str] = {}
        primary_drivers_by_id: Dict[str, str] = {}
        limiting_factors_by_id: Dict[str, str] = {}
        trade_offs_by_id: Dict[str, str] = {}
        absorbing_schemes: Set[str] = set()

        c1_max = cls._get_max_limit(c1, factors_map, financial_profile=financial_profile)
        c2_max = cls._get_max_limit(c2, factors_map, financial_profile=financial_profile)
        c1_mult = cls._get_multiple(c1.scheme_id)
        c2_mult = cls._get_multiple(c2.scheme_id)

        has_sb = (c1.scheme_id == "PO_SB" or c2.scheme_id == "PO_SB")
        has_capped = (c1_max is not None and total_capital > c1_max) or (c2_max is not None and total_capital > c2_max)

        # Case 1: PO_SB present AND citizen has a meaningful liquidity requirement
        if has_sb and req.has_liquidity_requirement and req.target_liquidity_ratio > 0.0:
            liq_c = c1 if c1.scheme_id == "PO_SB" else c2
            other_c = c2 if liq_c == c1 else c1
            l_mult = cls._get_multiple(liq_c.scheme_id)
            o_mult = cls._get_multiple(other_c.scheme_id)
            o_max = cls._get_max_limit(other_c, factors_map, financial_profile=financial_profile)

            raw_liq = round(total_capital * req.target_liquidity_ratio, 2)
            snapped_liq = math.floor(raw_liq / l_mult) * l_mult
            min_dep_l = cls._get_min_deposit(liq_c, factors_map)
            snapped_liq = max(snapped_liq, min_dep_l if snapped_liq > 0 else 0.0)

            growth_cap = round(total_capital - snapped_liq, 2)
            if o_max is not None and growth_cap > o_max:
                alloc_o = math.floor(o_max / o_mult) * o_mult
                surplus = round(growth_cap - alloc_o, 2)
                snapped_liq += surplus
            else:
                alloc_o = math.floor(growth_cap / o_mult) * o_mult
                rem = round(growth_cap - alloc_o, 2)
                if rem > 0:
                    snapped_liq += rem

            allocated_by_id[liq_c.scheme_id] = snapped_liq
            allocated_by_id[other_c.scheme_id] = alloc_o

            pct_l = f"{round((snapped_liq / total_capital) * 100.0, 1)}%"
            reasons_by_id[liq_c.scheme_id] = (
                f"Allocated ₹{snapped_liq:,.0f} ({pct_l}) as an accessible liquidity reserve "
                f"to satisfy your stated access requirement."
            )
            constraints_by_id[liq_c.scheme_id] = ["LIQUIDITY_BUFFER_ROLE", f"TARGET_LIQUIDITY_RATIO: {req.target_liquidity_ratio * 100:.0f}%"]
            primary_drivers_by_id[liq_c.scheme_id] = "On-demand cash accessibility matching stated access requirement"
            limiting_factors_by_id[liq_c.scheme_id] = "Sized to DakNivesh liquidity policy target to prevent yield drag"
            trade_offs_by_id[liq_c.scheme_id] = "Yield sacrificed relative to term deposit to guarantee immediate access."

            reasons_by_id[other_c.scheme_id] = (
                f"Allocated ₹{alloc_o:,.0f} to anchor term growth, securing sovereign fixed returns."
            )
            constraints_by_id[other_c.scheme_id] = ["CAPITAL_ABSORPTION_ROLE"]
            primary_drivers_by_id[other_c.scheme_id] = "Top-ranked growth vehicle matching horizon comfort"
            limiting_factors_by_id[other_c.scheme_id] = "Residual available capital after fulfilling liquidity reserve"
            trade_offs_by_id[other_c.scheme_id] = "Fixed term lock-in accepted to secure yield premium."

        # Case 2: One candidate is statutorily capped below capital (e.g. PPF, SSA, MIS)
        elif has_capped:
            capped_c = c1 if (c1_max is not None and total_capital > c1_max) else c2
            absorb_c = c2 if capped_c == c1 else c1
            f_capped = factors_map.get(capped_c.scheme_id)
            f_absorb = factors_map.get(absorb_c.scheme_id)

            # Check if capped scheme was fulfilling regular income
            if f_capped and f_capped.has_regular_income and req.has_income_requirement:
                # If citizen's primary priority is regular income, absorb_c MUST also provide regular income.
                # Cumulative growth schemes cannot absorb regular income funds.
                is_income_primary = bool(req.raw_needs and req.raw_needs[0] in ("regular_income", "income", "monthly", "payout"))
                if is_income_primary and (not f_absorb or not f_absorb.has_regular_income):
                    return None  # Cannot pair non-income scheme when citizen strictly mandates regular income

            cap_limit = cls._get_max_limit(capped_c, factors_map, financial_profile=financial_profile)
            cap_mult = cls._get_multiple(capped_c.scheme_id)
            abs_mult = cls._get_multiple(absorb_c.scheme_id)
            abs_max = cls._get_max_limit(absorb_c, factors_map, financial_profile=financial_profile)

            alloc_cap = math.floor(cap_limit / cap_mult) * cap_mult
            rem_cap = round(total_capital - alloc_cap, 2)
            if abs_max is not None and rem_cap > abs_max:
                alloc_abs = math.floor(abs_max / abs_mult) * abs_mult
            else:
                alloc_abs = math.floor(rem_cap / abs_mult) * abs_mult

            allocated_by_id[capped_c.scheme_id] = alloc_cap
            allocated_by_id[absorb_c.scheme_id] = alloc_abs

            capped_role = cls._derive_allocation_role(
                capped_c.scheme_id, alloc_cap, total_capital, req, factors_map, is_absorbing_capped_surplus=False
            )
            is_active_requirement_capped = capped_role in ("TAX_EFFICIENCY", "PRIMARY_GROWTH", "REGULAR_PAYOUT")
            if is_active_requirement_capped:
                absorbing_schemes.add(absorb_c.scheme_id)

            reasons_by_id[capped_c.scheme_id] = (
                f"Allocated statutory annual maximum deposit of ₹{alloc_cap:,.0f} under scheme rules "
                f"to maximize sovereign compounding and tax-efficiency benefits."
            )
            constraints_by_id[capped_c.scheme_id] = [f"STATUTORY_ANNUAL_CEILING: ₹{cap_limit:,.0f}"]
            primary_drivers_by_id[capped_c.scheme_id] = "Highest sovereign yield / tax exemption within statutory limit"
            limiting_factors_by_id[capped_c.scheme_id] = f"Statutory annual maximum deposit limit of ₹{cap_limit:,.0f}"
            trade_offs_by_id[capped_c.scheme_id] = f"Capped at ₹{cap_limit:,.0f}; surplus capital diverted to secondary absorption vehicle."

            reasons_by_id[absorb_c.scheme_id] = (
                f"Allocated ₹{alloc_abs:,.0f} to absorb surplus capital beyond primary scheme's statutory ceiling."
            )
            constraints_by_id[absorb_c.scheme_id] = ["CAPITAL_ABSORPTION_ROLE"]
            primary_drivers_by_id[absorb_c.scheme_id] = "Highest available sovereign yield accommodating residual capital"
            limiting_factors_by_id[absorb_c.scheme_id] = "Residual available capital after fulfilling primary scheme ceiling"
            trade_offs_by_id[absorb_c.scheme_id] = "Term lock-in accepted for sovereign return."

        # Case 3: Both uncapped / flexible capacity
        else:
            f1 = factors_map.get(c1.scheme_id)
            f2 = factors_map.get(c2.scheme_id)
            if req.has_income_requirement:
                is_income_primary = bool(req.raw_needs and req.raw_needs[0] in ("regular_income", "income", "monthly", "payout"))
                if is_income_primary:
                    c1_inc = f1.has_regular_income if f1 else False
                    c2_inc = f2.has_regular_income if f2 else False
                    if c1_inc != c2_inc:
                        return None  # Do not dilute 100% regular income into non-income deposit

            u1 = cls._compute_marginal_utility(c1, factors_map, req, preferences)
            u2 = cls._compute_marginal_utility(c2, factors_map, req, preferences)
            sum_u = u1 + u2
            share1 = u1 / sum_u if sum_u > 0 else 0.5
            alloc1 = round((total_capital * share1) / c1_mult) * c1_mult
            rem1 = round(total_capital - alloc1, 2)
            alloc2 = math.floor(rem1 / c2_mult) * c2_mult
            rem_final = round(total_capital - (alloc1 + alloc2), 2)
            if rem_final > 0:
                if c1_max is None or alloc1 + rem_final <= c1_max:
                    alloc1 += rem_final
                elif c2_max is None or alloc2 + rem_final <= c2_max:
                    alloc2 += rem_final

            allocated_by_id[c1.scheme_id] = alloc1
            allocated_by_id[c2.scheme_id] = alloc2

            reasons_by_id[c1.scheme_id] = f"Allocated ₹{alloc1:,.0f} based on preference and yield optimization."
            reasons_by_id[c2.scheme_id] = f"Allocated ₹{alloc2:,.0f} based on preference and yield optimization."
            constraints_by_id[c1.scheme_id] = ["STANDARD_SUITABILITY_ALLOCATION"]
            constraints_by_id[c2.scheme_id] = ["STANDARD_SUITABILITY_ALLOCATION"]
            primary_drivers_by_id[c1.scheme_id] = "Suitability and preference alignment"
            primary_drivers_by_id[c2.scheme_id] = "Suitability and preference alignment"
            limiting_factors_by_id[c1.scheme_id] = "Available capital"
            limiting_factors_by_id[c2.scheme_id] = "Available capital"
            trade_offs_by_id[c1.scheme_id] = "Standard sovereign risk-return trade-off"
            trade_offs_by_id[c2.scheme_id] = "Standard sovereign risk-return trade-off"

        scheme_allocs: List[SchemeAllocation] = []
        total_alloc = 0.0
        for c in (c1, c2):
            amt = allocated_by_id.get(c.scheme_id, 0.0)
            total_alloc += amt
            pct = round((amt / total_capital) * 100.0, 2)
            role = cls._derive_allocation_role(
                c.scheme_id,
                amt,
                total_capital,
                req,
                factors_map,
                is_absorbing_capped_surplus=(c.scheme_id in absorbing_schemes),
            )
            sa = SchemeAllocation(
                scheme_id=c.scheme_id,
                scheme_name=c.scheme_name,
                role=role,
                allocated_amount_inr=amt,
                allocation_percentage=pct,
                topsis_score=round(c.match_score / 100.0, 4),
                allocation_reason=reasons_by_id.get(c.scheme_id, f"Allocated ₹{amt:,.0f}."),
                constraints_applied=constraints_by_id.get(c.scheme_id, []),
                primary_driver=primary_drivers_by_id.get(c.scheme_id, "Statutory suitability"),
                limiting_factor=limiting_factors_by_id.get(c.scheme_id, "Allocation constraints"),
                trade_off_considered=trade_offs_by_id.get(c.scheme_id, "Standard sovereign risk-return trade-off"),
            )
            scheme_allocs.append(sa)

        total_alloc = round(total_alloc, 2)
        unallocated = round(max(0.0, total_capital - total_alloc), 2)
        status = "FULLY_ALLOCATED" if unallocated == 0.0 else "CAPACITY_CONSTRAINED" if (c1_max and c2_max) else "PARTIALLY_ALLOCATED"

        v_score, audit_m = cls._evaluate_portfolio_objective(
            scheme_allocs, total_capital, req, factors_map
        )

        active_s = [sa for sa in scheme_allocs if sa.allocated_amount_inr > 0]
        port_summary = [f"{sa.scheme_name}: ₹{sa.allocated_amount_inr:,.0f} ({sa.allocation_percentage}%)" for sa in active_s]
        port_exp = f"Total investment of ₹{total_alloc:,.0f} deployed across {len(active_s)} complementary schemes: {'; '.join(port_summary)}."

        port = PortfolioAllocation(
            total_investment_inr=total_capital,
            total_allocated_inr=total_alloc,
            unallocated_amount_inr=unallocated,
            allocation_status=status,
            allocation_method="CONSTRAINED_PORTFOLIO_OPTIMIZATION",
            allocation_explanation=port_exp,
            allocations=scheme_allocs,
            policy_assumptions=policy_meta or {},
            audit_notes=[
                f"Two-scheme candidate pair: {c1.scheme_id} + {c2.scheme_id} evaluated with V={v_score:.4f}."
            ],
        )
        return port, v_score, audit_m

    @classmethod
    def _build_three_scheme_allocation(
        cls,
        c1: RecommendedCandidate,
        c2: RecommendedCandidate,
        c3: RecommendedCandidate,
        total_capital: float,
        req: Optional[PortfolioRequirements] = None,
        factors_map: Optional[Dict[str, SchemeSuitabilityFactors]] = None,
        policy_meta: Optional[Dict[str, Any]] = None,
        *,
        goal: Optional[CitizenGoal] = None,
        preferences: Optional[CitizenPreferences] = None,
        financial_profile: Optional[CitizenFinancialProfile] = None,
        citizen: Optional[CitizenProfile] = None,
        **kwargs: Any,
    ) -> Optional[Tuple[PortfolioAllocation, float, Dict[str, Any]]]:
        if total_capital <= 0.0:
            return None

        if factors_map is None:
            factors_map = {}
        if req is None:
            req = PortfolioRequirements.from_inputs(
                total_capital=total_capital,
                citizen=citizen,
                goal=goal,
                preferences=preferences,
                financial_profile=financial_profile,
            )
        if policy_meta is None:
            _, policy_meta = DakNiveshLiquidityPolicy.resolve_target_ratio(goal, preferences)

        candidates_triple = [c1, c2, c3]
        allocated_by_id: Dict[str, float] = {c.scheme_id: 0.0 for c in candidates_triple}
        constraints_by_id: Dict[str, List[str]] = {c.scheme_id: [] for c in candidates_triple}
        reasons_by_id: Dict[str, str] = {}
        primary_drivers_by_id: Dict[str, str] = {}
        limiting_factors_by_id: Dict[str, str] = {}
        trade_offs_by_id: Dict[str, str] = {}
        absorbing_schemes: Set[str] = set()

        capital_remaining = total_capital

        # Step 1: Allocate to PO_SB if present in triple AND liquidity required
        sb_candidate = next((c for c in candidates_triple if c.scheme_id == "PO_SB"), None)
        if sb_candidate is not None and req.has_liquidity_requirement and req.target_liquidity_ratio > 0.0:
            raw_liq = round(total_capital * req.target_liquidity_ratio, 2)
            sb_mult = cls._get_multiple(sb_candidate.scheme_id)
            snapped_liq = math.floor(raw_liq / sb_mult) * sb_mult
            min_dep_sb = cls._get_min_deposit(sb_candidate, factors_map)
            snapped_liq = max(snapped_liq, min_dep_sb if snapped_liq > 0 else 0.0)

            allocated_by_id[sb_candidate.scheme_id] = snapped_liq
            capital_remaining = round(capital_remaining - snapped_liq, 2)
            reasons_by_id[sb_candidate.scheme_id] = f"Allocated ₹{snapped_liq:,.0f} as accessible liquidity reserve."
            constraints_by_id[sb_candidate.scheme_id] = ["LIQUIDITY_BUFFER_ROLE", f"TARGET_LIQUIDITY_RATIO: {req.target_liquidity_ratio * 100:.0f}%"]
            primary_drivers_by_id[sb_candidate.scheme_id] = "On-demand cash accessibility"
            limiting_factors_by_id[sb_candidate.scheme_id] = "Sized to liquidity policy target"
            trade_offs_by_id[sb_candidate.scheme_id] = "Yield sacrificed for liquidity."

        # Step 2: Allocate remaining capital to other schemes in the triple
        other_cands = [c for c in candidates_triple if c.scheme_id != (sb_candidate.scheme_id if sb_candidate and allocated_by_id.get(sb_candidate.scheme_id, 0.0) > 0 else None)]
        
        # Separate other_cands into capped schemes and uncapped schemes:
        capped_cands = [c for c in other_cands if cls._get_max_limit(c, factors_map, financial_profile=financial_profile) is not None]
        uncapped_cands = [c for c in other_cands if cls._get_max_limit(c, factors_map, financial_profile=financial_profile) is None]

        # Sort capped candidates by marginal utility / topsis score (higher first)
        capped_cands.sort(key=lambda c: cls._compute_marginal_utility(c, factors_map, req, preferences), reverse=True)
        # Sort uncapped candidates by marginal utility / topsis score (higher first)
        uncapped_cands.sort(key=lambda c: cls._compute_marginal_utility(c, factors_map, req, preferences), reverse=True)

        # 1. Allocate to capped candidates up to their ceiling or remaining capital
        for c in capped_cands:
            c_max = cls._get_max_limit(c, factors_map, financial_profile=financial_profile)
            c_mult = cls._get_multiple(c.scheme_id)
            c_min = cls._get_min_deposit(c, factors_map)
            alloc = min(capital_remaining, c_max) if c_max else capital_remaining
            alloc = math.floor(alloc / c_mult) * c_mult
            if alloc >= c_min:
                allocated_by_id[c.scheme_id] = alloc
                capital_remaining = round(capital_remaining - alloc, 2)
                reasons_by_id[c.scheme_id] = f"Allocated statutory annual maximum deposit of ₹{alloc:,.0f} under scheme rules."
                constraints_by_id[c.scheme_id] = [f"STATUTORY_ANNUAL_CEILING: ₹{c_max:,.0f}"]
                primary_drivers_by_id[c.scheme_id] = "Statutory compounding yield / tax efficiency"
                limiting_factors_by_id[c.scheme_id] = f"Statutory ceiling ₹{c_max:,.0f}"
                trade_offs_by_id[c.scheme_id] = "Surplus capital diverted to absorption vehicle."

        # 2. Allocate remaining capital to uncapped candidates
        if capital_remaining > 0 and uncapped_cands:
            if len(uncapped_cands) == 1:
                uc = uncapped_cands[0]
                uc_mult = cls._get_multiple(uc.scheme_id)
                alloc_uc = math.floor(capital_remaining / uc_mult) * uc_mult
                allocated_by_id[uc.scheme_id] = alloc_uc
                capital_remaining = round(capital_remaining - alloc_uc, 2)
                absorbing_schemes.add(uc.scheme_id)
                reasons_by_id[uc.scheme_id] = f"Allocated ₹{alloc_uc:,.0f} to absorb surplus capital beyond primary scheme's statutory ceiling."
                constraints_by_id[uc.scheme_id] = ["CAPITAL_ABSORPTION_ROLE"]
                primary_drivers_by_id[uc.scheme_id] = "Highest available sovereign yield accommodating residual capital"
                limiting_factors_by_id[uc.scheme_id] = "Residual available capital"
                trade_offs_by_id[uc.scheme_id] = "Term lock-in accepted for sovereign return."
            else:
                # Multiple uncapped: split by utility
                utils = [cls._compute_marginal_utility(uc, factors_map, req, preferences) for uc in uncapped_cands]
                sum_u = sum(utils)
                for idx, uc in enumerate(uncapped_cands):
                    uc_mult = cls._get_multiple(uc.scheme_id)
                    share = utils[idx] / sum_u if sum_u > 0 else 1.0 / len(uncapped_cands)
                    alloc = math.floor((capital_remaining * share) / uc_mult) * uc_mult
                    allocated_by_id[uc.scheme_id] = alloc
                    reasons_by_id[uc.scheme_id] = f"Allocated ₹{alloc:,.0f} based on preference and yield optimization."
                    constraints_by_id[uc.scheme_id] = ["STANDARD_SUITABILITY_ALLOCATION"]
                    primary_drivers_by_id[uc.scheme_id] = "Suitability and preference alignment"
                    limiting_factors_by_id[uc.scheme_id] = "Available capital"
                    trade_offs_by_id[uc.scheme_id] = "Standard sovereign risk-return trade-off"
                rem = round(capital_remaining - sum(allocated_by_id[uc.scheme_id] for uc in uncapped_cands), 2)
                if rem > 0:
                    allocated_by_id[uncapped_cands[0].scheme_id] += rem
                capital_remaining = 0.0

        # Step 3: Absorb any rounding remainder into uncapped vehicle
        if capital_remaining > 0:
            for c in candidates_triple:
                c_m = cls._get_max_limit(c, factors_map, financial_profile=financial_profile)
                curr = allocated_by_id[c.scheme_id]
                if c_m is None or curr + capital_remaining <= c_m:
                    allocated_by_id[c.scheme_id] += capital_remaining
                    capital_remaining = 0.0
                    break

        scheme_allocs: List[SchemeAllocation] = []
        total_alloc = 0.0
        for c in candidates_triple:
            amt = allocated_by_id.get(c.scheme_id, 0.0)
            total_alloc += amt
            pct = round((amt / total_capital) * 100.0, 2)
            role = cls._derive_allocation_role(
                c.scheme_id,
                amt,
                total_capital,
                req,
                factors_map,
                is_absorbing_capped_surplus=(c.scheme_id in absorbing_schemes),
            )
            sa = SchemeAllocation(
                scheme_id=c.scheme_id,
                scheme_name=c.scheme_name,
                role=role,
                allocated_amount_inr=amt,
                allocation_percentage=pct,
                topsis_score=round(c.match_score / 100.0, 4),
                allocation_reason=reasons_by_id.get(c.scheme_id, f"Allocated ₹{amt:,.0f}."),
                constraints_applied=constraints_by_id.get(c.scheme_id, []),
                primary_driver=primary_drivers_by_id.get(c.scheme_id, "Statutory suitability"),
                limiting_factor=limiting_factors_by_id.get(c.scheme_id, "Allocation constraints"),
                trade_off_considered=trade_offs_by_id.get(c.scheme_id, "Standard sovereign risk-return trade-off"),
            )
            scheme_allocs.append(sa)

        total_alloc = round(total_alloc, 2)
        unallocated = round(max(0.0, total_capital - total_alloc), 2)
        status = "FULLY_ALLOCATED" if unallocated == 0.0 else "PARTIALLY_ALLOCATED"

        v_score, audit_m = cls._evaluate_portfolio_objective(
            scheme_allocs, total_capital, req, factors_map
        )

        active_s = [sa for sa in scheme_allocs if sa.allocated_amount_inr > 0]
        port_summary = [f"{sa.scheme_name}: ₹{sa.allocated_amount_inr:,.0f} ({sa.allocation_percentage}%)" for sa in active_s]
        port_exp = f"Total investment of ₹{total_alloc:,.0f} deployed across {len(active_s)} complementary schemes: {'; '.join(port_summary)}."

        port = PortfolioAllocation(
            total_investment_inr=total_capital,
            total_allocated_inr=total_alloc,
            unallocated_amount_inr=unallocated,
            allocation_status=status,
            allocation_method="CONSTRAINED_PORTFOLIO_OPTIMIZATION",
            allocation_explanation=port_exp,
            allocations=scheme_allocs,
            policy_assumptions=policy_meta or {},
            audit_notes=[
                f"Three-scheme candidate triple: {c1.scheme_id} + {c2.scheme_id} + {c3.scheme_id} evaluated with V={v_score:.4f}."
            ],
        )
        return port, v_score, audit_m

    # -------------------------------------------------------------------------
    # Dynamic Role Assignment
    # -------------------------------------------------------------------------

    @classmethod
    def _derive_allocation_role(
        cls,
        scheme_id: str,
        allocated_amt: float,
        total_capital: float,
        req: PortfolioRequirements,
        factors_map: Dict[str, SchemeSuitabilityFactors],
        is_absorbing_capped_surplus: bool = False,
    ) -> str:
        """
        Dynamically derives machine-readable allocation role based on actual portfolio contribution.
        Canonical roles: PRIMARY_GROWTH, CAPITAL_ABSORPTION, LIQUIDITY_BUFFER, REGULAR_PAYOUT, TAX_EFFICIENCY, CORE_PORTFOLIO.
        """
        f = factors_map.get(scheme_id)

        # 1. Dedicated Liquidity Buffer
        if scheme_id == "PO_SB" and req.has_liquidity_requirement and allocated_amt > 0:
            return "LIQUIDITY_BUFFER"

        # 2. Regular Income / Payout
        if f and f.has_regular_income and req.has_income_requirement and allocated_amt > 0:
            return "REGULAR_PAYOUT"

        # 3. Capital Absorption: absorbing surplus from a scheme that hit statutory ceiling
        if is_absorbing_capped_surplus and allocated_amt > 0:
            return "CAPITAL_ABSORPTION"

        # 4. Tax Efficiency / 80C
        is_80c = f.is_tax_saving_80c if f else False
        is_eee = scheme_id in ("PO_PPF", "PO_SSA")
        if req.has_tax_priority and (is_80c or is_eee) and allocated_amt <= 150000.0:
            return "TAX_EFFICIENCY"

        # 5. Primary Growth Engine (highest yield compounding, e.g. SSA 8.2%, SCSS 8.2%, NSC 7.7%, TD 7.5%)
        nom_rate = (f.interest_rate_nominal if f else 0.0) or 0.0
        if scheme_id in ("PO_SSA", "PO_SCSS") or nom_rate >= 7.5:
            return "PRIMARY_GROWTH"

        return "CORE_PORTFOLIO"

    # -------------------------------------------------------------------------
    # Helper getters
    # -------------------------------------------------------------------------

    @classmethod
    def _get_max_limit(
        cls,
        cand: RecommendedCandidate,
        factors_map: Dict[str, SchemeSuitabilityFactors],
        financial_profile: Optional[CitizenFinancialProfile] = None,
    ) -> Optional[float]:
        return cls._get_max_limit_by_id(cand.scheme_id, factors_map, cand, financial_profile=financial_profile)

    @classmethod
    def _get_max_limit_by_id(
        cls,
        scheme_id: str,
        factors_map: Dict[str, SchemeSuitabilityFactors],
        cand: Optional[RecommendedCandidate] = None,
        financial_profile: Optional[CitizenFinancialProfile] = None,
    ) -> Optional[float]:
        statutory_cap: Optional[float] = None
        if cand and cand.statutory_constraints.get("max_investment_inr") is not None:
            statutory_cap = float(cand.statutory_constraints["max_investment_inr"])
        elif scheme_id in factors_map and factors_map[scheme_id].max_investment_inr is not None:
            statutory_cap = float(factors_map[scheme_id].max_investment_inr)
        elif scheme_id in factors_map and factors_map[scheme_id].financial_profile and factors_map[scheme_id].financial_profile.deposit_profile and factors_map[scheme_id].financial_profile.deposit_profile.max_deposit is not None:
            statutory_cap = float(factors_map[scheme_id].financial_profile.deposit_profile.max_deposit)
        elif scheme_id == "PO_SCSS":
            statutory_cap = 3000000.0
        elif scheme_id == "PO_MIS":
            statutory_cap = 900000.0
        elif scheme_id in ("PO_PPF", "PO_SSA"):
            statutory_cap = 150000.0
        elif scheme_id == "PO_MSSC":
            statutory_cap = 200000.0

        if statutory_cap is None:
            return None

        # Deduct existing holdings in this scheme
        if financial_profile and financial_profile.existing_holdings:
            existing_amt = sum(
                float(h.current_balance_inr) for h in financial_profile.existing_holdings
                if h.scheme_id == scheme_id and h.current_balance_inr is not None
            )
            statutory_cap = max(0.0, statutory_cap - existing_amt)

        return statutory_cap

    @classmethod
    def _get_min_deposit(
        cls,
        cand: RecommendedCandidate,
        factors_map: Dict[str, SchemeSuitabilityFactors],
    ) -> float:
        c_min = cand.statutory_constraints.get("min_investment_inr")
        if c_min is not None:
            return float(c_min)
        f = factors_map.get(cand.scheme_id)
        if f and f.min_investment_inr is not None:
            return float(f.min_investment_inr)
        return STATUTORY_MINIMUMS.get(cand.scheme_id, 500.0)

    @classmethod
    def _get_multiple(cls, scheme_id: str) -> float:
        return STATUTORY_DEPOSIT_MULTIPLES.get(scheme_id, 100.0)

    @classmethod
    def _compute_marginal_utility(
        cls,
        cand: RecommendedCandidate,
        factors_map: Dict[str, SchemeSuitabilityFactors],
        req: PortfolioRequirements,
        preferences: Optional[CitizenPreferences] = None,
    ) -> float:
        w_ret = 0.50
        if preferences and preferences.priority_order:
            order = [p.lower() for p in preferences.priority_order]
            for term in ("higher_returns", "returns", "long_term_growth", "growth"):
                if term in order:
                    RANK_WEIGHTS = [0.80, 0.60, 0.425, 0.25, 0.15]
                    w_ret = RANK_WEIGHTS[min(order.index(term), len(RANK_WEIGHTS) - 1)]
                    break
        elif req and req.growth_priority_weight:
            w_ret = max(0.20, req.growth_priority_weight * 2.0)
        w_suit = 0.55
        sum_w = w_ret + w_suit
        w_ret_norm = w_ret / sum_w
        w_suit_norm = w_suit / sum_w

        f = factors_map.get(cand.scheme_id)
        nom_rate = (f.interest_rate_nominal if f else None) or 7.0
        suit = cand.match_score / 100.0
        return (w_ret_norm * (nom_rate / 10.0)) + (w_suit_norm * suit)

    # -------------------------------------------------------------------------
    # Generalized Normalized Portfolio Objective Evaluation V(P)
    # -------------------------------------------------------------------------

    @classmethod
    def _evaluate_portfolio_objective(
        cls,
        allocations: List[SchemeAllocation],
        total_capital: float,
        req: PortfolioRequirements,
        factors_map: Dict[str, SchemeSuitabilityFactors],
    ) -> Tuple[float, Dict[str, Any]]:
        """
        Evaluates the comprehensive, normalized objective value V(P) for a candidate portfolio P.

        V(P) = w_suit * U_suit + w_ret * U_ret + w_tax * U_tax + w_liq * U_liq
               + w_inc * U_inc + w_goal * U_goal + w_deploy * U_deploy + w_comp * U_comp
               - P_frag - P_unmet
        """
        if total_capital <= 0.0 or not allocations:
            return 0.0, {}

        active_allocs = [sa for sa in allocations if sa.allocated_amount_inr > 0.0]
        total_allocated = sum(sa.allocated_amount_inr for sa in active_allocs)

        # 1. Base weights from requirements
        p_suit = 30.0
        p_ret = getattr(req, "raw_ret_priority", 50.0) if req.has_growth_priority else (getattr(req, "raw_ret_priority", 30.0) if any(k in (req.raw_needs or []) for k in ["higher_returns", "returns", "growth", "long_term_growth"]) else 20.0)
        p_tax = getattr(req, "raw_tax_priority", 30.0) if req.has_tax_priority else 5.0
        p_liq = getattr(req, "raw_liq_priority", 30.0) if req.has_liquidity_requirement else 5.0
        p_inc = getattr(req, "raw_inc_priority", 30.0) if req.has_income_requirement else 5.0
        p_goal = 35.0 if req.is_girl_child_goal else 10.0
        p_deploy = 40.0
        p_comp = 20.0

        sum_w = p_suit + p_ret + p_tax + p_liq + p_inc + p_goal + p_deploy + p_comp
        if sum_w <= 0.0:
            sum_w = 1.0

        w_suit = p_suit / sum_w
        w_ret = p_ret / sum_w
        w_tax = p_tax / sum_w
        w_liq = p_liq / sum_w
        w_inc = p_inc / sum_w
        w_goal = p_goal / sum_w
        w_deploy = p_deploy / sum_w
        w_comp = p_comp / sum_w

        # 2. Compute portfolio components
        U_suit = 0.0
        U_ret = 0.0
        actual_80c = 0.0
        actual_eee = 0.0
        actual_high_liq = 0.0
        actual_income = 0.0
        actual_ssa = 0.0
        penalty_horizon = 0.0
        roles_set: Set[str] = set()

        H_max = req.required_horizon_years

        for sa in active_allocs:
            w_i = sa.allocated_amount_inr / total_capital
            f = factors_map.get(sa.scheme_id)
            roles_set.add(sa.role)

            # Suitability
            suit = sa.topsis_score if sa.topsis_score is not None else 0.5
            U_suit += w_i * suit

            # Return yield: normalized across small savings universe [4.0% to 8.2%]
            rate = (f.interest_rate_nominal if f else 7.0) or 7.0
            norm_rate = min(1.0, max(0.0, (rate - 4.0) / 3.7))
            U_ret += w_i * norm_rate

            # Tax coverage
            is_eee = sa.scheme_id in ("PO_PPF", "PO_SSA")
            is_80c = (f.is_tax_saving_80c if f else False) or is_eee
            if is_80c:
                actual_80c += sa.allocated_amount_inr
            if is_eee:
                actual_eee += sa.allocated_amount_inr

            # Liquidity
            liq_level = f.liquidity_level if f else SchemeLiquidityLevel.LOW
            if liq_level == SchemeLiquidityLevel.HIGH:
                actual_high_liq += sa.allocated_amount_inr

            # Income
            if f and f.has_regular_income:
                actual_income += sa.allocated_amount_inr

            # Goal
            if sa.scheme_id == "PO_SSA":
                actual_ssa += sa.allocated_amount_inr

            # Horizon violation
            if H_max is not None and H_max > 0.0:
                tenure = (f.statutory_tenure_years if f and f.statutory_tenure_years is not None else (f.lock_in_years if f else 0.0)) or 0.0
                if tenure > H_max:
                    excess_ratio = (tenure - H_max) / H_max
                    penalty_horizon += w_i * 2.0 * excess_ratio

        # Capital Deployment Efficiency: [0.0, 1.0]
        U_deploy = total_allocated / total_capital

        # Tax Utility: [0.0, 1.0]
        if req.has_tax_priority and req.target_80c_amount > 0:
            target_eee = 300000.0 if (req.is_girl_child_goal and total_capital >= 300000.0) else req.target_80c_amount
            cov_80c = min(1.0, actual_80c / req.target_80c_amount)
            cov_eee = min(1.0, actual_eee / target_eee) if req.desires_eee_exemption else cov_80c
            U_tax = (0.50 * cov_80c) + (0.50 * cov_eee)
        else:
            # Baseline neutral tax utility gives modest recognition to 80C deduction over fully taxable
            cov_80c = min(1.0, actual_80c / total_capital)
            U_tax = 0.85 + (0.15 * cov_80c)

        # Liquidity Utility: [0.0, 1.0]
        actual_liq_ratio = actual_high_liq / total_capital
        target_liq = req.target_liquidity_ratio
        if req.has_liquidity_requirement and target_liq > 0.0:
            if actual_liq_ratio >= target_liq:
                U_liq = 1.0
            else:
                U_liq = actual_liq_ratio / target_liq
        else:
            U_liq = 1.0  # neutral when liquidity is not required

        # Income Utility: [0.0, 1.0]
        if req.has_income_requirement:
            inc_target = total_capital
            U_inc = min(1.0, actual_income / inc_target) if inc_target > 0 else 0.0
        else:
            U_inc = 1.0

        # Goal Utility: [0.0, 1.0]
        if req.is_girl_child_goal:
            U_goal = min(1.0, actual_ssa / 150000.0)
        else:
            U_goal = 1.0

        # Complementarity Utility: [0.0, 1.0]
        active_functional_roles: Set[str] = set()
        for sa in active_allocs:
            r = sa.role
            if r == "LIQUIDITY_BUFFER" and req.has_liquidity_requirement:
                active_functional_roles.add(r)
            elif r == "REGULAR_PAYOUT" and req.has_income_requirement:
                active_functional_roles.add(r)
            elif r == "TAX_EFFICIENCY" and req.has_tax_priority:
                active_functional_roles.add(r)
            elif r == "PRIMARY_GROWTH" and (req.has_growth_priority or req.is_girl_child_goal):
                active_functional_roles.add(r)
            elif r == "CAPITAL_ABSORPTION":
                active_functional_roles.add(r)

        has_dual_statutory_need = any(sa.role == "CAPITAL_ABSORPTION" for sa in active_allocs)
        has_dual_liquidity_need = any(sa.role == "LIQUIDITY_BUFFER" for sa in active_allocs) and any(sa.role in ("PRIMARY_GROWTH", "CAPITAL_ABSORPTION", "CORE_PORTFOLIO") for sa in active_allocs)
        has_distinct_functional_roles = len(active_functional_roles) >= 2

        is_genuine_complementarity = (
            len(active_allocs) >= 2
            and (has_dual_statutory_need or has_dual_liquidity_need or has_distinct_functional_roles)
        )

        if is_genuine_complementarity:
            U_comp = min(1.0, 0.40 * len(active_functional_roles))
        else:
            U_comp = 0.0

        # 3. Penalties
        num_active = len(active_allocs)
        P_frag = max(0, num_active - 1) * FRAGMENTATION_PENALTY_RATE

        # Deficit / Unmet Requirement Penalties
        P_unmet = 0.0
        unmet_list: List[str] = []

        # Unallocated capital penalty: disincentivizes leaving capital undeployed
        res_capital = max(0.0, total_capital - total_allocated)
        if res_capital > 0.0:
            if not (req.has_income_requirement and any(sa.scheme_id == "PO_MIS" for sa in active_allocs)):
                P_unmet += 0.35 * (res_capital / total_capital)
                unmet_list.append(f"Residual unallocated capital: ₹{res_capital:,.0f}")

        # Liquidity deficit penalty
        if req.has_liquidity_requirement and target_liq > 0.0:
            if actual_liq_ratio < target_liq:
                def_liq = (target_liq - actual_liq_ratio) / target_liq
                P_unmet += 0.15 * def_liq * w_liq
                unmet_list.append("Liquidity buffer below stated target")
            elif actual_liq_ratio > (target_liq + 0.15):
                drag = actual_liq_ratio - target_liq
                P_unmet += 0.12 * drag

        # Tax deficit penalty
        if req.has_tax_priority and actual_80c == 0.0:
            P_unmet += 0.15 * w_tax
            unmet_list.append("Zero allocation to Section 80C tax-saving schemes")

        # Income deficit penalty
        if req.has_income_requirement and actual_income == 0.0:
            P_unmet += 0.40 * w_inc
            unmet_list.append("Zero allocation to regular income payout schemes")

        # High Liquidity duration drag: if citizen has short horizon (<=3y) AND requires immediate access / easy access as #1 priority
        if (req.required_horizon_years is not None and req.required_horizon_years <= 3.0) and (req.liquidity_level == LiquidityRequirement.HIGH or (req.raw_needs and req.raw_needs[0] in ("easy_access", "liquidity", "emergency", "access"))):
            for sa in active_allocs:
                if sa.scheme_id != "PO_SB":
                    f_sa = factors_map.get(sa.scheme_id)
                    tenure = (f_sa.statutory_tenure_years if f_sa and f_sa.statutory_tenure_years is not None else 1.0) or 1.0
                    if tenure > 1.0:
                        w_i = sa.allocated_amount_inr / total_capital
                        P_unmet += 0.05 * w_i * (tenure - 1.0)

        # Total Utility
        v_total = (
            (w_suit * U_suit)
            + (w_ret * U_ret)
            + (w_tax * U_tax)
            + (w_liq * U_liq)
            + (w_inc * U_inc)
            + (w_goal * U_goal)
            + (w_deploy * U_deploy)
            + (w_comp * U_comp)
            - P_frag
            - P_unmet
            - penalty_horizon
        )

        audit_metrics = {
            "v_total": round(v_total, 4),
            "U_suit": round(U_suit, 4),
            "U_ret": round(U_ret, 4),
            "U_tax": round(U_tax, 4),
            "U_liq": round(U_liq, 4),
            "U_inc": round(U_inc, 4),
            "U_goal": round(U_goal, 4),
            "U_deploy": round(U_deploy, 4),
            "U_comp": round(U_comp, 4),
            "P_frag": round(P_frag, 4),
            "P_unmet": round(P_unmet, 4),
            "penalty_horizon": round(penalty_horizon, 4),
            "requirement_coverage": {
                "suitability_coverage": round(U_suit, 4),
                "return_yield_utility": round(U_ret, 4),
                "tax_deduction_coverage": round(U_tax, 4),
                "liquidity_reserve_coverage": round(U_liq, 4),
                "regular_income_coverage": round(U_inc, 4),
                "capital_deployment_ratio": round(U_deploy, 4),
                "portfolio_complementarity": round(U_comp, 4),
            },
            "unmet_requirements": unmet_list,
            "weights": {
                "w_suit": round(w_suit, 4),
                "w_ret": round(w_ret, 4),
                "w_tax": round(w_tax, 4),
                "w_liq": round(w_liq, 4),
                "w_inc": round(w_inc, 4),
                "w_goal": round(w_goal, 4),
                "w_deploy": round(w_deploy, 4),
                "w_comp": round(w_comp, 4),
            }
        }
        return v_total, audit_metrics
