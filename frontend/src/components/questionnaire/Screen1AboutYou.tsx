import React from 'react';
import type { QuestionnaireState } from '../../types/questionnaire';
import {
  EMPLOYMENT_SECTORS,
  INVESTING_FOR_OPTIONS,
  GENDER_OPTIONS,
} from '../../types/questionnaire';
import { QuestionCard } from './QuestionCard';
import { ArrowRight, Sparkles } from 'lucide-react';

interface Screen1Props {
  state: QuestionnaireState;
  onChange: (patch: Partial<QuestionnaireState>) => void;
  onNext: () => void;
  onCancel: () => void;
  validationError: string | null;
  setValidationError: (msg: string | null) => void;
}

export const Screen1AboutYou: React.FC<Screen1Props> = ({
  state,
  onChange,
  onNext,
  onCancel,
  validationError,
  setValidationError,
}) => {
  const handleAgeChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value ? parseInt(e.target.value, 10) : null;
    if (val !== null && isNaN(val)) return;
    const clamped = val !== null ? Math.max(0, Math.min(120, val)) : null;
    onChange({ age: clamped });
    if (validationError) setValidationError(null);
  };

  const handleNextClick = () => {
    if (state.age === null || state.age === undefined) {
      setValidationError('Please enter your age in completed years to begin.');
      const el = document.getElementById('dn-screen1-age');
      if (el) el.focus();
      return;
    }
    if (state.age < 10 || state.age > 120) {
      setValidationError('Please enter a valid age between 10 and 120 years.');
      return;
    }
    if (!state.employmentSector) {
      setValidationError('Please select your employment sector.');
      return;
    }
    if (state.hasGirlChild === true && (state.girlChildAge === null || state.girlChildAge === undefined)) {
      setValidationError("Please specify your daughter's age (0 to 10 years).");
      return;
    }
    setValidationError(null);
    onNext();
  };

  return (
    <QuestionCard
      stepBadge="Step 1 of 3 • About You"
      title="Tell us about yourself"
      subtitle="A few basic details establish your eligibility across 27 sovereign Indian postal schemes."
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

      {/* 1. AGE */}
      <div className="dn-question-section">
        <label htmlFor="dn-screen1-age" className="dn-section-label">
          1. What is your age? <span className="dn-required-asterisk">*</span>
        </label>
        <div className="dn-age-input-row" style={{ marginTop: '0.5rem' }}>
          <input
            id="dn-screen1-age"
            type="number"
            className="dn-age-input"
            min={10}
            max={120}
            value={state.age ?? ''}
            onChange={handleAgeChange}
            placeholder="e.g. 35"
            autoFocus
            aria-describedby="dn-age-context"
          />
          <span className="dn-age-label">completed years</span>
        </div>
        <div id="dn-age-context" className="dn-statutory-tip" style={{ marginTop: '0.6rem' }}>
          💡 <strong>Why age matters:</strong> Senior Citizen Savings Scheme (SCSS) opens at age 60, while certain insurance schemes have entry ceilings.
        </div>
      </div>

      {/* 2. EMPLOYMENT SECTOR */}
      <div className="dn-question-section" style={{ marginTop: '2rem' }}>
        <label className="dn-section-label" id="employment-sector-label">
          2. Employment sector <span className="dn-required-asterisk">*</span>
        </label>
        <p className="dn-section-subtext">
          Certain schemes like Postal Life Insurance (PLI) offer special bonus rates for government and certified professionals.
        </p>
        <div
          className="dn-selection-grid two-cols"
          role="radiogroup"
          aria-labelledby="employment-sector-label"
          style={{ marginTop: '0.75rem' }}
        >
          {EMPLOYMENT_SECTORS.map((sec) => {
            const isSelected = state.employmentSector === sec.id;
            return (
              <button
                key={sec.id}
                type="button"
                className={`dn-selection-card ${isSelected ? 'selected' : ''}`}
                onClick={() => {
                  onChange({ employmentSector: sec.id });
                  if (validationError) setValidationError(null);
                }}
                role="radio"
                aria-checked={isSelected}
              >
                <div className="dn-selection-card-header">
                  <span className="dn-selection-icon" aria-hidden="true">
                    {sec.icon}
                  </span>
                  {sec.badge && <span className="dn-badge-pli">{sec.badge}</span>}
                </div>
                <div className="dn-selection-card-body">
                  <div className="dn-selection-card-title">{sec.title}</div>
                  <div className="dn-selection-card-desc">{sec.description}</div>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* 3. WHO ARE YOU INVESTING FOR */}
      <div className="dn-question-section" style={{ marginTop: '2rem' }}>
        <label className="dn-section-label" id="investing-for-label">
          3. Who are you investing for?
        </label>
        <p className="dn-section-subtext">
          Helps us contextualize recommendations for your life goals.
        </p>
        <div
          className="dn-selection-grid two-cols"
          role="radiogroup"
          aria-labelledby="investing-for-label"
          style={{ marginTop: '0.75rem' }}
        >
          {INVESTING_FOR_OPTIONS.map((item) => {
            const isSelected = state.investingFor === item.id;
            return (
              <button
                key={item.id}
                type="button"
                className={`dn-selection-card ${isSelected ? 'selected' : ''}`}
                onClick={() => {
                  onChange({ investingFor: item.id });
                  // If investing for child, default girl child toggle to prompt
                  if (item.id === 'CHILD' && state.hasGirlChild === null) {
                    onChange({ investingFor: item.id, hasGirlChild: true, girlChildAge: state.girlChildAge ?? 5 });
                  }
                }}
                role="radio"
                aria-checked={isSelected}
              >
                <div className="dn-selection-card-header">
                  <span className="dn-selection-icon" aria-hidden="true">
                    {item.icon}
                  </span>
                </div>
                <div className="dn-selection-card-body">
                  <div className="dn-selection-card-title">{item.title}</div>
                  <div className="dn-selection-card-desc">{item.description}</div>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* 4. GIRL CHILD PROGRESSIVE DISCLOSURE */}
      <div
        className="dn-question-section dn-girl-child-box"
        style={{
          marginTop: '2rem',
          padding: '1.25rem',
          backgroundColor: 'var(--dn-cream-surface)',
          border: '1.5px solid var(--dn-cream-border)',
          borderRadius: 'var(--radius-md)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.35rem' }}>
          <Sparkles size={18} color="var(--dn-red)" />
          <label className="dn-section-label" style={{ marginBottom: 0 }}>
            4. Do you have a girl child?
          </label>
        </div>
        <p className="dn-section-subtext" style={{ marginBottom: '1rem' }}>
          This helps us check eligibility for government-backed girl child savings schemes (like Sukanya Samriddhi Account with high tax-free returns).
        </p>

        <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
          <button
            type="button"
            className={`dn-chip ${state.hasGirlChild === true ? 'selected' : ''}`}
            style={{ padding: '0.6rem 1.4rem', fontSize: '0.95rem' }}
            onClick={() => {
              onChange({
                hasGirlChild: true,
                girlChildAge: state.girlChildAge ?? 5,
              });
              if (validationError) setValidationError(null);
            }}
          >
            👧 Yes, I have a daughter
          </button>
          <button
            type="button"
            className={`dn-chip ${state.hasGirlChild === false ? 'selected' : ''}`}
            style={{ padding: '0.6rem 1.4rem', fontSize: '0.95rem' }}
            onClick={() => {
              onChange({
                hasGirlChild: false,
                girlChildAge: null,
              });
              if (validationError) setValidationError(null);
            }}
          >
            No
          </button>
        </div>

        {state.hasGirlChild === true && (
          <div
            style={{
              marginTop: '1.25rem',
              paddingTop: '1rem',
              borderTop: '1px dashed var(--dn-cream-border)',
              display: 'flex',
              alignItems: 'center',
              gap: '1rem',
              flexWrap: 'wrap',
            }}
          >
            <label
              htmlFor="dn-girl-child-age"
              style={{ fontWeight: 700, fontSize: '0.95rem', color: 'var(--dn-navy)' }}
            >
              Girl child's age:
            </label>
            <input
              id="dn-girl-child-age"
              type="number"
              min={0}
              max={10}
              value={state.girlChildAge ?? ''}
              onChange={(e) => {
                const val = e.target.value ? parseInt(e.target.value, 10) : null;
                const clamped = val !== null ? Math.max(0, Math.min(10, val)) : null;
                onChange({ girlChildAge: clamped });
                if (validationError) setValidationError(null);
              }}
              placeholder="5"
              style={{
                width: '80px',
                padding: '0.45rem 0.65rem',
                fontSize: '1.05rem',
                fontWeight: 700,
                textAlign: 'center',
                borderRadius: 'var(--radius-sm)',
                border: '1.5px solid var(--dn-border)',
                backgroundColor: '#ffffff',
              }}
            />
            <span style={{ fontSize: '0.85rem', color: 'var(--dn-slate)' }}>
              completed years (Sukanya Samriddhi is available for girls up to age 10)
            </span>
          </div>
        )}
      </div>

      {/* 5. GENDER (OPTIONAL) */}
      <div className="dn-question-section" style={{ marginTop: '2rem' }}>
        <div style={{ display: 'flex', alignItems: 'baseline', gap: '0.5rem', marginBottom: '0.35rem' }}>
          <label className="dn-section-label" style={{ marginBottom: 0 }}>
            5. What is your gender? <span style={{ fontSize: '0.85rem', fontWeight: 500, color: 'var(--dn-slate)' }}>(Optional)</span>
          </label>
        </div>
        <p className="dn-section-subtext" style={{ marginBottom: '1rem' }}>
          Postal scheme eligibility is open to all genders. This information is purely optional and does not restrict your recommendations.
        </p>

        <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
          {GENDER_OPTIONS.map((opt) => {
            const isSelected = state.gender === opt.id;
            return (
              <button
                key={opt.id}
                type="button"
                className={`dn-chip ${isSelected ? 'selected' : ''}`}
                style={{ padding: '0.55rem 1.25rem', fontSize: '0.95rem' }}
                onClick={() => {
                  onChange({ gender: isSelected ? null : opt.id });
                }}
              >
                {opt.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Navigation */}
      <div className="dn-wizard-nav" style={{ marginTop: '2.5rem' }}>
        <button type="button" className="dn-btn-secondary" onClick={onCancel}>
          Cancel
        </button>
        <button type="button" className="dn-btn-primary" onClick={handleNextClick}>
          Continue to Investment <ArrowRight size={16} />
        </button>
      </div>
    </QuestionCard>
  );
};
