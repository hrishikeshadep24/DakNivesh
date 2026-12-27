import React, { useState } from 'react';
import type { PortfolioFinancialSummary, PortfolioAllocation } from '../../services/api';
import { ChevronDown, ChevronUp, Cpu, FileCheck } from 'lucide-react';

interface AssumptionsMethodologySectionProps {
  summary?: PortfolioFinancialSummary | null;
  allocation?: PortfolioAllocation | null;
  asOfPolicyDate: string;
}

export const AssumptionsMethodologySection: React.FC<AssumptionsMethodologySectionProps> = ({
  summary,
  allocation,
  asOfPolicyDate,
}) => {
  const [openAssumptions, setOpenAssumptions] = useState<boolean>(false);
  const [openMethodology, setOpenMethodology] = useState<boolean>(false);

  const formattedDate = new Date(asOfPolicyDate).toLocaleDateString('en-IN', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  });

  return (
    <section className="dn-assumptions-container" aria-labelledby="assumptions-heading">
      {/* 1. Collapsible Assumptions Drawer */}
      <div className="dn-accordion-item">
        <button
          type="button"
          className="dn-accordion-trigger"
          onClick={() => setOpenAssumptions(!openAssumptions)}
          aria-expanded={openAssumptions}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
            <FileCheck size={20} color="var(--dn-red)" />
            <span style={{ fontWeight: 700, fontSize: '1rem', color: 'var(--dn-navy)' }}>
              Assumptions & Disclosures
            </span>
          </div>
          {openAssumptions ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
        </button>

        {openAssumptions && (
          <div className="dn-accordion-content">
            <ul className="dn-assumptions-list">
              <li>
                <strong>Statutory Policy Date:</strong> Evaluated as of {formattedDate}. All interest rates and eligibility terms reflect Government of India Gazette notifications active on this date.
              </li>
              <li>
                <strong>No Automatic Reinvestment Policy:</strong> When a scheme matures, proceeds are held as liquid cash available to the investor. No hypothetical future reinvestment or continuation yield is assumed.
              </li>
              <li>
                <strong>Classification Distinction:</strong> Figures labeled <em>Scheme-Defined</em> carry statutory rate locks for their entire duration. Figures labeled <em>Projected</em> (e.g. Sukanya Samriddhi or PPF) use current notified rates and are subject to official quarterly reviews by the Ministry of Finance.
              </li>
              <li>
                <strong>Taxation Context:</strong> Section 80C tax deduction benefits are applicable under the Old Tax Regime up to ₹1,50,000 annually. Interest income treatment follows standard Income Tax Act rules.
              </li>
              <li>
                <strong>Denomination Multiples:</strong> Allocations strictly observe statutory minimum deposit rules and permissible denomination multiples (e.g. multiples of ₹100 or ₹1,000).
              </li>
            </ul>

            {summary?.key_portfolio_assumptions && summary.key_portfolio_assumptions.length > 0 && (
              <div style={{ marginTop: '0.75rem', paddingTop: '0.75rem', borderTop: '1px dashed #CBD5E1' }}>
                <strong style={{ fontSize: '0.85rem', color: 'var(--dn-navy)' }}>Calculations Summary Notes:</strong>
                <ul style={{ paddingLeft: '1.25rem', marginTop: '0.25rem', fontSize: '0.85rem', color: 'var(--dn-slate)' }}>
                  {summary.key_portfolio_assumptions.map((note, i) => (
                    <li key={i}>{note}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </div>

      {/* 2. Collapsible Methodology Drawer */}
      <div className="dn-accordion-item" style={{ marginTop: '0.75rem' }}>
        <button
          type="button"
          className="dn-accordion-trigger"
          onClick={() => setOpenMethodology(!openMethodology)}
          aria-expanded={openMethodology}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
            <Cpu size={20} color="var(--dn-red)" />
            <span style={{ fontWeight: 700, fontSize: '1rem', color: 'var(--dn-navy)' }}>
              How DakNivesh Decided (Methodology Transparency)
            </span>
          </div>
          {openMethodology ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
        </button>

        {openMethodology && (
          <div className="dn-accordion-content">
            <p style={{ fontSize: '0.9rem', color: 'var(--dn-slate)', marginBottom: '1rem', lineHeight: '1.5' }}>
              DakNivesh computes eligibility, suitability, allocation, and financial outcomes using structured rules and deterministic calculations. AI may be used to explain the computed result, but does not determine the investment allocation or financial calculations:
            </p>

            <div className="dn-methodology-steps-grid">
              <div className="dn-method-step-card">
                <div className="dn-method-step-num">1</div>
                <div className="dn-method-step-body">
                  <strong>Statutory Eligibility Filter:</strong>
                  <span>Checks age, residency, and qualifying beneficiary criteria across 27 canonical Indian Post Office savings schemes.</span>
                </div>
              </div>

              <div className="dn-method-step-card">
                <div className="dn-method-step-num">2</div>
                <div className="dn-method-step-body">
                  <strong>Multi-Criteria Suitability (TOPSIS):</strong>
                  <span>Compares eligible schemes against your explicit priority hierarchy across return, safety, duration, liquidity, and tax benefits.</span>
                </div>
              </div>

              <div className="dn-method-step-card">
                <div className="dn-method-step-num">3</div>
                <div className="dn-method-step-body">
                  <strong>Candidate Set Selection:</strong>
                  <span>Selects 1 to $N$ complementary schemes based on statutory capacity saturation (e.g. ₹1.5L annual cap) and portfolio diversification.</span>
                </div>
              </div>

              <div className="dn-method-step-card">
                <div className="dn-method-step-num">4</div>
                <div className="dn-method-step-body">
                  <strong>Constrained Portfolio Allocation:</strong>
                  <span>Solves constrained capital optimization enforcing exact capital conservation ($\sum x_i = C$), statutory floors, and deposit multiples.</span>
                </div>
              </div>

              <div className="dn-method-step-card">
                <div className="dn-method-step-num">5</div>
                <div className="dn-method-step-body">
                  <strong>Financial Outcome Engine:</strong>
                  <span>Calculates closed-form compound interest, periodic payouts, date-explicit milestone valuations, and lifecycle timeline events.</span>
                </div>
              </div>
            </div>

            {allocation?.audit_notes && allocation.audit_notes.length > 0 && (
              <div className="dn-audit-notes-box" style={{ marginTop: '1.25rem' }}>
                <strong style={{ fontSize: '0.85rem', color: 'var(--dn-navy)' }}>Allocation Audit Trace:</strong>
                <ul style={{ paddingLeft: '1.25rem', marginTop: '0.35rem', fontSize: '0.8rem', color: 'var(--dn-slate)' }}>
                  {allocation.audit_notes.map((an, i) => (
                    <li key={i}>{an}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  );
};
