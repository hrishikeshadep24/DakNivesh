import React, { useEffect } from 'react';
import type { SchemeSummary } from '../services/api';
import {
  Clock,
  Lock,
  Percent,
  TrendingUp,
  Shield,
  ArrowRight,
  AlertTriangle,
} from 'lucide-react';

interface SchemeModalProps {
  scheme: SchemeSummary | null;
  onClose: () => void;
  onStartQuestionnaire?: () => void;
}

const getSchemeBackingInfo = (schemeId: string) => {
  if (schemeId.startsWith('PO_')) {
    return {
      title: 'Consolidated Fund of India (Sovereign Guarantee)',
      desc: 'All Post Office small savings deposit schemes are backed by the sovereign guarantee of the Government of India under Ministry of Finance statutory rules. Zero commercial default risk.',
      entity: 'Ministry of Finance & Department of Posts',
      classification: 'Statutory Small Savings Scheme',
    };
  }
  if (schemeId.startsWith('PLI_')) {
    return {
      title: 'Postal Life Insurance Fund (Department of Posts)',
      desc: 'Administered under the Post Office Life Insurance Rules, 2011. Life cover and actuarial bonuses are backed by the Postal Life Insurance Fund, Government of India.',
      entity: 'Department of Posts, Ministry of Communications',
      classification: 'Central Government Life Insurance',
    };
  }
  if (schemeId.startsWith('RPLI_')) {
    return {
      title: 'Rural Postal Life Insurance Fund (Department of Posts)',
      desc: 'Formulated following the Malhotra Committee recommendations (1993) to extend life cover to rural residents. Administered by Department of Posts.',
      entity: 'Department of Posts, Ministry of Communications',
      classification: 'Rural Postal Life Insurance',
    };
  }
  if (schemeId === 'SOC_SEC_APY') {
    return {
      title: 'Government of India Guaranteed Pension (PFRDA)',
      desc: 'Administered under statutory Central Government scheme guidelines. Minimum monthly pension is guaranteed by the Government of India.',
      entity: 'Ministry of Finance & PFRDA',
      classification: 'Central Government Guaranteed Pension',
    };
  }
  return {
    title: 'Central Government Social Security Scheme',
    desc: 'Statutory social security insurance scheme administered under Central Government guidelines through postal and banking networks.',
    entity: 'Ministry of Finance & Department of Posts',
    classification: 'Central Social Security Scheme',
  };
};

const getSchemeCategoryBadge = (schemeId: string) => {
  if (schemeId.startsWith('PLI_')) {
    return {
      label: 'Postal Life Insurance (PLI)',
      badgeClass: 'dn-badge-pli',
      icon: '🛡️',
      type: 'LIFE_INSURANCE',
    };
  }
  if (schemeId.startsWith('RPLI_')) {
    return {
      label: 'Rural Postal Life Insurance (RPLI)',
      badgeClass: 'dn-badge-rpli',
      icon: '🌾',
      type: 'RURAL_INSURANCE',
    };
  }
  if (schemeId.startsWith('SOC_SEC_')) {
    return {
      label: 'Social Security & Pension',
      badgeClass: 'dn-badge-socsec',
      icon: '🏛️',
      type: 'SOCIAL_SECURITY',
    };
  }
  return {
    label: 'Postal Savings & Deposit',
    badgeClass: 'dn-badge-savings',
    icon: '💰',
    type: 'SAVINGS_DEPOSIT',
  };
};

const getSchemePlainDescription = (scheme: SchemeSummary): string => {
  const id = scheme.scheme_id;
  if (id === 'PO_PPF') return 'Public Provident Fund (PPF) is a 15-year statutory long-term savings instrument backed by the Government of India, featuring annual compounding interest and tax-free maturity under Section 80C.';
  if (id === 'PO_SCSS') return 'Senior Citizen Savings Scheme (SCSS) is a sovereign savings instrument designed for citizens aged 60 and above, providing quarterly interest payouts with complete capital safety.';
  if (id === 'PO_SSA') return 'Sukanya Samriddhi Account (SSA) is a sovereign welfare deposit programme for a girl child under 10 years of age, offering the highest postal interest rate and Section 80C tax exemption.';
  if (id === 'PO_NSC') return 'National Savings Certificate (VIII Issue) is a 5-year fixed-term sovereign deposit with guaranteed interest compounding annually and paid out on maturity.';
  if (id === 'PO_KVP') return 'Kisan Vikas Patra is a statutory certificate designed to double the invested principal over a fixed tenure determined by the Ministry of Finance.';
  if (id === 'PO_MIS') return 'Monthly Income Scheme (MIS) is a 5-year deposit that distributes interest on a monthly basis directly to the depositor\'s savings account.';
  if (id.startsWith('PO_TD_')) return `Post Office Time Deposit (${scheme.statutory_tenure_years || 1}-Year) is a fixed-term sovereign deposit offering guaranteed interest compounded quarterly and payable annually.`;
  if (id === 'PO_RD') return '5-Year Post Office Recurring Deposit Account is a systematic monthly savings scheme with sovereign-backed quarterly compounding.';
  if (id === 'PO_SB') return 'Post Office Savings Account is a basic liquid savings facility offering nominal interest and checkbook/ATM access at Post Office branches.';
  if (id === 'PLI_SURAKSHA') return 'Whole Life Assurance (Suraksha) is a Postal Life Insurance policy providing life cover up to age 80 with high actuarial bonus payouts on death or maturity.';
  if (id === 'PLI_SUVIDHA') return 'Convertible Whole Life Assurance (Suvidha) allows policyholders to convert their whole life policy into an Endowment Assurance after 5 years.';
  if (id === 'PLI_SANTOSH') return 'Endowment Assurance (Santosh) provides life cover with guaranteed sum assured and actuarial bonuses payable at a predetermined maturity age or upon death.';
  if (id === 'PLI_SUMANGAL') return 'Anticipated Endowment Assurance (Sumangal) is a money-back life insurance policy with periodic survival benefit payouts and life cover.';
  if (id === 'PLI_YUGAL_SURAKSHA') return 'Joint Life Assurance (Yugal Suraksha) covers both spouses under a single policy with life cover and actuarial bonus payouts.';
  if (id === 'PLI_BAL_JEEVAN_BIMA') return 'Children Policy (Bal Jeevan Bima) provides life insurance cover for children of existing PLI policyholders.';
  if (id === 'RPLI_GRAM_SURAKSHA') return 'Whole Life Assurance (Gram Suraksha) provides life cover for rural residents up to age 80 with annual actuarial bonuses.';
  if (id === 'RPLI_GRAM_SUVIDHA') return 'Convertible Whole Life Assurance (Gram Suvidha) offers rural residents whole life protection with an option to convert to endowment assurance.';
  if (id === 'RPLI_GRAM_SANTOSH') return 'Endowment Assurance (Gram Santosh) provides rural citizens with guaranteed life coverage and accrued bonuses upon maturity.';
  if (id === 'RPLI_GRAM_SUMANGAL') return 'Anticipated Endowment Assurance (Gram Sumangal) is a rural money-back policy offering periodic cash returns and full life cover.';
  if (id === 'RPLI_GRAM_PRIYA') return '10-Year Rural PLI (Gram Priya) provides life insurance coverage for 10 years with survival returns after 4, 7, and 10 years.';
  if (id === 'RPLI_BAL_JEEVAN_BIMA') return 'Rural Children Policy (Bal Jeevan Bima) provides life insurance cover for children of rural policyholders.';
  if (id === 'SOC_SEC_APY') return 'Atal Pension Yojana is a Government of India guaranteed pension scheme for unorganized sector citizens aged 18-40, providing monthly pensions of ₹1,000 to ₹5,000 from age 60.';
  if (id === 'SOC_SEC_PMJJBY') return 'Pradhan Mantri Jeevan Jyoti Bima Yojana is a central life insurance scheme providing ₹2 Lakhs life cover for any cause of death at a nominal annual premium.';
  if (id === 'SOC_SEC_PMSBY') return 'Pradhan Mantri Suraksha Bima Yojana is a central accident insurance scheme providing ₹2 Lakhs accidental death/disability cover at a nominal annual premium.';
  return `${scheme.scheme_name} is a verified statutory postal scheme administered under Government of India guidelines.`;
};

const getGoalReadableText = (goal: string): string => {
  switch (goal) {
    case 'WEALTH_GROWTH': return 'Long-term wealth compounding and growth';
    case 'RETIREMENT': return 'Retirement planning and long-term pension security';
    case 'CHILD_EDUCATION': return 'Dedicated savings for child education or daughter\'s future';
    case 'REGULAR_INCOME': return 'Dependable monthly or quarterly income payouts';
    case 'TAX_SAVING': return 'Tax saving under Section 80C (Old Tax Regime)';
    case 'SAFE_CAPITAL_PRESERVATION': return '100% sovereign capital safety and preservation';
    case 'EMERGENCY_SAVINGS': return 'Accessible emergency parking with capital security';
    case 'LIFE_INSURANCE': return 'Affordable life insurance protection with bonus';
    default: return goal.replace(/_/g, ' ').toLowerCase();
  }
};

export const SchemeModal: React.FC<SchemeModalProps> = ({ scheme, onClose, onStartQuestionnaire }) => {
  // Listen for Escape key
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onClose]);

  if (!scheme) return null;

  const backing = getSchemeBackingInfo(scheme.scheme_id);
  const categoryBadge = getSchemeCategoryBadge(scheme.scheme_id);
  const isInsurance = scheme.scheme_id.startsWith('PLI_') || scheme.scheme_id.startsWith('RPLI_');
  const isApy = scheme.scheme_id === 'SOC_SEC_APY';
  const isRiskOnly = scheme.scheme_id === 'SOC_SEC_PMJJBY' || scheme.scheme_id === 'SOC_SEC_PMSBY';

  return (
    <div
      className="modal-overlay"
      onClick={onClose}
      role="presentation"
    >
      <div
        className="dn-modal-card"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
        aria-labelledby="modal-scheme-title"
      >
        {/* Header Bar */}
        <div className="dn-modal-header">
          <div className="dn-modal-header-meta">
            <span className={`dn-cat-badge ${categoryBadge.badgeClass}`}>
              {categoryBadge.icon} {categoryBadge.label}
            </span>
            <span className="dn-modal-source-tag">
              Source/provenance information available in the scheme record
            </span>
          </div>
          <button
            type="button"
            className="modal-close"
            onClick={onClose}
            aria-label="Close scheme details"
          >
            ✕
          </button>
        </div>

        {/* Title Section */}
        <div className="dn-modal-title-box">
          <h2 id="modal-scheme-title" className="dn-modal-title">
            {scheme.scheme_name}
          </h2>
          <p className="dn-modal-subtitle">
            {backing.entity} • {backing.classification}
          </p>
        </div>

        {/* Modal Scrollable Body */}
        <div className="dn-modal-body">
          {/* 1. What is this? */}
          <div className="dn-modal-section">
            <h3 className="dn-modal-section-title">What is this scheme?</h3>
            <p className="dn-modal-section-text">
              {getSchemePlainDescription(scheme)}
            </p>
          </div>

          {/* 2. Who may find this useful */}
          {scheme.primary_goals && scheme.primary_goals.length > 0 && (
            <div className="dn-modal-section">
              <h3 className="dn-modal-section-title">Who may find this useful</h3>
              <p className="dn-modal-section-subtitle">
                Based on statutory parameters and scheme design, this option is designed for citizens seeking:
              </p>
              <ul className="dn-modal-goals-list">
                {scheme.primary_goals.map((g, i) => (
                  <li key={i}>
                    <span className="dn-goal-bullet">✓</span>
                    <span>{getGoalReadableText(g)}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* 3. Returns & Benefits Presentation */}
          <div className="dn-modal-section">
            <h3 className="dn-modal-section-title">Returns & Payout Mechanism</h3>
            <div className="dn-modal-return-card">
              {scheme.interest_rate_nominal !== null && scheme.interest_rate_nominal !== undefined ? (
                <div>
                  <div className="dn-modal-rate-value">
                    {scheme.interest_rate_nominal.toFixed(2)}% p.a.
                  </div>
                  <div className="dn-modal-rate-desc">
                    Statutory interest rate applicable under Ministry of Finance gazette rules. Rates are reviewed quarterly by the Government of India.
                  </div>
                </div>
              ) : isInsurance ? (
                <div>
                  <div className="dn-modal-rate-value">
                    Actuarial Bonus + Guaranteed Sum Assured
                  </div>
                  <div className="dn-modal-rate-desc">
                    Bonus rates are declared annually by the Department of Posts. The guaranteed sum assured plus accumulated actuarial bonus is paid upon policy maturity or to the nominee upon demise. This is an insurance contract, not a fixed-rate deposit.
                  </div>
                </div>
              ) : isApy ? (
                <div>
                  <div className="dn-modal-rate-value">
                    Guaranteed Pension: ₹1,000 to ₹5,000 / month
                  </div>
                  <div className="dn-modal-rate-desc">
                    Guaranteed minimum lifelong monthly pension payable from age 60, backed by the Government of India. Exact pension depends on contribution age and chosen slab.
                  </div>
                </div>
              ) : isRiskOnly ? (
                <div>
                  <div className="dn-modal-rate-value">
                    ₹2,00,000 Statutory Coverage
                  </div>
                  <div className="dn-modal-rate-desc">
                    Standard risk protection payable on death or accidental disability at a nominal annual renewal premium. Not an investment return instrument.
                  </div>
                </div>
              ) : (
                <div>
                  <div className="dn-modal-rate-value">
                    {scheme.payout_nature.replace(/_/g, ' ')}
                  </div>
                  <div className="dn-modal-rate-desc">
                    Statutory payout structure as defined by scheme gazette rules.
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* 4. Key Specifications Grid */}
          <div className="dn-modal-section">
            <h3 className="dn-modal-section-title">Key Specifications</h3>
            <div className="dn-modal-facts-grid">
              <div className="dn-modal-fact-item">
                <div className="dn-modal-fact-header">
                  <Clock size={15} className="dn-fact-icon" />
                  <span>Statutory Duration</span>
                </div>
                <div className="dn-modal-fact-val">
                  {scheme.statutory_tenure_years ? `${scheme.statutory_tenure_years} Years` : 'Open-ended'}
                </div>
                <div className="dn-modal-fact-sub">Tenure until maturity or term</div>
              </div>

              <div className="dn-modal-fact-item">
                <div className="dn-modal-fact-header">
                  <Lock size={15} className="dn-fact-icon" />
                  <span>Lock-in & Liquidity</span>
                </div>
                <div className="dn-modal-fact-val">
                  {scheme.lock_in_years ? `${scheme.lock_in_years} Years Lock-in` : 'Flexible / No lock-in'}
                </div>
                <div className="dn-modal-fact-sub">Liquidity level: {scheme.liquidity_level}</div>
              </div>

              <div className="dn-modal-fact-item">
                <div className="dn-modal-fact-header">
                  <Percent size={15} className="dn-fact-icon" />
                  <span>Tax Treatment</span>
                </div>
                <div className="dn-modal-fact-val" style={{ color: scheme.is_tax_saving_80c ? '#166534' : 'inherit' }}>
                  {scheme.is_tax_saving_80c ? '80C Deduction Eligible' : 'Standard IT Act Rules'}
                </div>
                <div className="dn-modal-fact-sub">
                  {scheme.is_tax_saving_80c ? 'Up to ₹1.5L in Old Tax Regime' : 'Taxable per individual tax slab'}
                </div>
              </div>

              <div className="dn-modal-fact-item">
                <div className="dn-modal-fact-header">
                  <TrendingUp size={15} className="dn-fact-icon" />
                  <span>Deposit Limits</span>
                </div>
                <div className="dn-modal-fact-val">
                  {scheme.min_investment_inr ? `₹${scheme.min_investment_inr.toLocaleString('en-IN')}` : 'Statutory Min'}
                  {' '}-{' '}
                  {scheme.max_investment_inr ? `₹${scheme.max_investment_inr.toLocaleString('en-IN')}` : 'No Limit'}
                </div>
                <div className="dn-modal-fact-sub">Minimum & maximum thresholds</div>
              </div>
            </div>
          </div>

          {/* 5. Things to know / Important considerations */}
          <div className="dn-modal-section">
            <h3 className="dn-modal-section-title warning">
              <AlertTriangle size={16} color="#b45309" />
              <span>Things to know before opening</span>
            </h3>
            <div className="dn-modal-cautions-box">
              <ul>
                <li>
                  <strong>Statutory Lock-in:</strong> Withdrawals prior to maturity are subject to statutory conditions, penalties, or scheme-specific lock-in periods.
                </li>
                <li>
                  <strong>Residency Requirement:</strong> As per Government of India Post Office Savings Bank General Rules, depositors must be resident citizens of India.
                </li>
                {scheme.scheme_id.startsWith('RPLI_') && (
                  <li>
                    <strong>Rural Jurisdiction:</strong> Rural Postal Life Insurance is designated specifically for workers, farmers, and residents of rural areas.
                  </li>
                )}
                {scheme.scheme_id.startsWith('PLI_') && (
                  <li>
                    <strong>Eligibility Criterion:</strong> Postal Life Insurance covers government/PSU employees, accredited defense personnel, and professionals/graduates.
                  </li>
                )}
                {scheme.scheme_id === 'PO_SCSS' && (
                  <li>
                    <strong>Age Requirement:</strong> Applicable to senior citizens aged 60+ (or 55-60 for eligible defense / superannuation retirees).
                  </li>
                )}
                {scheme.scheme_id === 'PO_SSA' && (
                  <li>
                    <strong>Beneficiary Requirement:</strong> Account can only be opened for a girl child aged 10 years or younger at the time of opening.
                  </li>
                )}
              </ul>
            </div>
          </div>

          {/* 6. Sovereign Backing & Governance */}
          <div className="dn-modal-section">
            <h3 className="dn-modal-section-title">
              <Shield size={16} color="var(--dn-navy)" />
              <span>Statutory Backing & Administration</span>
            </h3>
            <div className="dn-modal-backing-card">
              <div style={{ fontWeight: 700, color: 'var(--dn-navy)', marginBottom: '0.25rem' }}>
                {backing.title}
              </div>
              <p style={{ margin: 0, fontSize: '0.85rem', color: 'var(--dn-slate)', lineHeight: 1.5 }}>
                {backing.desc}
              </p>
            </div>
          </div>
        </div>

        {/* Modal Footer Actions */}
        <div className="dn-modal-footer">
          {onStartQuestionnaire && (
            <button
              type="button"
              className="dn-btn-primary"
              onClick={() => {
                onClose();
                onStartQuestionnaire();
              }}
            >
              Find schemes for my situation <ArrowRight size={16} />
            </button>
          )}
          <button
            type="button"
            className="dn-btn-secondary"
            onClick={onClose}
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};
