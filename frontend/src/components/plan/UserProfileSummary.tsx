import React from 'react';
import type { QuestionnaireState } from '../../types/questionnaire';
import { formatIndianCurrency } from '../../utils/indianCurrency';
import { User, Edit3, Briefcase, Heart, Calendar, Target, Shield } from 'lucide-react';

interface UserProfileSummaryProps {
  userProfile?: QuestionnaireState | null;
  totalInvestment: number;
  onEditParameters?: () => void;
}

const HUMAN_PURPOSE_MAP: Record<string, string> = {
  MYSELF: 'Myself (Personal Growth)',
  CHILD: 'Child / Daughter / Son',
  FAMILY: 'Family Security',
  SENIOR: 'Senior Citizen Care',
};

const HUMAN_EMPLOYMENT_MAP: Record<string, string> = {
  SALARIED: 'Salaried Professional',
  GOVERNMENT: 'Government Employee',
  BUSINESS: 'Business / Self-Employed',
  STUDENT: 'Student',
  HOMEMAKER: 'Homemaker',
  RETIRED: 'Senior / Retired',
  PRIVATE: 'Private Sector',
  OTHER: 'General Citizen',
};

const HUMAN_HORIZON_MAP: Record<string, string> = {
  '1_TO_3_YEARS': 'Short-Term (1–3 Years)',
  '3_TO_5_YEARS': 'Medium-Term (3–5 Years)',
  '5_TO_10_YEARS': 'Long-Term (5–10 Years)',
  '10_PLUS_YEARS': 'Long-Term (10+ Years)',
};

const HUMAN_PRIORITY_MAP: Record<string, string> = {
  SAFETY: 'Maximum Safety',
  HIGHER_RETURNS: 'Higher Returns',
  TAX_BENEFITS: 'Tax Benefits (80C)',
  EASY_ACCESS: 'Liquid Access',
  REGULAR_INCOME: 'Regular Income',
  LONG_TERM_GROWTH: 'Long-Term Growth',
  CHILD_FUTURE: "Child's Future",
  PREDICTABLE_RETURNS: 'Predictable Returns',
  safety: 'Maximum Safety',
  higher_returns: 'Higher Returns',
  tax_benefits: 'Tax Benefits (80C)',
  easy_access: 'Liquid Access',
  regular_income: 'Regular Income',
  long_term_growth: 'Long-Term Growth',
  growth: 'Long-Term Growth',
  returns: 'Higher Returns',
  liquidity: 'Liquid Access',
};

export const UserProfileSummary: React.FC<UserProfileSummaryProps> = ({
  userProfile,
  totalInvestment,
  onEditParameters,
}) => {
  if (!userProfile) return null;

  const ageDisplay = userProfile.age ? `${userProfile.age} Years` : 'Not specified';
  const purposeDisplay = userProfile.hasGirlChild
    ? `Daughter (Age ${userProfile.girlChildAge || 'Minor'})`
    : userProfile.investingFor
    ? HUMAN_PURPOSE_MAP[userProfile.investingFor] || userProfile.investingFor
    : 'Personal Wealth';

  let employmentDisplay = userProfile.employmentSector
    ? HUMAN_EMPLOYMENT_MAP[userProfile.employmentSector.toUpperCase()] || userProfile.employmentSector
    : 'Citizen';
  if (userProfile.employmentSector === 'RETIRED') {
    if (userProfile.isRetiredVrsSuperannuation) {
      employmentDisplay = 'Retired (Superannuation / VRS)';
    } else if (userProfile.isRetiredDefense) {
      employmentDisplay = 'Retired (Defense)';
    }
  }

  const horizonDisplay = userProfile.comfortableHorizon
    ? HUMAN_HORIZON_MAP[userProfile.comfortableHorizon] || userProfile.comfortableHorizon
    : 'Multi-Year Growth';

  const prioritiesList = (userProfile.orderedPriorities || userProfile.selectedPriorities || [])
    .map((p) => HUMAN_PRIORITY_MAP[p] || p)
    .slice(0, 3);

  return (
    <div className="dn-profile-summary-card" role="region" aria-label="Your Profile Summary">
      <div className="dn-profile-summary-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <User size={18} color="var(--dn-red)" />
          <h3 style={{ margin: 0, fontSize: '0.95rem', fontWeight: 800, color: 'var(--dn-navy)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
            Your Profile & Situation
          </h3>
        </div>
        {onEditParameters && (
          <button
            type="button"
            className="dn-btn-text"
            onClick={onEditParameters}
            style={{ fontSize: '0.8rem', color: 'var(--dn-navy)', display: 'flex', alignItems: 'center', gap: '0.3rem', cursor: 'pointer' }}
          >
            <Edit3 size={13} /> Edit Parameters
          </button>
        )}
      </div>

      <div className="dn-profile-summary-grid">
        <div className="dn-profile-item">
          <div className="dn-profile-item-label">
            <Calendar size={13} style={{ display: 'inline', marginRight: '4px' }} /> Age
          </div>
          <div className="dn-profile-item-value">{ageDisplay}</div>
        </div>

        <div className="dn-profile-item">
          <div className="dn-profile-item-label">
            <Briefcase size={13} style={{ display: 'inline', marginRight: '4px' }} /> Employment
          </div>
          <div className="dn-profile-item-value">{employmentDisplay}</div>
        </div>

        <div className="dn-profile-item">
          <div className="dn-profile-item-label">
            <Heart size={13} style={{ display: 'inline', marginRight: '4px' }} /> Investing For
          </div>
          <div className="dn-profile-item-value">{purposeDisplay}</div>
        </div>

        <div className="dn-profile-item">
          <div className="dn-profile-item-label">
            <Target size={13} style={{ display: 'inline', marginRight: '4px' }} /> Investment Amount
          </div>
          <div className="dn-profile-item-value primary">
            ₹{formatIndianCurrency(totalInvestment)}
          </div>
        </div>

        <div className="dn-profile-item">
          <div className="dn-profile-item-label">
            <Calendar size={13} style={{ display: 'inline', marginRight: '4px' }} /> Investment Horizon
          </div>
          <div className="dn-profile-item-value">{horizonDisplay}</div>
        </div>

        <div className="dn-profile-item">
          <div className="dn-profile-item-label">
            <Shield size={13} style={{ display: 'inline', marginRight: '4px' }} /> Key Priorities
          </div>
          <div className="dn-profile-item-value priorities">
            {prioritiesList.length > 0 ? prioritiesList.join(' • ') : 'Growth • Safety'}
          </div>
        </div>
      </div>
    </div>
  );
};
