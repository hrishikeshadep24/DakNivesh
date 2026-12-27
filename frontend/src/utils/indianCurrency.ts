/**
 * Indian Currency Utilities
 * Formats numbers into the Indian numbering format (e.g. 10,00,000)
 * and translates numbers into Indian words (e.g. "Ten Lakh Rupees").
 */

const ONES = [
  '', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine',
  'Ten', 'Eleven', 'Twelve', 'Thirteen', 'Fourteen', 'Fifteen', 'Sixteen',
  'Seventeen', 'Eighteen', 'Nineteen',
];

const TENS = [
  '', '', 'Twenty', 'Thirty', 'Forty', 'Fifty', 'Sixty', 'Seventy', 'Eighty', 'Ninety',
];

function convertBelowThousand(n: number): string {
  let str = '';
  if (n >= 100) {
    str += ONES[Math.floor(n / 100)] + ' Hundred ';
    n %= 100;
  }
  if (n >= 20) {
    str += TENS[Math.floor(n / 10)];
    if (n % 10 > 0) {
      str += '-' + ONES[n % 10];
    }
    str += ' ';
  } else if (n > 0) {
    str += ONES[n] + ' ';
  }
  return str.trim();
}

/**
 * Converts a positive number up to 99,99,99,999 (99 Crore) into Indian words.
 * Example: 1000000 -> "Ten Lakh Rupees"
 */
export function numberToIndianWords(num: number | null | undefined): string {
  if (num === null || num === undefined || isNaN(num) || num <= 0) {
    return '';
  }

  const rounded = Math.floor(num);
  if (rounded === 0) return 'Zero Rupees';
  if (rounded > 999999999) {
    return 'Amount exceeds ₹99 Crore';
  }

  const crore = Math.floor(rounded / 10000000);
  const remAfterCrore = rounded % 10000000;

  const lakh = Math.floor(remAfterCrore / 100000);
  const remAfterLakh = remAfterCrore % 100000;

  const thousand = Math.floor(remAfterLakh / 1000);
  const remAfterThousand = remAfterLakh % 1000;

  let words = '';

  if (crore > 0) {
    words += convertBelowThousand(crore) + ' Crore ';
  }
  if (lakh > 0) {
    words += convertBelowThousand(lakh) + ' Lakh ';
  }
  if (thousand > 0) {
    words += convertBelowThousand(thousand) + ' Thousand ';
  }
  if (remAfterThousand > 0) {
    words += convertBelowThousand(remAfterThousand) + ' ';
  }

  return words.trim() + ' Rupees';
}

/**
 * Formats a raw numeric string or number with Indian comma grouping.
 * e.g., 1000000 -> "10,00,000"
 * e.g., 685000.0 -> "6,85,000"
 */
export function formatIndianCurrency(value: number | string | null | undefined): string {
  if (value === null || value === undefined || value === '') return '';
  const num = typeof value === 'number' ? value : parseFloat(String(value).replace(/,/g, '').trim());
  if (isNaN(num)) return '';

  return new Intl.NumberFormat('en-IN', { maximumFractionDigits: 0 }).format(Math.round(num));
}

/**
 * Parses an Indian formatted string or any numeric string into a raw number.
 * e.g., "10,00,000" -> 1000000
 */
export function parseIndianCurrency(value: string | null | undefined): number | null {
  if (!value) return null;
  const cleaned = String(value).replace(/,/g, '').trim();
  if (!cleaned) return null;
  const parsed = parseFloat(cleaned);
  return isNaN(parsed) ? null : parsed;
}
