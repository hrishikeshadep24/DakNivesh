/**
 * Types for the DakNivesh 3-Screen Input Flow.
 */

export type EmploymentSector =
  | 'GOVERNMENT'
  | 'PRIVATE'
  | 'SELF_EMPLOYED'
  | 'PROFESSIONAL'
  | 'STUDENT'
  | 'RETIRED'
  | 'OTHER';

export interface EmploymentSectorOption {
  id: EmploymentSector;
  title: string;
  description: string;
  icon: string;
  badge?: string;
}

export const EMPLOYMENT_SECTORS: EmploymentSectorOption[] = [
  {
    id: 'GOVERNMENT',
    title: 'Government',
    description: 'Central, state, defense, PSU, or municipal employee',
    icon: '🏛️',
    badge: 'PLI Eligible',
  },
  {
    id: 'PRIVATE',
    title: 'Private',
    description: 'Private company employee or corporate professional',
    icon: '🏢',
  },
  {
    id: 'SELF_EMPLOYED',
    title: 'Self-employed / Business',
    description: 'Business owner, trader, merchant, or entrepreneur',
    icon: '🏪',
  },
  {
    id: 'PROFESSIONAL',
    title: 'Professional',
    description: 'Doctor, CA, lawyer, engineer, or certified specialist',
    icon: '🩺',
    badge: 'PLI Eligible',
  },
  {
    id: 'STUDENT',
    title: 'Student',
    description: 'Pursuing higher studies, vocational training, or school',
    icon: '🎓',
  },
  {
    id: 'RETIRED',
    title: 'Retired',
    description: 'Pensioner, superannuated employee, or senior citizen',
    icon: '🧓',
    badge: 'SCSS Priority',
  },
  {
    id: 'OTHER',
    title: 'Other',
    description: 'Homemaker, consultant, agriculturalist, or freelancer',
    icon: '💼',
  },
];

export type InvestingFor = 'MYSELF' | 'CHILD' | 'FAMILY' | 'GENERAL';

export interface InvestingForOption {
  id: InvestingFor;
  title: string;
  description: string;
  icon: string;
}

export const INVESTING_FOR_OPTIONS: InvestingForOption[] = [
  {
    id: 'MYSELF',
    title: 'Myself',
    description: 'Personal savings, wealth growth, or future security',
    icon: '👤',
  },
  {
    id: 'CHILD',
    title: 'My child',
    description: 'Education, higher studies, or wedding corpus',
    icon: '👧',
  },
  {
    id: 'FAMILY',
    title: 'My family',
    description: 'Family financial cushion or shared milestone',
    icon: '👨‍👩‍👧',
  },
  {
    id: 'GENERAL',
    title: 'General savings',
    description: 'Disciplined reserve with sovereign protection',
    icon: '🏦',
  },
];

export type NeedMoneyWhen = 'SOON' | 'SOME_SOON' | 'NOT_SOON' | 'NOT_SURE';

export interface NeedMoneyWhenOption {
  id: NeedMoneyWhen;
  title: string;
  description: string;
}

export const NEED_MONEY_WHEN_OPTIONS: NeedMoneyWhenOption[] = [
  {
    id: 'SOON',
    title: 'I may need most of it soon',
    description: 'High liquidity required; prefer easy access or flexible withdrawal.',
  },
  {
    id: 'SOME_SOON',
    title: 'I may need some of it, but I can keep the rest invested longer',
    description: 'Moderate liquidity; partial withdrawal or loan facility is helpful.',
  },
  {
    id: 'NOT_SOON',
    title: "I don't expect to need this money soon",
    description: 'Can stay invested until maturity for maximum compounding.',
  },
  {
    id: 'NOT_SURE',
    title: "I'm not sure",
    description: 'Dak Nivesh will balance liquidity with safety and returns.',
  },
];

export type ComfortableHorizon =
  | '1_TO_3_YEARS'
  | '3_TO_5_YEARS'
  | '5_TO_10_YEARS'
  | '10_PLUS_YEARS'
  | 'NOT_SURE';

export interface ComfortableHorizonOption {
  id: ComfortableHorizon;
  title: string;
  description: string;
}

export const COMFORTABLE_HORIZON_OPTIONS: ComfortableHorizonOption[] = [
  {
    id: '1_TO_3_YEARS',
    title: '1–3 years',
    description: 'Short-term savings with minimal lock-in.',
  },
  {
    id: '3_TO_5_YEARS',
    title: '3–5 years',
    description: 'Medium-term goal like NSC, 5-year TD, or KVP.',
  },
  {
    id: '5_TO_10_YEARS',
    title: '5–10 years',
    description: 'Extended growth and compounding.',
  },
  {
    id: '10_PLUS_YEARS',
    title: '10+ years',
    description: 'Long-term corpus for retirement or child future.',
  },
  {
    id: 'NOT_SURE',
    title: "I'm not sure",
    description: 'Dak Nivesh will evaluate options across all standard tenures.',
  },
];

export type PriorityTagId =
  | 'HIGHER_RETURNS'
  | 'SAFETY'
  | 'LONG_TERM_GROWTH'
  | 'EASY_ACCESS'
  | 'TAX_BENEFITS'
  | 'REGULAR_INCOME'
  | 'CHILD_FUTURE'
  | 'PREDICTABLE_RETURNS';

export interface PriorityTagOption {
  id: PriorityTagId;
  label: string;
  icon: string;
  description: string;
}

export const PRIORITY_TAGS: PriorityTagOption[] = [
  {
    id: 'HIGHER_RETURNS',
    label: 'Higher returns',
    icon: '📈',
    description: 'Maximize interest rate and compounding yield',
  },
  {
    id: 'SAFETY',
    label: 'Safety of money',
    icon: '🛡️',
    description: 'Sovereign guarantee by the Government of India',
  },
  {
    id: 'LONG_TERM_GROWTH',
    label: 'Long-term growth',
    icon: '🌱',
    description: 'Multi-year exponential compounding corpus',
  },
  {
    id: 'EASY_ACCESS',
    label: 'Easy access to money',
    icon: '🔓',
    description: 'Quick withdrawal or loan facility without heavy penalty',
  },
  {
    id: 'TAX_BENEFITS',
    label: 'Tax benefits',
    icon: '🧾',
    description: 'Deduction under Section 80C and tax-free interest',
  },
  {
    id: 'REGULAR_INCOME',
    label: 'Regular income',
    icon: '💵',
    description: 'Predictable monthly or quarterly interest payouts',
  },
  {
    id: 'CHILD_FUTURE',
    label: "Child's future",
    icon: '👧',
    description: 'Dedicated welfare and education schemes',
  },
  {
    id: 'PREDICTABLE_RETURNS',
    label: 'Predictable returns',
    icon: '⚖️',
    description: 'Stable sovereign returns without market volatility',
  },
];

export type GenderOption = 'MALE' | 'FEMALE' | 'TRANSGENDER' | 'PREFER_NOT_TO_SAY';

export const GENDER_OPTIONS: { id: GenderOption; label: string }[] = [
  { id: 'MALE', label: 'Male' },
  { id: 'FEMALE', label: 'Female' },
  { id: 'PREFER_NOT_TO_SAY', label: 'Prefer not to say' },
];

export interface QuestionnaireState {
  // Screen 1: About You
  age: number | null;
  gender?: GenderOption | null;
  employmentSector: EmploymentSector | null;
  investingFor: InvestingFor | null;
  hasGirlChild: boolean | null;
  girlChildAge: number | null;
  isRetiredVrsSuperannuation: boolean | string | null;
  isRetiredDefense: boolean | string | null;

  // Screen 2: Your Investment
  amountRaw: string;
  amountNumber: number | null;
  needMoneyWhen: NeedMoneyWhen | null;
  comfortableHorizon: ComfortableHorizon | null;

  // Screen 3: Your Priorities
  selectedPriorities: PriorityTagId[];
  orderedPriorities: PriorityTagId[];
}

export const INITIAL_QUESTIONNAIRE_STATE: QuestionnaireState = {
  age: null,
  gender: null,
  employmentSector: null,
  investingFor: 'MYSELF',
  hasGirlChild: null,
  girlChildAge: null,
  isRetiredVrsSuperannuation: null,
  isRetiredDefense: null,

  amountRaw: '1,00,000',
  amountNumber: 100000,
  needMoneyWhen: 'SOME_SOON',
  comfortableHorizon: '3_TO_5_YEARS',

  selectedPriorities: ['SAFETY', 'HIGHER_RETURNS', 'TAX_BENEFITS'],
  orderedPriorities: ['SAFETY', 'HIGHER_RETURNS', 'TAX_BENEFITS'],
};
