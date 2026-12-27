import React, { useState } from 'react';
import type { ClarifyingQuestion } from '../services/api';
import { ArrowRight, ArrowLeft, Check, Sparkles, Loader2 } from 'lucide-react';

interface AdaptiveQuestionCardProps {
  question: ClarifyingQuestion | string;
  onSubmitAnswer: (answer: any, question: ClarifyingQuestion) => void;
  onBackToQuestionnaire: () => void;
  isSubmitting?: boolean;
}

export const AdaptiveQuestionCard: React.FC<AdaptiveQuestionCardProps> = ({
  question,
  onSubmitAnswer,
  onBackToQuestionnaire,
  isSubmitting = false,
}) => {
  // Normalize question object if raw string received
  const qObj: ClarifyingQuestion = typeof question === 'string'
    ? {
        id: 'Q_FALLBACK',
        prompt: question,
        input_type: question.toLowerCase().includes('age') || question.toLowerCase().includes('tenure') || question.toLowerCase().includes('years') ? 'number' : 'yes_no',
        options: [
          { label: 'Yes', value: true },
          { label: 'No', value: false },
        ],
        help_text: 'Please answer this question to help us personalize your sovereign postal savings recommendations.',
        target_field: undefined,
        target_model: undefined,
      }
    : question;

  const [selectedValue, setSelectedValue] = useState<any>(null);
  const [validationError, setValidationError] = useState<string | null>(null);

  const isGirlChildAge = qObj.target_field === 'girl_child_age_years' || qObj.id === 'Q_SSA_GIRL_CHILD_AGE';
  const isTenure = qObj.target_field === 'preferred_duration_years' || qObj.id === 'Q_INVESTMENT_HORIZON';

  const handleSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (selectedValue === null || selectedValue === undefined || selectedValue === '') {
      setValidationError('Please select or enter an answer before continuing.');
      return;
    }
    if (qObj.input_type === 'number') {
      const num = Number(selectedValue);
      if (isNaN(num)) {
        setValidationError('Please enter a valid number.');
        return;
      }
      if (isGirlChildAge && (num < 0 || num > 10)) {
        setValidationError('Daughter’s age must be between 0 and 10 years for Sukanya Samriddhi eligibility.');
        return;
      }
      if (num < 0) {
        setValidationError('Value cannot be negative.');
        return;
      }
    }
    setValidationError(null);
    onSubmitAnswer(selectedValue, qObj);
  };

  return (
    <div className="dn-rec-container" style={{ maxWidth: '640px', margin: '2rem auto' }}>
      <div
        className="dn-card"
        style={{
          padding: '2.5rem 2rem',
          borderRadius: 'var(--radius-lg, 16px)',
          border: '1.5px solid var(--dn-cream-border, #e2e8f0)',
          backgroundColor: '#ffffff',
          boxShadow: '0 10px 25px -5px rgba(0, 0, 0, 0.05), 0 8px 10px -6px rgba(0, 0, 0, 0.03)',
        }}
        role="region"
        aria-label="Clarifying Question"
      >
        {/* Header Badge */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.25rem' }}>
          <span
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '0.4rem',
              padding: '0.35rem 0.85rem',
              fontSize: '0.8rem',
              fontWeight: 700,
              textTransform: 'uppercase',
              letterSpacing: '0.05em',
              color: '#b45309',
              backgroundColor: '#fef3c7',
              borderRadius: '9999px',
            }}
          >
            <Sparkles size={14} /> Quick Clarification
          </span>
          <span style={{ fontSize: '0.82rem', color: 'var(--dn-slate, #64748b)', fontWeight: 600 }}>
            1 question remaining
          </span>
        </div>

        {/* Prompt */}
        <h2
          style={{
            fontSize: '1.35rem',
            fontWeight: 800,
            color: 'var(--dn-navy, #0f172a)',
            marginBottom: '0.6rem',
            lineHeight: 1.35,
          }}
        >
          {qObj.prompt}
        </h2>

        {/* Help text */}
        {qObj.help_text && (
          <p
            style={{
              fontSize: '0.92rem',
              color: 'var(--dn-slate, #64748b)',
              marginBottom: '1.75rem',
              lineHeight: 1.5,
            }}
          >
            {qObj.help_text}
          </p>
        )}

        {/* Validation error */}
        {validationError && (
          <div
            style={{
              padding: '0.65rem 1rem',
              marginBottom: '1.25rem',
              borderRadius: '8px',
              backgroundColor: '#fee2e2',
              color: '#b91c1c',
              fontSize: '0.88rem',
              fontWeight: 600,
              display: 'flex',
              alignItems: 'center',
              gap: '0.5rem',
            }}
            role="alert"
          >
            ⚠️ {validationError}
          </div>
        )}

        {/* Question Form */}
        <form onSubmit={handleSubmit}>
          {/* 1. YES / NO / CHOICE INPUT TYPE */}
          {(qObj.input_type === 'yes_no' || qObj.input_type === 'choice') && (
            <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', marginBottom: '2rem' }}>
              {(qObj.options && qObj.options.length > 0 ? qObj.options : [
                { label: 'Yes', value: true },
                { label: 'No', value: false },
              ]).map((opt, idx) => {
                const isSelected = selectedValue === opt.value;
                return (
                  <button
                    key={idx}
                    type="button"
                    className={`dn-chip ${isSelected ? 'selected' : ''}`}
                    style={{
                      padding: '0.85rem 1.5rem',
                      fontSize: '1rem',
                      fontWeight: 700,
                      borderRadius: '10px',
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '0.5rem',
                      transition: 'all 0.15s ease',
                      flex: '1 1 140px',
                      justifyContent: 'center',
                    }}
                    onClick={() => {
                      setSelectedValue(opt.value);
                      setValidationError(null);
                    }}
                  >
                    {isSelected && <Check size={18} />}
                    {opt.label}
                  </button>
                );
              })}
            </div>
          )}

          {/* 2. NUMBER INPUT TYPE */}
          {qObj.input_type === 'number' && (
            <div style={{ marginBottom: '2rem' }}>
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '0.75rem',
                  marginTop: '0.5rem',
                }}
              >
                <input
                  type="number"
                  min={isGirlChildAge ? 0 : 0}
                  max={isGirlChildAge ? 10 : 120}
                  step={1}
                  value={selectedValue ?? ''}
                  onChange={(e) => {
                    setSelectedValue(e.target.value === '' ? null : Number(e.target.value));
                    setValidationError(null);
                  }}
                  placeholder={isGirlChildAge ? 'e.g. 5' : 'e.g. 3'}
                  autoFocus
                  style={{
                    width: '120px',
                    padding: '0.75rem 1rem',
                    fontSize: '1.25rem',
                    fontWeight: 700,
                    textAlign: 'center',
                    borderRadius: 'var(--radius-sm, 8px)',
                    border: '2px solid var(--dn-border, #cbd5e1)',
                    backgroundColor: '#ffffff',
                    outline: 'none',
                  }}
                />
                <span style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--dn-slate, #64748b)' }}>
                  {isGirlChildAge ? 'years old (completed years)' : isTenure ? 'years' : ''}
                </span>
              </div>
              {isGirlChildAge && (
                <p style={{ fontSize: '0.82rem', color: 'var(--dn-slate, #64748b)', marginTop: '0.5rem' }}>
                  Sukanya Samriddhi Account rules mandate the girl child must be under 10 years of age at account opening.
                </p>
              )}
            </div>
          )}

          {/* 3. SELECT INPUT TYPE */}
          {qObj.input_type === 'select' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', marginBottom: '2rem' }}>
              {(qObj.options || []).map((opt, idx) => {
                const isSelected = selectedValue === opt.value;
                return (
                  <button
                    key={idx}
                    type="button"
                    className={`dn-selection-card ${isSelected ? 'selected' : ''}`}
                    style={{
                      padding: '1rem 1.25rem',
                      textAlign: 'left',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      borderRadius: '10px',
                      border: isSelected ? '2px solid var(--dn-red, #dc2626)' : '1.5px solid var(--dn-border, #e2e8f0)',
                      backgroundColor: isSelected ? '#fef2f2' : '#ffffff',
                      cursor: 'pointer',
                    }}
                    onClick={() => {
                      setSelectedValue(opt.value);
                      setValidationError(null);
                    }}
                  >
                    <div>
                      <div style={{ fontWeight: 700, fontSize: '0.98rem', color: 'var(--dn-navy, #0f172a)' }}>
                        {opt.label}
                      </div>
                      {opt.description && (
                        <div style={{ fontSize: '0.83rem', color: 'var(--dn-slate, #64748b)', marginTop: '0.2rem' }}>
                          {opt.description}
                        </div>
                      )}
                    </div>
                    {isSelected && <Check size={20} color="var(--dn-red, #dc2626)" />}
                  </button>
                );
              })}
            </div>
          )}

          {/* 4. TEXT INPUT TYPE */}
          {qObj.input_type === 'text' && (
            <div style={{ marginBottom: '2rem' }}>
              <input
                type="text"
                value={selectedValue ?? ''}
                onChange={(e) => {
                  setSelectedValue(e.target.value);
                  setValidationError(null);
                }}
                placeholder="Type your answer..."
                autoFocus
                style={{
                  width: '100%',
                  padding: '0.75rem 1rem',
                  fontSize: '1rem',
                  borderRadius: 'var(--radius-sm, 8px)',
                  border: '2px solid var(--dn-border, #cbd5e1)',
                  backgroundColor: '#ffffff',
                  outline: 'none',
                }}
              />
            </div>
          )}

          {/* Action buttons */}
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              gap: '1rem',
              borderTop: '1px solid var(--dn-cream-border, #e2e8f0)',
              paddingTop: '1.5rem',
            }}
          >
            <button
              type="button"
              className="dn-btn-secondary"
              onClick={onBackToQuestionnaire}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '0.4rem',
                fontSize: '0.9rem',
              }}
              disabled={isSubmitting}
            >
              <ArrowLeft size={16} /> Back to questionnaire
            </button>

            <button
              type="submit"
              className="dn-btn-primary"
              disabled={isSubmitting || selectedValue === null || selectedValue === undefined || selectedValue === ''}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '0.5rem',
                padding: '0.75rem 1.75rem',
                fontSize: '0.95rem',
                fontWeight: 700,
                opacity: isSubmitting || selectedValue === null || selectedValue === undefined || selectedValue === '' ? 0.6 : 1,
              }}
            >
              {isSubmitting ? (
                <>
                  <Loader2 size={16} className="dn-spin" /> Evaluating...
                </>
              ) : (
                <>
                  Continue <ArrowRight size={16} />
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
