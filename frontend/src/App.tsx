import { useState } from 'react';
import './App.css';
import { api } from './services/api';
import type {
  CustomerRecommendationView,
  ClarifyingQuestion,
  SchemeSummary,
  PolicyMetadataResponse,
  CitizenProfileInput,
  CitizenGoalInput,
  CandidatePoolResult,
} from './services/api';

import { Navbar } from './components/Navbar';
import type { PageView } from './components/Navbar';
import { LandingPage } from './components/LandingPage';
import { QuestionnaireWizard } from './components/QuestionnaireWizard';
import { mapQuestionnaireToBackend, type QuestionnaireSubmitPayload } from './utils/questionnaireMapper';
import {
  INITIAL_QUESTIONNAIRE_STATE,
  type QuestionnaireState,
} from './types/questionnaire';
import { EligibilityProcessingView } from './components/EligibilityProcessingView';
import { PlanGeneratingView } from './components/PlanGeneratingView';
import { EligibilityScreeningView } from './components/EligibilityScreeningView';
import { RecommendationView } from './components/RecommendationView';
import { SchemeCatalog } from './components/SchemeCatalog';
import { SchemeModal } from './components/SchemeModal';
import { PolicyView } from './components/PolicyView';
import { EndpointSettingsModal } from './components/EndpointSettingsModal';

export default function App() {
  const [currentPage, setCurrentPage] = useState<PageView>('LANDING');
  const [settingsOpen, setSettingsOpen] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(false);
  const [loadingStage, setLoadingStage] = useState<string>('');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [validationError, setValidationError] = useState<string | null>(null);

  // 3-Screen Questionnaire State
  const [questionnaireState, setQuestionnaireState] =
    useState<QuestionnaireState>(INITIAL_QUESTIONNAIRE_STATE);

  // Recommendation State (Phase 4 TOPSIS Ranked Recommendations)
  const [recommendationResult, setRecommendationResult] = useState<CustomerRecommendationView | null>(null);

  // Eligibility Candidate Pool Screening State (Phase 3)
  const [eligibilityResult, setEligibilityResult] = useState<CandidatePoolResult | null>(null);

  // Scheme Explorer State
  const [schemes, setSchemes] = useState<SchemeSummary[]>([]);
  const [selectedScheme, setSelectedScheme] = useState<SchemeSummary | null>(null);

  // Policy Metadata State
  const [policyMeta, setPolicyMeta] = useState<PolicyMetadataResponse | null>(null);

  // Citizen Profile Input (Phase 3: Minimal, clean, no upfront child/tax/sliders)
  const [profile, setProfile] = useState<CitizenProfileInput>({
    age_years: null,
    gender: 'MALE',
    is_resident_indian: true,
    is_rural_resident: false,
    is_income_tax_payer: null,
    annual_income_inr: null,
    occupation_category: null,
    girl_child_age_years: null,
  });

  const [goal, setGoal] = useState<CitizenGoalInput>({
    primary_goal: 'WEALTH_GROWTH',
    target_horizon: 'MEDIUM_TERM',
    approximate_investment_amount: 100000,
    required_liquidity: 'MEDIUM',
    regular_income_desired: false,
  });

  // Load Schemes
  const loadSchemes = async () => {
    try {
      setLoading(true);
      setErrorMessage(null);
      const data = await api.listSchemes();
      setSchemes(data);
    } catch (err: any) {
      setErrorMessage(
        err.message || 'Unable to load postal schemes catalog. Please verify that the local server is running.'
      );
    } finally {
      setLoading(false);
    }
  };

  // Load Policy Metadata
  const loadPolicyMetadata = async () => {
    try {
      setLoading(true);
      setErrorMessage(null);
      const data = await api.getPolicyMetadata();
      setPolicyMeta(data);
    } catch (err: any) {
      setErrorMessage(
        err.message || 'Unable to load policy repository metadata. Please verify that the local server is running.'
      );
    } finally {
      setLoading(false);
    }
  };

  const handleOpenSchemes = () => {
    setCurrentPage('SCHEMES');
    if (schemes.length === 0) {
      loadSchemes();
    }
  };

  const handleOpenPolicy = () => {
    setCurrentPage('POLICY');
    if (!policyMeta) {
      loadPolicyMetadata();
    }
  };

  const handleStartQuestionnaire = () => {
    setErrorMessage(null);
    setValidationError(null);
    setCurrentPage('QUESTIONNAIRE');
  };

  // Phase 3: Evaluate Eligibility via POST /api/eligibility
  const handleCheckEligibility = async () => {
    if (profile.age_years === null || profile.age_years === undefined) {
      setValidationError('Please enter your age to check statutory scheme eligibility.');
      return;
    }
    setValidationError(null);
    setLoading(true);
    setErrorMessage(null);
    setLoadingStage('ELIGIBILITY');

    try {
      const result = await api.evaluateEligibility({ profile });
      setEligibilityResult(result);
      setCurrentPage('SCREENING');
    } catch (err: any) {
      console.error('Eligibility evaluation error:', err);
      setErrorMessage(
        'Something went wrong while checking your options. Please verify the backend service is running and try again.'
      );
    } finally {
      setLoading(false);
      setLoadingStage('');
    }
  };
  void handleCheckEligibility;

  // Update profile attributes inline (e.g., answering conditional prompt or modifying a field)
  const handleUpdateProfileField = async (field: keyof CitizenProfileInput, value: any) => {
    const updatedProfile = { ...profile, [field]: value };
    setProfile(updatedProfile);

    // Live re-evaluate eligibility immediately
    try {
      const result = await api.evaluateEligibility({ profile: updatedProfile });
      setEligibilityResult(result);
    } catch (err: any) {
      setErrorMessage(err.message || 'Unable to update scheme eligibility.');
    }
  };

  // Proceed from 3-Screen Questionnaire directly to Screen 4 (Recommendations)
  const handleQuestionnaireSubmit = async (payload: QuestionnaireSubmitPayload) => {
    setProfile(payload.profile);
    setGoal(payload.goal);
    setLoading(true);
    setErrorMessage(null);
    setLoadingStage('PLAN_GENERATING');

    try {
      const result = await api.getRecommendation({
        profile: payload.profile,
        goal: payload.goal,
        preferences: payload.preferences,
        financial_profile: payload.financial_profile,
      });
      setRecommendationResult(result);
      setCurrentPage('RESULT');
    } catch (err: any) {
      setErrorMessage(
        err.message || 'Unable to compute scheme recommendations. Please verify the backend service is running.'
      );
    } finally {
      setLoading(false);
      setLoadingStage('');
    }
  };

  // Proceed from Candidate Pool Screening to Recommendations
  const handleGetRecommendations = async () => {
    setLoading(true);
    setErrorMessage(null);
    setLoadingStage('Preparing your recommendations...');

    try {
      const result = await api.getRecommendation({
        profile,
        goal,
      });
      setRecommendationResult(result);
      setCurrentPage('RESULT');
    } catch (err: any) {
      setErrorMessage(
        err.message || 'Unable to compute scheme recommendations. Please verify the backend service is running.'
      );
    } finally {
      setLoading(false);
      setLoadingStage('');
    }
  };

  const handleSelectScheme = async (schemeId: string) => {
    try {
      setLoading(true);
      const details = await api.getSchemeDetails(schemeId);
      setSelectedScheme(details);
    } catch (err: any) {
      setErrorMessage(err.message || 'Error fetching scheme details.');
    } finally {
      setLoading(false);
    }
  };

  const [submittingClarification, setSubmittingClarification] = useState<boolean>(false);

  const handleAnswerClarification = async (answer: any, question: ClarifyingQuestion) => {
    setSubmittingClarification(true);
    setErrorMessage(null);

    // Compute patch for questionnaireState based on question metadata
    const patch: Partial<QuestionnaireState> = {};
    const field = question.target_field;
    const qId = question.id;

    if (field === 'has_girl_child' || qId === 'Q_SSA_HAS_GIRL_CHILD') {
      const boolVal = Boolean(answer);
      patch.hasGirlChild = boolVal;
      if (!boolVal) {
        patch.girlChildAge = null;
      }
    } else if (field === 'girl_child_age_years' || qId === 'Q_SSA_GIRL_CHILD_AGE') {
      patch.hasGirlChild = true;
      patch.girlChildAge = Number(answer);
    } else if (field === 'is_retired_vrs_superannuation_55_plus' || qId === 'Q_SCSS_RETIREMENT_STATUS') {
      if (answer === true || answer === 'YES' || answer === 'true') {
        patch.isRetiredVrsSuperannuation = true;
      } else if (answer === false || answer === 'NO' || answer === 'false') {
        patch.isRetiredVrsSuperannuation = false;
      } else {
        patch.isRetiredVrsSuperannuation = 'NOT_SURE';
      }
    } else if (field === 'is_retired_defense_50_plus' || qId === 'Q_SCSS_DEFENSE_RETIREMENT') {
      if (answer === true || answer === 'YES' || answer === 'true') {
        patch.isRetiredDefense = true;
      } else if (answer === false || answer === 'NO' || answer === 'false') {
        patch.isRetiredDefense = false;
      } else {
        patch.isRetiredDefense = 'NOT_SURE';
      }
    } else if (field === 'preferred_duration_years' || field === 'target_horizon' || qId === 'Q_INVESTMENT_HORIZON') {
      let horizon = questionnaireState.comfortableHorizon;
      if (typeof answer === 'string' && ['1_TO_3_YEARS', '3_TO_5_YEARS', '5_TO_10_YEARS', '10_PLUS_YEARS'].includes(answer)) {
        horizon = answer as any;
      } else if (typeof answer === 'number') {
        if (answer <= 3) horizon = '1_TO_3_YEARS';
        else if (answer <= 5) horizon = '3_TO_5_YEARS';
        else if (answer <= 10) horizon = '5_TO_10_YEARS';
        else horizon = '10_PLUS_YEARS';
      }
      patch.comfortableHorizon = horizon;
    } else if (field === 'age_years' || qId === 'Q_CITIZEN_AGE') {
      patch.age = Number(answer);
    } else if (field === 'gender') {
      patch.gender = String(answer) as any;
    } else if (field === 'has_children' || qId === 'Q_HAS_CHILDREN') {
      patch.investingFor = answer ? 'CHILD' : 'MYSELF';
    }

    const updatedState: QuestionnaireState = { ...questionnaireState, ...patch };
    setQuestionnaireState(updatedState);

    // Formulate backend payload preserving all previous state (amount, priorities, horizon)
    const payload = mapQuestionnaireToBackend(updatedState);

    // Directly assign specific field if target_field is present and not covered
    if (field && question.target_model === 'profile') {
      (payload.profile as any)[field] = answer;
    } else if (field && question.target_model === 'goal') {
      (payload.goal as any)[field] = answer;
    }

    try {
      const result = await api.getRecommendation({
        profile: payload.profile,
        goal: payload.goal,
        preferences: payload.preferences,
        financial_profile: payload.financial_profile,
      });
      setRecommendationResult(result);
    } catch (err: any) {
      console.error('Clarification evaluation error:', err);
      setErrorMessage(
        err.message || 'Unable to update recommendations. Please verify the backend service is running.'
      );
    } finally {
      setSubmittingClarification(false);
    }
  };

  return (
    <div className="app-root">
      {/* Top Header & Brand Navbar */}
      <Navbar
        currentPage={currentPage}
        onNavigate={(page) => {
          if (page === 'SCHEMES') handleOpenSchemes();
          else if (page === 'POLICY') handleOpenPolicy();
          else setCurrentPage(page);
        }}
        onStartQuestionnaire={handleStartQuestionnaire}
        onOpenSettings={() => setSettingsOpen(true)}
      />

      <EndpointSettingsModal isOpen={settingsOpen} onClose={() => setSettingsOpen(false)} />

      {/* Main Container */}
      <main id="main-content" className="main-container">
        {errorMessage && (
          <div className="state-box error" style={{ marginBottom: '1.5rem', textAlign: 'left' }} role="alert">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
              <div>
                <div style={{ fontWeight: 800, color: 'var(--error-color)', marginBottom: '0.25rem' }}>
                  Unable to Complete Request
                </div>
                <div style={{ fontSize: '0.9rem', color: 'var(--text-muted)' }}>{errorMessage}</div>
              </div>
              <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                {currentPage === 'QUESTIONNAIRE' && (
                  <button
                    type="button"
                    className="dn-btn-primary"
                    style={{ padding: '0.35rem 0.9rem', fontSize: '0.85rem', minHeight: '34px' }}
                    onClick={() => handleQuestionnaireSubmit(mapQuestionnaireToBackend(questionnaireState))}
                  >
                    Try Again
                  </button>
                )}
                {currentPage === 'SCREENING' && (
                  <button
                    type="button"
                    className="dn-btn-primary"
                    style={{ padding: '0.35rem 0.9rem', fontSize: '0.85rem', minHeight: '34px' }}
                    onClick={handleGetRecommendations}
                  >
                    Try Again
                  </button>
                )}
                <button
                  type="button"
                  className="dn-btn-secondary"
                  style={{ padding: '0.35rem 0.8rem', fontSize: '0.85rem', minHeight: '34px' }}
                  onClick={() => setErrorMessage(null)}
                >
                  Dismiss
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Stage 3: Truthful Eligibility Processing View */}
        {loading && loadingStage === 'ELIGIBILITY' && (
          <EligibilityProcessingView
            onCancel={() => {
              setLoading(false);
              setLoadingStage('');
            }}
          />
        )}

        {/* Step 6: Meaningful Multi-Step Plan Generating Processing View */}
        {loading && loadingStage === 'PLAN_GENERATING' && (
          <PlanGeneratingView
            onCancel={() => {
              setLoading(false);
              setLoadingStage('');
            }}
          />
        )}

        {/* Dynamic Loading Overlay for Other Operations */}
        {loading && loadingStage && loadingStage !== 'ELIGIBILITY' && loadingStage !== 'PLAN_GENERATING' && (
          <div className="loading-box" role="status" aria-live="polite">
            <div className="loading-spinner" aria-hidden="true" />
            <div className="loading-title">Analyzing Postal Schemes...</div>
            <div className="loading-subtext">{loadingStage}</div>
          </div>
        )}

        {/* 1. LANDING PAGE */}
        {currentPage === 'LANDING' && (
          <LandingPage
            onStartQuestionnaire={handleStartQuestionnaire}
            onExploreSchemes={handleOpenSchemes}
          />
        )}

        {/* 2. STAGE 2: 3-SCREEN QUESTIONNAIRE WIZARD */}
        {currentPage === 'QUESTIONNAIRE' && !loading && (
          <QuestionnaireWizard
            state={questionnaireState}
            onChangeState={(patch) =>
              setQuestionnaireState((prev) => ({ ...prev, ...patch }))
            }
            onSubmit={handleQuestionnaireSubmit}
            onCancel={() => setCurrentPage('LANDING')}
            loading={loading}
            validationError={validationError}
            setValidationError={setValidationError}
          />
        )}

        {/* 3. PHASE 3: PROGRESSIVE ELIGIBILITY SCREENING */}
        {currentPage === 'SCREENING' && eligibilityResult && !loading && (
          <EligibilityScreeningView
            result={eligibilityResult}
            profile={profile}
            onUpdateProfileField={handleUpdateProfileField}
            onEditProfile={() => setCurrentPage('QUESTIONNAIRE')}
            onSelectScheme={handleSelectScheme}
            onExploreSchemes={handleOpenSchemes}
            onProceedToRecommendations={handleGetRecommendations}
          />
        )}

        {/* 4. RECOMMENDATION RESULTS (STAGE 4) */}
        {currentPage === 'RESULT' && recommendationResult && !loading && (
          <>
            <RecommendationView
              result={recommendationResult}
              userProfile={questionnaireState}
              onResetQuestionnaire={handleStartQuestionnaire}
              onOpenSchemes={handleOpenSchemes}
              onSelectScheme={handleSelectScheme}
              onAnswerClarification={handleAnswerClarification}
              isSubmittingClarification={submittingClarification}
            />
            {selectedScheme && (
              <SchemeModal
                scheme={selectedScheme}
                onClose={() => setSelectedScheme(null)}
              />
            )}
          </>
        )}

        {/* 5. SCHEME EXPLORER */}
        {currentPage === 'SCHEMES' && !loading && (
          <SchemeCatalog
            schemes={schemes}
            loading={loading}
            selectedScheme={selectedScheme}
            onSelectScheme={handleSelectScheme}
            onCloseModal={() => setSelectedScheme(null)}
            onStartQuestionnaire={handleStartQuestionnaire}
          />
        )}

        {/* 6. POLICY & GAZETTE INFORMATION */}
        {currentPage === 'POLICY' && !loading && (
          <PolicyView
            policyMeta={policyMeta}
            loading={loading}
          />
        )}
      </main>

      {/* Footer */}
      <footer className="app-footer" role="contentinfo">
        <div style={{ maxWidth: '1220px', margin: '0 auto' }}>
          <div>
            <strong>Dak Nivesh</strong> — Independent Decision Support Platform for Indian Postal Schemes
          </div>
          <div className="app-footer-disclaimer">
            Dak Nivesh is an independent decision-support platform and is not an official Government of India or Department of Posts portal. No official government affiliation or endorsement is implied. Please verify official scheme rules, deposit limits, interest rates, account opening forms, and KYC guidelines with official Gazette notifications or at your nearest Branch Post Office.
          </div>
        </div>
      </footer>
    </div>
  );
}
