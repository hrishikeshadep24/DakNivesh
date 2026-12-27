"""
DakNivesh - Financial Feasibility Evaluators (Phase 2.4)

Implements specialized, product-type-aware financial feasibility evaluators
that respect statutory limits, contribution modes, and product heterogeneity:
- evaluate_deposit_scheme: Lump-sum term deposits, savings, certificates, MIS, SCSS
- evaluate_recurring_scheme: 5-Year Recurring Deposit (PO_RD)
- evaluate_provident_fund_scheme: Public Provident Fund (PO_PPF), Sukanya Samriddhi (PO_SSA)
- evaluate_insurance_scheme: Postal Life Insurance (PLI / RPLI)
- evaluate_pension_scheme: Atal Pension Yojana (SOC_SEC_APY)
- evaluate_social_security_insurance: PMJJBY, PMSBY
"""

import math
from typing import Optional, List

from src.dak_nivesh.citizen_domain.citizen_profile import CitizenProfile
from src.dak_nivesh.citizen_domain.goals import CitizenGoal
from src.dak_nivesh.citizen_domain.citizen_financial_profile import (
    CitizenFinancialProfile,
    AccountHoldingConfiguration,
    ExistingHolding,
)
from src.dak_nivesh.citizen_domain.financial_model import (
    SchemeFinancialProfile,
    ProductType,
    ContributionMode,
    LimitScope,
)
from src.dak_nivesh.financial_feasibility.models import (
    FinancialFeasibilityStatus,
    FeasibilityReasonCode,
    SchemeFinancialFeasibility,
)


def _validate_non_negative_finite(val: Optional[float], field_name: str) -> None:
    """Validates that a financial quantity is finite and non-negative."""
    if val is not None:
        if not math.isfinite(val) or val < 0.0:
            raise ValueError(f"{field_name} must be a non-negative, finite number, got {val}")


def evaluate_deposit_scheme(
    scheme: SchemeFinancialProfile,
    citizen: CitizenProfile,
    financial_profile: Optional[CitizenFinancialProfile] = None,
    goal: Optional[CitizenGoal] = None,
) -> SchemeFinancialFeasibility:
    """
    Evaluates lump-sum deposit, savings, and certificate products.
    (PO_SB, PO_TD_1YR..5YR, PO_NSC, PO_KVP, PO_MIS, PO_SCSS)
    """
    dep = scheme.deposit_profile
    if not dep:
        return SchemeFinancialFeasibility(
            scheme_id=scheme.scheme_id,
            status=FinancialFeasibilityStatus.NOT_MODELED,
            reason_codes=[FeasibilityReasonCode.CONTRIBUTION_REQUIREMENT_UNKNOWN],
            human_readable_reason=f"Deposit parameters for {scheme.scheme_name} are unmodeled.",
            limit_scope=scheme.limit_scope,
            contribution_mode=scheme.contribution_mode,
        )

    # Determine considered capital:
    # Prefer explicitly intended postal allocation if specified; otherwise available lump-sum capital.
    considered_amount: Optional[float] = None
    if financial_profile:
        if financial_profile.intended_postal_allocation_inr is not None:
            considered_amount = financial_profile.intended_postal_allocation_inr
        elif financial_profile.available_lump_sum_inr is not None:
            considered_amount = financial_profile.available_lump_sum_inr
    if considered_amount is None and goal:
        if goal.lump_sum_investment_inr is not None:
            considered_amount = goal.lump_sum_investment_inr
        elif goal.approximate_investment_amount is not None:
            considered_amount = goal.approximate_investment_amount

    _validate_non_negative_finite(considered_amount, "Considered deposit amount")

    # If amount is unknown, feasibility cannot be determined
    if considered_amount is None:
        return SchemeFinancialFeasibility(
            scheme_id=scheme.scheme_id,
            status=FinancialFeasibilityStatus.UNKNOWN,
            reason_codes=[FeasibilityReasonCode.USER_AMOUNT_UNKNOWN],
            human_readable_reason="Available investment capital is not specified; cannot determine scheme feasibility.",
            required_amount=dep.min_deposit,
            available_amount=None,
            limit_scope=scheme.limit_scope,
            contribution_mode=scheme.contribution_mode,
        )

    # 1. Statutory Minimum Deposit Check
    if dep.min_deposit is not None and considered_amount < dep.min_deposit:
        return SchemeFinancialFeasibility(
            scheme_id=scheme.scheme_id,
            status=FinancialFeasibilityStatus.INFEASIBLE,
            reason_codes=[FeasibilityReasonCode.MINIMUM_AMOUNT_NOT_MET],
            human_readable_reason=(
                f"Intended investment of ₹{considered_amount:,.2f} is below the statutory "
                f"minimum deposit of ₹{dep.min_deposit:,.2f} for {scheme.scheme_name}."
            ),
            required_amount=dep.min_deposit,
            available_amount=considered_amount,
            limit_scope=scheme.limit_scope,
            contribution_mode=scheme.contribution_mode,
        )

    # 2. Statutory Maximum & Headroom Checks
    # --------------------------------------------------------------------------
    # Case A: Senior Citizens' Savings Scheme (PO_SCSS) - ₹30 Lakh Aggregate Cap
    # --------------------------------------------------------------------------
    if scheme.scheme_id == "PO_SCSS":
        scss_cap = 3000000.0
        existing_balance: Optional[float] = None

        if financial_profile:
            scss_holdings = [h for h in financial_profile.existing_holdings if h.scheme_id == "PO_SCSS"]
            if scss_holdings:
                # If any holding balance is unknown, headroom cannot be determined
                if any(h.current_balance_inr is None for h in scss_holdings):
                    existing_balance = None
                else:
                    existing_balance = sum(float(h.current_balance_inr) for h in scss_holdings)
            elif financial_profile.notes and "no_existing_holdings" in financial_profile.notes:
                existing_balance = 0.0
            elif financial_profile.notes and "has_existing_holdings" in financial_profile.notes:
                existing_balance = None
            else:
                # If existing holdings list is empty and no indication of prior accounts, default to 0.0
                existing_balance = 0.0

        if existing_balance is None:
            return SchemeFinancialFeasibility(
                scheme_id=scheme.scheme_id,
                status=FinancialFeasibilityStatus.UNKNOWN,
                reason_codes=[FeasibilityReasonCode.EXISTING_HOLDING_UNKNOWN],
                human_readable_reason=(
                    "Existing SCSS account balance is unknown; cannot determine remaining "
                    "statutory headroom under the ₹30 Lakh aggregate ceiling."
                ),
                required_amount=dep.min_deposit,
                available_amount=considered_amount,
                remaining_headroom=None,
                limit_scope=scheme.limit_scope,
                contribution_mode=scheme.contribution_mode,
            )

        _validate_non_negative_finite(existing_balance, "Existing SCSS balance")
        remaining_headroom = max(0.0, scss_cap - existing_balance)

        if considered_amount > remaining_headroom:
            reasons = [FeasibilityReasonCode.AGGREGATE_LIMIT_EXCEEDED]
            if existing_balance > 0.0:
                reasons.append(FeasibilityReasonCode.EXISTING_HOLDING_REDUCES_HEADROOM)
            return SchemeFinancialFeasibility(
                scheme_id=scheme.scheme_id,
                status=FinancialFeasibilityStatus.INFEASIBLE,
                reason_codes=reasons,
                human_readable_reason=(
                    f"Intended amount of ₹{considered_amount:,.2f} exceeds remaining SCSS headroom of "
                    f"₹{remaining_headroom:,.2f} (₹30 Lakh statutory limit less ₹{existing_balance:,.2f} existing holdings)."
                ),
                required_amount=dep.min_deposit,
                available_amount=considered_amount,
                remaining_headroom=remaining_headroom,
                limit_scope=scheme.limit_scope,
                contribution_mode=scheme.contribution_mode,
            )

        # Feasible under SCSS
        reasons = [FeasibilityReasonCode.FINANCIAL_DATA_SUFFICIENT]
        if existing_balance > 0.0:
            reasons.append(FeasibilityReasonCode.EXISTING_HOLDING_REDUCES_HEADROOM)
        headroom_after = remaining_headroom - considered_amount
        return SchemeFinancialFeasibility(
            scheme_id=scheme.scheme_id,
            status=FinancialFeasibilityStatus.FEASIBLE,
            reason_codes=reasons,
            human_readable_reason=(
                f"Investment of ₹{considered_amount:,.2f} is within remaining SCSS headroom of "
                f"₹{remaining_headroom:,.2f}."
            ),
            required_amount=dep.min_deposit,
            available_amount=considered_amount,
            remaining_headroom=remaining_headroom,
            headroom_after_allocation=headroom_after,
            limit_scope=scheme.limit_scope,
            contribution_mode=scheme.contribution_mode,
        )

    # --------------------------------------------------------------------------
    # --------------------------------------------------------------------------
    # Case B: Monthly Income Scheme (PO_MIS) - ₹9 Lakh (Single) / ₹15 Lakh (Joint) Cap
    # --------------------------------------------------------------------------
    if scheme.scheme_id == "PO_MIS":
        # 1. Determine intended account configuration
        intended_config = AccountHoldingConfiguration.UNKNOWN
        if financial_profile and financial_profile.intended_mis_configuration != AccountHoldingConfiguration.UNKNOWN:
            intended_config = financial_profile.intended_mis_configuration
        elif getattr(citizen, "is_joint_account", None) is True:
            intended_config = AccountHoldingConfiguration.JOINT
        elif financial_profile and financial_profile.notes:
            notes_lower = financial_profile.notes.lower()
            if "joint" in notes_lower and "single" not in notes_lower and "individual" not in notes_lower:
                intended_config = AccountHoldingConfiguration.JOINT
            elif "individual" in notes_lower or "single" in notes_lower:
                intended_config = AccountHoldingConfiguration.INDIVIDUAL

        # 2. Existing MIS holdings
        existing_balance = 0.0
        mis_holdings: List[ExistingHolding] = []
        if financial_profile:
            mis_holdings = [h for h in financial_profile.existing_holdings if h.scheme_id == "PO_MIS"]
            if mis_holdings:
                # If any holding balance is unknown, headroom cannot be determined
                if any(h.current_balance_inr is None for h in mis_holdings):
                    return SchemeFinancialFeasibility(
                        scheme_id=scheme.scheme_id,
                        status=FinancialFeasibilityStatus.UNKNOWN,
                        reason_codes=[FeasibilityReasonCode.EXISTING_HOLDING_UNKNOWN],
                        human_readable_reason=(
                            "Existing MIS account balance is unknown; cannot determine remaining "
                            "statutory headroom under the applicable aggregate limit."
                        ),
                        required_amount=dep.min_deposit,
                        available_amount=considered_amount,
                        limit_scope=scheme.limit_scope,
                        contribution_mode=scheme.contribution_mode,
                    )

                # If any holding has balance > 0 and configuration is UNKNOWN, check if it affects headroom
                unknown_config_holdings = [
                    h for h in mis_holdings
                    if (h.current_balance_inr and h.current_balance_inr > 0)
                    and h.account_configuration == AccountHoldingConfiguration.UNKNOWN
                    and not (h.notes and ("joint" in h.notes.lower() or "individual" in h.notes.lower() or "single" in h.notes.lower()))
                ]
                if unknown_config_holdings:
                    return SchemeFinancialFeasibility(
                        scheme_id=scheme.scheme_id,
                        status=FinancialFeasibilityStatus.UNKNOWN,
                        reason_codes=[FeasibilityReasonCode.ACCOUNT_CONFIGURATION_UNKNOWN],
                        human_readable_reason=(
                            "Existing MIS account configuration (INDIVIDUAL vs JOINT) is unknown and "
                            "affects remaining aggregate headroom calculation."
                        ),
                        required_amount=dep.min_deposit,
                        available_amount=considered_amount,
                        limit_scope=scheme.limit_scope,
                        contribution_mode=scheme.contribution_mode,
                    )

                existing_balance = sum(float(h.current_balance_inr) for h in mis_holdings)
            elif financial_profile.notes and "has_existing_holdings" in financial_profile.notes:
                return SchemeFinancialFeasibility(
                    scheme_id=scheme.scheme_id,
                    status=FinancialFeasibilityStatus.UNKNOWN,
                    reason_codes=[FeasibilityReasonCode.EXISTING_HOLDING_UNKNOWN],
                    human_readable_reason="Existing postal holding balance is unknown for MIS.",
                    required_amount=dep.min_deposit,
                    available_amount=considered_amount,
                    limit_scope=scheme.limit_scope,
                    contribution_mode=scheme.contribution_mode,
                )

        _validate_non_negative_finite(existing_balance, "Existing MIS balance")

        # 3. Headroom & limit calculation
        if intended_config == AccountHoldingConfiguration.INDIVIDUAL:
            mis_cap = 900000.0
            remaining_headroom = max(0.0, mis_cap - existing_balance)
            if considered_amount > remaining_headroom:
                reasons = [FeasibilityReasonCode.AGGREGATE_LIMIT_EXCEEDED]
                if existing_balance > 0.0:
                    reasons.append(FeasibilityReasonCode.EXISTING_HOLDING_REDUCES_HEADROOM)
                return SchemeFinancialFeasibility(
                    scheme_id=scheme.scheme_id,
                    status=FinancialFeasibilityStatus.INFEASIBLE,
                    reason_codes=reasons,
                    human_readable_reason=(
                        f"Intended amount of ₹{considered_amount:,.2f} exceeds remaining MIS individual headroom of "
                        f"₹{remaining_headroom:,.2f} (individual statutory limit ₹{mis_cap:,.2f} less ₹{existing_balance:,.2f} existing holdings)."
                    ),
                    required_amount=dep.min_deposit,
                    available_amount=considered_amount,
                    remaining_headroom=remaining_headroom,
                    limit_scope=scheme.limit_scope,
                    contribution_mode=scheme.contribution_mode,
                )
            reasons = [FeasibilityReasonCode.FINANCIAL_DATA_SUFFICIENT]
            if existing_balance > 0.0:
                reasons.append(FeasibilityReasonCode.EXISTING_HOLDING_REDUCES_HEADROOM)
            headroom_after = remaining_headroom - considered_amount
            return SchemeFinancialFeasibility(
                scheme_id=scheme.scheme_id,
                status=FinancialFeasibilityStatus.FEASIBLE,
                reason_codes=reasons,
                human_readable_reason=(
                    f"Investment of ₹{considered_amount:,.2f} is within remaining individual MIS headroom of "
                    f"₹{remaining_headroom:,.2f}."
                ),
                required_amount=dep.min_deposit,
                available_amount=considered_amount,
                remaining_headroom=remaining_headroom,
                headroom_after_allocation=headroom_after,
                limit_scope=scheme.limit_scope,
                contribution_mode=scheme.contribution_mode,
            )

        elif intended_config == AccountHoldingConfiguration.JOINT:
            mis_cap = 1500000.0
            remaining_headroom = max(0.0, mis_cap - existing_balance)
            if considered_amount > remaining_headroom:
                reasons = [FeasibilityReasonCode.AGGREGATE_LIMIT_EXCEEDED]
                if existing_balance > 0.0:
                    reasons.append(FeasibilityReasonCode.EXISTING_HOLDING_REDUCES_HEADROOM)
                return SchemeFinancialFeasibility(
                    scheme_id=scheme.scheme_id,
                    status=FinancialFeasibilityStatus.INFEASIBLE,
                    reason_codes=reasons,
                    human_readable_reason=(
                        f"Intended amount of ₹{considered_amount:,.2f} exceeds remaining MIS joint headroom of "
                        f"₹{remaining_headroom:,.2f} (joint statutory limit ₹{mis_cap:,.2f} less ₹{existing_balance:,.2f} existing holdings)."
                    ),
                    required_amount=dep.min_deposit,
                    available_amount=considered_amount,
                    remaining_headroom=remaining_headroom,
                    limit_scope=scheme.limit_scope,
                    contribution_mode=scheme.contribution_mode,
                )
            reasons = [FeasibilityReasonCode.FINANCIAL_DATA_SUFFICIENT]
            if existing_balance > 0.0:
                reasons.append(FeasibilityReasonCode.EXISTING_HOLDING_REDUCES_HEADROOM)
            headroom_after = remaining_headroom - considered_amount
            return SchemeFinancialFeasibility(
                scheme_id=scheme.scheme_id,
                status=FinancialFeasibilityStatus.FEASIBLE,
                reason_codes=reasons,
                human_readable_reason=(
                    f"Investment of ₹{considered_amount:,.2f} is within remaining joint MIS headroom of "
                    f"₹{remaining_headroom:,.2f}."
                ),
                required_amount=dep.min_deposit,
                available_amount=considered_amount,
                remaining_headroom=remaining_headroom,
                headroom_after_allocation=headroom_after,
                limit_scope=scheme.limit_scope,
                contribution_mode=scheme.contribution_mode,
            )

        else:
            # intended_config is UNKNOWN
            total_intended = existing_balance + considered_amount
            if total_intended > 1500000.0:
                # Exceeds even the joint maximum cap of ₹15 Lakh
                reasons = [FeasibilityReasonCode.AGGREGATE_LIMIT_EXCEEDED]
                if existing_balance > 0.0:
                    reasons.append(FeasibilityReasonCode.EXISTING_HOLDING_REDUCES_HEADROOM)
                return SchemeFinancialFeasibility(
                    scheme_id=scheme.scheme_id,
                    status=FinancialFeasibilityStatus.INFEASIBLE,
                    reason_codes=reasons,
                    human_readable_reason=(
                        f"Intended total allocation of ₹{total_intended:,.2f} exceeds even the maximum joint MIS ceiling "
                        f"of ₹15,00,000.00."
                    ),
                    required_amount=dep.min_deposit,
                    available_amount=considered_amount,
                    remaining_headroom=max(0.0, 1500000.0 - existing_balance),
                    limit_scope=scheme.limit_scope,
                    contribution_mode=scheme.contribution_mode,
                )
            elif total_intended > 900000.0:
                # Total is between ₹9L and ₹15L: requires configuration to determine feasibility
                return SchemeFinancialFeasibility(
                    scheme_id=scheme.scheme_id,
                    status=FinancialFeasibilityStatus.UNKNOWN,
                    reason_codes=[FeasibilityReasonCode.ACCOUNT_CONFIGURATION_UNKNOWN],
                    human_readable_reason=(
                        f"Intended total allocation of ₹{total_intended:,.2f} exceeds the individual limit of ₹9,00,000 "
                        f"but is within the joint limit of ₹15,00,000. Account configuration (INDIVIDUAL vs JOINT) "
                        f"is unknown; cannot determine feasibility without limit selection."
                    ),
                    required_amount=dep.min_deposit,
                    available_amount=considered_amount,
                    remaining_headroom=None,
                    limit_scope=scheme.limit_scope,
                    contribution_mode=scheme.contribution_mode,
                )
            else:
                # Total is <= ₹9,00,000: feasible under both INDIVIDUAL and JOINT configurations
                reasons = [FeasibilityReasonCode.FINANCIAL_DATA_SUFFICIENT]
                if existing_balance > 0.0:
                    reasons.append(FeasibilityReasonCode.EXISTING_HOLDING_REDUCES_HEADROOM)
                return SchemeFinancialFeasibility(
                    scheme_id=scheme.scheme_id,
                    status=FinancialFeasibilityStatus.FEASIBLE,
                    reason_codes=reasons,
                    human_readable_reason=(
                        f"Investment of ₹{considered_amount:,.2f} is within statutory limits under both individual "
                        f"and joint configurations (applicable ceiling at least ₹9,00,000.00)."
                    ),
                    required_amount=dep.min_deposit,
                    available_amount=considered_amount,
                    remaining_headroom=None,
                    headroom_after_allocation=None,
                    limit_scope=scheme.limit_scope,
                    contribution_mode=scheme.contribution_mode,
                )

    # --------------------------------------------------------------------------
    # Case C: PER_ACCOUNT limits
    # --------------------------------------------------------------------------
    if dep.deposit_limit_scope == LimitScope.PER_ACCOUNT and dep.max_deposit is not None:
        if considered_amount > dep.max_deposit:
            return SchemeFinancialFeasibility(
                scheme_id=scheme.scheme_id,
                status=FinancialFeasibilityStatus.INFEASIBLE,
                reason_codes=[FeasibilityReasonCode.MAXIMUM_AMOUNT_EXCEEDED],
                human_readable_reason=(
                    f"Intended amount of ₹{considered_amount:,.2f} exceeds statutory maximum deposit limit of "
                    f"₹{dep.max_deposit:,.2f} per account for {scheme.scheme_name}."
                ),
                required_amount=dep.min_deposit,
                available_amount=considered_amount,
                remaining_headroom=dep.max_deposit,
                limit_scope=scheme.limit_scope,
                contribution_mode=scheme.contribution_mode,
            )
        return SchemeFinancialFeasibility(
            scheme_id=scheme.scheme_id,
            status=FinancialFeasibilityStatus.FEASIBLE,
            reason_codes=[FeasibilityReasonCode.FINANCIAL_DATA_SUFFICIENT],
            human_readable_reason=(
                f"Investment of ₹{considered_amount:,.2f} conforms to statutory deposit limits for {scheme.scheme_name}."
            ),
            required_amount=dep.min_deposit,
            available_amount=considered_amount,
            remaining_headroom=dep.max_deposit,
            headroom_after_allocation=dep.max_deposit - considered_amount,
            limit_scope=scheme.limit_scope,
            contribution_mode=scheme.contribution_mode,
        )

    # --------------------------------------------------------------------------
    # Case D: LimitScope.NONE (No upper deposit ceiling: PO_SB, PO_TD_*, PO_NSC, PO_KVP)
    # --------------------------------------------------------------------------
    return SchemeFinancialFeasibility(
        scheme_id=scheme.scheme_id,
        status=FinancialFeasibilityStatus.FEASIBLE,
        reason_codes=[FeasibilityReasonCode.FINANCIAL_DATA_SUFFICIENT, FeasibilityReasonCode.NO_FINANCIAL_CONSTRAINT],
        human_readable_reason=(
            f"Investment of ₹{considered_amount:,.2f} conforms to statutory deposit requirements "
            f"for {scheme.scheme_name} (no statutory upper ceiling)."
        ),
        required_amount=dep.min_deposit,
        available_amount=considered_amount,
        remaining_headroom=None,
        headroom_after_allocation=None,
        limit_scope=scheme.limit_scope,
        contribution_mode=scheme.contribution_mode,
    )


def evaluate_recurring_scheme(
    scheme: SchemeFinancialProfile,
    citizen: CitizenProfile,
    financial_profile: Optional[CitizenFinancialProfile] = None,
    goal: Optional[CitizenGoal] = None,
) -> SchemeFinancialFeasibility:
    """
    Evaluates recurring contribution products (PO_RD).
    Compares recurring monthly capacity against recurring monthly deposit requirements.
    Never conflates lump-sum capital with monthly capacity.
    """
    dep = scheme.deposit_profile
    min_monthly = dep.min_deposit if dep and dep.min_deposit is not None else 100.0

    # Extract monthly recurring capacity
    monthly_capacity: Optional[float] = None
    if financial_profile and financial_profile.monthly_contribution_capacity_inr is not None:
        monthly_capacity = financial_profile.monthly_contribution_capacity_inr
    elif goal and goal.monthly_investment_inr is not None:
        monthly_capacity = goal.monthly_investment_inr

    _validate_non_negative_finite(monthly_capacity, "Monthly contribution capacity")

    if monthly_capacity is None:
        return SchemeFinancialFeasibility(
            scheme_id=scheme.scheme_id,
            status=FinancialFeasibilityStatus.UNKNOWN,
            reason_codes=[FeasibilityReasonCode.MONTHLY_CAPACITY_UNKNOWN],
            human_readable_reason="Recurring monthly contribution capacity is unknown; cannot evaluate Recurring Deposit (RD) feasibility.",
            required_amount=min_monthly,
            available_amount=None,
            limit_scope=scheme.limit_scope,
            contribution_mode=scheme.contribution_mode,
        )

    if monthly_capacity < min_monthly:
        return SchemeFinancialFeasibility(
            scheme_id=scheme.scheme_id,
            status=FinancialFeasibilityStatus.INFEASIBLE,
            reason_codes=[FeasibilityReasonCode.MONTHLY_CAPACITY_INSUFFICIENT],
            human_readable_reason=(
                f"Monthly contribution capacity of ₹{monthly_capacity:,.2f} is below the minimum required "
                f"recurring deposit of ₹{min_monthly:,.2f}/month for {scheme.scheme_name}."
            ),
            required_amount=min_monthly,
            available_amount=monthly_capacity,
            limit_scope=scheme.limit_scope,
            contribution_mode=scheme.contribution_mode,
        )

    return SchemeFinancialFeasibility(
        scheme_id=scheme.scheme_id,
        status=FinancialFeasibilityStatus.FEASIBLE,
        reason_codes=[FeasibilityReasonCode.FINANCIAL_DATA_SUFFICIENT],
        human_readable_reason=(
            f"Monthly contribution capacity of ₹{monthly_capacity:,.2f} meets the recurring deposit requirement "
            f"(minimum ₹{min_monthly:,.2f}/month) for {scheme.scheme_name}."
        ),
        required_amount=min_monthly,
        available_amount=monthly_capacity,
        limit_scope=scheme.limit_scope,
        contribution_mode=scheme.contribution_mode,
    )


def evaluate_provident_fund_scheme(
    scheme: SchemeFinancialProfile,
    citizen: CitizenProfile,
    financial_profile: Optional[CitizenFinancialProfile] = None,
    goal: Optional[CitizenGoal] = None,
) -> SchemeFinancialFeasibility:
    """
    Evaluates provident fund products with PER_FINANCIAL_YEAR statutory ceilings (PO_PPF, PO_SSA).
    Distinguishes lifetime/historical contributions from current financial year contributions.
    """
    dep = scheme.deposit_profile
    min_annual = dep.min_deposit if dep and dep.min_deposit is not None else 500.0
    annual_cap = dep.max_deposit if dep and dep.max_deposit is not None else 150000.0

    # 1. Existing current-financial-year contribution
    existing_current_fy = 0.0
    if financial_profile:
        pf_holdings = [h for h in financial_profile.existing_holdings if h.scheme_id == scheme.scheme_id]
        if pf_holdings:
            for h in pf_holdings:
                # Check explicit current FY contribution field
                if h.current_fy_contribution_inr is not None:
                    existing_current_fy += float(h.current_fy_contribution_inr)
                # Check annual_contribution_inr with explicit current FY confirmation
                elif h.annual_contribution_inr is not None and h.is_current_fy is True:
                    existing_current_fy += float(h.annual_contribution_inr)
                elif (
                    h.annual_contribution_inr is not None
                    and h.notes
                    and any(term in h.notes.lower() for term in ("current_fy", "current fy", "current year", "this year"))
                ):
                    existing_current_fy += float(h.annual_contribution_inr)
                else:
                    # Contribution temporal period is unknown or historical only (is_current_fy is False or unspecified)
                    # Do NOT assume ₹0 current-year contribution.
                    # Do NOT use total lifetime balance as current-year contribution.
                    return SchemeFinancialFeasibility(
                        scheme_id=scheme.scheme_id,
                        status=FinancialFeasibilityStatus.UNKNOWN,
                        reason_codes=[FeasibilityReasonCode.EXISTING_HOLDING_UNKNOWN],
                        human_readable_reason=(
                            f"Current financial year contribution to {scheme.scheme_name} is unknown; "
                            f"cannot calculate remaining capacity under the ₹{annual_cap:,.2f} annual ceiling."
                        ),
                        required_amount=min_annual,
                        limit_scope=scheme.limit_scope,
                        contribution_mode=scheme.contribution_mode,
                    )
        elif financial_profile.notes and "has_existing_holdings" in financial_profile.notes:
            return SchemeFinancialFeasibility(
                scheme_id=scheme.scheme_id,
                status=FinancialFeasibilityStatus.UNKNOWN,
                reason_codes=[FeasibilityReasonCode.EXISTING_HOLDING_UNKNOWN],
                human_readable_reason=f"Existing holding contribution to {scheme.scheme_name} is unknown.",
                required_amount=min_annual,
                limit_scope=scheme.limit_scope,
                contribution_mode=scheme.contribution_mode,
            )

    _validate_non_negative_finite(existing_current_fy, "Existing current FY contribution")
    remaining_annual_headroom = max(0.0, annual_cap - existing_current_fy)

    # If existing current-FY contribution already exceeds annual cap
    if existing_current_fy > annual_cap:
        return SchemeFinancialFeasibility(
            scheme_id=scheme.scheme_id,
            status=FinancialFeasibilityStatus.INFEASIBLE,
            reason_codes=[
                FeasibilityReasonCode.ANNUAL_LIMIT_EXCEEDED,
                FeasibilityReasonCode.EXISTING_HOLDING_REDUCES_HEADROOM,
            ],
            human_readable_reason=(
                f"Existing current-year contribution of ₹{existing_current_fy:,.2f} already exceeds the "
                f"statutory annual ceiling of ₹{annual_cap:,.2f} for {scheme.scheme_name}."
            ),
            required_amount=min_annual,
            remaining_headroom=0.0,
            limit_scope=scheme.limit_scope,
            contribution_mode=scheme.contribution_mode,
        )

    # 2. Planned annual contribution
    planned_annual: Optional[float] = None
    if financial_profile:
        if financial_profile.annual_contribution_capacity_inr is not None:
            planned_annual = financial_profile.annual_contribution_capacity_inr
        elif financial_profile.intended_postal_allocation_inr is not None:
            planned_annual = financial_profile.intended_postal_allocation_inr
        elif financial_profile.available_lump_sum_inr is not None:
            planned_annual = financial_profile.available_lump_sum_inr
    if planned_annual is None and goal:
        if getattr(goal, "annual_investment_inr", None) is not None:
            planned_annual = getattr(goal, "annual_investment_inr")
        elif goal.approximate_investment_amount is not None:
            planned_annual = goal.approximate_investment_amount

    _validate_non_negative_finite(planned_annual, "Planned annual contribution")

    if planned_annual is None:
        return SchemeFinancialFeasibility(
            scheme_id=scheme.scheme_id,
            status=FinancialFeasibilityStatus.UNKNOWN,
            reason_codes=[FeasibilityReasonCode.USER_AMOUNT_UNKNOWN],
            human_readable_reason=f"Planned annual contribution for {scheme.scheme_name} is unspecified.",
            required_amount=min_annual,
            remaining_headroom=remaining_annual_headroom,
            limit_scope=scheme.limit_scope,
            contribution_mode=scheme.contribution_mode,
        )

    # Check minimum annual deposit
    if planned_annual < min_annual:
        return SchemeFinancialFeasibility(
            scheme_id=scheme.scheme_id,
            status=FinancialFeasibilityStatus.INFEASIBLE,
            reason_codes=[FeasibilityReasonCode.MINIMUM_AMOUNT_NOT_MET],
            human_readable_reason=(
                f"Planned contribution of ₹{planned_annual:,.2f} is below statutory minimum annual deposit "
                f"of ₹{min_annual:,.2f} for {scheme.scheme_name}."
            ),
            required_amount=min_annual,
            available_amount=planned_annual,
            remaining_headroom=remaining_annual_headroom,
            limit_scope=scheme.limit_scope,
            contribution_mode=scheme.contribution_mode,
        )

    # If existing contribution has already exhausted the headroom (current_fy >= annual_cap)
    if existing_current_fy >= annual_cap:
        return SchemeFinancialFeasibility(
            scheme_id=scheme.scheme_id,
            status=FinancialFeasibilityStatus.INFEASIBLE,
            reason_codes=[
                FeasibilityReasonCode.ANNUAL_LIMIT_EXCEEDED,
                FeasibilityReasonCode.EXISTING_HOLDING_REDUCES_HEADROOM,
            ],
            human_readable_reason=(
                f"Current financial year limit of ₹{annual_cap:,.2f} is already fully utilized "
                f"(₹{existing_current_fy:,.2f} contributed); cannot make additional contribution of ₹{planned_annual:,.2f}."
            ),
            required_amount=min_annual,
            available_amount=planned_annual,
            remaining_headroom=0.0,
            limit_scope=scheme.limit_scope,
            contribution_mode=scheme.contribution_mode,
        )

    # Check annual ceiling breach
    if planned_annual > remaining_annual_headroom:
        reasons = [FeasibilityReasonCode.ANNUAL_LIMIT_EXCEEDED]
        if existing_current_fy > 0.0:
            reasons.append(FeasibilityReasonCode.EXISTING_HOLDING_REDUCES_HEADROOM)
        return SchemeFinancialFeasibility(
            scheme_id=scheme.scheme_id,
            status=FinancialFeasibilityStatus.INFEASIBLE,
            reason_codes=reasons,
            human_readable_reason=(
                f"Planned contribution of ₹{planned_annual:,.2f} exceeds remaining annual headroom of "
                f"₹{remaining_annual_headroom:,.2f} (statutory annual ceiling ₹{annual_cap:,.2f} less "
                f"₹{existing_current_fy:,.2f} already contributed this financial year)."
            ),
            required_amount=min_annual,
            available_amount=planned_annual,
            remaining_headroom=remaining_annual_headroom,
            limit_scope=scheme.limit_scope,
            contribution_mode=scheme.contribution_mode,
        )

    reasons = [FeasibilityReasonCode.FINANCIAL_DATA_SUFFICIENT]
    if existing_current_fy > 0.0:
        reasons.append(FeasibilityReasonCode.EXISTING_HOLDING_REDUCES_HEADROOM)
    headroom_after = remaining_annual_headroom - planned_annual
    return SchemeFinancialFeasibility(
        scheme_id=scheme.scheme_id,
        status=FinancialFeasibilityStatus.FEASIBLE,
        reason_codes=reasons,
        human_readable_reason=(
            f"Contribution of ₹{planned_annual:,.2f} is within the remaining annual ceiling of "
            f"₹{remaining_annual_headroom:,.2f} for {scheme.scheme_name}."
        ),
        required_amount=min_annual,
        available_amount=planned_annual,
        remaining_headroom=remaining_annual_headroom,
        headroom_after_allocation=headroom_after,
        limit_scope=scheme.limit_scope,
        contribution_mode=scheme.contribution_mode,
    )


def evaluate_insurance_scheme(
    scheme: SchemeFinancialProfile,
    citizen: CitizenProfile,
    financial_profile: Optional[CitizenFinancialProfile] = None,
    goal: Optional[CitizenGoal] = None,
) -> SchemeFinancialFeasibility:
    """
    Evaluates life insurance schemes (PLI / RPLI).
    Sum assured (₹20k to ₹50L) is life coverage, NOT cash investment corpus.
    Periodic premium schedules are unmodeled in Phase 2.1; returns NOT_MODELED.
    """
    return SchemeFinancialFeasibility(
        scheme_id=scheme.scheme_id,
        status=FinancialFeasibilityStatus.NOT_MODELED,
        reason_codes=[FeasibilityReasonCode.PREMIUM_SCHEDULE_NOT_MODELED],
        human_readable_reason=(
            f"Actuarial periodic premium schedule for {scheme.scheme_name} is unmodeled in current product "
            f"parameters; cannot certify affordability from available capital."
        ),
        limit_scope=LimitScope.SUM_ASSURED,
        contribution_mode=ContributionMode.INSURANCE_PREMIUM,
    )


def evaluate_pension_scheme(
    scheme: SchemeFinancialProfile,
    citizen: CitizenProfile,
    financial_profile: Optional[CitizenFinancialProfile] = None,
    goal: Optional[CitizenGoal] = None,
) -> SchemeFinancialFeasibility:
    """
    Evaluates pension schemes (SOC_SEC_APY).
    Available lump sum is NOT an APY deposit. Age-graded contribution tables are unmodeled; returns NOT_MODELED.
    """
    return SchemeFinancialFeasibility(
        scheme_id=scheme.scheme_id,
        status=FinancialFeasibilityStatus.NOT_MODELED,
        reason_codes=[FeasibilityReasonCode.PENSION_CONTRIBUTION_NOT_MODELED],
        human_readable_reason=(
            f"Age-graded periodic contribution schedule for {scheme.scheme_name} is unmodeled; "
            f"cannot evaluate feasibility from lump-sum capital."
        ),
        limit_scope=LimitScope.UNKNOWN,
        contribution_mode=ContributionMode.PENSION_CONTRIBUTION,
    )


def evaluate_social_security_insurance(
    scheme: SchemeFinancialProfile,
    citizen: CitizenProfile,
    financial_profile: Optional[CitizenFinancialProfile] = None,
    goal: Optional[CitizenGoal] = None,
) -> SchemeFinancialFeasibility:
    """
    Evaluates fixed statutory social-security insurance (SOC_SEC_PMJJBY, SOC_SEC_PMSBY).
    Evaluates fixed annual auto-debit premium (₹436 / ₹20) against citizen's capacity.
    Coverage (₹2,00,000) is life/accident cover, NOT deposit amount.
    """
    ins = scheme.insurance_profile
    fixed_premium = ins.fixed_annual_premium if ins and ins.fixed_annual_premium is not None else 0.0

    capacity: Optional[float] = None
    if financial_profile:
        if financial_profile.annual_contribution_capacity_inr is not None:
            capacity = financial_profile.annual_contribution_capacity_inr
        elif financial_profile.monthly_contribution_capacity_inr is not None:
            capacity = financial_profile.monthly_contribution_capacity_inr * 12.0
        elif financial_profile.available_lump_sum_inr is not None:
            capacity = financial_profile.available_lump_sum_inr
    if capacity is None and goal:
        if getattr(goal, "annual_investment_inr", None) is not None:
            capacity = getattr(goal, "annual_investment_inr")
        elif goal.approximate_investment_amount is not None:
            capacity = goal.approximate_investment_amount

    _validate_non_negative_finite(capacity, "Financial capacity")

    if capacity is None:
        return SchemeFinancialFeasibility(
            scheme_id=scheme.scheme_id,
            status=FinancialFeasibilityStatus.UNKNOWN,
            reason_codes=[FeasibilityReasonCode.USER_AMOUNT_UNKNOWN],
            human_readable_reason=(
                f"Financial capacity to service the ₹{fixed_premium:,.2f}/year statutory auto-debit premium "
                f"for {scheme.scheme_name} is unknown."
            ),
            required_amount=fixed_premium,
            available_amount=None,
            limit_scope=scheme.limit_scope,
            contribution_mode=scheme.contribution_mode,
        )

    if capacity < fixed_premium:
        return SchemeFinancialFeasibility(
            scheme_id=scheme.scheme_id,
            status=FinancialFeasibilityStatus.INFEASIBLE,
            reason_codes=[FeasibilityReasonCode.ANNUAL_CAPACITY_INSUFFICIENT],
            human_readable_reason=(
                f"Financial capacity of ₹{capacity:,.2f} is insufficient for the ₹{fixed_premium:,.2f}/year "
                f"statutory auto-debit premium for {scheme.scheme_name}."
            ),
            required_amount=fixed_premium,
            available_amount=capacity,
            limit_scope=scheme.limit_scope,
            contribution_mode=scheme.contribution_mode,
        )

    return SchemeFinancialFeasibility(
        scheme_id=scheme.scheme_id,
        status=FinancialFeasibilityStatus.FEASIBLE,
        reason_codes=[FeasibilityReasonCode.FINANCIAL_DATA_SUFFICIENT],
        human_readable_reason=(
            f"Financial capacity of ₹{capacity:,.2f} satisfies the fixed statutory premium of "
            f"₹{fixed_premium:,.2f}/year for {scheme.scheme_name}."
        ),
        required_amount=fixed_premium,
        available_amount=capacity,
        limit_scope=scheme.limit_scope,
        contribution_mode=scheme.contribution_mode,
    )
