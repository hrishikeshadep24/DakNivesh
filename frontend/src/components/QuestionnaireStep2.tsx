import React from 'react';
import { CITIZEN_GOAL_OPTIONS, HORIZON_OPTIONS } from '../types/citizen';
import type { CitizenGoalInput, CitizenProfileInput } from '../services/api';

interface Step2Props {
  goal: CitizenGoalInput;
  onChangeGoal: (goal: CitizenGoalInput) => void;
  profile: CitizenProfileInput;
  onChangeProfile: (profile: CitizenProfileInput) => void;
  onBack: () => void;
  onNext: () => void;
  onSubmit: () => void;
  loading: boolean;
}

export const QuestionnaireStep2: React.FC<Step2Props> = ({
  goal,
  onChangeGoal,
  profile,
  onChangeProfile,
  onBack,
  onNext,
  onSubmit,
  loading,
}) => {
  const selectedGoalId = goal.primary_goal || 'REGULAR_INCOME';

  const handleSelectGoal = (id: string, defaultHorizon: 'SHORT_TERM' | 'MEDIUM_TERM' | 'LONG_TERM') => {
    onChangeGoal({
      ...goal,
      primary_goal: id,
      target_horizon: goal.target_horizon || defaultHorizon,
    });
  };

  return (
    <div className="step-content">
      <h2 style={{ fontSize: '1.35rem', fontWeight: 800, marginBottom: '0.35rem', color: 'var(--text-main)' }}>
        Step 2: What is Your Main Goal?
      </h2>
      <p style={{ fontSize: '0.9rem', color: 'var(--text-muted)', marginBottom: '1.25rem' }}>
        Select what you want to achieve with your savings. We will match schemes that specialize in your goal.
      </p>

      <div className="goal-cards-grid" role="radiogroup" aria-label="Primary Financial Goal">
        {CITIZEN_GOAL_OPTIONS.map((g) => {
          const isSelected = selectedGoalId === g.id;
          return (
            <div
              key={g.id}
              className={`goal-card-selectable ${isSelected ? 'selected' : ''}`}
              onClick={() => handleSelectGoal(g.id, g.defaultHorizon)}
              role="radio"
              aria-checked={isSelected}
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  handleSelectGoal(g.id, g.defaultHorizon);
                }
              }}
            >
              {g.badge && <span className="goal-badge">{g.badge}</span>}
              <div className="goal-icon" aria-hidden="true">{g.icon}</div>
              <div className="goal-title">{g.title}</div>
              <div className="goal-subtitle">{g.subtitle}</div>
              {isSelected && (
                <div className="goal-check-indicator">
                  ✓ Selected Goal
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Contextual In-Place Daughter Age Input when CHILD_EDUCATION is chosen */}
      {selectedGoalId === 'CHILD_EDUCATION' && (
        <div className="daughter-age-inline-box" role="region" aria-label="Girl Child Details">
          <label htmlFor="inline-daughter-age">
            👧 Daughter's Current Age (in completed years)
          </label>
          <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', flexWrap: 'wrap' }}>
            <input
              id="inline-daughter-age"
              type="number"
              className="form-input"
              style={{ maxWidth: '180px' }}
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
              placeholder="e.g. 4"
              aria-describedby="daughter-hint"
            />
            <span id="daughter-hint" style={{ fontSize: '0.825rem', color: 'var(--text-muted)' }}>
              Eligible up to age 10 for Sukanya Samriddhi Account (SSA). If older, alternative savings schemes like PPF will be evaluated.
            </span>
          </div>
        </div>
      )}

      <div className="form-row" style={{ marginTop: '1rem' }}>
        <div className="form-group">
          <label htmlFor="goal-horizon-select" className="form-label">
            How long do you plan to invest?
          </label>
          <select
            id="goal-horizon-select"
            className="form-select"
            value={goal.target_horizon || 'LONG_TERM'}
            onChange={(e) => onChangeGoal({ ...goal, target_horizon: e.target.value })}
          >
            {HORIZON_OPTIONS.map((h) => (
              <option key={h.id} value={h.id}>
                {h.label} — {h.description}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="goal-amount-input" className="form-label">
            Approximate Amount to Invest (₹){' '}
            <span style={{ fontSize: '0.8rem', color: 'var(--text-subtle)', fontWeight: 400 }}>
              (Optional)
            </span>
          </label>
          <input
            id="goal-amount-input"
            type="number"
            className="form-input"
            min={0}
            value={goal.approximate_investment_amount ?? ''}
            onChange={(e) => {
              const val = e.target.value ? parseFloat(e.target.value) : null;
              onChangeGoal({
                ...goal,
                approximate_investment_amount: val !== null ? Math.max(0, val) : null,
              });
            }}
            placeholder="e.g. 50,000 (standard scheme limits apply)"
          />
        </div>
      </div>

      <div className="form-actions">
        <button type="button" className="btn-secondary" onClick={onBack}>
          ← Back
        </button>
        <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
          <button
            type="button"
            className="btn-secondary"
            onClick={onSubmit}
            disabled={loading}
            title="Generate recommendation immediately with standard neutral priorities"
          >
            {loading ? 'Evaluating...' : 'Get Recommendations Now →'}
          </button>
          <button type="button" className="btn-primary" onClick={onNext}>
            Adjust Priorities (Optional) →
          </button>
        </div>
      </div>
    </div>
  );
};
