export interface GoalCardItem {
  id: string;
  title: string;
  desc: string;
  iconName: string;
  emoji: string;
}

export interface EmploymentCardItem {
  id: string;
  title: string;
  desc: string;
  emoji: string;
  badge?: string;
}

export const GOAL_CARDS: GoalCardItem[] = [
  {
    id: 'WEALTH_GROWTH',
    title: 'Growing my savings',
    desc: 'Compounded long-term capital appreciation & wealth accumulation.',
    iconName: 'TrendingUp',
    emoji: '📈',
  },
  {
    id: 'RETIREMENT',
    title: 'Retirement planning',
    desc: 'Guaranteed pension corpus and steady post-retirement security.',
    iconName: 'Palmtree',
    emoji: '🏖️',
  },
  {
    id: 'CHILD_EDUCATION',
    title: "Child's education & future",
    desc: 'Dedicated fund for higher education or daughter marriage.',
    iconName: 'GraduationCap',
    emoji: '🎓',
  },
  {
    id: 'REGULAR_INCOME',
    title: 'Regular monthly income',
    desc: 'Guaranteed periodic interest payouts directly to your account.',
    iconName: 'Coins',
    emoji: '💰',
  },
  {
    id: 'TAX_SAVING',
    title: 'Tax saving (Section 80C)',
    desc: 'Save up to ₹1.5 Lakh in eligible deductions under the Old Tax Regime.',
    iconName: 'ShieldCheck',
    emoji: '🛡️',
  },
  {
    id: 'EMERGENCY_SAVINGS',
    title: 'Emergency savings',
    desc: 'High liquidity and accessible cash reserves with safe interest.',
    iconName: 'AlertCircle',
    emoji: '🚨',
  },
  {
    id: 'SAFE_CAPITAL_PRESERVATION',
    title: 'Safe capital preservation',
    desc: 'Zero risk tolerance with full government-backed principal security.',
    iconName: 'Lock',
    emoji: '🔒',
  },
];

export const EMPLOYMENT_CARDS: EmploymentCardItem[] = [
  {
    id: 'GOVERNMENT',
    title: 'Government / Public Sector',
    desc: 'Central, State, Municipal, or Public Sector Undertaking (PSU).',
    emoji: '🏛️',
    badge: 'PLI Eligible',
  },
  {
    id: 'DEFENSE',
    title: 'Defence / Para-military',
    desc: 'Armed forces, coast guard, CRPF, BSF, or security personnel.',
    emoji: '🎖️',
    badge: 'PLI Eligible',
  },
  {
    id: 'PROFESSIONAL',
    title: 'Accredited Professional',
    desc: 'Doctor, CA, Engineer, Teacher, Lawyer, or Bank Employee.',
    emoji: '💼',
    badge: 'PLI Eligible',
  },
  {
    id: 'PRIVATE',
    title: 'Private Sector / Corporate',
    desc: 'Private company employee or startup staff.',
    emoji: '🏢',
  },
  {
    id: 'SELF_EMPLOYED',
    title: 'Self-Employed / Business',
    desc: 'Traders, entrepreneurs, shopkeepers, or independent consultants.',
    emoji: '🏪',
  },
  {
    id: 'NOT_SURE',
    title: 'General Citizen / Other',
    desc: 'Homemaker, student, retired, or other occupation.',
    emoji: '👥',
  },
];
