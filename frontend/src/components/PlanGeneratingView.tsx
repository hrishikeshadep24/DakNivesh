import React, { useEffect, useState } from 'react';
import { ShieldCheck, CheckCircle2, Circle } from 'lucide-react';

interface PlanGeneratingViewProps {
  onCancel?: () => void;
}

interface StepItem {
  id: string;
  label: string;
}

const GENERATION_STEPS: StepItem[] = [
  { id: 'eligibility', label: 'Checking statutory eligibility across 27 postal schemes' },
  { id: 'suitability', label: 'Evaluating suitability against your prioritized needs' },
  { id: 'selection', label: 'Selecting complementary portfolio candidate set' },
  { id: 'allocation', label: 'Optimizing constrained capital allocation & deposit caps' },
  { id: 'outcomes', label: 'Calculating scheme-specific financial outcomes & timelines' },
  { id: 'plan', label: 'Assembling your personalized DakNivesh investment plan' },
];

export const PlanGeneratingView: React.FC<PlanGeneratingViewProps> = ({ onCancel }) => {
  const [currentStepIndex, setCurrentStepIndex] = useState<number>(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentStepIndex((prev) => (prev < GENERATION_STEPS.length - 1 ? prev + 1 : prev));
    }, 450);

    return () => clearInterval(timer);
  }, []);

  return (
    <div className="dn-wizard-container dn-animate-in">
      <div className="dn-eligibility-processing-card" role="status" aria-live="polite">
        <div className="dn-processing-icon-wrapper" aria-hidden="true">
          <ShieldCheck size={36} className="dn-processing-icon" />
        </div>

        <h2 className="dn-processing-title">Constructing Your DakNivesh Plan</h2>
        <p className="dn-processing-desc">
          Analyzing your profile against official Government of India rules and optimizing your capital allocation across safe postal savings schemes.
        </p>

        <div className="dn-processing-steps">
          {GENERATION_STEPS.map((step, idx) => {
            const isCompleted = idx < currentStepIndex;
            const isActive = idx === currentStepIndex;

            return (
              <div
                key={step.id}
                className={`dn-processing-step ${isCompleted ? 'completed' : isActive ? 'active' : 'pending'}`}
              >
                {isCompleted ? (
                  <CheckCircle2 size={18} className="dn-step-status-icon completed" />
                ) : isActive ? (
                  <div className="dn-step-spinner" />
                ) : (
                  <Circle size={18} className="dn-step-status-icon pending" />
                )}
                <span>{step.label}</span>
              </div>
            );
          })}
        </div>

        <div className="dn-processing-reassurance">
          🛡️ <strong>Statutory Guarantee:</strong> DakNivesh performs zero-inference, rules-grounded optimization directly backed by sovereign Gazette provisions.
        </div>

        {onCancel && (
          <div style={{ marginTop: '1.5rem', textAlign: 'center' }}>
            <button
              type="button"
              className="dn-btn-secondary"
              style={{ fontSize: '0.85rem', padding: '0.4rem 1rem', minHeight: '34px' }}
              onClick={onCancel}
            >
              Cancel
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
