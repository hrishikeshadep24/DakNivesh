"""
Dak Nivesh Financial Outcome and Projection Engine Data Models.
Defines strongly typed DTOs for scheme-level financial returns,
payout schedules, yearly growth timelines, and portfolio aggregation.
"""
from datetime import date
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, computed_field


class ValueClassification(str, Enum):
    """
    Distinguishes values directly fixed by statutory scheme rules
    from values that depend on behavioral or continuation assumptions.
    """
    SCHEME_DEFINED = "scheme_defined"
    PROJECTED = "projected"


class FinancialCalculationStatus(str, Enum):
    """Authoritative calculation status across canonical schemes."""
    CALCULATED = "CALCULATED"
    INFORMATIONAL = "INFORMATIONAL"
    NOT_MODELED = "NOT_MODELED"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"


class ProductBehaviorClass(str, Enum):
    """Financial and cashflow behavior class of the statutory instrument."""
    LUMP_SUM_ACCUMULATION = "LUMP_SUM_ACCUMULATION"
    PERIODIC_PAYOUT = "PERIODIC_PAYOUT"
    RECURRING_CONTRIBUTION = "RECURRING_CONTRIBUTION"
    FLEXIBLE_ANNUAL = "FLEXIBLE_ANNUAL"
    FLEXIBLE_ON_DEMAND = "FLEXIBLE_ON_DEMAND"
    INSURANCE_INDEMNITY = "INSURANCE_INDEMNITY"
    PENSION_BENEFIT = "PENSION_BENEFIT"


class PayoutFrequency(str, Enum):
    """Frequency of interest or annuity disbursement."""
    AT_MATURITY = "AT_MATURITY"
    MONTHLY = "MONTHLY"
    QUARTERLY = "QUARTERLY"
    ANNUAL = "ANNUAL"
    ON_DEMAND = "ON_DEMAND"


class TimelineEventType(str, Enum):
    """Classification of chronological events along the portfolio lifecycle."""
    INCEPTION = "INCEPTION"
    PERIODIC_PAYOUT = "PERIODIC_PAYOUT"
    SCHEME_MATURITY = "SCHEME_MATURITY"
    ANNUAL_COMPOUNDING = "ANNUAL_COMPOUNDING"
    HORIZON_VALUATION = "HORIZON_VALUATION"


class ClassifiedValue(BaseModel):
    """A financial figure paired with its guarantee or projection classification."""
    value_inr: float
    classification: ValueClassification
    note: Optional[str] = None


class RateMetadata(BaseModel):
    """Statutory interest rate with point-in-time provenance."""
    rate_pct: float
    rate_type: str = "FIXED_SOVEREIGN"
    compounding_frequency: str = "ANNUAL"
    payout_frequency: str = "AT_MATURITY"
    effective_from: Optional[date] = None
    effective_to: Optional[date] = None
    source_document: Optional[str] = None
    is_current: bool = True

    @computed_field
    @property
    def nominal_rate_pct(self) -> float:
        return self.rate_pct

    @computed_field
    @property
    def source_gazette_ref(self) -> Optional[str]:
        return self.source_document


class YearlyProjectionPoint(BaseModel):
    """Annual milestone in a scheme or portfolio growth timeline."""
    year_index: int
    calendar_year: int
    beginning_balance_inr: float
    contribution_inr: float = 0.0
    interest_earned_inr: float
    cumulative_interest_inr: float
    closing_balance_inr: float
    payout_received_inr: float = 0.0
    cumulative_payouts_inr: float = 0.0
    total_economic_value_inr: float = 0.0
    classification: ValueClassification = ValueClassification.SCHEME_DEFINED

    @computed_field
    @property
    def year(self) -> int:
        return self.year_index

    @computed_field
    @property
    def opening_balance_inr(self) -> float:
        return self.beginning_balance_inr


class SchemeFinancialOutcome(BaseModel):
    """Comprehensive financial outcome for an individual allocated scheme."""
    scheme_id: str
    scheme_name: str
    role_in_plan: str
    allocated_amount_inr: float
    investment_date: date
    maturity_date: Optional[date] = None
    tenure_months: Optional[int] = None
    tenure_years: Optional[float] = None
    lock_in_years: Optional[float] = None

    rate_info: RateMetadata
    payout_frequency: PayoutFrequency = PayoutFrequency.AT_MATURITY
    periodic_payout_amount_inr: Optional[float] = None

    # Explicit Cashflow vs Balance Separation
    invested_principal_inr: float = 0.0
    active_balance_inr: float = 0.0
    total_payout_received_inr: float = 0.0
    maturity_principal_returned_inr: Optional[float] = None
    maturity_proceeds_inr: Optional[float] = None
    total_economic_value_inr: float = 0.0

    # Status & Behavioral Classification
    calculation_status: FinancialCalculationStatus = FinancialCalculationStatus.CALCULATED
    product_behavior_class: ProductBehaviorClass = ProductBehaviorClass.LUMP_SUM_ACCUMULATION
    status_explanation: Optional[str] = None
    policy_benefits: Dict[str, Any] = Field(default_factory=dict)

    # Legacy & Summary compatibility fields
    total_principal_inr: float = 0.0
    projected_interest_earned_inr: float = 0.0
    total_outcome_value_inr: float = 0.0
    maturity_value_classification: ValueClassification = ValueClassification.SCHEME_DEFINED

    # Explanations and Disclosures
    calculation_method: str = "STATUTORY_POLICY_CALCULATION"
    guarantee_status: str = "SOVEREIGN_STATUTORY_FIXED_RATE"
    tax_treatment: str = "Per applicable Income Tax Act provisions"
    key_assumptions: List[str] = Field(default_factory=list)
    trade_offs: List[str] = Field(default_factory=list)

    # Optional timeline
    yearly_projections: List[YearlyProjectionPoint] = Field(default_factory=list)

    @computed_field
    @property
    def value_classification(self) -> ValueClassification:
        return self.maturity_value_classification

    @computed_field
    @property
    def maturity_amount_inr(self) -> Optional[float]:
        """
        Authoritative maturity capital/proceeds released to citizen.
        For Periodic Payout schemes (MIS, SCSS), returns maturity_proceeds_inr (principal returned).
        For Accumulation schemes (NSC, KVP), returns total accumulated maturity proceeds.
        For unmodeled/open-ended schemes, returns None or active balance.
        """
        if self.calculation_status != FinancialCalculationStatus.CALCULATED:
            return None
        if self.maturity_proceeds_inr is not None:
            return self.maturity_proceeds_inr
        return self.total_outcome_value_inr

    @computed_field
    @property
    def total_interest_earned_inr(self) -> float:
        return self.projected_interest_earned_inr

    @computed_field
    @property
    def total_financial_benefit_inr(self) -> float:
        return self.projected_interest_earned_inr

    @computed_field
    @property
    def yearly_projection(self) -> List[YearlyProjectionPoint]:
        return self.yearly_projections

    @computed_field
    @property
    def rate_metadata(self) -> RateMetadata:
        return self.rate_info

    @computed_field
    @property
    def explanation_notes(self) -> List[str]:
        return self.key_assumptions


class TimelineEvent(BaseModel):
    """An event occurring on a specific date along the portfolio lifecycle."""
    event_date: date
    calendar_year: int
    year_index: int
    event_type: TimelineEventType
    scheme_id: str
    scheme_name: str
    amount_inr: float
    description: str
    cash_released_inr: float = 0.0  # Liquid proceeds unlocked into citizen's hands


class MilestoneValuation(BaseModel):
    """
    Explicit-date valuation of the portfolio at a key scheme maturity or milestone date.
    Preserves: PortfolioValue(D) = Sum_i ValueOfSchemeAtDate(Scheme_i, D).
    Enforces 'No Silent Reinvestment': Matured scheme proceeds remain liquid cash available.
    """
    valuation_date: date
    calendar_year: int
    year_index: int
    milestone_label: str
    total_portfolio_value_inr: float
    matured_cash_available_inr: float = 0.0  # Capital from already-matured schemes
    active_schemes_value_inr: float = 0.0    # Value of still-compounding schemes
    cumulative_payouts_received_inr: float = 0.0  # Periodic cashflows collected to date
    scheme_values: Dict[str, float] = Field(default_factory=dict)
    has_projected_components: bool = False
    notes: List[str] = Field(default_factory=list)


class PortfolioTimelinePoint(BaseModel):
    """Portfolio-wide balance milestone for a calendar year."""
    year_index: int
    calendar_year: int
    portfolio_balance_inr: float
    total_cumulative_earnings_inr: float
    total_payouts_received_to_date_inr: float
    scheme_balances: Dict[str, float] = Field(default_factory=dict)
    matured_cash_available_inr: float = 0.0
    active_schemes_value_inr: float = 0.0
    annual_interest_inr: float = 0.0
    annual_payout_inr: float = 0.0
    events: List[TimelineEvent] = Field(default_factory=list)

    @computed_field
    @property
    def year(self) -> int:
        return self.year_index

    @computed_field
    @property
    def portfolio_value_inr(self) -> float:
        return round(self.portfolio_balance_inr + self.total_payouts_received_to_date_inr, 2)

    @computed_field
    @property
    def cumulative_payout_inr(self) -> float:
        return self.total_payouts_received_to_date_inr


class PortfolioFinancialSummary(BaseModel):
    """Consolidated financial summary across all allocated schemes."""
    total_investment_inr: float
    total_projected_interest_inr: float
    total_outcome_value_inr: float
    total_periodic_income_per_month_inr: float = 0.0
    total_periodic_income_per_quarter_inr: float = 0.0
    earliest_maturity_date: Optional[date] = None
    latest_maturity_date: Optional[date] = None
    schemes_count: int
    scheme_outcomes: List[SchemeFinancialOutcome] = Field(default_factory=list)
    portfolio_timeline: List[PortfolioTimelinePoint] = Field(default_factory=list)
    milestone_valuations: List[MilestoneValuation] = Field(default_factory=list)
    portfolio_events: List[TimelineEvent] = Field(default_factory=list)
    key_portfolio_assumptions: List[str] = Field(default_factory=list)

    @computed_field
    @property
    def total_invested_inr(self) -> float:
        return self.total_investment_inr

    @computed_field
    @property
    def total_projected_outcome_inr(self) -> float:
        return self.total_outcome_value_inr

    @computed_field
    @property
    def total_projected_payouts_inr(self) -> float:
        return round(sum(o.total_payout_received_inr for o in self.scheme_outcomes), 2)

    @computed_field
    @property
    def timeline(self) -> List[PortfolioTimelinePoint]:
        return self.portfolio_timeline

    @computed_field
    @property
    def has_long_term_projections(self) -> bool:
        return any(
            o.maturity_value_classification == ValueClassification.PROJECTED
            for o in self.scheme_outcomes
        )

    @computed_field
    @property
    def max_horizon_years(self) -> int:
        return len(self.portfolio_timeline)

    def value_at_year(self, year_index: int) -> float:
        """Returns total portfolio value (active + matured cash) at specified year index."""
        for pt in self.portfolio_timeline:
            if pt.year_index == year_index:
                return pt.portfolio_balance_inr
        if self.portfolio_timeline:
            if year_index > self.portfolio_timeline[-1].year_index:
                return self.portfolio_timeline[-1].portfolio_balance_inr
        return self.total_investment_inr

    def value_at_date(self, target_date: date) -> float:
        """Returns total portfolio value at a specified calendar date."""
        for mv in self.milestone_valuations:
            if mv.valuation_date == target_date:
                return mv.total_portfolio_value_inr
        matching_pts = [pt for pt in self.portfolio_timeline if pt.calendar_year == target_date.year]
        if matching_pts:
            return matching_pts[0].portfolio_balance_inr
        if self.scheme_outcomes:
            y_diff = target_date.year - self.scheme_outcomes[0].investment_date.year
            return self.value_at_year(max(1, y_diff))
        return self.total_investment_inr
