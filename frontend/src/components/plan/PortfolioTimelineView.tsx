import React from 'react';
import type { TimelineEvent, MilestoneValuation } from '../../services/api';
import { formatIndianCurrency } from '../../utils/indianCurrency';
import { getSchemeDisplayName } from '../../utils/schemeDisplayNames';
import { Clock, Calendar, CheckCircle, ArrowDownCircle, AlertCircle } from 'lucide-react';

interface PortfolioTimelineViewProps {
  events?: TimelineEvent[];
  milestones?: MilestoneValuation[];
  totalInvestment?: number;
  schemesCount?: number;
}

export const PortfolioTimelineView: React.FC<PortfolioTimelineViewProps> = ({
  events = [],
  milestones = [],
  totalInvestment = 0,
  schemesCount = 0,
}) => {
  // Sort events chronologically
  const sortedEvents = [...events].sort((a, b) => {
    return new Date(a.event_date).getTime() - new Date(b.event_date).getTime();
  });

  const milestoneYears = milestones.map((m) => m.calendar_year).sort((a, b) => a - b);
  const firstMaturityYear = milestoneYears.length > 0 ? milestoneYears[0] : null;
  const longestHorizonYear = milestoneYears.length > 0 ? milestoneYears[milestoneYears.length - 1] : null;

  return (
    <section className="dn-timeline-section-card" aria-labelledby="portfolio-timeline-title">
      <div className="dn-timeline-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
          <Clock size={22} color="var(--dn-red)" />
          <h2 id="portfolio-timeline-title" className="dn-timeline-title" style={{ margin: 0, fontSize: '1.25rem', fontWeight: 800, color: 'var(--dn-navy)' }}>
            What Happens at Maturity & Key Milestones
          </h2>
        </div>
        <span className="dn-badge-amber">Date-Explicit Schedule</span>
      </div>

      <p className="dn-timeline-intro" style={{ marginTop: '0.4rem', color: 'var(--dn-slate)', fontSize: '0.9rem' }}>
        Track exactly when capital is deployed, when periodic interest distributions occur, and when each scheme matures into available cash.
      </p>

      {/* 1. Compact Portfolio Milestone Highlights Summary */}
      <div className="dn-milestone-summary-bar" style={{ marginTop: '1.25rem', display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '1rem', background: '#F8FAFC', padding: '1rem', borderRadius: '8px', border: '1px solid #E2E8F0' }}>
        <div>
          <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--dn-slate)', textTransform: 'uppercase' }}>Initial Investment</div>
          <div style={{ fontSize: '1.15rem', fontWeight: 800, color: 'var(--dn-navy)', marginTop: '0.2rem' }}>
            ₹{formatIndianCurrency(totalInvestment)}
          </div>
        </div>

        <div>
          <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--dn-slate)', textTransform: 'uppercase' }}>First Major Maturity</div>
          <div style={{ fontSize: '1.15rem', fontWeight: 800, color: '#166534', marginTop: '0.2rem' }}>
            {firstMaturityYear || 'Ongoing'}
          </div>
        </div>

        <div>
          <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--dn-slate)', textTransform: 'uppercase' }}>Longest Horizon</div>
          <div style={{ fontSize: '1.15rem', fontWeight: 800, color: '#1E40AF', marginTop: '0.2rem' }}>
            {longestHorizonYear || 'Ongoing'}
          </div>
        </div>

        <div>
          <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--dn-slate)', textTransform: 'uppercase' }}>Recommended Schemes</div>
          <div style={{ fontSize: '1.15rem', fontWeight: 800, color: 'var(--dn-navy)', marginTop: '0.2rem' }}>
            {schemesCount} {schemesCount === 1 ? 'Scheme' : 'Schemes'}
          </div>
        </div>
      </div>

      {/* 2. No Silent Reinvestment Callout */}
      <div className="dn-no-reinvest-banner" style={{ marginTop: '1rem', padding: '0.75rem 1rem', background: '#FEF3C7', borderRadius: '8px', border: '1px solid #FDE68A', display: 'flex', alignItems: 'flex-start', gap: '0.6rem' }}>
        <AlertCircle size={18} color="#B45309" style={{ flexShrink: 0, marginTop: '2px' }} />
        <div style={{ fontSize: '0.85rem', color: '#92400E' }}>
          <strong>No Automatic Reinvestment Assumed:</strong> When a scheme matures, proceeds are displayed as available liquid cash. We do not artificially assume money continues compounding beyond its official statutory maturity.
        </div>
      </div>

      {/* 3. Milestone Valuations Cards */}
      {milestones.length > 0 && (
        <div className="dn-milestones-summary-box" style={{ marginTop: '1.5rem' }}>
          <h3 style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--dn-navy)', marginBottom: '0.75rem' }}>
            Portfolio Position at Key Maturity Milestones:
          </h3>
          <div className="dn-milestone-cards-grid">
            {milestones.map((ms) => (
              <div key={ms.valuation_date} className="dn-milestone-card">
                <div className="dn-milestone-date-row">
                  <Calendar size={15} color="var(--dn-red)" />
                  <strong className="dn-milestone-year">{ms.calendar_year}</strong>
                  <span className="dn-milestone-label">({ms.milestone_label})</span>
                </div>

                <div className="dn-milestone-total" style={{ marginTop: '0.5rem' }}>
                  <span className="dn-val-label">Portfolio Value in {ms.calendar_year}:</span>
                  <div className="dn-val-num">₹{formatIndianCurrency(ms.total_portfolio_value_inr)}</div>
                </div>

                <div className="dn-milestone-breakdown" style={{ marginTop: '0.5rem', fontSize: '0.8rem', color: 'var(--dn-slate-dark)', borderTop: '1px dashed #E2E8F0', paddingTop: '0.5rem' }}>
                  {ms.matured_cash_available_inr > 0 && (
                    <div style={{ display: 'flex', justifyContent: 'space-between', color: '#166534', fontWeight: 600 }}>
                      <span>Matured Liquid Cash:</span>
                      <span>₹{formatIndianCurrency(ms.matured_cash_available_inr)}</span>
                    </div>
                  )}
                  {ms.active_schemes_value_inr > 0 && (
                    <div style={{ display: 'flex', justifyContent: 'space-between', color: '#1E40AF', marginTop: '2px' }}>
                      <span>Active Ongoing Value:</span>
                      <span>₹{formatIndianCurrency(ms.active_schemes_value_inr)}</span>
                    </div>
                  )}
                  {ms.cumulative_payouts_received_inr > 0 && (
                    <div style={{ display: 'flex', justifyContent: 'space-between', color: '#92400E', marginTop: '2px' }}>
                      <span>Cumulative Payouts:</span>
                      <span>₹{formatIndianCurrency(ms.cumulative_payouts_received_inr)}</span>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 4. Chronological Lifecycle Events Stream */}
      {sortedEvents.length > 0 && (
        <div className="dn-events-stream-container" style={{ marginTop: '2rem' }}>
          <h3 style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--dn-navy)', marginBottom: '1rem' }}>
            Chronological Timeline Events
          </h3>

          <div className="dn-timeline-stream">
            {sortedEvents.map((ev, i) => {
              const isMaturity = ev.event_type === 'SCHEME_MATURITY';
              const isInception = ev.event_type === 'INCEPTION';
              const isPayout = ev.event_type === 'PERIODIC_PAYOUT';
              const schemeLabel = getSchemeDisplayName(ev.scheme_id, ev.scheme_name);

              return (
                <div key={i} className={`dn-timeline-node ${ev.event_type.toLowerCase()}`}>
                  <div className="dn-timeline-node-marker">
                    {isInception ? (
                      <span className="dn-marker-dot inception" />
                    ) : isMaturity ? (
                      <CheckCircle size={18} className="dn-marker-icon maturity" />
                    ) : (
                      <ArrowDownCircle size={18} className="dn-marker-icon payout" />
                    )}
                  </div>

                  <div className="dn-timeline-node-content">
                    <div className="dn-node-header">
                      <span className="dn-node-year">{ev.calendar_year}</span>
                      <span className="dn-node-date">({ev.event_date})</span>
                      <span className={`dn-node-type-badge ${ev.event_type.toLowerCase()}`}>
                        {isInception ? 'Inception' : isMaturity ? 'Maturity' : 'Periodic Payout'}
                      </span>
                    </div>

                    <div className="dn-node-title">
                      <strong>{schemeLabel}:</strong> {ev.description}
                    </div>

                    {isMaturity && ev.cash_released_inr > 0 && (
                      <div className="dn-node-cash-unlocked" style={{ marginTop: '0.25rem', color: '#166534', fontWeight: 700, fontSize: '0.88rem' }}>
                        🎉 ₹{formatIndianCurrency(ev.cash_released_inr)} liquid cash unlocked into your hands
                      </div>
                    )}

                    {isPayout && ev.amount_inr > 0 && (
                      <div className="dn-node-cash-payout" style={{ marginTop: '0.25rem', color: '#92400E', fontWeight: 600, fontSize: '0.85rem' }}>
                        +₹{formatIndianCurrency(ev.amount_inr)} credited to your Post Office Savings Account
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
};
