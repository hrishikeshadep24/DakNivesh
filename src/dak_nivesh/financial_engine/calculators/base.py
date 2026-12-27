from __future__ import annotations
from abc import ABC, abstractmethod
from datetime import date
from typing import Optional, Any, Tuple, TYPE_CHECKING
from src.dak_nivesh.financial_engine.models import SchemeFinancialOutcome, RateMetadata
from src.dak_nivesh.financial_engine.parameters import STATUTORY_SCHEME_SPECS, resolve_scheme_rate

if TYPE_CHECKING:
    from src.dak_nivesh.recommendation_contract.result_models import SchemeAllocation


def add_calendar_years(d: date, years: int) -> date:
    """Safely adds integer years to a date handling leap-year boundary (Feb 29 -> Feb 28)."""
    try:
        return d.replace(year=d.year + years)
    except ValueError:
        return d.replace(month=2, day=28, year=d.year + years)


class BaseSchemeCalculator(ABC):
    """Abstract interface for scheme-specific financial calculations."""

    add_calendar_years = staticmethod(add_calendar_years)

    def _resolve_inputs(
        self,
        default_scheme_id: str,
        *args,
        **kwargs
    ) -> Tuple[str, str, float, str, date, RateMetadata]:
        scheme_id = kwargs.get("scheme_id") or default_scheme_id
        scheme_name = default_scheme_id
        role = "CORE_GROWTH"
        amount = 0.0
        inv_date = kwargs.get("investment_date") or date.today()
        rate_info = kwargs.get("rate_metadata") or kwargs.get("rate_info")

        alloc = kwargs.get("allocation")
        if alloc is not None:
            if hasattr(alloc, "allocated_amount_inr"):
                scheme_id = getattr(alloc, "scheme_id", scheme_id)
                scheme_name = getattr(alloc, "scheme_name", scheme_id)
                role = getattr(alloc, "role", role)
                amount = float(getattr(alloc, "allocated_amount_inr", 0.0))
            elif isinstance(alloc, (int, float)):
                amount = float(alloc)
            elif isinstance(alloc, dict):
                scheme_id = alloc.get("scheme_id", scheme_id)
                scheme_name = alloc.get("scheme_name", scheme_id)
                role = alloc.get("role", role)
                amount = float(alloc.get("allocated_amount_inr", 0.0))

        if len(args) >= 1:
            first = args[0]
            if hasattr(first, "allocated_amount_inr"):
                scheme_id = getattr(first, "scheme_id", scheme_id)
                scheme_name = getattr(first, "scheme_name", scheme_id)
                role = getattr(first, "role", role)
                amount = float(getattr(first, "allocated_amount_inr", 0.0))
            elif isinstance(first, str):
                scheme_id = first
                scheme_name = first
            elif isinstance(first, (int, float)):
                amount = float(first)

        if len(args) >= 2:
            second = args[1]
            if isinstance(second, (int, float)):
                amount = float(second)
            elif isinstance(second, date):
                inv_date = second

        if len(args) >= 3:
            third = args[2]
            if isinstance(third, RateMetadata):
                rate_info = third
            elif isinstance(third, date):
                inv_date = third

        if len(args) >= 4:
            fourth = args[3]
            if isinstance(fourth, date):
                inv_date = fourth
            elif isinstance(fourth, RateMetadata):
                rate_info = fourth

        if "allocated_amount_inr" in kwargs and kwargs["allocated_amount_inr"] is not None:
            amount = float(kwargs["allocated_amount_inr"])
        if "investment_date" in kwargs and isinstance(kwargs["investment_date"], date):
            inv_date = kwargs["investment_date"]

        if amount < 0.0:
            raise ValueError(f"Investment amount cannot be negative: {amount}")

        allow_unconstrained = kwargs.get("allow_unconstrained_amounts", False)
        if not allow_unconstrained:
            spec = STATUTORY_SCHEME_SPECS.get(scheme_id)
            if spec and amount > 0:
                min_dep = spec.get("min_deposit", 0.0)
                max_dep = spec.get("max_deposit")
                if min_dep and amount < min_dep:
                    raise ValueError(
                        f"Amount ₹{amount} is below statutory minimum of ₹{min_dep} for {scheme_id}"
                    )
                if max_dep and amount > max_dep:
                    raise ValueError(
                        f"Amount ₹{amount} exceeds statutory annual ceiling of ₹{max_dep} for {scheme_id}"
                    )

        if not isinstance(rate_info, RateMetadata):
            rate_info = resolve_scheme_rate(scheme_id=scheme_id, as_of_date=inv_date)

        return scheme_id, scheme_name, amount, role, inv_date, rate_info

    @abstractmethod
    def calculate(self, *args, **kwargs) -> SchemeFinancialOutcome:
        pass
