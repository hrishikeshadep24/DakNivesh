/**
 * Maps canonical scheme IDs to official human-readable Post Office scheme display names
 * with their standard Indian Post Office acronyms.
 */
export const SCHEME_DISPLAY_NAMES: Record<string, string> = {
  PO_SSA: 'Sukanya Samriddhi Account (SSA)',
  PO_NSC: 'National Savings Certificate (NSC)',
  PO_SB: 'Post Office Savings Account (PO-SB)',
  PO_SCSS: 'Senior Citizen Savings Scheme (SCSS)',
  PO_PPF: 'Public Provident Fund (PPF)',
  PO_MIS: 'Post Office Monthly Income Scheme (MIS)',
  PO_KVP: 'Kisan Vikas Patra (KVP)',
  PO_RD: 'Post Office 5-Year Recurring Deposit (RD)',
  PO_TD_1YR: 'Post Office 1-Year Time Deposit (TD)',
  PO_TD_2YR: 'Post Office 2-Year Time Deposit (TD)',
  PO_TD_3YR: 'Post Office 3-Year Time Deposit (TD)',
  PO_TD_5YR: 'Post Office 5-Year Time Deposit (TD)',
  PLI_SURAKSHA: 'Whole Life Assurance (Suraksha)',
  PLI_SANTOSH: 'Endowment Assurance (Santosh)',
  PLI_SUVIDHA: 'Convertible Whole Life Assurance (Suvidha)',
  PLI_SUMANGAL: 'Anticipated Endowment Assurance (Sumangal)',
  PLI_YUGAL_SURAKSHA: 'Joint Life Assurance (Yugal Suraksha)',
  PLI_BAL_JEEVAN_BIMA: 'Children Policy (Bal Jeevan Bima)',
  RPLI_GRAM_SURAKSHA: 'Rural Whole Life Assurance (Gram Suraksha)',
  RPLI_GRAM_SANTOSH: 'Rural Endowment Assurance (Gram Santosh)',
  RPLI_GRAM_SUVIDHA: 'Rural Convertible Whole Life (Gram Suvidha)',
  RPLI_GRAM_SUMANGAL: 'Rural Anticipated Endowment (Gram Sumangal)',
  RPLI_BAL_JEEVAN_BIMA: 'Rural Children Policy (Bal Jeevan Bima)',
  RPLI_GRAM_PRIYA: '10-Year Rural PLI (Gram Priya)',
  SOC_SEC_APY: 'Atal Pension Yojana (APY)',
  SOC_SEC_PMJJBY: 'PM Jeevan Jyoti Bima Yojana (PMJJBY)',
  SOC_SEC_PMSBY: 'PM Suraksha Bima Yojana (PMSBY)',
};

/**
 * Returns the human-readable display name with acronym for any scheme.
 */
export function getSchemeDisplayName(schemeId: string, fallbackName?: string): string {
  if (SCHEME_DISPLAY_NAMES[schemeId]) {
    return SCHEME_DISPLAY_NAMES[schemeId];
  }
  if (fallbackName) {
    if (fallbackName.toLowerCase().includes('sukanya') && !fallbackName.includes('(SSA)')) {
      return `${fallbackName} (SSA)`;
    }
    if (fallbackName.toLowerCase().includes('national savings certificate') && !fallbackName.includes('(NSC)')) {
      return `${fallbackName} (NSC)`;
    }
    if (fallbackName.toLowerCase().includes('savings account') && !fallbackName.includes('(PO-SB)')) {
      return `${fallbackName} (PO-SB)`;
    }
    return fallbackName;
  }
  return schemeId;
}

/**
 * Maps raw backend role identifiers to citizen-friendly functional labels.
 */
export function getHumanRoleLabel(role: string): string {
  switch (role) {
    case 'PRIMARY_GROWTH':
      return 'Primary Growth';
    case 'CAPITAL_ABSORPTION':
      return 'Capital Absorption';
    case 'LIQUIDITY_BUFFER':
      return 'Liquidity Buffer';
    case 'REGULAR_PAYOUT':
      return 'Regular Income';
    case 'TAX_EFFICIENCY':
      return 'Tax Efficiency';
    default:
      return role ? role.replace(/_/g, ' ') : 'Core Investment';
  }
}
