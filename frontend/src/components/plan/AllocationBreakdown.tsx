import React from 'react';
import type { SchemeAllocation, RecommendedCandidate } from '../../services/api';
import { formatIndianCurrency } from '../../utils/indianCurrency';
import { getSchemeDisplayName } from '../../utils/schemeDisplayNames';
import { Layers, ShieldCheck } from 'lucide-react';

interface AllocationBreakdownProps {
  totalInvestment: number;
  allocations: SchemeAllocation[];
  allocationExplanation: string;
  isCapacityMode?: boolean;
  candidates?: RecommendedCandidate[];
}

// Consistent palette for scheme allocation visualization
const SCHEME_PALETTE = [
  '#D71920', // Postal Red
  '#1E40AF', // Classic Blue
  '#0D9488', // Teal
  '#D97706', // Amber / Gold
  '#7C3AED', // Violet
  '#059669', // Emerald
];

const getRoleBadgeInfo = (role: string) => {
  switch (role) {
    case 'PRIMARY_GROWTH':
      return { label: 'Primary Growth', bg: '#EFF6FF', text: '#1E40AF', border: '#BFDBFE' };
    case 'CAPITAL_ABSORPTION':
      return { label: 'Capital Absorption', bg: '#FDF2F8', text: '#9D174D', border: '#FBCFE8' };
    case 'LIQUIDITY_BUFFER':
      return { label: 'Liquidity Buffer', bg: '#F0FDF4', text: '#166534', border: '#BBF7D0' };
    case 'REGULAR_PAYOUT':
      return { label: 'Periodic Income', bg: '#FEF3C7', text: '#92400E', border: '#FDE68A' };
    case 'TAX_EFFICIENCY':
      return { label: 'Tax Efficiency', bg: '#F5F3FF', text: '#5B21B6', border: '#DDD6FE' };
    default:
      return { label: 'Core Portfolio', bg: '#F1F5F9', text: '#334155', border: '#CBD5E1' };
  }
};

export const AllocationBreakdown: React.FC<AllocationBreakdownProps> = ({
  totalInvestment,
  allocations,
  allocationExplanation,
  isCapacityMode = false,
  candidates = [],
}) => {
  const activeAllocations = allocations.filter((a) => a.allocated_amount_inr > 0);

  return (
    <div className="dn-allocation-breakdown-card" role="region" aria-label="Portfolio Allocation Breakdown">
      <div className="dn-allocation-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
          <Layers size={22} color="var(--dn-red)" />
          <h2 className="dn-allocation-title" style={{ margin: 0 }}>
            {isCapacityMode ? 'Statutory Headroom & Capacity' : 'Allocation Breakdown'}
          </h2>
        </div>
        <div
          className="dn-total-allocated-badge"
          style={isCapacityMode ? { backgroundColor: '#F8FAFC', border: '1px solid #CBD5E1' } : undefined}
        >
          <span className="dn-total-label">{isCapacityMode ? 'Available Investment:' : 'Total Allocated:'}</span>
          <span className="dn-total-val" style={isCapacityMode ? { color: 'var(--dn-navy)' } : undefined}>
            ₹{formatIndianCurrency(totalInvestment)}
          </span>
        </div>
      </div>

      <p className="dn-allocation-subtitle" style={{ marginTop: '0.5rem', color: 'var(--dn-slate)' }}>
        {isCapacityMode
          ? `Evaluating individual scheme capacity for ₹${formatIndianCurrency(totalInvestment)}. Each recommended scheme is displayed with its maximum eligible headroom without executing an actual portfolio split.`
          : allocationExplanation}
      </p>

      {/* Proportional Multi-Segment Horizontal Bar or Capacity Mode Notice */}
      {isCapacityMode ? (
        <div
          style={{
            marginTop: '1.25rem',
            padding: '0.85rem 1rem',
            backgroundColor: '#F8FAFC',
            borderRadius: '8px',
            border: '1px dashed #CBD5E1',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            flexWrap: 'wrap',
            gap: '0.5rem',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--dn-navy)', fontWeight: 600, fontSize: '0.88rem' }}>
            <ShieldCheck size={18} color="var(--dn-navy)" />
            <span>Capacity Evaluation: No capital deployed. Showing individual headroom for ₹{formatIndianCurrency(totalInvestment)}.</span>
          </div>
          <span style={{ fontSize: '0.78rem', color: 'var(--dn-slate)', fontWeight: 600 }}>
            Actual portfolio deployment: Not specified
          </span>
        </div>
      ) : (
        <div
          className="dn-allocation-bar-container"
          style={{
            marginTop: '1.25rem',
            height: '24px',
            borderRadius: '8px',
            overflow: 'hidden',
            display: 'flex',
            backgroundColor: '#E2E8F0',
            boxShadow: 'inset 0 1px 2px rgba(0,0,0,0.1)',
          }}
        >
          {activeAllocations.map((alloc, idx) => {
            const color = SCHEME_PALETTE[idx % SCHEME_PALETTE.length];
            return (
              <div
                key={alloc.scheme_id}
                style={{
                  width: `${alloc.allocation_percentage}%`,
                  minWidth: '4px',
                  backgroundColor: color,
                  transition: 'width 0.6s ease-in-out',
                  position: 'relative',
                }}
                title={`${alloc.scheme_name}: ₹${formatIndianCurrency(alloc.allocated_amount_inr)} (${alloc.allocation_percentage.toFixed(1)}%)`}
              />
            );
          })}
        </div>
      )}

      {/* Numerical Data Rows / Cards: Scheme -> Amount -> Percentage */}
      <div className="dn-allocation-grid" style={{ marginTop: '1.25rem' }}>
        {isCapacityMode && activeAllocations.length === 0
          ? candidates.map((cand, idx) => {
              const color = SCHEME_PALETTE[idx % SCHEME_PALETTE.length];
              const badge = getRoleBadgeInfo(cand.role || 'PRIMARY_GROWTH');
              const maxCap = cand.allocation_capacity?.maximum_allocatable_amount_inr ?? totalInvestment;
              const isCapped = cand.allocation_capacity?.is_statutorily_capped;

              return (
                <div key={cand.scheme_id} className="dn-allocation-item-card">
                  <div className="dn-alloc-color-bar" style={{ backgroundColor: color }} />
                  <div className="dn-alloc-details">
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '0.5rem', flexWrap: 'wrap' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <span
                          style={{
                            width: '10px',
                            height: '10px',
                            borderRadius: '50%',
                            backgroundColor: color,
                            display: 'inline-block',
                          }}
                        />
                        <strong className="dn-alloc-name">
                          {getSchemeDisplayName(cand.scheme_id, cand.scheme_name)}
                        </strong>
                      </div>
                      <span
                        className="dn-role-badge"
                        style={{
                          backgroundColor: badge.bg,
                          color: badge.text,
                          border: `1px solid ${badge.border}`,
                          fontSize: '0.75rem',
                          fontWeight: 600,
                          padding: '0.2rem 0.6rem',
                          borderRadius: '12px',
                        }}
                      >
                        {badge.label}
                      </span>
                    </div>

                    <div className="dn-alloc-figures-row" style={{ marginTop: '0.6rem', display: 'flex', alignItems: 'baseline', justifyContent: 'space-between' }}>
                      <div className="dn-alloc-rupee" style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--dn-navy)' }}>
                        ₹{formatIndianCurrency(maxCap)}
                      </div>
                      <div className="dn-alloc-percentage" style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--dn-slate)' }}>
                        Maximum Eligible Headroom
                      </div>
                    </div>

                    <div className="dn-alloc-reason-text" style={{ marginTop: '0.5rem', fontSize: '0.85rem', color: 'var(--dn-slate-dark)' }}>
                      {cand.why_included || 'Statutorily eligible scheme aligned with your financial priorities.'}
                    </div>

                    {isCapped && cand.allocation_capacity?.statutory_limit_inr && (
                      <div className="dn-alloc-constraint-note" style={{ marginTop: '0.35rem', fontSize: '0.8rem', color: '#B45309' }}>
                        <ShieldCheck size={14} style={{ display: 'inline', verticalAlign: 'text-bottom', marginRight: '4px' }} />
                        <strong>Statutory Limit:</strong> Capped at ₹{formatIndianCurrency(cand.allocation_capacity.statutory_limit_inr)}
                      </div>
                    )}
                  </div>
                </div>
              );
            })
          : activeAllocations.map((alloc, idx) => {
              const color = SCHEME_PALETTE[idx % SCHEME_PALETTE.length];
              const badge = getRoleBadgeInfo(alloc.role);

              return (
                <div key={alloc.scheme_id} className="dn-allocation-item-card">
                  <div className="dn-alloc-color-bar" style={{ backgroundColor: color }} />
                  <div className="dn-alloc-details">
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '0.5rem', flexWrap: 'wrap' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <span
                          style={{
                            width: '10px',
                            height: '10px',
                            borderRadius: '50%',
                            backgroundColor: color,
                            display: 'inline-block',
                          }}
                        />
                        <strong className="dn-alloc-name">
                          {getSchemeDisplayName(alloc.scheme_id, alloc.scheme_name)}
                        </strong>
                      </div>
                      <span
                        className="dn-role-badge"
                        style={{
                          backgroundColor: badge.bg,
                          color: badge.text,
                          border: `1px solid ${badge.border}`,
                          fontSize: '0.75rem',
                          fontWeight: 600,
                          padding: '0.2rem 0.6rem',
                          borderRadius: '12px',
                        }}
                      >
                        {badge.label}
                      </span>
                    </div>

                    <div className="dn-alloc-figures-row" style={{ marginTop: '0.6rem', display: 'flex', alignItems: 'baseline', justifyContent: 'space-between' }}>
                      <div className="dn-alloc-rupee" style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--dn-navy)' }}>
                        ₹{formatIndianCurrency(alloc.allocated_amount_inr)}
                      </div>
                      <div className="dn-alloc-percentage" style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--dn-slate)' }}>
                        {alloc.allocation_percentage.toFixed(1)}% of capital
                      </div>
                    </div>

                    <div className="dn-alloc-reason-text" style={{ marginTop: '0.5rem', fontSize: '0.85rem', color: 'var(--dn-slate-dark)' }}>
                      {alloc.allocation_reason}
                    </div>

                    {alloc.limiting_factor && (
                      <div className="dn-alloc-constraint-note" style={{ marginTop: '0.35rem', fontSize: '0.8rem', color: '#B45309' }}>
                        <ShieldCheck size={14} style={{ display: 'inline', verticalAlign: 'text-bottom', marginRight: '4px' }} />
                        <strong>Capacity factor:</strong> {alloc.limiting_factor}
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
      </div>
    </div>
  );
};
