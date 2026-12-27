import React from 'react';

export interface StepItem {
  number: number;
  label: string;
}

interface ProgressIndicatorProps {
  currentStep: number;
  totalSteps: number;
  steps: StepItem[];
  onStepClick?: (stepNumber: number) => void;
}

export const ProgressIndicator: React.FC<ProgressIndicatorProps> = ({
  currentStep,
  totalSteps,
  steps,
  onStepClick,
}) => {
  const percent = Math.round((currentStep / totalSteps) * 100);
  const currentStepObj = steps.find((s) => s.number === currentStep) || steps[0];

  return (
    <div className="dn-progress-container" aria-label={`Questionnaire progress: Step ${currentStep} of ${totalSteps}`}>
      <div className="dn-progress-bar-track" role="progressbar" aria-valuenow={percent} aria-valuemin={0} aria-valuemax={100}>
        <div className="dn-progress-bar-fill" style={{ width: `${percent}%` }} />
      </div>

      <div className="dn-progress-meta">
        <div className="dn-progress-step-label">
          Step {currentStep} of {totalSteps} • {currentStepObj?.label}
        </div>

        <div className="dn-progress-steps-list">
          {steps.map((s) => {
            const isCompleted = s.number < currentStep;
            const isActive = s.number === currentStep;
            const canClick = isCompleted && onStepClick;

            return (
              <button
                key={s.number}
                type="button"
                className={`dn-progress-pill ${isActive ? 'active' : ''} ${isCompleted ? 'completed' : ''}`}
                style={{
                  border: 'none',
                  cursor: canClick ? 'pointer' : 'default',
                  textDecoration: canClick ? 'underline' : 'none',
                }}
                disabled={!canClick}
                onClick={() => canClick && onStepClick(s.number)}
                title={canClick ? `Return to ${s.label}` : undefined}
              >
                {s.label}
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
};
