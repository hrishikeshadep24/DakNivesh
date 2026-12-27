/**
 * Dak Nivesh API Client & TypeScript Type Definitions.
 * Strictly reflects backend Pydantic models from src/dak_nivesh/api/api_models.py
 * and src/dak_nivesh/recommendation_contract/customer_models.py.
 * 
 * Invariants:
 * - Exactly ONE primary_recommendation when status === "RECOMMEND".
 * - Secondary alternatives clearly marked as subordinate.
 * - Zero research telemetry (no AHP, TOPSIS, eigenvalues, closeness coefficients, etc.).
 */

import { Capacitor } from '@capacitor/core';

export function resolveApiBaseUrl(): string {
  if (typeof window !== 'undefined') {
    const custom = localStorage.getItem('dak_nivesh_api_url');
    if (custom && custom.trim()) {
      return custom.trim().replace(/\/$/, '');
    }
  }

  if (import.meta.env.VITE_API_BASE_URL) {
    return import.meta.env.VITE_API_BASE_URL.replace(/\/$/, '');
  }

  // On Android native device / emulator:
  if (typeof window !== 'undefined' && Capacitor.isNativePlatform() && Capacitor.getPlatform() === 'android') {
    return 'http://10.0.2.2:8000';
  }

  return 'http://127.0.0.1:8000';
}

export const DEFAULT_API_BASE_URL = resolveApiBaseUrl();

export interface HealthResponse {
  status: string;
  version: string;
  catalog_status: string;
  timestamp: string;
}

export interface PolicyMetadataResponse {
  catalog_status: string;
  as_of_policy_date: string;
  canonical_schemes_count: number;
  registered_sources_count: number;
  verified_temporal_parameters_count: number;
  verified_temporal_rules_count: number;
  default_recommendation_strategy: {
    weight_method: string;
    ranking_algorithm: string;
    single_output_contract: boolean;
  };
}

export interface SchemeSummary {
  scheme_id: string;
  scheme_name: string;
  primary_goals: string[];
  interest_rate_nominal?: number | null;
  statutory_tenure_years?: number | null;
  lock_in_years?: number | null;
  payout_nature: string;
  liquidity_level: string;
  is_tax_saving_80c?: boolean | null;
  has_regular_income: boolean;
  min_investment_inr?: number | null;
  max_investment_inr?: number | null;
  safety_guarantee: string;
  as_of_policy_date: string;
}

export interface KeyCharacteristic {
  label: string;
  value: string;
  detail?: string | null;
}

export interface PrimaryRecommendationCard {
  scheme_id: string;
  scheme_name: string;
  category_id?: string | null;
  match_score: number;
  summary_headline: string;
  why_recommended: string[];
  key_characteristics: KeyCharacteristic[];
  trade_offs_to_consider: string[];
  statutory_eligibility_note: string;
}

export interface SecondaryAlternativeCard {
  scheme_id: string;
  scheme_name: string;
  match_score: number;
  relative_fit: string;
  distinguishing_trade_off: string;
}

export type CustomerRecommendationStatus =
  | 'RECOMMEND'
  | 'ELIGIBLE_WITH_TRADEOFFS'
  | 'NEED_MORE_INFO'
  | 'NO_ELIGIBLE_SCHEMES'
  | 'NO_FINANCIALLY_FEASIBLE_SCHEMES'
  | 'NO_MATCH';

export interface RateMetadata {
  nominal_rate_pct: number;
  compounding_frequency: string;
  payout_frequency: string;
  source_gazette_ref?: string | null;
  effective_date?: string | null;
}

export interface YearlyProjectionPoint {
  year: number;
  year_index?: number;
  calendar_year: number;
  opening_balance_inr: number;
  beginning_balance_inr?: number;
  contribution_inr?: number;
  interest_earned_inr: number;
  cumulative_interest_inr?: number;
  payout_received_inr: number;
  closing_balance_inr: number;
  classification: 'scheme_defined' | 'projected';
}

export interface TimelineEvent {
  event_date: string;
  calendar_year: number;
  year_index: number;
  event_type: 'INCEPTION' | 'PERIODIC_PAYOUT' | 'SCHEME_MATURITY' | 'ANNUAL_COMPOUNDING' | 'HORIZON_VALUATION';
  scheme_id: string;
  scheme_name: string;
  amount_inr: number;
  description: string;
  cash_released_inr: number;
}

export interface MilestoneValuation {
  valuation_date: string;
  calendar_year: number;
  year_index: number;
  milestone_label: string;
  total_portfolio_value_inr: number;
  matured_cash_available_inr: number;
  active_schemes_value_inr: number;
  cumulative_payouts_received_inr: number;
  scheme_values: Record<string, number>;
  has_projected_components: boolean;
  notes: string[];
}

export interface SchemeFinancialOutcome {
  scheme_id: string;
  scheme_name: string;
  allocated_amount_inr: number;
  rate_metadata: RateMetadata;
  rate_info?: RateMetadata;
  payout_frequency?: string;
  tenure_months?: number | null;
  maturity_date?: string | null;
  periodic_payout_amount_inr?: number | null;
  invested_principal_inr?: number;
  active_balance_inr?: number;
  total_interest_earned_inr: number;
  projected_interest_earned_inr?: number;
  total_payout_received_inr: number;
  maturity_principal_returned_inr?: number | null;
  maturity_proceeds_inr?: number | null;
  total_economic_value_inr?: number;
  calculation_status?: 'CALCULATED' | 'INFORMATIONAL' | 'NOT_MODELED' | 'INSUFFICIENT_DATA';
  product_behavior_class?: string;
  status_explanation?: string | null;
  policy_benefits?: Record<string, any>;
  maturity_amount_inr?: number | null;
  total_outcome_value_inr?: number;
  total_financial_benefit_inr: number;
  value_classification: 'scheme_defined' | 'projected';
  maturity_value_classification?: 'scheme_defined' | 'projected';
  guarantee_status?: string;
  explanation_notes: string[];
  key_assumptions?: string[];
  yearly_projection: YearlyProjectionPoint[];
  yearly_projections?: YearlyProjectionPoint[];
}

export interface PortfolioTimelinePoint {
  year?: number;
  year_index?: number;
  calendar_year: number;
  portfolio_value_inr: number;
  annual_interest_inr: number;
  annual_payout_inr: number;
  cumulative_payout_inr: number;
  matured_cash_available_inr?: number;
  active_schemes_value_inr?: number;
  events?: TimelineEvent[];
}

export interface PortfolioFinancialSummary {
  total_invested_inr: number;
  total_projected_interest_inr: number;
  total_projected_payouts_inr: number;
  total_outcome_value_inr: number;
  total_projected_outcome_inr?: number;
  has_long_term_projections: boolean;
  max_horizon_years: number;
  scheme_outcomes: SchemeFinancialOutcome[];
  timeline: PortfolioTimelinePoint[];
  milestone_valuations?: MilestoneValuation[];
  portfolio_events?: TimelineEvent[];
  key_portfolio_assumptions?: string[];
}

export interface SchemeAllocation {
  scheme_id: string;
  scheme_name: string;
  role: string;
  allocated_amount_inr: number;
  allocation_percentage: number;
  topsis_score: number;
  allocation_reason: string;
  constraints_applied: string[];
  primary_driver?: string | null;
  limiting_factor?: string | null;
  trade_off_considered?: string | null;
}

export interface PortfolioAllocation {
  total_investment_inr: number;
  total_allocated_inr: number;
  unallocated_amount_inr: number;
  allocation_status: string;
  allocation_method: string;
  allocation_explanation: string;
  allocations: SchemeAllocation[];
  policy_assumptions?: Record<string, any>;
  audit_notes?: string[];
}

export interface RecommendedCandidate {
  scheme_id: string;
  scheme_name: string;
  category_id?: string | null;
  match_score: number;
  rank: number;
  role: string;
  suitability_status?: string;
  suitability_reasons?: string[];
  criteria_scores?: Record<string, number>;
  positive_drivers?: string[];
  trade_offs?: string[];
  statutory_constraints?: Record<string, any>;
  complementary_characteristics?: Record<string, any>;
  allocation_capacity?: Record<string, any>;
  why_included: string;
  allocated_amount_inr?: number | null;
  allocation_percentage?: number | null;
  allocation_reason?: string | null;
}

export interface ClarifyingQuestionOption {
  label: string;
  value: any;
  description?: string | null;
}

export interface ClarifyingQuestion {
  id: string;
  prompt: string;
  input_type: 'yes_no' | 'choice' | 'number' | 'select' | 'text';
  options?: ClarifyingQuestionOption[];
  help_text?: string | null;
  target_field?: string | null;
  target_model?: string | null;
}

export interface CustomerRecommendationView {
  session_id: string;
  evaluated_at: string;
  as_of_policy_date: string;
  status: CustomerRecommendationStatus;
  candidates?: RecommendedCandidate[];
  portfolio_allocation?: PortfolioAllocation | null;
  portfolio_financial_summary?: PortfolioFinancialSummary | null;
  financial_outcomes?: SchemeFinancialOutcome[];
  primary_recommendation?: PrimaryRecommendationCard | null;
  secondary_alternatives: SecondaryAlternativeCard[];
  eligible_schemes_count: number;
  suitable_schemes_count: number;
  excluded_schemes_count: number;
  clarifying_questions: (ClarifyingQuestion | string)[];
  disclaimer: string;
  is_capacity_mode?: boolean;
}

export interface RuleEvaluationDetail {
  rule_code: string;
  status: string;
  explanation: string;
  missing_attributes: string[];
}

export interface SchemeEligibilityResult {
  scheme_id: string;
  scheme_name: string;
  category_id?: string | null;
  status: 'ELIGIBLE' | 'INELIGIBLE' | 'UNKNOWN';
  is_provisionally_eligible: boolean;
  requires_verification: boolean;
  reasons: string[];
  missing_information: string[];
  invalid_information: string[];
  evaluated_rules: RuleEvaluationDetail[];
  as_of_policy_date: string;
}

export interface CandidatePoolResult {
  as_of_policy_date: string;
  total_schemes_evaluated: number;
  candidate_pool: SchemeEligibilityResult[];
  eligible_schemes: SchemeEligibilityResult[];
  confirmed_eligible_schemes: SchemeEligibilityResult[];
  provisionally_eligible_schemes: SchemeEligibilityResult[];
  ineligible_schemes: SchemeEligibilityResult[];
  unknown_schemes: SchemeEligibilityResult[];
  infeasible_schemes: SchemeEligibilityResult[];
  all_schemes: SchemeEligibilityResult[];
  summary_reasons: Record<string, string>;
}

export interface EligibilityEvaluationRequest {
  profile: CitizenProfileInput;
  investment_amount?: number | null;
  as_of_date?: string | null;
}

export interface CitizenProfileInput {
  age_years?: number | null;
  gender?: string | null;
  pincode?: string | null;
  is_rural_resident?: boolean | null;
  is_resident_indian?: boolean | null;
  is_income_tax_payer?: boolean | null;
  is_retired_vrs_superannuation_55_plus?: boolean | string | null;
  is_retired_defense_50_plus?: boolean | string | null;
  girl_child_age_years?: number | null;
  child_age_years?: number | null;
  has_children?: boolean | null;
  has_girl_child?: boolean | null;
  annual_income_inr?: number | null;
  occupation_category?: string | null;
}

export interface CitizenGoalInput {
  primary_goal?: string | null;
  target_horizon?: string | null;
  target_horizon_years?: number | null;
  preferred_duration_years?: number | null;
  approximate_investment_amount?: number | null;
  lump_sum_investment_inr?: number | null;
  monthly_investment_inr?: number | null;
  required_liquidity?: string | null;
  regular_income_desired?: boolean | null;
}

export interface CitizenPreferencesInput {
  return_priority?: number | null;
  liquidity_priority?: number | null;
  tax_benefit_priority?: number | null;
  payout_priority?: number | null;
  duration_priority?: number | null;
  safety_priority?: number | null;
  flexibility_priority?: number | null;
  goal_alignment_priority?: number | null;
  priority_order?: string[] | null;
  selected_needs?: string[] | null;
}

export interface RecommendationRequest {
  profile: CitizenProfileInput;
  goal?: CitizenGoalInput | null;
  preferences?: CitizenPreferencesInput | null;
  as_of_date?: string | null;
  financial_profile?: any;
  session_id?: string | null;
}

export interface ApiErrorResponse {
  error_code: string;
  message: string;
  details?: string[];
  timestamp?: string;
}

class ApiService {
  private baseUrl: string;

  constructor(baseUrl: string = DEFAULT_API_BASE_URL) {
    this.baseUrl = baseUrl.replace(/\/$/, '');
  }

  setBaseUrl(url: string) {
    this.baseUrl = url.replace(/\/$/, '');
    if (typeof window !== 'undefined') {
      localStorage.setItem('dak_nivesh_api_url', this.baseUrl);
    }
  }

  resetBaseUrl() {
    if (typeof window !== 'undefined') {
      localStorage.removeItem('dak_nivesh_api_url');
    }
    this.baseUrl = resolveApiBaseUrl();
  }

  getBaseUrl(): string {
    return this.baseUrl;
  }

  private async request<T>(endpoint: string, options?: RequestInit): Promise<T> {
    const url = `${this.baseUrl}${endpoint}`;
    let response: Response;
    try {
      response = await fetch(url, {
        ...options,
        headers: {
          'Content-Type': 'application/json',
          ...(options?.headers || {}),
        },
      });
    } catch {
      throw new Error(
        `Unable to connect to Dak Nivesh API at ${this.baseUrl}. Please verify your network connection and server status.`
      );
    }
    if (!response.ok) {
      let errorBody: ApiErrorResponse | null = null;
      try {
        errorBody = await response.json();
      } catch {
        // Fallback for non-JSON errors
      }

      if (errorBody && errorBody.message) {
        throw new Error(errorBody.message + (errorBody.details?.length ? `: ${errorBody.details.join(', ')}` : ''));
      }
      throw new Error(`API request failed with HTTP ${response.status}: ${response.statusText}`);
    }

    return response.json();
  }

  async checkHealth(): Promise<HealthResponse> {
    return this.request<HealthResponse>('/api/health');
  }

  async getPolicyMetadata(asOfDate?: string): Promise<PolicyMetadataResponse> {
    const query = asOfDate ? `?as_of_date=${encodeURIComponent(asOfDate)}` : '';
    return this.request<PolicyMetadataResponse>(`/api/policy${query}`);
  }

  async listSchemes(asOfDate?: string): Promise<SchemeSummary[]> {
    const query = asOfDate ? `?as_of_date=${encodeURIComponent(asOfDate)}` : '';
    return this.request<SchemeSummary[]>(`/api/schemes${query}`);
  }

  async getSchemeDetails(schemeId: string, asOfDate?: string): Promise<SchemeSummary> {
    const query = asOfDate ? `?as_of_date=${encodeURIComponent(asOfDate)}` : '';
    return this.request<SchemeSummary>(`/api/schemes/${encodeURIComponent(schemeId)}${query}`);
  }

  async getRecommendation(payload: RecommendationRequest): Promise<CustomerRecommendationView> {
    return this.request<CustomerRecommendationView>('/api/recommend', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  async evaluateEligibility(payload: EligibilityEvaluationRequest): Promise<CandidatePoolResult> {
    return this.request<CandidatePoolResult>('/api/eligibility', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }
}

export const api = new ApiService();
