import React from 'react';
import type { QuestionnaireState } from '../../types/questionnaire';
import {
  NEED_MONEY_WHEN_OPTIONS,
  COMFORTABLE_HORIZON_OPTIONS,
} from '../../types/questionnaire';
import {
  formatIndianCurrency,
  parseIndianCurrency,
  numberToIndianWords,
} from '../../utils/indianCurrency';
import { QuestionCard } from './QuestionCard';
import { ArrowRight, ArrowLeft } from 'lucide-react';

interface Screen2Props {
  state: QuestionnaireState;
  onChange: (patch: Partial<QuestionnaireState>) => void;
  onNext: () => void;
  onPrev: () => void;
  validationError: string | null;
  setValidationError: (msg: string | null) => void;
}

const QUICK_AMOUNTS = [
  { label: '₹25,000', value: 25000 },
  { label: '₹50,000', value: 50000 },
  { label: '₹1.5 Lakh', value: 150000 },
  { label: '₹5 Lakh', value: 500000 },
  { label: '₹10 Lakh', value: 1000000 },
  { label: '₹15 Lakh', value: 1500000 },
];

export const Screen2YourInvestment: React.FC<Screen2Props> = ({
  state,
  onChange,
  onNext,
  onPrev,
  validationError,
  setValidationError,
}) => {
  const handleAmountInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const raw = e.target.value;
    const parsed = parseIndianCurrency(raw);
    const formatted = formatIndianCurrency(raw);

    onChange({
      amountRaw: formatted,
      amountNumber: parsed,
    });

    if (validationError) setValidationError(null);
  };

  const handleQuickAmountClick = (amount: number) => {
    onChange({
      amountNumber: amount,
      amountRaw: formatIndianCurrency(amount),
    });
    if (validationError) setValidationError(null);
  };

  const handleNextClick = () => {
    if (!state.amountNumber || state.amountNumber <= 0) {
      setValidationError('Please enter a valid investment amount (e.g. ₹50,000).');
      const el = document.getElementById('dn-screen2-amount');
      if (el) el.focus();
      return;
    }
    if (state.amountNumber < 500) {
      setValidationError('Minimum postal investment starts from ₹500.');
      return;
    }
    setValidationError(null);
    onNext();
  };

  const words = numberToIndianWords(state.amountNumber);

  return (
    <QuestionCard
      stepBadge="Step 2 of 3 • Your Investment"
      title="Tell us about your investment"
      subtitle="Enter the amount you wish to invest and your comfort level with timing. Dak Nivesh will check scheme deposit limits and liquidity rules."
    >
      {validationError && (
        <div
          className="state-box error"
          style={{
            padding: '0.75rem 1rem',
            marginBottom: '1.5rem',
            borderLeft: '4px solid var(--dn-red)',
            background: '#ffffff',
            textAlign: 'left',
          }}
          role="alert"
          aria-live="polite"
        >
          <div style={{ fontWeight: 700, color: 'var(--dn-red)', fontSize: '0.9rem' }}>
            ⚠️ {validationError}
          </div>
        </div>
      )}

      {/* 1. TOTAL AMOUNT AVAILABLE TO INVEST */}
      <div className="dn-question-section">
        <label htmlFor="dn-screen2-amount" className="dn-section-label">
          1. Total amount available to invest <span className="dn-required-asterisk">*</span>
        </label>
        <p className="dn-section-subtext">
          Type the total capital you wish to allocate across safe postal options.
        </p>

        <div className="dn-currency-input-container" style={{ marginTop: '0.75rem' }}>
          <div className="dn-currency-input-wrapper">
            <span className="dn-currency-prefix" aria-hidden="true">
              ₹
            </span>
            <input
              id="dn-screen2-amount"
              type="text"
              inputMode="numeric"
              className="dn-currency-input"
              value={state.amountRaw}
              onChange={handleAmountInputChange}
              placeholder="1,00,000"
              autoFocus
              aria-describedby="dn-amount-in-words"
            />
          </div>

          {/* Amount In Words Real-Time Badge */}
          {words && (
            <div id="dn-amount-in-words" className="dn-currency-words" role="status" aria-live="polite">
              <span className="dn-words-badge">In Words</span>
              <span className="dn-words-text">{words}</span>
            </div>
          )}

          {/* Quick-fill pills */}
          <div className="dn-quick-amounts" style={{ marginTop: '0.75rem' }}>
            <span style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--dn-slate)' }}>
              Quick select:
            </span>
            {QUICK_AMOUNTS.map((q) => (
              <button
                key={q.value}
                type="button"
                className={`dn-quick-pill ${state.amountNumber === q.value ? 'selected' : ''}`}
                onClick={() => handleQuickAmountClick(q.value)}
              >
                {q.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* 2. WHEN MIGHT YOU NEED THIS MONEY */}
      <div className="dn-question-section" style={{ marginTop: '2.25rem' }}>
        <label className="dn-section-label" id="need-money-label">
          2. When might you need this money?
        </label>
        <p className="dn-section-subtext">
          Helps ensure your funds are not locked away when you might need them.
        </p>

        <div
          className="dn-selection-grid two-cols"
          role="radiogroup"
          aria-labelledby="need-money-label"
          style={{ marginTop: '0.75rem' }}
        >
          {NEED_MONEY_WHEN_OPTIONS.map((opt) => {
            const isSelected = state.needMoneyWhen === opt.id;
            return (
              <button
                key={opt.id}
                type="button"
                className={`dn-selection-card ${isSelected ? 'selected' : ''}`}
                onClick={() => onChange({ needMoneyWhen: opt.id })}
                role="radio"
                aria-checked={isSelected}
              >
                <div className="dn-selection-card-body">
                  <div className="dn-selection-card-title">{opt.title}</div>
                  <div className="dn-selection-card-desc">{opt.description}</div>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* 3. HOW LONG ARE YOU COMFORTABLE INVESTING */}
      <div className="dn-question-section" style={{ marginTop: '2.25rem' }}>
        <label className="dn-section-label" id="comfortable-horizon-label">
          3. How long are you comfortable investing?
        </label>
        <p className="dn-section-subtext">
          Select your intended investment horizon for maximum compounding.
        </p>

        <div
          className="dn-selection-grid"
          role="radiogroup"
          aria-labelledby="comfortable-horizon-label"
          style={{ marginTop: '0.75rem' }}
        >
          {COMFORTABLE_HORIZON_OPTIONS.map((opt) => {
            const isSelected = state.comfortableHorizon === opt.id;
            return (
              <button
                key={opt.id}
                type="button"
                className={`dn-selection-card ${isSelected ? 'selected' : ''}`}
                onClick={() => onChange({ comfortableHorizon: opt.id })}
                role="radio"
                aria-checked={isSelected}
              >
                <div className="dn-selection-card-body">
                  <div className="dn-selection-card-title">{opt.title}</div>
                  <div className="dn-selection-card-desc">{opt.description}</div>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Navigation */}
      <div className="dn-wizard-nav" style={{ marginTop: '2.5rem' }}>
        <button type="button" className="dn-btn-secondary" onClick={onPrev}>
          <ArrowLeft size={16} /> Back
        </button>
        <button type="button" className="dn-btn-primary" onClick={handleNextClick}>
          Continue to Priorities <ArrowRight size={16} />
        </button>
      </div>
    </QuestionCard>
  );
};
