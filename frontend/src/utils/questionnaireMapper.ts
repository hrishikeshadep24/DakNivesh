import type { QuestionnaireState } from '../types/questionnaire';
import type {
  CitizenProfileInput,
  CitizenGoalInput,
  CitizenPreferencesInput,
} from '../services/api';

export interface QuestionnaireSubmitPayload {
  profile: CitizenProfileInput;
  goal: CitizenGoalInput;
  preferences: CitizenPreferencesInput;
  financial_profile?: any;
  investingFor?: string | null;
}

/**
 * Maps the 3-Screen frontend state into existing backend contracts:
 * CitizenProfileInput, CitizenGoalInput, CitizenPreferencesInput, and CitizenFinancialProfile.
 */
export function mapQuestionnaireToBackend(state: QuestionnaireState): QuestionnaireSubmitPayload {
  // 1. Profile Mapping
  const profile: CitizenProfileInput = {
    age_years: state.age,
    gender: state.gender ?? undefined,
    is_resident_indian: true,
    is_rural_resident: false,
    occupation_category: state.employmentSector ?? 'OTHER',
    has_children: state.investingFor === 'CHILD' || state.hasGirlChild === true,
    has_girl_child: state.hasGirlChild ?? undefined,
    girl_child_age_years: state.hasGirlChild === true ? (state.girlChildAge ?? undefined) : undefined,
    is_retired_vrs_superannuation_55_plus: state.isRetiredVrsSuperannuation ?? undefined,
    is_retired_defense_50_plus: state.isRetiredDefense ?? undefined,
  };

  // 2. Goal Mapping
  // Ordered priorities reflect user's primary intent.
  let primaryGoal = 'WEALTH_GROWTH';
  if (state.orderedPriorities.length > 0) {
    const top = state.orderedPriorities[0];
    if (top === 'CHILD_FUTURE') primaryGoal = 'CHILD_EDUCATION';
    else if (top === 'TAX_BENEFITS') primaryGoal = 'TAX_SAVING';
    else if (top === 'REGULAR_INCOME') primaryGoal = 'REGULAR_INCOME';
    else if (top === 'SAFETY') primaryGoal = 'SAFE_CAPITAL_PRESERVATION';
    else if (top === 'EASY_ACCESS') primaryGoal = 'EMERGENCY_SAVINGS';
    else primaryGoal = 'WEALTH_GROWTH';
  } else if (state.investingFor === 'CHILD') {
    primaryGoal = 'CHILD_EDUCATION';
  }

  // Liquidity mapping
  let requiredLiquidity: 'HIGH' | 'MEDIUM' | 'LOW' | null = null;
  if (state.needMoneyWhen === 'SOON') requiredLiquidity = 'HIGH';
  else if (state.needMoneyWhen === 'SOME_SOON') requiredLiquidity = 'MEDIUM';
  else if (state.needMoneyWhen === 'NOT_SOON') requiredLiquidity = 'LOW';
  else requiredLiquidity = null;

  // Horizon mapping
  let targetHorizon: 'SHORT_TERM' | 'MEDIUM_TERM' | 'LONG_TERM' | null = null;
  let targetHorizonYears: number | null = null;
  let preferredDurationYears: number | null = null;

  if (state.comfortableHorizon === '1_TO_3_YEARS') {
    targetHorizon = 'SHORT_TERM';
    targetHorizonYears = 3;
    preferredDurationYears = 3;
  } else if (state.comfortableHorizon === '3_TO_5_YEARS') {
    targetHorizon = 'MEDIUM_TERM';
    targetHorizonYears = 5;
    preferredDurationYears = 5;
  } else if (state.comfortableHorizon === '5_TO_10_YEARS') {
    targetHorizon = 'LONG_TERM';
    targetHorizonYears = 10;
    preferredDurationYears = 10;
  } else if (state.comfortableHorizon === '10_PLUS_YEARS') {
    targetHorizon = 'LONG_TERM';
    targetHorizonYears = 15;
    preferredDurationYears = 15;
  }

  const regularIncomeDesired = state.orderedPriorities.includes('REGULAR_INCOME');

  const goal: CitizenGoalInput = {
    primary_goal: primaryGoal,
    target_horizon: targetHorizon,
    target_horizon_years: targetHorizonYears,
    preferred_duration_years: preferredDurationYears,
    approximate_investment_amount: state.amountNumber ?? 100000,
    required_liquidity: requiredLiquidity,
    regular_income_desired: regularIncomeDesired,
  };

  // 3. Priorities & TOPSIS Weights Mapping
  // Ordered rank determines relative weights: 1st=100, 2nd=85, 3rd=70, 4th=55, etc.
  const WEIGHT_TIERS = [100, 85, 70, 55, 45, 35, 25, 15];
  const preferences: CitizenPreferencesInput = {
    return_priority: 30,
    safety_priority: 30,
    liquidity_priority: 30,
    tax_benefit_priority: 30,
    payout_priority: 30,
    duration_priority: 30,
    flexibility_priority: 30,
    goal_alignment_priority: 30,
  };

  state.orderedPriorities.forEach((id, idx) => {
    const weight = WEIGHT_TIERS[idx] ?? 20;
    switch (id) {
      case 'HIGHER_RETURNS':
        preferences.return_priority = weight;
        break;
      case 'SAFETY':
        preferences.safety_priority = weight;
        break;
      case 'LONG_TERM_GROWTH':
        preferences.duration_priority = weight;
        break;
      case 'EASY_ACCESS':
        preferences.liquidity_priority = weight;
        break;
      case 'TAX_BENEFITS':
        preferences.tax_benefit_priority = weight;
        break;
      case 'REGULAR_INCOME':
        preferences.payout_priority = weight;
        break;
      case 'CHILD_FUTURE':
        preferences.goal_alignment_priority = weight;
        break;
      case 'PREDICTABLE_RETURNS':
        preferences.flexibility_priority = weight;
        break;
    }
  });

  // Map canonical keys for priority_order and selected_needs to ensure backend exact ranking
  const CANONICAL_PRIORITY_MAP: Record<string, string> = {
    HIGHER_RETURNS: 'higher_returns',
    SAFETY: 'safety',
    LONG_TERM_GROWTH: 'long_term_growth',
    EASY_ACCESS: 'easy_access',
    TAX_BENEFITS: 'tax_benefits',
    REGULAR_INCOME: 'regular_income',
    CHILD_FUTURE: 'child_future',
    PREDICTABLE_RETURNS: 'predictable_returns',
  };

  preferences.priority_order = state.orderedPriorities.map((p) => CANONICAL_PRIORITY_MAP[p] || p.toLowerCase());
  preferences.selected_needs = state.selectedPriorities.map((p) => CANONICAL_PRIORITY_MAP[p] || p.toLowerCase());

  const financial_profile = state.amountNumber
    ? {
        available_lump_sum_inr: state.amountNumber,
      }
    : undefined;

  return {
    profile,
    goal,
    preferences,
    financial_profile,
    investingFor: state.investingFor,
  };
}
