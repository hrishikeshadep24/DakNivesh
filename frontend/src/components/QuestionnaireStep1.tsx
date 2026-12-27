import React, { useState } from 'react';
import type { CitizenProfileInput } from '../services/api';

interface Step1Props {
  profile: CitizenProfileInput;
  onChangeProfile: (profile: CitizenProfileInput) => void;
  onNext: () => void;
  onCancel: () => void;
  validationError: string | null;
  setValidationError: (msg: string | null) => void;
}

export const QuestionnaireStep1: React.FC<Step1Props> = ({
  profile,
  onChangeProfile,
  onNext,
  onCancel,
  validationError,
  setValidationError,
}) => {
  const [showOptionalDetails, setShowOptionalDetails] = useState<boolean>(false);

  const handleAgeChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value ? parseInt(e.target.value, 10) : null;
    if (val !== null && isNaN(val)) return;
    onChangeProfile({
      ...profile,
      age_years: val !== null ? Math.max(0, Math.min(120, val)) : null,
    });
    if (validationError) setValidationError(null);
  };

  const handleNextClick = () => {
    if (profile.age_years === null || profile.age_years === undefined) {
      setValidationError('Please enter your age in completed years to check statutory scheme eligibility.');
      const ageInput = document.getElementById('citizen-age-input');
      if (ageInput) ageInput.focus();
      return;
    }
    if (profile.age_years < 10 || profile.age_years > 120) {
      setValidationError('Please enter a valid age between 10 and 120 years.');
      return;
    }
    setValidationError(null);
    onNext();
  };

  return (
    <div className="step-content">
      <h2 style={{ fontSize: '1.35rem', fontWeight: 800, marginBottom: '0.35rem', color: 'var(--text-main)' }}>
        Step 1: Tell Us About Yourself
      </h2>
      <p style={{ fontSize: '0.9rem', color: 'var(--text-muted)', marginBottom: '1.25rem' }}>
        Your age is required because government postal schemes have statutory age rules.
      </p>

      {validationError && (
        <div
          className="state-box error"
          style={{ padding: '0.75rem 1rem', marginBottom: '1.25rem', textAlign: 'left', borderLeft: '4px solid var(--error-color)' }}
          role="alert"
          aria-live="polite"
        >
          <div style={{ fontWeight: 700, color: 'var(--error-color)', fontSize: '0.9rem' }}>
            ⚠️ {validationError}
          </div>
        </div>
      )}

      <div className="form-row">
        <div className="form-group">
          <label htmlFor="citizen-age-input" className="form-label">
            Your Age (in completed years) <span style={{ color: 'var(--primary-color)' }}>*</span>
          </label>
          <input
            id="citizen-age-input"
            type="number"
            className="form-input"
            min={10}
            max={120}
            value={profile.age_years ?? ''}
            onChange={handleAgeChange}
            placeholder="e.g. 35"
            required
            aria-describedby="age-hint"
          />
          <div id="age-hint" className="input-hint">
            Valid range: 10 to 120 years
          </div>
        </div>

        <div className="form-group">
          <label htmlFor="citizen-gender-select" className="form-label">
            Gender
          </label>
          <select
            id="citizen-gender-select"
            className="form-select"
            value={profile.gender || 'MALE'}
            onChange={(e) => onChangeProfile({ ...profile, gender: e.target.value || null })}
          >
            <option value="MALE">Male</option>
            <option value="FEMALE">Female</option>
            <option value="TRANSGENDER">Transgender</option>
            <option value="PREFER_NOT_TO_SAY">Prefer Not to Say</option>
          </select>
        </div>
      </div>

      <div className="age-tip-box" role="note">
        💡 <strong>Why age matters:</strong> Indian post office schemes have statutory age brackets. For instance, Post Office Savings Account is available from age 10+, PMJJBY from 18–50, and Senior Citizens Savings Scheme (SCSS) from age 60 (or 55 for eligible retirees).
      </div>

      <div className="form-row">
        <div className="form-group">
          <label htmlFor="citizen-residency-select" className="form-label">
            Are you a Resident Indian?
          </label>
          <select
            id="citizen-residency-select"
            className="form-select"
            value={profile.is_resident_indian ? 'YES' : 'NO'}
            onChange={(e) => onChangeProfile({ ...profile, is_resident_indian: e.target.value === 'YES' })}
          >
            <option value="YES">Yes, Resident Indian Citizen</option>
            <option value="NO">No, Non-Resident Indian (NRI)</option>
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="citizen-rural-select" className="form-label">
            Do you live in a Rural or Village Area?
          </label>
          <select
            id="citizen-rural-select"
            className="form-select"
            value={profile.is_rural_resident ? 'YES' : 'NO'}
            onChange={(e) => onChangeProfile({ ...profile, is_rural_resident: e.target.value === 'YES' })}
          >
            <option value="NO">Urban or City Area</option>
            <option value="YES">Rural / Village (Eligible for Rural Postal Life Insurance)</option>
          </select>
        </div>
      </div>

      {/* Optional additional details accordion */}
      <div className="optional-accordion">
        <button
          type="button"
          className="optional-accordion-header"
          onClick={() => setShowOptionalDetails(!showOptionalDetails)}
          aria-expanded={showOptionalDetails}
        >
          <span>{showOptionalDetails ? '▼' : '►'} Additional Profile Details (Optional)</span>
          <span style={{ fontSize: '0.8rem', color: 'var(--text-subtle)' }}>
            {showOptionalDetails ? 'Click to collapse' : 'Click to add tax or daughter info'}
          </span>
        </button>

        {showOptionalDetails && (
          <div className="optional-accordion-content">
            <div className="form-row">
              <div className="form-group">
                <label htmlFor="citizen-tax-select" className="form-label">
                  Do you pay Income Tax?
                </label>
                <select
                  id="citizen-tax-select"
                  className="form-select"
                  value={profile.is_income_tax_payer ? 'YES' : 'NO'}
                  onChange={(e) => onChangeProfile({ ...profile, is_income_tax_payer: e.target.value === 'YES' })}
                >
                  <option value="YES">Yes, I file/pay income tax</option>
                  <option value="NO">No, my income is below taxable limits</option>
                </select>
              </div>

              <div className="form-group">
                <label htmlFor="citizen-daughter-age-input" className="form-label">
                  Daughter Age (if saving for girl child)
                </label>
                <input
                  id="citizen-daughter-age-input"
                  type="number"
                  className="form-input"
                  min={0}
                  max={10}
                  value={profile.girl_child_age_years ?? ''}
                  onChange={(e) => {
                    const val = e.target.value ? parseInt(e.target.value, 10) : null;
                    onChangeProfile({
                      ...profile,
                      girl_child_age_years: val !== null ? Math.max(0, Math.min(10, val)) : null,
                    });
                  }}
                  placeholder="e.g. 5 (up to age 10 for Sukanya Samriddhi)"
                />
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="form-actions">
        <button type="button" className="btn-secondary" onClick={onCancel}>
          Cancel
        </button>
        <button type="button" className="btn-primary" onClick={handleNextClick}>
          Next: Choose Your Goal →
        </button>
      </div>
    </div>
  );
};
