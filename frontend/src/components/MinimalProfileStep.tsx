import React, { useState } from 'react';
import type { CitizenProfileInput, CitizenGoalInput } from '../services/api';
import { QuestionnaireWizard } from './QuestionnaireWizard';
import { INITIAL_QUESTIONNAIRE_STATE, type QuestionnaireState } from '../types/questionnaire';

interface MinimalProfileStepProps {
  profile: CitizenProfileInput;
  onChangeProfile: (profile: CitizenProfileInput) => void;
  goal: CitizenGoalInput;
  onChangeGoal: (goal: CitizenGoalInput) => void;
  onSubmit: () => void;
  onCancel: () => void;
  loading: boolean;
  validationError: string | null;
  setValidationError: (msg: string | null) => void;
}

/**
 * MinimalProfileStep forwards to Stage 2 QuestionnaireWizard
 * ensuring complete backward compatibility.
 */
export const MinimalProfileStep: React.FC<MinimalProfileStepProps> = (props) => {
  const [state, setState] = useState<QuestionnaireState>({
    ...INITIAL_QUESTIONNAIRE_STATE,
    age: props.profile.age_years ?? null,
  });

  return (
    <QuestionnaireWizard
      state={state}
      onChangeState={(patch) => setState((prev) => ({ ...prev, ...patch }))}
      onSubmit={() => props.onSubmit()}
      onCancel={props.onCancel}
      loading={props.loading}
      validationError={props.validationError}
      setValidationError={props.setValidationError}
    />
  );
};
