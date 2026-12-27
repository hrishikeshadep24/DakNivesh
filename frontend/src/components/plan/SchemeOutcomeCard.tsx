import React, { useState } from 'react';
import type { SchemeFinancialOutcome, SchemeAllocation, RecommendedCandidate } from '../../services/api';
import { formatIndianCurrency } from '../../utils/indianCurrency';
import { getSchemeDisplayName, getHumanRoleLabel } from '../../utils/schemeDisplayNames';
import {
  TrendingUp,
  Shield,
  ChevronDown,
  ChevronUp,
  FileText,
  CheckCircle2,
  AlertTriangle,
} from 'lucide-react';

interface SchemeOutcomeCardProps {
  outcome: SchemeFinancialOutcome;
  allocation?: SchemeAllocation;
  candidate?: RecommendedCandidate;
  rank?: number;
  isCapacityMode?: boolean;
  userHorizon?: string | null;
  userHorizonYears?: number | null;
  isMultiScheme?: boolean;
  onSelectScheme?: (schemeId: string) => void;
}

export const SchemeOutcomeCard: React.FC<SchemeOutcomeCardProps> = ({
  outcome,
  allocation,
  candidate,
  rank,
  isCapacityMode = false,
  userHorizon,
  userHorizonYears,
  isMultiScheme = false,
  onSelectScheme,
}) => {
  // Rank #1 scheme has its growth chart expanded by default so graph is immediately visible
  const [showGrowth, setShowGrowth] = useState<boolean>(rank === 1);
  const [hoveredPointIndex, setHoveredPointIndex] = useState<number | null>(null);

  const schemeDisplayName = getSchemeDisplayName(outcome.scheme_id, outcome.scheme_name);
  const rawRole = candidate?.role || allocation?.role || 'Core Investment';
  const roleLabel = getHumanRoleLabel(rawRole);

  const classification = outcome.value_classification || outcome.maturity_value_classification || 'scheme_defined';
  const isSchemeDefined = classification === 'scheme_defined';
  const maturityYear = outcome.maturity_date ? new Date(outcome.maturity_date).getFullYear() : null;

  const isPureSavingsAccount = outcome.scheme_id === 'PO_SB';

  const tenureDisplay = outcome.tenure_months
    ? outcome.tenure_months >= 12 && outcome.tenure_months % 12 === 0
      ? `${outcome.tenure_months / 12} Years`
      : `${outcome.tenure_months} Months`
    : 'On-demand / Open-ended';

  const tenureYears = outcome.tenure_months
    ? outcome.tenure_months / 12
    : (candidate?.statutory_constraints?.statutory_tenure_years ?? null);

  const rateMeta = outcome.rate_metadata || outcome.rate_info || {
    nominal_rate_pct: 0,
    compounding_frequency: 'ANNUAL',
    payout_frequency: 'AT_MATURITY',
  };
  const nominalRate = rateMeta.nominal_rate_pct ?? (rateMeta as any).rate_pct ?? (rateMeta as any).annual_interest_rate_percent ?? 0;
  const compoundingFreq = (rateMeta.compounding_frequency || 'ANNUAL').toLowerCase();
  const interestEarned = outcome.total_interest_earned_inr ?? outcome.projected_interest_earned_inr ?? 0;
  const maturityVal = outcome.maturity_amount_inr ?? outcome.total_outcome_value_inr;
  const totalPayout = outcome.total_payout_received_inr ?? 0;
  const hasPayouts = totalPayout > 0;

  // Strict backend single source of truth: zero synthetic frontend math
  const projectionsList = React.useMemo(() => {
    return outcome.yearly_projections || outcome.yearly_projection || [];
  }, [outcome]);

  const isInformational =
    outcome.calculation_status === 'INFORMATIONAL' ||
    outcome.calculation_status === 'NOT_MODELED' ||
    outcome.product_behavior_class === 'INSURANCE_INDEMNITY' ||
    outcome.product_behavior_class === 'PENSION_BENEFIT';

  const isPeriodicPayout =
    outcome.product_behavior_class === 'PERIODIC_PAYOUT' ||
    outcome.scheme_id === 'PO_MIS' ||
    outcome.scheme_id === 'PO_SCSS' ||
    (outcome.periodic_payout_amount_inr !== undefined && outcome.periodic_payout_amount_inr !== null && outcome.periodic_payout_amount_inr > 0);

  const periodicPayoutText = outcome.payout_frequency === 'MONTHLY' || outcome.scheme_id === 'PO_MIS'
    ? 'Monthly Income'
    : outcome.payout_frequency === 'QUARTERLY' || outcome.scheme_id === 'PO_SCSS'
    ? 'Quarterly Income'
    : 'Annual Payout';

  const periodicPayoutAmount = outcome.periodic_payout_amount_inr || 0;
  const maturityPrincipalReturned = outcome.maturity_principal_returned_inr ?? outcome.allocated_amount_inr ?? 0;
  const totalEconomicBenefit = outcome.total_economic_value_inr ?? ((outcome.allocated_amount_inr || 0) + totalPayout);

  // Horizon trade-off check:
  const hasHorizonTradeoff = Boolean(
    (userHorizonYears && tenureYears && tenureYears > userHorizonYears) ||
    (userHorizon === '1_TO_3_YEARS' && tenureYears && tenureYears > 3) ||
    candidate?.trade_offs?.some((to) => to.includes('[HORIZON]') || to.includes('[DURATION]'))
  );

  // Scheme-appropriate liquidity and maturity status
  const getSchemeLiquidityText = () => {
    if (isPureSavingsAccount) {
      return 'Liquid on-demand balance';
    }
    if (outcome.scheme_id === 'PO_NSC') {
      return '5-year fixed maturity certificate (Section 80C reinvested)';
    }
    if (outcome.scheme_id.startsWith('PO_TD_')) {
      return 'Maturity-based term deposit (premature closure allowed after 6 months)';
    }
    if (outcome.scheme_id === 'PO_PPF') {
      return '15-year statutory maturity (partial withdrawal permitted from 7th FY)';
    }
    if (outcome.scheme_id === 'PO_SSA') {
      return '21-year child savings account (partial withdrawal for education after age 18)';
    }
    if (outcome.scheme_id === 'PO_MIS') {
      return '5-year monthly payout scheme (premature closure allowed after 1 year)';
    }
    if (outcome.scheme_id === 'PO_SCSS') {
      return '5-year senior citizen deposit (quarterly payout; premature closure per rules)';
    }
    if (outcome.scheme_id === 'PO_KVP') {
      return 'Doubling certificate with statutory lock-in period of 2.5 years';
    }
    if (outcome.scheme_id === 'PO_RD') {
      return '5-year recurring deposit (premature closure allowed after 3 years)';
    }
    return outcome.tenure_months
      ? `Statutory tenure: ${tenureDisplay}`
      : 'Government of India savings scheme';
  };

  // Why this scheme fits you: from backend candidate or allocation data
  const whyFits =
    candidate?.why_included ||
    allocation?.primary_driver ||
    allocation?.allocation_reason ||
    'Selected to match your financial objective, risk preference, and horizon.';

  return (
    <div className="dn-scheme-outcome-card" role="region" aria-label={`Recommendation: ${schemeDisplayName}`}>
      {/* 1. Header: Scheme Name, Rank & Role */}
      <div className="dn-outcome-top-bar">
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', flexWrap: 'wrap' }}>
            {rank !== undefined && (
              <span
                className={`dn-rank-badge ${rank === 1 ? 'rank-1' : 'rank-2'}`}
                style={{
                  backgroundColor: isMultiScheme
                    ? (allocation && allocation.allocated_amount_inr > 0 ? '#1E40AF' : '#64748B')
                    : (rank === 1 ? '#D71920' : '#1E40AF'),
                  color: '#FFFFFF',
                  fontWeight: 800,
                  fontSize: '0.8rem',
                  padding: '0.2rem 0.55rem',
                  borderRadius: '6px',
                  letterSpacing: '0.5px',
                  display: 'inline-flex',
                  alignItems: 'center',
                }}
              >
                {isMultiScheme
                  ? (allocation && allocation.allocated_amount_inr > 0
                      ? `${allocation.allocation_percentage.toFixed(0)}% Allocation • ${roleLabel}`
                      : 'Comparison Alternative (₹0 Allocated)')
                  : `#${rank} • ${rank === 1 ? 'Recommended Scheme' : 'Next Alternative'}`}
              </span>
            )}
            <h3 className="dn-outcome-scheme-title" style={{ margin: 0, fontSize: '1.25rem', fontWeight: 800, color: 'var(--dn-navy)' }}>
              {schemeDisplayName}
            </h3>
            <span className="dn-role-badge-sm">
              {roleLabel}
            </span>
            {candidate?.match_score !== undefined && (
              <span style={{ fontSize: '0.8rem', color: 'var(--dn-slate)', fontWeight: 600 }}>
                (Match Score: {candidate.match_score.toFixed(1)}/100)
              </span>
            )}
          </div>
          <div style={{ fontSize: '0.85rem', color: 'var(--dn-slate)', marginTop: '0.35rem' }}>
            Government of India Post Office Savings Scheme
          </div>
        </div>

        {/* Precise Classification Badge */}
        <div className="dn-classification-pill-wrapper">
          {isSchemeDefined ? (
            <span className="dn-classification-badge scheme-defined" title="Calculated using applicable documented scheme terms">
              <Shield size={13} style={{ display: 'inline', marginRight: '4px' }} />
              SCHEME-DEFINED
            </span>
          ) : (
            <span className="dn-classification-badge projected" title="Based on applicable current rate assumption; future rates may change">
              <TrendingUp size={13} style={{ display: 'inline', marginRight: '4px' }} />
              PROJECTED
            </span>
          )}
        </div>
      </div>

      {/* 2. Highlight: Recommended Amount / Capacity & Primary Metrics */}
      <div className="dn-outcome-metrics-grid" style={{ marginTop: '1.25rem' }}>
        <div className="dn-outcome-metric main-capital">
          <span className="dn-metric-label">
            {isCapacityMode ? 'Available Capacity' : 'Recommended Investment'}
          </span>
          <span className="dn-metric-val primary">
            ₹{formatIndianCurrency(outcome.allocated_amount_inr || 0)}
          </span>
          <span className="dn-metric-sub">
            {isCapacityMode
              ? (candidate?.allocation_capacity?.is_statutorily_capped
                  ? `Statutory ceiling applies (Max ₹${formatIndianCurrency(candidate.allocation_capacity.maximum_allocatable_amount_inr)})`
                  : 'Maximum Eligible Headroom')
              : (allocation ? `${allocation.allocation_percentage.toFixed(1)}% of your portfolio` : 'Allocated capital')}
          </span>
        </div>

        {isInformational ? (
          <>
            <div className="dn-outcome-metric">
              <span className="dn-metric-label">Policy Protection</span>
              <span className="dn-metric-val">
                {outcome.product_behavior_class === 'PENSION_BENEFIT' ? 'Guaranteed Pension' : 'Life / Accidental Cover'}
              </span>
              <span className="dn-metric-sub">Statutory Government Backing</span>
            </div>

            <div className="dn-outcome-metric">
              <span className="dn-metric-label">Benefit Schedule</span>
              <span className="dn-metric-val">Statutory Defined</span>
              <span className="dn-metric-sub">Sum Assured + Bonus / Pension</span>
            </div>

            <div className="dn-outcome-metric highlight">
              <span className="dn-metric-label">Financial Structure</span>
              <span className="dn-metric-val maturity">Protection</span>
              <span className="dn-metric-sub">Indemnity / Annuity Policy</span>
            </div>
          </>
        ) : isPeriodicPayout ? (
          <>
            <div className="dn-outcome-metric">
              <span className="dn-metric-label">{periodicPayoutText}</span>
              <span className="dn-metric-val" style={{ color: '#166534' }}>
                ₹{formatIndianCurrency(periodicPayoutAmount)}
              </span>
              <span className="dn-metric-sub">Regular Cash Distribution ({nominalRate.toFixed(2)}% p.a.)</span>
            </div>

            <div className="dn-outcome-metric">
              <span className="dn-metric-label">Maturity Capital</span>
              <span className="dn-metric-val">
                ₹{formatIndianCurrency(maturityPrincipalReturned)}
              </span>
              <span className="dn-metric-sub">Principal returned in full at maturity</span>
            </div>

            <div className="dn-outcome-metric highlight">
              <span className="dn-metric-label">Total Economic Benefit</span>
              <span className="dn-metric-val maturity">
                ₹{formatIndianCurrency(totalEconomicBenefit)}
              </span>
              <span className="dn-metric-sub">Principal + ₹{formatIndianCurrency(totalPayout)} total payouts</span>
            </div>
          </>
        ) : (
          <>
            <div className="dn-outcome-metric">
              <span className="dn-metric-label">Applicable Rate</span>
              <span className="dn-metric-val">
                {nominalRate.toFixed(2)}% p.a.
              </span>
              <span className="dn-metric-sub">
                {compoundingFreq} compounding
              </span>
            </div>

            <div className="dn-outcome-metric">
              <span className="dn-metric-label">Tenure / Maturity</span>
              <span className="dn-metric-val">
                {maturityYear ? `${maturityYear}` : 'Ongoing'}
              </span>
              <span className="dn-metric-sub">{tenureDisplay}</span>
            </div>

            <div className="dn-outcome-metric highlight">
              <span className="dn-metric-label">
                {isPureSavingsAccount ? 'Projected Balance' : `Maturity Value (${maturityYear ? maturityYear : tenureDisplay})`}
              </span>
              <span className="dn-metric-val maturity">
                {maturityVal !== null && maturityVal !== undefined && maturityVal > 0
                  ? `₹${formatIndianCurrency(maturityVal)}`
                  : 'Projection not available'}
              </span>
              <span className="dn-metric-sub">
                {getSchemeLiquidityText()}
              </span>
            </div>
          </>
        )}
      </div>

      {/* 3. Horizon Trade-Off Banner (Problem 1) */}
      {hasHorizonTradeoff && (
        <div
          className="dn-scheme-tradeoff-box"
          style={{
            marginTop: '1rem',
            padding: '0.8rem 1rem',
            backgroundColor: '#FFFBEB',
            border: '1.5px solid #FDE68A',
            borderRadius: '8px',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'flex-start', gap: '0.6rem' }}>
            <AlertTriangle size={18} color="#D97706" style={{ flexShrink: 0, marginTop: '2px' }} />
            <div style={{ fontSize: '0.85rem', color: '#92400E', lineHeight: '1.45' }}>
              <strong>Horizon Trade-Off ({tenureYears || 5} Years vs 1–3 Years Preferred): </strong>
              This scheme requires a {tenureYears || 5}-year commitment, exceeding your preferred 1–3 year horizon. It is recommended because your selected priorities (Section 80C Tax Benefits and Higher Returns) require a minimum 5-year statutory tenure under Government of India savings rules; no 1–3 year postal scheme qualifies for Section 80C deductions.
            </div>
          </div>
        </div>
      )}

      {/* 4. Why This Scheme Fits You */}
      <div className="dn-scheme-why-box" style={{ marginTop: '1rem', padding: '0.75rem 1rem', background: '#F8FAFC', borderRadius: '8px', border: '1px solid #E2E8F0' }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: '0.5rem' }}>
          <CheckCircle2 size={16} color="#166534" style={{ flexShrink: 0, marginTop: '2px' }} />
          <div style={{ fontSize: '0.85rem', color: 'var(--dn-slate-dark)' }}>
            <strong style={{ color: 'var(--dn-navy)' }}>Why it fits you: </strong>
            {whyFits}
          </div>
        </div>
      </div>

      {/* 5. Guarantee & Regulatory Notice */}
      <div
        className={`dn-outcome-guarantee-notice ${isSchemeDefined ? 'fixed' : 'projected'}`}
        style={{ marginTop: '0.85rem' }}
      >
        {isSchemeDefined ? (
          <div>
            📋 <strong>Scheme-Defined Terms:</strong> Calculated using applicable documented scheme terms at{' '}
            {nominalRate.toFixed(2)}% p.a. {!isPureSavingsAccount ? `for ${tenureDisplay}` : 'on-demand'}.
          </div>
        ) : (
          <div>
            📈 <strong>Projected Return:</strong> Based on the applicable current rate assumption ({nominalRate.toFixed(2)}% p.a.). Sovereign principal is protected; interest rates are reviewed periodically by the Ministry of Finance and future rates may change.
          </div>
        )}
      </div>

      {/* 6. Card Actions: View Growth Toggle + Official Scheme Terms */}
      <div className="dn-outcome-card-footer" style={{ marginTop: '1rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
        <button
          type="button"
          className="dn-btn-growth-toggle"
          onClick={() => setShowGrowth(!showGrowth)}
          aria-expanded={showGrowth}
        >
          {showGrowth ? (
            <>
              {isInformational ? 'Hide Policy Benefits' : 'Hide Investment Growth'} <ChevronUp size={15} />
            </>
          ) : (
            <>
              {isInformational ? 'View Policy Benefits' : 'View Investment Growth'} <ChevronDown size={15} />
            </>
          )}
        </button>

        {onSelectScheme && (
          <button
            type="button"
            className="dn-btn-secondary dn-btn-sm"
            onClick={() => onSelectScheme(outcome.scheme_id)}
          >
            <FileText size={14} /> Official Scheme Rules
          </button>
        )}
      </div>

      {/* 7. Expandable Scheme-Specific Growth Section with Visual Graph (Problem 4) */}
      {showGrowth && (
        <div className="dn-scheme-growth-drawer" style={{ marginTop: '1rem', borderTop: '1px solid #E2E8F0', paddingTop: '1rem' }}>
          {isInformational ? (
            <div style={{ padding: '1rem', background: '#F8FAFC', borderRadius: '8px', border: '1px solid #E2E8F0' }}>
              <div style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--dn-navy)', marginBottom: '0.5rem' }}>
                Statutory Policy Benefits & Cover Specifications
              </div>
              <div style={{ fontSize: '0.85rem', color: 'var(--dn-slate)', marginBottom: '1rem' }}>
                {outcome.status_explanation || 'This is a sovereign-backed protection instrument. Payouts are defined by statutory insurance and pension terms rather than compounding deposit interest.'}
              </div>
              {outcome.policy_benefits && Object.keys(outcome.policy_benefits).length > 0 ? (
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '0.75rem' }}>
                  {Object.entries(outcome.policy_benefits).map(([k, v]) => (
                    <div key={k} style={{ padding: '0.6rem 0.8rem', background: '#FFFFFF', borderRadius: '6px', border: '1px solid #CBD5E1' }}>
                      <span style={{ fontSize: '0.75rem', color: 'var(--dn-slate)', textTransform: 'capitalize', display: 'block', fontWeight: 600 }}>
                        {k.replace(/_/g, ' ')}
                      </span>
                      <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--dn-navy)' }}>
                        {typeof v === 'number' ? `₹${formatIndianCurrency(v)}` : Array.isArray(v) ? v.join(', ') : String(v)}
                      </span>
                    </div>
                  ))}
                </div>
              ) : null}
            </div>
          ) : (
            <>
              <div className="dn-growth-drawer-summary-grid">
                <div className="dn-growth-summary-item">
                  <span className="dn-growth-summary-label">Initial Investment</span>
                  <span className="dn-growth-summary-val">₹{formatIndianCurrency(outcome.allocated_amount_inr)}</span>
                </div>

                {isPeriodicPayout ? (
                  <>
                    <div className="dn-growth-summary-item">
                      <span className="dn-growth-summary-label">{periodicPayoutText}</span>
                      <span className="dn-growth-summary-val" style={{ color: '#166534', fontWeight: 700 }}>
                        ₹{formatIndianCurrency(periodicPayoutAmount)}
                      </span>
                    </div>

                    <div className="dn-growth-summary-item">
                      <span className="dn-growth-summary-label">Duration</span>
                      <span className="dn-growth-summary-val">{tenureDisplay}</span>
                    </div>

                    <div className="dn-growth-summary-item">
                      <span className="dn-growth-summary-label">Total Cash Payouts</span>
                      <span className="dn-growth-summary-val" style={{ color: '#166534', fontWeight: 700 }}>
                        ₹{formatIndianCurrency(totalPayout || interestEarned)}
                      </span>
                    </div>

                    <div className="dn-growth-summary-item highlight">
                      <span className="dn-growth-summary-label">Maturity Capital</span>
                      <span className="dn-growth-summary-val">₹{formatIndianCurrency(maturityPrincipalReturned)}</span>
                    </div>
                  </>
                ) : (
                  <>
                    <div className="dn-growth-summary-item">
                      <span className="dn-growth-summary-label">Rate of Return</span>
                      <span className="dn-growth-summary-val">{nominalRate.toFixed(2)}% p.a.</span>
                    </div>

                    <div className="dn-growth-summary-item">
                      <span className="dn-growth-summary-label">Duration</span>
                      <span className="dn-growth-summary-val">{tenureDisplay}</span>
                    </div>

                    <div className="dn-growth-summary-item">
                      <span className="dn-growth-summary-label">Total Interest Earned</span>
                      <span className="dn-growth-summary-val" style={{ color: '#166534', fontWeight: 700 }}>
                        ₹{formatIndianCurrency(interestEarned)}
                      </span>
                    </div>

                    <div className="dn-growth-summary-item highlight">
                      <span className="dn-growth-summary-label">
                        {isPureSavingsAccount ? 'Projected Balance' : 'Maturity / Outcome'}
                      </span>
                      <span className="dn-growth-summary-val">
                        {maturityVal !== null && maturityVal !== undefined && maturityVal > 0
                          ? `₹${formatIndianCurrency(maturityVal)}`
                          : 'Projection not available'}
                      </span>
                    </div>
                  </>
                )}
              </div>

          {/* Visual Year-by-Year Growth Chart */}
          {projectionsList.length > 0 ? (
            <div style={{ marginTop: '1.25rem', padding: '1rem', background: '#F8FAFC', borderRadius: '8px', border: '1px solid #E2E8F0' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.75rem', flexWrap: 'wrap', gap: '0.5rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.85rem', fontWeight: 700, color: 'var(--dn-navy)' }}>
                  <TrendingUp size={16} color="var(--dn-red)" />
                  <span>Visual Investment Growth (Year 0 → Maturity)</span>
                </div>
                <span style={{ fontSize: '0.75rem', color: 'var(--dn-slate)', fontWeight: 600 }}>
                  Derived from authoritative scheme calculation
                </span>
              </div>

              {(() => {
                const initVal = outcome.allocated_amount_inr || (projectionsList[0]?.opening_balance_inr ?? projectionsList[0]?.beginning_balance_inr ?? 0);
                const chartPoints = [
                  {
                    yearIndex: 0,
                    yearLabel: 'Yr 0',
                    val: initVal,
                    isMaturity: false,
                  },
                  ...projectionsList.map((pt, idx) => {
                    const isMaturity = idx === projectionsList.length - 1;
                    const isPayoutOrTD = outcome.scheme_id.startsWith('PO_TD_') || outcome.scheme_id === 'PO_MIS' || outcome.scheme_id === 'PO_SCSS' || (pt.payout_received_inr ?? 0) > 0;
                    const val = isPayoutOrTD
                      ? (pt.closing_balance_inr > 0 ? pt.closing_balance_inr : initVal) + (pt.cumulative_interest_inr ?? 0)
                      : pt.closing_balance_inr;
                    return {
                      yearIndex: pt.year_index || idx + 1,
                      yearLabel: isMaturity ? `Yr ${pt.year_index || idx + 1} (Maturity)` : `Yr ${pt.year_index || idx + 1}`,
                      val: val,
                      isMaturity,
                    };
                  }),
                ];

                const maxVal = Math.max(...chartPoints.map((p) => p.val), 1);
                const minVal = Math.min(...chartPoints.map((p) => p.val));
                const range = maxVal - minVal || 1;

                const svgWidth = 520;
                const svgHeight = 175;
                const padLeft = 45;
                const padRight = 45;
                const padTop = 32;
                const padBottom = 32;
                const plotWidth = svgWidth - padLeft - padRight;
                const plotHeight = svgHeight - padTop - padBottom;

                const coords = chartPoints.map((p, idx) => {
                  const x = padLeft + (idx / (chartPoints.length - 1)) * plotWidth;
                  const y = padTop + plotHeight - ((p.val - minVal) / range) * (plotHeight * 0.85);
                  return { ...p, x, y };
                });

                const linePath = coords.map((c, i) => `${i === 0 ? 'M' : 'L'} ${c.x.toFixed(1)} ${c.y.toFixed(1)}`).join(' ');
                const areaPath = `${linePath} L ${coords[coords.length - 1].x.toFixed(1)} ${(padTop + plotHeight).toFixed(1)} L ${coords[0].x.toFixed(1)} ${(padTop + plotHeight).toFixed(1)} Z`;

                return (
                  <div style={{ width: '100%', maxWidth: '100%' }}>
                    <svg
                      viewBox={`0 0 ${svgWidth} ${svgHeight}`}
                      style={{ width: '100%', height: 'auto', display: 'block' }}
                      role="img"
                      aria-label="Year-by-year investment growth chart"
                    >
                      <defs>
                        <linearGradient id={`growth-grad-${outcome.scheme_id}`} x1="0" y1="0" x2="0" y2="1">
                          <stop offset="0%" stopColor="#D71920" stopOpacity="0.22" />
                          <stop offset="100%" stopColor="#D71920" stopOpacity="0.01" />
                        </linearGradient>
                      </defs>

                      {/* Baseline */}
                      <line
                        x1={padLeft}
                        y1={padTop + plotHeight}
                        x2={padLeft + plotWidth}
                        y2={padTop + plotHeight}
                        stroke="#CBD5E1"
                        strokeWidth="1"
                      />

                      {/* Y-Axis Grid Lines & Tick Labels */}
                      {[minVal, minVal + range * 0.5, maxVal].map((tVal, tIdx) => {
                        const yPos = padTop + plotHeight - ((tVal - minVal) / range) * (plotHeight * 0.85);
                        return (
                          <g key={tIdx}>
                            <line
                              x1={padLeft}
                              y1={yPos}
                              x2={padLeft + plotWidth}
                              y2={yPos}
                              stroke="#E2E8F0"
                              strokeDasharray="3 3"
                              strokeWidth="1"
                            />
                            <text
                              x={padLeft - 6}
                              y={yPos + 3}
                              textAnchor="end"
                              fontSize="8"
                              fontWeight="600"
                              fill="#94A3B8"
                            >
                              ₹{formatIndianCurrency(Math.round(tVal))}
                            </text>
                          </g>
                        );
                      })}

                      {/* Area Fill */}
                      <path d={areaPath} fill={`url(#growth-grad-${outcome.scheme_id})`} />

                      {/* Line */}
                      <path d={linePath} fill="none" stroke="#D71920" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />

                      {/* Points and Labels */}
                      {coords.map((c, idx) => (
                        <g
                          key={c.yearIndex}
                          onMouseEnter={() => setHoveredPointIndex(idx)}
                          onMouseLeave={() => setHoveredPointIndex(null)}
                          onClick={() => setHoveredPointIndex(hoveredPointIndex === idx ? null : idx)}
                          style={{ cursor: 'pointer' }}
                        >
                          <line
                            x1={c.x}
                            y1={c.y}
                            x2={c.x}
                            y2={padTop + plotHeight}
                            stroke={hoveredPointIndex === idx ? '#D71920' : '#E2E8F0'}
                            strokeDasharray={hoveredPointIndex === idx ? undefined : '2 2'}
                            strokeWidth={hoveredPointIndex === idx ? '1.5' : '1'}
                          />

                          <circle
                            cx={c.x}
                            cy={c.y}
                            r={hoveredPointIndex === idx ? (c.isMaturity ? 7 : 5.5) : (c.isMaturity ? 5.5 : 4)}
                            fill={c.isMaturity ? '#166534' : '#D71920'}
                            stroke="#FFFFFF"
                            strokeWidth={hoveredPointIndex === idx ? '2.5' : '2'}
                          />

                          <text
                            x={c.x}
                            y={c.y - 10}
                            textAnchor="middle"
                            fontSize={c.isMaturity ? '10' : '9'}
                            fontWeight={c.isMaturity || hoveredPointIndex === idx ? '800' : '600'}
                            fill={c.isMaturity ? '#166534' : '#1E293B'}
                          >
                            ₹{formatIndianCurrency(Math.round(c.val))}
                          </text>

                          <text
                            x={c.x}
                            y={padTop + plotHeight + 18}
                            textAnchor="middle"
                            fontSize="9"
                            fontWeight={c.isMaturity || hoveredPointIndex === idx ? '700' : '500'}
                            fill={c.isMaturity ? '#166534' : '#64748B'}
                          >
                            {c.isMaturity ? `Yr ${c.yearIndex} (Maturity)` : `Yr ${c.yearIndex}`}
                          </text>
                        </g>
                      ))}

                      {/* Tooltip Overlay if point hovered */}
                      {hoveredPointIndex !== null && coords[hoveredPointIndex] && (() => {
                        const hp = coords[hoveredPointIndex];
                        const boxW = 140;
                        const boxH = 46;
                        const boxX = Math.min(Math.max(hp.x - boxW / 2, 5), svgWidth - boxW - 5);
                        const boxY = Math.max(hp.y - boxH - 12, 5);
                        return (
                          <g pointerEvents="none">
                            <rect
                              x={boxX}
                              y={boxY}
                              width={boxW}
                              height={boxH}
                              rx="5"
                              fill="#0F172A"
                              opacity="0.94"
                            />
                            <text x={boxX + boxW / 2} y={boxY + 16} textAnchor="middle" fill="#F8FAFC" fontSize="9" fontWeight="700">
                              {hp.yearIndex === 0 ? 'Year 0 (Principal)' : (hp.isMaturity ? `Year ${hp.yearIndex} (Maturity)` : `Year ${hp.yearIndex}`)}
                            </text>
                            <text x={boxX + boxW / 2} y={boxY + 34} textAnchor="middle" fill="#38BDF8" fontSize="11" fontWeight="800">
                              ₹{formatIndianCurrency(Math.round(hp.val))}
                            </text>
                          </g>
                        );
                      })()}
                    </svg>
                  </div>
                );
              })()}

              {/* Year-by-Year Growth: Desktop Table View (>= 640px) */}
              <div className="dn-table-responsive dn-projection-table-desktop" style={{ marginTop: '1rem' }}>
                <table className="dn-projection-table">
                  <thead>
                    <tr>
                      <th>Year</th>
                      <th>Opening Balance</th>
                      <th>Interest Earned</th>
                      {hasPayouts && <th>Payout Received</th>}
                      <th>Closing Balance</th>
                      <th>Classification</th>
                    </tr>
                  </thead>
                  <tbody>
                    {projectionsList.map((pt) => (
                      <tr key={pt.year_index || pt.year}>
                        <td>
                          <strong>Yr {pt.year_index || pt.year}</strong> ({pt.calendar_year})
                        </td>
                        <td>₹{formatIndianCurrency(pt.opening_balance_inr)}</td>
                        <td style={{ color: '#166534', fontWeight: 600 }}>
                          +₹{formatIndianCurrency(pt.interest_earned_inr)}
                        </td>
                        {hasPayouts && (
                          <td style={{ color: '#92400E', fontWeight: 600 }}>
                            ₹{formatIndianCurrency(pt.payout_received_inr)}
                          </td>
                        )}
                        <td style={{ fontWeight: 700 }}>₹{formatIndianCurrency(pt.closing_balance_inr)}</td>
                        <td>
                          <span className={`dn-pill-mini ${pt.classification}`}>
                            {pt.classification === 'scheme_defined' ? 'Scheme-defined' : 'Projected'}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Year-by-Year Growth: Mobile Stacked Cards (< 640px) — Zero Horizontal Scroll */}
              <div className="dn-projection-mobile-cards" style={{ marginTop: '0.85rem' }}>
                {projectionsList.map((pt) => (
                  <div key={pt.year_index || pt.year} className="dn-projection-year-card">
                    <div className="dn-proj-card-header">
                      <div className="dn-proj-card-year">
                        <strong>Year {pt.year_index || pt.year}</strong>
                        <span className="dn-proj-cal-year">({pt.calendar_year})</span>
                      </div>
                      <span className={`dn-pill-mini ${pt.classification}`}>
                        {pt.classification === 'scheme_defined' ? 'Scheme-defined' : 'Projected'}
                      </span>
                    </div>

                    <div className="dn-proj-card-body">
                      <div className="dn-proj-card-stat">
                        <span className="dn-proj-stat-label">Opening</span>
                        <span className="dn-proj-stat-val">₹{formatIndianCurrency(pt.opening_balance_inr)}</span>
                      </div>
                      <div className="dn-proj-card-stat">
                        <span className="dn-proj-stat-label">Interest</span>
                        <span className="dn-proj-stat-val success">+₹{formatIndianCurrency(pt.interest_earned_inr)}</span>
                      </div>
                      {hasPayouts && (
                        <div className="dn-proj-card-stat">
                          <span className="dn-proj-stat-label">Payout</span>
                          <span className="dn-proj-stat-val payout">₹{formatIndianCurrency(pt.payout_received_inr)}</span>
                        </div>
                      )}
                      <div className="dn-proj-card-stat highlight">
                        <span className="dn-proj-stat-label">Closing Balance</span>
                        <span className="dn-proj-stat-val bold">₹{formatIndianCurrency(pt.closing_balance_inr)}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div style={{ marginTop: '1rem', padding: '1rem', textAlign: 'center', background: '#F8FAFC', borderRadius: '8px', border: '1px solid #E2E8F0', color: 'var(--dn-slate)', fontSize: '0.85rem' }}>
              Year-by-year projection is not available for this scheme structure.
            </div>
          )}
          </>
          )}
        </div>
      )}
    </div>
  );
};
