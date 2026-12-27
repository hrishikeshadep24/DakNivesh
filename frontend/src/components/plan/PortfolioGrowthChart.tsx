import React from 'react';
import type { PortfolioTimelinePoint, MilestoneValuation } from '../../services/api';
import { formatIndianCurrency } from '../../utils/indianCurrency';
import { TrendingUp, AlertCircle } from 'lucide-react';

interface PortfolioGrowthChartProps {
  timeline: PortfolioTimelinePoint[];
  milestones?: MilestoneValuation[];
}

export const PortfolioGrowthChart: React.FC<PortfolioGrowthChartProps> = ({
  timeline,
  milestones = [],
}) => {
  const [hoveredIdx, setHoveredIdx] = React.useState<number | null>(null);

  if (!timeline || timeline.length === 0) return null;

  // Find bounds for responsive SVG scaling
  const maxVal = Math.max(
    ...timeline.map((pt) => pt.portfolio_value_inr),
    ...milestones.map((m) => m.total_portfolio_value_inr),
    1000
  );
  const minVal = 0;

  const width = 760;
  const height = 280;
  const padLeft = 80;
  const padRight = 35;
  const padTop = 35;
  const padBottom = 45;

  const plotWidth = width - padLeft - padRight;
  const plotHeight = height - padTop - padBottom;

  const points = timeline.map((pt, idx) => {
    const x = padLeft + (idx / Math.max(timeline.length - 1, 1)) * plotWidth;
    const y = padTop + plotHeight - ((pt.portfolio_value_inr - minVal) / (maxVal - minVal)) * plotHeight;
    const matchedMilestone = milestones.find((m) => m.calendar_year === pt.calendar_year);
    return { x, y, pt, milestone: matchedMilestone };
  });

  const pathD = points.reduce((acc, curr, idx) => {
    return idx === 0 ? `M ${curr.x} ${curr.y}` : `${acc} L ${curr.x} ${curr.y}`;
  }, '');

  const areaD = `${pathD} L ${points[points.length - 1].x} ${padTop + plotHeight} L ${points[0].x} ${padTop + plotHeight} Z`;

  // Determine tick markers for Y axis (4 levels)
  const yTicks = [
    { val: maxVal, label: `₹${formatIndianCurrency(Math.round(maxVal))}` },
    { val: maxVal * 0.66, label: `₹${formatIndianCurrency(Math.round(maxVal * 0.66))}` },
    { val: maxVal * 0.33, label: `₹${formatIndianCurrency(Math.round(maxVal * 0.33))}` },
    { val: 0, label: '₹0' },
  ];

  return (
    <section className="dn-growth-chart-card" aria-labelledby="growth-chart-title">
      <div className="dn-chart-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
          <TrendingUp size={22} color="var(--dn-red)" />
          <h2 id="growth-chart-title" className="dn-chart-title" style={{ margin: 0, fontSize: '1.25rem', fontWeight: 800, color: 'var(--dn-navy)' }}>
            How Your Money Grows Over Time
          </h2>
        </div>
        <span className="dn-badge-socsec">Consistent Valuation</span>
      </div>

      <p className="dn-chart-subtitle" style={{ marginTop: '0.4rem', color: 'var(--dn-slate)', fontSize: '0.9rem' }}>
        Track your projected total portfolio balance across years. When a fixed-tenure scheme matures, its proceeds remain held as available liquid cash.
      </p>

      {/* Responsive SVG Chart — Fluid mobile-first layout with zero horizontal overflow */}
      <div className="dn-svg-container" style={{ marginTop: '1.25rem', width: '100%', maxWidth: '100%' }}>
        <svg
          viewBox={`0 0 ${width} ${height}`}
          style={{ width: '100%', height: 'auto', display: 'block', maxHeight: '320px' }}
          role="img"
          aria-label="Portfolio progression chart"
        >
          <defs>
            <linearGradient id="growthGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#D71920" stopOpacity="0.22" />
              <stop offset="100%" stopColor="#D71920" stopOpacity="0.01" />
            </linearGradient>
          </defs>

          {/* Grid lines & Y Axis */}
          {yTicks.map((tick, i) => {
            const yPos = padTop + plotHeight - ((tick.val - minVal) / (maxVal - minVal)) * plotHeight;
            return (
              <g key={i}>
                <line
                  x1={padLeft}
                  y1={yPos}
                  x2={padLeft + plotWidth}
                  y2={yPos}
                  stroke="#E2E8F0"
                  strokeDasharray="4,4"
                  strokeWidth="1"
                />
                <text
                  x={padLeft - 10}
                  y={yPos + 4}
                  textAnchor="end"
                  fontSize="11"
                  fill="#64748B"
                  fontWeight="600"
                >
                  {tick.label}
                </text>
              </g>
            );
          })}

          {/* Area under curve */}
          <path d={areaD} fill="url(#growthGradient)" />

          {/* Main line */}
          <path d={pathD} fill="none" stroke="#D71920" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />

          {/* Data points & X Axis labels */}
          {points.map((p, idx) => {
            const isMilestone = !!p.milestone;
            const showLabel =
              isMilestone ||
              timeline.length <= 8 ||
              idx === 0 ||
              idx === timeline.length - 1 ||
              idx % Math.ceil(timeline.length / 5) === 0;

            return (
              <g
                key={idx}
                onMouseEnter={() => setHoveredIdx(idx)}
                onMouseLeave={() => setHoveredIdx(null)}
                onClick={() => setHoveredIdx(hoveredIdx === idx ? null : idx)}
                style={{ cursor: 'pointer' }}
              >
                {/* Milestone vertical indicator line */}
                {isMilestone && (
                  <line
                    x1={p.x}
                    y1={padTop}
                    x2={p.x}
                    y2={padTop + plotHeight}
                    stroke="#D97706"
                    strokeDasharray="3,3"
                    strokeWidth="1.5"
                    opacity="0.75"
                  />
                )}

                <circle
                  cx={p.x}
                  cy={p.y}
                  r={hoveredIdx === idx ? (isMilestone ? 7.5 : 5.5) : (isMilestone ? 6 : 4)}
                  fill={isMilestone ? '#D97706' : '#FFFFFF'}
                  stroke={isMilestone ? '#92400E' : '#D71920'}
                  strokeWidth={hoveredIdx === idx ? 3 : 2}
                />

                {/* Milestone Tag above point */}
                {isMilestone && (
                  <text
                    x={p.x}
                    y={Math.max(p.y - 10, padTop + 5)}
                    textAnchor="middle"
                    fontSize="10"
                    fill="#92400E"
                    fontWeight="700"
                  >
                    ★ Maturity ({p.pt.calendar_year})
                  </text>
                )}

                {showLabel && (
                  <text
                    x={p.x}
                    y={padTop + plotHeight + 20}
                    textAnchor="middle"
                    fontSize="11"
                    fill={isMilestone ? '#92400E' : '#475569'}
                    fontWeight={isMilestone || hoveredIdx === idx ? '700' : '600'}
                  >
                    {p.pt.calendar_year}
                  </text>
                )}
              </g>
            );
          })}

          {/* Tooltip Overlay */}
          {hoveredIdx !== null && points[hoveredIdx] && (() => {
            const hp = points[hoveredIdx];
            const boxW = 160;
            const boxH = hp.milestone ? 58 : 46;
            const boxX = Math.min(Math.max(hp.x - boxW / 2, 10), width - boxW - 10);
            const boxY = Math.max(hp.y - boxH - 12, 10);
            return (
              <g pointerEvents="none">
                <rect
                  x={boxX}
                  y={boxY}
                  width={boxW}
                  height={boxH}
                  rx="6"
                  fill="#0F172A"
                  opacity="0.94"
                />
                <text x={boxX + boxW / 2} y={boxY + 16} textAnchor="middle" fill="#F8FAFC" fontSize="10" fontWeight="700">
                  {hp.pt.calendar_year} {(hp.pt.year ?? hp.pt.year_index) === 0 ? '(Inception)' : `(Year ${hp.pt.year ?? hp.pt.year_index ?? 1})`}
                </text>
                <text x={boxX + boxW / 2} y={boxY + 34} textAnchor="middle" fill="#38BDF8" fontSize="12" fontWeight="800">
                  ₹{formatIndianCurrency(Math.round(hp.pt.portfolio_value_inr))}
                </text>
                {hp.milestone && (
                  <text x={boxX + boxW / 2} y={boxY + 48} textAnchor="middle" fill="#F59E0B" fontSize="9" fontWeight="700">
                    ★ Scheme Maturity Milestone
                  </text>
                )}
              </g>
            );
          })()}
        </svg>
      </div>

      <div className="dn-chart-legend" style={{ marginTop: '1rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem', fontSize: '0.82rem', color: 'var(--dn-slate)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
            <span style={{ width: '14px', height: '3px', backgroundColor: '#D71920', display: 'inline-block', borderRadius: '2px' }} />
            <span>Total Portfolio Value</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
            <span style={{ width: '8px', height: '8px', backgroundColor: '#D97706', borderRadius: '50%', display: 'inline-block' }} />
            <span style={{ color: '#92400E', fontWeight: 600 }}>★ Scheme Maturity Milestone</span>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', color: '#92400E', fontSize: '0.8rem' }}>
          <AlertCircle size={14} />
          <span>No automatic reinvestment assumed after maturity.</span>
        </div>
      </div>
    </section>
  );
};
