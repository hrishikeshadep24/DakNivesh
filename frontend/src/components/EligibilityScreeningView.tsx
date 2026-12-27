import React, { useState } from 'react';
import type { CandidatePoolResult, CitizenProfileInput } from '../services/api';
import {
  CheckCircle2,
  ArrowRight,
  Edit3,
  HelpCircle,
  ChevronDown,
  ChevronUp,
  FileCheck,
  ShieldAlert,
} from 'lucide-react';

interface ScreeningViewProps {
  result: CandidatePoolResult;
  profile: CitizenProfileInput;
  onEditProfile: () => void;
  onUpdateProfileField: (field: keyof CitizenProfileInput, value: any) => void;
  onProceedToRecommendations?: () => void;
  onExploreSchemes?: () => void;
  onSelectScheme?: (schemeId: string) => void;
  loading?: boolean;
}

export const EligibilityScreeningView: React.FC<ScreeningViewProps> = ({
  result,
  profile,
  onEditProfile,
  onUpdateProfileField,
  onProceedToRecommendations,
  loading = false,
}) => {
  const [showCategoryBreakdown, setShowCategoryBreakdown] = useState<boolean>(false);
  const [tempGirlAge, setTempGirlAge] = useState<string>('');
  const [skippedCards, setSkippedCards] = useState<Record<string, boolean>>({});

  const eligibleCount = result.eligible_schemes?.length ?? 0;
  const confirmedCount = result.confirmed_eligible_schemes?.length ?? 0;
  const provisionalCount = result.provisionally_eligible_schemes?.length ?? 0;
  const unknownCount = result.unknown_schemes?.length ?? 0;
  const ineligibleCount = result.ineligible_schemes?.length ?? 0;
  const totalEvaluated = result.total_schemes_evaluated ?? 27;

  const handleSkip = (key: string) => {
    setSkippedCards((prev) => ({ ...prev, [key]: true }));
  };

  // Determine if specific conditional questions apply to unlock additional schemes
  const isSsaUnknown =
    result.unknown_schemes?.some((s) => s.scheme_id === 'PO_SSA') && !skippedCards['SSA'];
  const isApyUnknown =
    result.unknown_schemes?.some((s) => s.scheme_id === 'SOC_SEC_APY' || s.scheme_id === 'APY') &&
    !skippedCards['APY'];
  const isBjbUnknown =
    result.unknown_schemes?.some((s) => s.scheme_id === 'PLI_BAL_JEEVAN_BIMA') && !skippedCards['BJB'];

  const hasPendingOptionalDetails = isSsaUnknown || isApyUnknown || isBjbUnknown;

  // Case 1: Ineligible State (0 eligible schemes)
  if (eligibleCount === 0 && unknownCount === 0) {
    return (
      <div className="dn-wizard-container dn-animate-in">
        <div className="dn-question-card" style={{ textAlign: 'center', padding: 'clamp(2rem, 5vw, 3rem)' }}>
          <div
            style={{
              width: '56px',
              height: '56px',
              borderRadius: 'var(--radius-full)',
              background: 'var(--dn-cream)',
              color: 'var(--dn-burgundy)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              margin: '0 auto var(--space-4) auto',
            }}
            aria-hidden="true"
          >
            <ShieldAlert size={32} />
          </div>

          <h2 className="dn-question-title" style={{ fontSize: '1.5rem', marginBottom: '0.5rem' }}>
            These schemes aren't available for your current profile
          </h2>
          <p className="dn-question-subtitle" style={{ maxWidth: '520px', margin: '0 auto var(--space-6) auto' }}>
            Based on the statutory criteria set by the Government of India, none of the 27 postal schemes match your provided age or profile details.
          </p>

          {result.ineligible_schemes?.length > 0 && result.ineligible_schemes[0]?.reasons?.length > 0 && (
            <div
              style={{
                background: 'var(--dn-cream-surface)',
                border: '1px solid var(--dn-cream-border)',
                borderRadius: 'var(--radius-md)',
                padding: '1rem 1.25rem',
                maxWidth: '480px',
                margin: '0 auto var(--space-6) auto',
                textAlign: 'left',
                fontSize: '0.88rem',
                color: 'var(--dn-slate)',
              }}
            >
              <div style={{ fontWeight: 700, color: 'var(--dn-navy)', marginBottom: '0.35rem' }}>
                Statutory criteria noted:
              </div>
              <ul style={{ margin: 0, paddingLeft: '1.25rem' }}>
                {result.ineligible_schemes[0].reasons.slice(0, 3).map((r, i) => (
                  <li key={i} style={{ marginBottom: '0.25rem' }}>
                    {r}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div style={{ display: 'flex', justifyContent: 'center', gap: '1rem', flexWrap: 'wrap' }}>
            <button type="button" className="dn-btn-primary dn-btn-lg" onClick={onEditProfile}>
              <Edit3 size={16} /> Review Your Answers
            </button>
          </div>
        </div>
      </div>
    );
  }

  // Case 2: Standard Success State (Schemes Eligible)
  return (
    <div className="dn-wizard-container dn-animate-in">
      <div className="dn-eligibility-result-card">
        {/* Header Badge */}
        <div className="dn-eligibility-badge">
          <FileCheck size={14} /> Phase 3 • Statutory Eligibility Checked
        </div>

        {/* Headline */}
        <h2 className="dn-eligibility-headline">Your eligible options</h2>
        <p className="dn-eligibility-subheadline">
          <strong>{eligibleCount} schemes</strong> currently match your basic eligibility information out of {totalEvaluated} verified Government of India postal schemes.
        </p>

        {/* Dynamic Metric Chips (Strictly from Backend API) */}
        <div className="dn-eligibility-stat-pills" role="status" aria-label="Eligibility Breakdown">
          <div className="dn-eligibility-stat-pill confirmed">
            <CheckCircle2 size={16} color="#166534" />
            <span>
              <strong>{confirmedCount}</strong> Confirmed Eligible
            </span>
          </div>

          {provisionalCount > 0 && (
            <div className="dn-eligibility-stat-pill provisional">
              <span className="dn-dot-gold" />
              <span>
                <strong>{provisionalCount}</strong> Open with Standard KYC
              </span>
            </div>
          )}

          {unknownCount > 0 && (
            <div className="dn-eligibility-stat-pill unknown">
              <HelpCircle size={15} color="var(--dn-slate)" />
              <span>
                <strong>{unknownCount}</strong> Needs Details
              </span>
            </div>
          )}

          {ineligibleCount > 0 && (
            <div className="dn-eligibility-stat-pill ineligible">
              <span className="dn-dot-gray" />
              <span>
                <strong>{ineligibleCount}</strong> Not Applicable
              </span>
            </div>
          )}
        </div>

        {/* Profile Snapshot Bar */}
        <div className="dn-eligibility-profile-summary">
          <span className="dn-summary-label">Profile snapshot:</span>
          <span>Age {profile.age_years ?? 'Unspecified'}</span>
          <span className="dn-summary-sep">•</span>
          <span>{profile.is_rural_resident ? 'Rural / Village Area' : 'Urban / City Area'}</span>
          {profile.occupation_category && (
            <>
              <span className="dn-summary-sep">•</span>
              <span>{profile.occupation_category.replace('_', ' ')}</span>
            </>
          )}
        </div>

        {/* Optional Contextual Details for Specific Schemes */}
        {hasPendingOptionalDetails && (
          <div className="dn-optional-details-box">
            <div className="dn-optional-details-header">
              <span style={{ fontSize: '1rem' }}>⚡</span>
              <div>
                <div style={{ fontWeight: 700, fontSize: '0.92rem', color: 'var(--dn-navy)' }}>
                  Optional details for additional schemes
                </div>
                <div style={{ fontSize: '0.82rem', color: 'var(--dn-slate)' }}>
                  Some additional details may help us determine eligibility for more schemes. You can skip them and continue with the schemes already confirmed from your information.
                </div>
              </div>
            </div>

            {/* Sukanya Samriddhi Prompt */}
            {isSsaUnknown && (
              <div className="dn-conditional-prompt-card">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '0.4rem' }}>
                  <span style={{ fontWeight: 750, fontSize: '0.85rem', color: 'var(--dn-burgundy)' }}>
                    Sukanya Samriddhi Account (SSA)
                  </span>
                  <button type="button" className="dn-link-skip" onClick={() => handleSkip('SSA')}>
                    Skip
                  </button>
                </div>
                <p style={{ fontSize: '0.84rem', color: 'var(--dn-navy)', margin: '0 0 0.5rem 0' }}>
                  Do you have a girl child aged 10 or younger?
                </p>
                <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                  <input
                    type="number"
                    min={0}
                    max={10}
                    placeholder="Daughter age (0-10)"
                    value={tempGirlAge}
                    onChange={(e) => setTempGirlAge(e.target.value)}
                    className="dn-age-input"
                    style={{ width: '130px', fontSize: '0.9rem', padding: '0.35rem 0.6rem' }}
                  />
                  <button
                    type="button"
                    className="dn-btn-primary"
                    style={{ fontSize: '0.82rem', padding: '0.4rem 0.8rem', minHeight: '34px' }}
                    onClick={() => {
                      const parsed = parseInt(tempGirlAge, 10);
                      if (!isNaN(parsed) && parsed >= 0 && parsed <= 10) {
                        onUpdateProfileField('girl_child_age_years', parsed);
                      }
                    }}
                  >
                    Save
                  </button>
                </div>
              </div>
            )}

            {/* Atal Pension Yojana Prompt */}
            {isApyUnknown && (
              <div className="dn-conditional-prompt-card">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '0.4rem' }}>
                  <span style={{ fontWeight: 750, fontSize: '0.85rem', color: 'var(--dn-navy)' }}>
                    Atal Pension Yojana (APY)
                  </span>
                  <button type="button" className="dn-link-skip" onClick={() => handleSkip('APY')}>
                    Skip
                  </button>
                </div>
                <p style={{ fontSize: '0.84rem', color: 'var(--dn-navy)', margin: '0 0 0.5rem 0' }}>
                  Under statutory rules, income tax payers cannot open new APY accounts. Do you pay income tax?
                </p>
                <div style={{ display: 'flex', gap: '0.5rem' }}>
                  <button
                    type="button"
                    className="dn-btn-secondary"
                    style={{ fontSize: '0.82rem', padding: '0.35rem 0.8rem', minHeight: '32px' }}
                    onClick={() => onUpdateProfileField('is_income_tax_payer', false)}
                  >
                    No (Non-Taxpayer)
                  </button>
                  <button
                    type="button"
                    className="dn-btn-secondary"
                    style={{ fontSize: '0.82rem', padding: '0.35rem 0.8rem', minHeight: '32px' }}
                    onClick={() => onUpdateProfileField('is_income_tax_payer', true)}
                  >
                    Yes (Taxpayer)
                  </button>
                </div>
              </div>
            )}

            {/* Bal Jeevan Bima Prompt */}
            {isBjbUnknown && (
              <div className="dn-conditional-prompt-card">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '0.4rem' }}>
                  <span style={{ fontWeight: 750, fontSize: '0.85rem', color: 'var(--dn-navy)' }}>
                    Bal Jeevan Bima (Child Life Insurance)
                  </span>
                  <button type="button" className="dn-link-skip" onClick={() => handleSkip('BJB')}>
                    Skip
                  </button>
                </div>
                <p style={{ fontSize: '0.84rem', color: 'var(--dn-navy)', margin: '0 0 0.5rem 0' }}>
                  Provides life insurance cover for a dependent child aged 5 to 20. Do you have an eligible child?
                </p>
                <div style={{ display: 'flex', gap: '0.5rem' }}>
                  <button
                    type="button"
                    className="dn-btn-secondary"
                    style={{ fontSize: '0.82rem', padding: '0.35rem 0.8rem', minHeight: '32px' }}
                    onClick={() => onUpdateProfileField('child_age_years', 10)}
                  >
                    Yes, child aged 5–20
                  </button>
                  <button
                    type="button"
                    className="dn-btn-secondary"
                    style={{ fontSize: '0.82rem', padding: '0.35rem 0.8rem', minHeight: '32px' }}
                    onClick={() => {
                      onUpdateProfileField('has_children', false);
                      handleSkip('BJB');
                    }}
                  >
                    No
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Optional Scheme Categories Breakdown Expander */}
        <div style={{ marginBottom: '1.75rem' }}>
          <button
            type="button"
            className="dn-expander-toggle"
            onClick={() => setShowCategoryBreakdown(!showCategoryBreakdown)}
            aria-expanded={showCategoryBreakdown}
          >
            <span>Overview of eligible categories</span>
            {showCategoryBreakdown ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
          </button>

          {showCategoryBreakdown && (
            <div className="dn-category-breakdown-box dn-animate-in">
              <div className="dn-category-row">
                <span className="dn-cat-name">🏦 Postal Savings & Term Deposits</span>
                <span className="dn-cat-status confirmed">Eligible</span>
              </div>
              <div className="dn-category-row">
                <span className="dn-cat-name">🛡️ Postal Life Insurance (PLI / RPLI)</span>
                <span className="dn-cat-status confirmed">
                  {profile.is_rural_resident ? 'RPLI Unlocked' : 'Verified'}
                </span>
              </div>
              <div className="dn-category-row">
                <span className="dn-cat-name">🤝 Social Security & Pension Schemes</span>
                <span className="dn-cat-status provisional">Age Evaluated</span>
              </div>
              <p style={{ fontSize: '0.8rem', color: 'var(--dn-slate)', margin: '0.75rem 0 0 0', lineHeight: 1.45 }}>
                ℹ️ In the next step, eligible schemes are matched against your stated goals, time horizon, and liquidity priorities.
              </p>
            </div>
          )}
        </div>

        {/* Primary Action Buttons */}
        <div className="dn-wizard-nav" style={{ marginTop: '0.5rem' }}>
          <button
            type="button"
            className="dn-btn-secondary"
            onClick={onEditProfile}
            disabled={loading}
          >
            <Edit3 size={15} /> Edit Information
          </button>

          {onProceedToRecommendations && (
            <button
              type="button"
              className="dn-btn-primary dn-btn-lg"
              onClick={onProceedToRecommendations}
              disabled={loading}
              style={{ minWidth: '220px' }}
            >
              {loading ? (
                'Preparing recommendations...'
              ) : (
                <>
                  Continue to your recommendations <ArrowRight size={18} />
                </>
              )}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
