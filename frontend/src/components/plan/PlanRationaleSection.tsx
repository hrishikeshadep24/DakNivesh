import React from 'react';
import type { RecommendedCandidate, SchemeAllocation } from '../../services/api';
import { getSchemeDisplayName, getHumanRoleLabel } from '../../utils/schemeDisplayNames';
import { HelpCircle, CheckCircle2, AlertTriangle, ArrowRight } from 'lucide-react';

interface PlanRationaleSectionProps {
  candidates: RecommendedCandidate[];
  allocations: SchemeAllocation[];
  orderedPriorities?: string[];
}

const HUMAN_PRIORITY_LABELS: Record<string, string> = {
  higher_returns: 'Higher returns (maximum compounding yield)',
  safety: 'Safety of money (100% sovereign GoI backing)',
  long_term_growth: 'Long-term growth (multi-year corpus expansion)',
  easy_access: 'Easy access to money (liquidity & flexible exit)',
  tax_benefits: 'Tax benefits (Section 80C deductions)',
  regular_income: 'Regular income (monthly or quarterly disbursements)',
  child_future: "Child's future (dedicated education/welfare provisions)",
  predictable_returns: 'Predictable returns (zero market volatility)',
  HIGHER_RETURNS: 'Higher returns',
  SAFETY: 'Safety of money',
  LONG_TERM_GROWTH: 'Long-term growth',
  EASY_ACCESS: 'Easy access to money',
  TAX_BENEFITS: 'Tax benefits',
  REGULAR_INCOME: 'Regular income',
  CHILD_FUTURE: "Child's future",
  PREDICTABLE_RETURNS: 'Predictable returns',
};

export const PlanRationaleSection: React.FC<PlanRationaleSectionProps> = ({
  candidates,
  allocations,
  orderedPriorities,
}) => {
  // Collect explicit trade-offs from allocations
  const tradeOffs = allocations
    .filter((a) => a.trade_off_considered && a.allocated_amount_inr > 0)
    .map((a) => ({
      schemeName: getSchemeDisplayName(a.scheme_id, a.scheme_name),
      tradeOff: a.trade_off_considered as string,
    }));

  return (
    <section className="dn-plan-rationale-card" aria-labelledby="why-this-plan-title">
      <div className="dn-rationale-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
          <HelpCircle size={22} color="var(--dn-red)" />
          <h2 id="why-this-plan-title" className="dn-rationale-title" style={{ margin: 0, fontSize: '1.25rem', fontWeight: 800, color: 'var(--dn-navy)' }}>
            Why This Plan?
          </h2>
        </div>
        <span className="dn-badge-socsec">Objective Matching</span>
      </div>

      <p className="dn-rationale-intro" style={{ marginTop: '0.5rem', color: 'var(--dn-slate)', fontSize: '0.9rem', lineHeight: '1.5' }}>
        DakNivesh evaluated your age, employment situation, who you are investing for, investment capital, time horizon, and priorities against official Government of India scheme terms:
      </p>

      {/* 1. Stated Priorities Hierarchy */}
      {orderedPriorities && orderedPriorities.length > 0 && (
        <div className="dn-rationale-priorities-box" style={{ marginTop: '1rem' }}>
          <h3 style={{ fontSize: '0.9rem', fontWeight: 700, color: 'var(--dn-navy)', marginBottom: '0.4rem' }}>
            Your Relative Priorities:
          </h3>
          <div className="dn-priority-chips-list">
            {orderedPriorities.map((p, idx) => (
              <div key={p} className="dn-priority-rank-chip">
                <span className="dn-rank-num">#{idx + 1}</span>
                <span className="dn-rank-text">{HUMAN_PRIORITY_LABELS[p] || p}</span>
                {idx === 0 && <span className="dn-highest-badge">Top Priority</span>}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 2. Structured Role & Inclusion Rationale for Each Scheme */}
      <div className="dn-rationale-schemes-grid" style={{ marginTop: '1.25rem' }}>
        <h3 style={{ fontSize: '0.9rem', fontWeight: 700, color: 'var(--dn-navy)', marginBottom: '0.6rem' }}>
          How Each Recommended Scheme Contributes:
        </h3>

        <div style={{ display: 'grid', gap: '0.75rem' }}>
          {candidates.map((cand) => {
            const alloc = allocations.find((a) => a.scheme_id === cand.scheme_id);
            const schemeName = getSchemeDisplayName(cand.scheme_id, cand.scheme_name);
            const roleLabel = getHumanRoleLabel(cand.role || alloc?.role || '');

            return (
              <div key={cand.scheme_id} className="dn-scheme-rationale-row">
                <div style={{ display: 'flex', alignItems: 'baseline', gap: '0.5rem', flexWrap: 'wrap' }}>
                  <strong style={{ color: 'var(--dn-navy)', fontSize: '0.98rem' }}>{schemeName}</strong>
                  <span className="dn-role-badge-sm">{roleLabel}</span>
                </div>

                <div style={{ marginTop: '0.35rem', fontSize: '0.88rem', color: 'var(--dn-slate-dark)', display: 'flex', alignItems: 'flex-start', gap: '0.5rem' }}>
                  <CheckCircle2 size={16} color="#166534" style={{ flexShrink: 0, marginTop: '2px' }} />
                  <span>
                    <strong>Why included:</strong> {cand.why_included || alloc?.allocation_reason}
                  </span>
                </div>

                {alloc?.primary_driver && (
                  <div style={{ marginTop: '0.2rem', fontSize: '0.82rem', color: 'var(--dn-slate)', paddingLeft: '1.5rem' }}>
                    <ArrowRight size={13} style={{ display: 'inline', marginRight: '4px', verticalAlign: 'middle' }} />
                    <strong>Primary driver:</strong> {alloc.primary_driver}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* 3. Explicit Trade-Offs Evaluated */}
      {tradeOffs.length > 0 && (
        <div className="dn-tradeoffs-section" style={{ marginTop: '1.25rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.4rem' }}>
            <AlertTriangle size={17} color="#B45309" />
            <h3 style={{ fontSize: '0.9rem', fontWeight: 700, color: '#92400E', margin: 0 }}>
              Balanced Trade-Offs Considered
            </h3>
          </div>
          <p style={{ fontSize: '0.82rem', color: 'var(--dn-slate)', marginBottom: '0.5rem' }}>
            Every allocation balances competing objectives (such as maximizing return while preserving liquidity):
          </p>
          <ul className="dn-tradeoffs-evaluation-list">
            {tradeOffs.map((item, i) => (
              <li key={i}>
                <strong>{item.schemeName}:</strong> {item.tradeOff}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
};
