/**
 * Citizen-friendly types and options for Dak Nivesh.
 * Designed for ordinary Indian citizens with zero technical or financial jargon.
 */

export interface GoalOption {
  id: string;
  title: string;
  subtitle: string;
  icon: string;
  badge?: string;
  defaultHorizon: 'SHORT_TERM' | 'MEDIUM_TERM' | 'LONG_TERM';
}

export const CITIZEN_GOAL_OPTIONS: GoalOption[] = [
  {
    id: 'REGULAR_INCOME',
    title: 'Regular Monthly / Quarterly Income',
    subtitle: 'Receive regular monthly or quarterly interest payouts directly credited to your savings account.',
    icon: '💰',
    badge: 'Popular for Seniors',
    defaultHorizon: 'MEDIUM_TERM',
  },
  {
    id: 'CHILD_EDUCATION',
    title: 'Daughter / Child Future & Education',
    subtitle: 'Build a dedicated fund for child education with statutory tax-exempt compounding.',
    icon: '🎓',
    badge: 'Statutory Benefit',
    defaultHorizon: 'LONG_TERM',
  },
  {
    id: 'TAX_SAVING',
    title: 'Save Income Tax (Section 80C)',
    subtitle: 'Deduct up to ₹1.5 Lakhs under Old Tax Regime with sovereign safety.',
    icon: '🧾',
    defaultHorizon: 'LONG_TERM',
  },
  {
    id: 'RETIREMENT',
    title: 'Retirement & Long-Term Pension',
    subtitle: 'Accumulate a dependable corpus for peace of mind in your golden years.',
    icon: '🏡',
    defaultHorizon: 'LONG_TERM',
  },
  {
    id: 'WEALTH_GROWTH',
    title: 'Safe Wealth Growth & Compounding',
    subtitle: 'Grow your savings steadily with sovereign-backed interest rates and quarterly compounding.',
    icon: '📈',
    defaultHorizon: 'LONG_TERM',
  },
  {
    id: 'SAFE_CAPITAL_PRESERVATION',
    title: '100% Capital Safety',
    subtitle: 'Protect your hard-earned money backed by the Consolidated Fund of India.',
    icon: '🛡️',
    defaultHorizon: 'LONG_TERM',
  },
  {
    id: 'EMERGENCY_SAVINGS',
    title: 'Emergency Savings & Flexible Parking',
    subtitle: 'Keep your money safe with flexible withdrawal options whenever you need urgent cash.',
    icon: '🚨',
    defaultHorizon: 'SHORT_TERM',
  },
  {
    id: 'LIFE_INSURANCE',
    title: 'Postal Life Insurance Protection',
    subtitle: 'Affordable life cover with high bonus rates under Postal Life Insurance (PLI / RPLI).',
    icon: '🤝',
    defaultHorizon: 'LONG_TERM',
  },
];

export interface HorizonOption {
  id: 'SHORT_TERM' | 'MEDIUM_TERM' | 'LONG_TERM';
  label: string;
  description: string;
}

export const HORIZON_OPTIONS: HorizonOption[] = [
  {
    id: 'SHORT_TERM',
    label: 'Up to 3 Years',
    description: 'Need access to money in the near future with low or zero lock-in.',
  },
  {
    id: 'MEDIUM_TERM',
    label: '3 to 5 Years',
    description: 'Medium-term goals like purchasing an asset, home improvement, or 5-year deposit.',
  },
  {
    id: 'LONG_TERM',
    label: 'More than 5 Years',
    description: 'Long-term compounding for child education, retirement, or long-term certificates.',
  },
];

export interface LiquidityOption {
  id: 'LOW' | 'MEDIUM' | 'HIGH';
  label: string;
  description: string;
}

export const LIQUIDITY_OPTIONS: LiquidityOption[] = [
  {
    id: 'LOW',
    label: 'Can stay invested until maturity (Lock-in is fine)',
    description: 'Maximized return without needing midway withdrawals.',
  },
  {
    id: 'MEDIUM',
    label: 'Moderate (May need loan or partial withdrawal after 1–2 years)',
    description: 'Many postal schemes permit loans or partial withdrawal against deposits.',
  },
  {
    id: 'HIGH',
    label: 'High (Need ability to withdraw anytime on demand)',
    description: 'Requires flexible savings account or short-tenure options.',
  },
];

export interface PriorityCardOption {
  id: 'safety' | 'returns' | 'tax' | 'income' | 'liquidity';
  title: string;
  subtitle: string;
  icon: string;
}

export const PRIORITY_CARD_OPTIONS: PriorityCardOption[] = [
  {
    id: 'safety',
    title: 'Keep my money safe',
    subtitle: 'Highest government guarantee and capital security',
    icon: '🛡️',
  },
  {
    id: 'returns',
    title: 'Get higher returns',
    subtitle: 'Focus on higher interest rate and long-term compounding',
    icon: '📈',
  },
  {
    id: 'tax',
    title: 'Save income tax',
    subtitle: 'Benefit from Section 80C deductions',
    icon: '💰',
  },
  {
    id: 'income',
    title: 'Get regular income',
    subtitle: 'Receive monthly or quarterly interest payouts',
    icon: '💵',
  },
  {
    id: 'liquidity',
    title: 'Keep money accessible',
    subtitle: 'Easy withdrawal or loan facility when needed',
    icon: '🔓',
  },
];

export type SchemeCategory =
  | 'ALL'
  | 'TAX_SAVING'
  | 'SENIOR_CITIZEN'
  | 'GIRL_CHILD_WOMEN'
  | 'REGULAR_INCOME'
  | 'INSURANCE'
  | 'GENERAL_SAVINGS';

export interface SchemeCategoryFilter {
  id: SchemeCategory;
  label: string;
  icon: string;
}

export const SCHEME_CATEGORIES: SchemeCategoryFilter[] = [
  { id: 'ALL', label: 'All Schemes (27)', icon: '📋' },
  { id: 'TAX_SAVING', label: 'Tax Saving (80C)', icon: '🧾' },
  { id: 'SENIOR_CITIZEN', label: 'Senior Citizens', icon: '👴' },
  { id: 'GIRL_CHILD_WOMEN', label: 'Girl Child & Women', icon: '👧' },
  { id: 'REGULAR_INCOME', label: 'Monthly / Regular Income', icon: '💵' },
  { id: 'INSURANCE', label: 'Postal Life Insurance', icon: '🛡️' },
  { id: 'GENERAL_SAVINGS', label: 'Savings & Term Deposits', icon: '🏦' },
];

export interface PostOfficeChecklistItem {
  id: string;
  title: string;
  description: string;
  requiredFor: string;
  mandatory: boolean;
}

export const DEFAULT_POST_OFFICE_CHECKLIST: PostOfficeChecklistItem[] = [
  {
    id: 'aadhaar',
    title: 'Aadhaar Card (Original & Self-Attested Photocopy)',
    description: 'Mandatory Proof of Identity (PoI) and Proof of Address (PoA) under Post Office Savings Bank rules.',
    requiredFor: 'All Schemes',
    mandatory: true,
  },
  {
    id: 'pan',
    title: 'PAN Card or Form 60',
    description: 'Required for deposits exceeding statutory thresholds and for opening accounts with tax reporting.',
    requiredFor: 'All Schemes',
    mandatory: true,
  },
  {
    id: 'photos',
    title: 'Passport-Sized Color Photographs (2 Copies)',
    description: 'Required for physical account opening ledger and KYC verification form.',
    requiredFor: 'All Schemes',
    mandatory: true,
  },
  {
    id: 'deposit',
    title: 'Initial Deposit Amount (Cheque, DD, or Cash)',
    description: 'Payable to the Postmaster of your local Branch or Head Post Office for opening deposit.',
    requiredFor: 'All Schemes',
    mandatory: true,
  },
  {
    id: 'age_proof',
    title: 'Birth Certificate (For Girl Child / Minor)',
    description: 'Statutory requirement issued by Registrar of Births for Sukanya Samriddhi Account (SSA).',
    requiredFor: 'Sukanya Samriddhi (SSA) & Minor Accounts',
    mandatory: false,
  },
  {
    id: 'retirement_proof',
    title: 'Retirement Proof / PPO Order (For SCSS age 55–60)',
    description: 'Superannuation or VRS employer letter and retirement dues receipt if aged between 55 and 60.',
    requiredFor: 'Senior Citizen Savings Scheme (Retirees 55-60)',
    mandatory: false,
  },
];

