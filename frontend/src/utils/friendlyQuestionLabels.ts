/**
 * Friendly Question Labels for Citizen Display.
 * Guarantees that internal Python, database, or API variable names
 * are NEVER displayed to an ordinary Indian citizen.
 */

const RAW_KEY_TO_FRIENDLY_LABEL: Record<string, string> = {
  is_retired_vrs_superannuation_55_plus:
    'Did you retire through superannuation or VRS at age 55 or above?',
  is_retired_defense_50_plus:
    'Did you retire from Defense service at age 50 or above?',
  girl_child_age_years:
    "What is your daughter's age in completed years (0 to 10)?",
  girl_children_ages:
    'What are the ages of your daughter(s) in completed years?',
  preferred_duration_years:
    'What investment duration are you comfortable with (in years)?',
  target_horizon:
    'What investment duration are you comfortable with (Short-Term, Medium-Term, or Long-Term)?',
  target_horizon_years:
    'What is your target investment horizon in completed years?',
  approximate_investment_amount:
    'Approximately how much money do you intend to invest (in ₹)?',
  available_lump_sum_inr:
    'Approximately how much total money do you have available to invest (in ₹)?',
  liquidity_requirement:
    'How important is early access to your money before maturity?',
  regular_income_desired:
    'Do you require regular monthly or quarterly income payouts?',
  has_children:
    'Do you have any dependent children?',
  child_age_years:
    'What is the age of your dependent child in completed years?',
  occupation_category:
    'What is your occupation (Government, Defense, Professional, Private, etc.)?',
  annual_income_inr:
    'What is your approximate annual income in ₹?',
  is_income_tax_payer:
    'Are you an income tax payer?',
  is_resident_indian:
    'Are you a resident citizen of India?',
  is_rural_resident:
    'Do you reside in a rural area served by a Branch Post Office?',
  pincode:
    'What is your 6-digit residential PIN code?',
  age_years:
    'What is your age in completed years?',
};

/**
 * Returns a polished, plain-English question for any raw attribute or question string.
 */
export function getFriendlyQuestionPrompt(raw: string): string {
  if (!raw) return '';
  const clean = raw.trim();

  // If already mapped directly
  if (RAW_KEY_TO_FRIENDLY_LABEL[clean]) {
    return RAW_KEY_TO_FRIENDLY_LABEL[clean];
  }

  // Check lowercase match
  const lower = clean.toLowerCase();
  if (RAW_KEY_TO_FRIENDLY_LABEL[lower]) {
    return RAW_KEY_TO_FRIENDLY_LABEL[lower];
  }

  // If it already looks like a complete sentence/question, return it
  if (clean.includes(' ') && (clean.endsWith('?') || clean.length > 25)) {
    return clean;
  }

  // Fallback cleanup of snake_case or camelCase into a readable title
  const formatted = clean
    .replace(/([A-Z])/g, ' $1')
    .replace(/_/g, ' ')
    .trim();
  return `${formatted.charAt(0).toUpperCase() + formatted.slice(1)} is required.`;
}
