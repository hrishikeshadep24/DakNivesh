import React from 'react';
import { PRIORITY_CARD_OPTIONS } from '../types/citizen';

interface Step3Props {
  selectedPriorities: string[];
  onTogglePriority: (id: string) => void;
  onClearPriorities: () => void;
  onBack: () => void;
  onSubmit: () => void;
  loading: boolean;
}

export const QuestionnaireStep3: React.FC<Step3Props> = ({
  selectedPriorities,
  onTogglePriority,
  onClearPriorities,
  onBack,
  onSubmit,
  loading,
}) => {
  return (
    <div className="step-content">
      <h2 style={{ fontSize: '1.35rem', fontWeight: 800, marginBottom: '0.35rem', color: 'var(--text-main)' }}>
        Step 3: What Matters Most to You? (Optional)
      </h2>
      <p style={{ fontSize: '0.9rem', color: 'var(--text-muted)', marginBottom: '1.25rem' }}>
        Select up to 2 priorities that are most important to you, or leave unselected to balance all features equally:
      </p>

      <div className="priority-cards-grid" role="group" aria-label="Citizen Priorities Selection">
        {PRIORITY_CARD_OPTIONS.map((opt) => {
          const priorityIndex = selectedPriorities.indexOf(opt.id);
          const isSelected = priorityIndex !== -1;
          const sequenceLabel = isSelected ? (priorityIndex === 0 ? '1st Priority' : '2nd Priority') : null;

          return (
            <div
              key={opt.id}
              className={`priority-card ${isSelected ? 'selected' : ''}`}
              onClick={() => onTogglePriority(opt.id)}
              role="checkbox"
              aria-checked={isSelected}
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  onTogglePriority(opt.id);
                }
              }}
            >
              <div className="priority-card-icon" aria-hidden="true">{opt.icon}</div>
              <div className="priority-card-content">
                <div className="priority-card-title">{opt.title}</div>
                <div className="priority-card-subtitle">{opt.subtitle}</div>
              </div>
              {sequenceLabel && (
                <span className="priority-sequence-badge">{sequenceLabel}</span>
              )}
            </div>
          );
        })}
      </div>

      <div className="priority-hint-box">
        <span>
          {selectedPriorities.length === 0
            ? 'No priority selected: All statutory features (safety, returns, liquidity, tax) will be balanced equally.'
            : `Selected ${selectedPriorities.length} of 2 priorities.`}
        </span>
        {selectedPriorities.length > 0 && (
          <button
            type="button"
            className="btn-secondary"
            style={{ padding: '0.25rem 0.65rem', fontSize: '0.775rem' }}
            onClick={onClearPriorities}
          >
            Clear Selection
          </button>
        )}
      </div>

      <div className="form-actions" style={{ marginTop: '2rem' }}>
        <button type="button" className="btn-secondary" onClick={onBack}>
          ← Back
        </button>
        <button
          type="button"
          className="btn-primary"
          onClick={onSubmit}
          disabled={loading}
        >
          {loading ? 'Finding Your Best Schemes...' : 'Find My Recommended Schemes →'}
        </button>
      </div>
    </div>
  );
};
