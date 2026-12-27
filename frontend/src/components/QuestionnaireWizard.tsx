import React, { useState } from 'react';
import type { QuestionnaireState } from '../types/questionnaire';
import { mapQuestionnaireToBackend, type QuestionnaireSubmitPayload } from '../utils/questionnaireMapper';
import { ProgressIndicator, type StepItem } from './questionnaire/ProgressIndicator';
import { Screen1AboutYou } from './questionnaire/Screen1AboutYou';
import { Screen2YourInvestment } from './questionnaire/Screen2YourInvestment';
import { Screen3YourPriorities } from './questionnaire/Screen3YourPriorities';

interface QuestionnaireWizardProps {
  state: QuestionnaireState;
  onChangeState: (patch: Partial<QuestionnaireState>) => void;
  onSubmit: (payload: QuestionnaireSubmitPayload) => void;
  onCancel: () => void;
  loading: boolean;
  validationError: string | null;
  setValidationError: (msg: string | null) => void;
}

const WIZARD_STEPS: StepItem[] = [
  { number: 1, label: 'About You' },
  { number: 2, label: 'Your Investment' },
  { number: 3, label: 'Your Priorities' },
];

export const QuestionnaireWizard: React.FC<QuestionnaireWizardProps> = ({
  state,
  onChangeState,
  onSubmit,
  onCancel,
  loading,
  validationError,
  setValidationError,
}) => {
  const [currentStep, setCurrentStep] = useState<number>(1);

  const jumpToStep = (stepNumber: number) => {
    if (stepNumber < currentStep) {
      setCurrentStep(stepNumber);
      setValidationError(null);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  };

  const handleNext = () => {
    if (currentStep === 1) {
      setCurrentStep(2);
      window.scrollTo({ top: 0, behavior: 'smooth' });
      return;
    }
    if (currentStep === 2) {
      setCurrentStep(3);
      window.scrollTo({ top: 0, behavior: 'smooth' });
      return;
    }
  };

  const handlePrev = () => {
    if (currentStep > 1) {
      setCurrentStep(currentStep - 1);
      setValidationError(null);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } else {
      onCancel();
    }
  };

  const handleSubmit = () => {
    const payload = mapQuestionnaireToBackend(state);
    onSubmit(payload);
  };

  return (
    <div className="dn-wizard-container">
      {/* 3-Step Progress Indicator */}
      <ProgressIndicator
        currentStep={currentStep}
        totalSteps={3}
        steps={WIZARD_STEPS}
        onStepClick={jumpToStep}
      />

      {/* Screen 1: About You */}
      {currentStep === 1 && (
        <Screen1AboutYou
          state={state}
          onChange={onChangeState}
          onNext={handleNext}
          onCancel={onCancel}
          validationError={validationError}
          setValidationError={setValidationError}
        />
      )}

      {/* Screen 2: Your Investment */}
      {currentStep === 2 && (
        <Screen2YourInvestment
          state={state}
          onChange={onChangeState}
          onNext={handleNext}
          onPrev={handlePrev}
          validationError={validationError}
          setValidationError={setValidationError}
        />
      )}

      {/* Screen 3: Your Priorities */}
      {currentStep === 3 && (
        <Screen3YourPriorities
          state={state}
          onChange={onChangeState}
          onSubmit={handleSubmit}
          onPrev={handlePrev}
          loading={loading}
          validationError={validationError}
          setValidationError={setValidationError}
        />
      )}
    </div>
  );
};
