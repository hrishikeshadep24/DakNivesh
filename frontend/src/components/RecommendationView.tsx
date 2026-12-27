import React from 'react';
import type { CustomerRecommendationView, ClarifyingQuestion } from '../services/api';
import type { QuestionnaireState } from '../types/questionnaire';
import { PostOfficeChecklist } from './PostOfficeChecklist';
import { AllocationBreakdown } from './plan/AllocationBreakdown';
import { PlanRationaleSection } from './plan/PlanRationaleSection';
import { SchemeOutcomeCard } from './plan/SchemeOutcomeCard';
import { PortfolioTimelineView } from './plan/PortfolioTimelineView';
import { PortfolioGrowthChart } from './plan/PortfolioGrowthChart';
import { AssumptionsMethodologySection } from './plan/AssumptionsMethodologySection';
import { UserProfileSummary } from './plan/UserProfileSummary';
import { AdaptiveQuestionCard } from './AdaptiveQuestionCard';
import { formatIndianCurrency } from '../utils/indianCurrency';
import {
  Sparkles,
  AlertTriangle,
  Edit3,
  ExternalLink,
  TrendingUp,
  Clock,
  Layers,
  FileText,
} from 'lucide-react';

interface RecommendationViewProps {
  result: CustomerRecommendationView;
  userProfile?: QuestionnaireState | null;
  onResetQuestionnaire: () => void;
  onOpenSchemes: () => void;
  onSelectScheme?: (schemeId: string) => void;
  onAnswerClarification?: (answer: any, question: ClarifyingQuestion) => void;
  isSubmittingClarification?: boolean;
}

export const RecommendationView: React.FC<RecommendationViewProps> = ({
  result,
  userProfile,
  onResetQuestionnaire,
  onOpenSchemes,
  onSelectScheme,
  onAnswerClarification,
  isSubmittingClarification = false,
}) => {
  // Extract portfolio allocation and financial summaries
  const allocation = result.portfolio_allocation;
  const financialSummary = result.portfolio_financial_summary;
  const candidates = result.candidates || [];
  const allocationsList = allocation?.allocations || [];
  const activeAllocations = allocationsList.filter((a) => a.allocated_amount_inr > 0);

  const rawOutcomes = financialSummary?.scheme_outcomes || result.financial_outcomes || [];

  // Robust total investment resolution:
  // 1. Allocation total investment
  // 2. Sum of active allocation amounts
  // 3. User's entered investment amount from profile state
  // 4. Fallback 0
  const totalInvestment =
    (allocation && allocation.total_investment_inr > 0 ? allocation.total_investment_inr : null) ??
    (activeAllocations.length > 0 ? activeAllocations.reduce((sum, a) => sum + a.allocated_amount_inr, 0) : null) ??
    (userProfile && userProfile.amountNumber && userProfile.amountNumber > 0 ? userProfile.amountNumber : null) ??
    0;

  // Determine capacity evaluation mode:
  const isCapacityMode = Boolean(
    result.is_capacity_mode ||
    allocation?.allocation_status === 'CAPACITY_MODE' ||
    (activeAllocations.length === 0 && (candidates.length > 0 || rawOutcomes.length > 0))
  );

  // Synthesize effective outcomes if backend summary is absent or empty:
  let effectiveOutcomes = rawOutcomes;
  if (effectiveOutcomes.length === 0) {
    if (activeAllocations.length > 0) {
      effectiveOutcomes = activeAllocations.map((alloc) => {
        const cand = candidates.find((c) => c.scheme_id === alloc.scheme_id);
        return {
          scheme_id: alloc.scheme_id,
          scheme_name: alloc.scheme_name,
          allocated_amount_inr: alloc.allocated_amount_inr,
          tenure_months: cand?.statutory_constraints?.statutory_tenure_years ? cand.statutory_constraints.statutory_tenure_years * 12 : null,
          total_interest_earned_inr: 0,
          total_payout_received_inr: 0,
          total_financial_benefit_inr: alloc.allocated_amount_inr,
          value_classification: 'scheme_defined',
          maturity_amount_inr: alloc.allocated_amount_inr,
          calculation_status: 'INSUFFICIENT_DATA',
          status_explanation: 'Financial valuation pending authoritative backend calculation',
          rate_metadata: {
            nominal_rate_pct: 0,
            compounding_frequency: 'ANNUAL',
            payout_frequency: 'AT_MATURITY',
          },
          explanation_notes: alloc.allocation_reason ? [alloc.allocation_reason] : (cand?.why_included ? [cand.why_included] : []),
          yearly_projection: [],
        };
      });
    } else if (candidates.length > 0) {
      effectiveOutcomes = candidates.map((cand) => ({
        scheme_id: cand.scheme_id,
        scheme_name: cand.scheme_name,
        allocated_amount_inr: cand.allocated_amount_inr || totalInvestment,
        tenure_months: cand.statutory_constraints?.statutory_tenure_years ? cand.statutory_constraints.statutory_tenure_years * 12 : null,
        total_interest_earned_inr: 0,
        total_payout_received_inr: 0,
        total_financial_benefit_inr: cand.allocated_amount_inr || totalInvestment,
        value_classification: 'scheme_defined',
        maturity_amount_inr: cand.allocated_amount_inr || totalInvestment,
        calculation_status: 'INSUFFICIENT_DATA',
        status_explanation: 'Financial valuation pending authoritative backend calculation',
        rate_metadata: {
          nominal_rate_pct: 0,
          compounding_frequency: 'ANNUAL',
          payout_frequency: 'AT_MATURITY',
        },
        explanation_notes: cand.why_included ? [cand.why_included] : [],
        yearly_projection: [],
      }));
    } else if (result.primary_recommendation) {
      const p = result.primary_recommendation;
      effectiveOutcomes = [
        {
          scheme_id: p.scheme_id,
          scheme_name: p.scheme_name,
          allocated_amount_inr: totalInvestment,
          tenure_months: null,
          total_interest_earned_inr: 0,
          total_payout_received_inr: 0,
          total_financial_benefit_inr: totalInvestment,
          value_classification: 'scheme_defined',
          maturity_amount_inr: totalInvestment,
          calculation_status: 'INSUFFICIENT_DATA',
          status_explanation: 'Financial valuation pending authoritative backend calculation',
          rate_metadata: {
            nominal_rate_pct: 0,
            compounding_frequency: 'ANNUAL',
            payout_frequency: 'AT_MATURITY',
          },
          explanation_notes: p.why_recommended || [p.summary_headline],
          yearly_projection: [],
        },
      ];
    }
  }

  // Segregate outcomes into active allocated schemes vs unallocated comparison schemes:
  const allocatedOutcomes = isCapacityMode
    ? effectiveOutcomes
    : effectiveOutcomes.filter((o) => {
        const alloc = allocationsList.find((a) => a.scheme_id === o.scheme_id);
        return alloc ? alloc.allocated_amount_inr > 0 : (o.allocated_amount_inr || 0) > 0;
      });

  const unallocatedOutcomes = isCapacityMode
    ? []
    : effectiveOutcomes.filter((o) => {
        const alloc = allocationsList.find((a) => a.scheme_id === o.scheme_id);
        return alloc ? alloc.allocated_amount_inr === 0 : (o.allocated_amount_inr || 0) === 0;
      });

  // Resolve or aggregate timeline points for the Portfolio Growth Chart
  const effectiveTimeline = React.useMemo(() => {
    const rawTimeline = financialSummary?.timeline || (financialSummary as any)?.portfolio_timeline;
    if (rawTimeline && rawTimeline.length > 0) {
      return rawTimeline;
    }
    if (allocatedOutcomes.length === 0) return [];

    const maxTenureMonths = Math.max(...allocatedOutcomes.map((o) => o.tenure_months || 60), 12);
    const maxYears = Math.ceil(maxTenureMonths / 12);
    const startYr = new Date().getFullYear();
    const pts: any[] = [];

    const initialInvested = totalInvestment || allocatedOutcomes.reduce((s, o) => s + (o.allocated_amount_inr || 0), 0);
    pts.push({
      year_index: 0,
      calendar_year: startYr,
      portfolio_value_inr: initialInvested,
      total_portfolio_value_inr: initialInvested,
      portfolio_balance_inr: initialInvested,
      active_schemes_value_inr: initialInvested,
      cumulative_payouts_inr: 0,
      events: [],
    });

    for (let y = 1; y <= maxYears; y++) {
      let totalBal = 0;
      let cumPayouts = 0;
      for (const o of allocatedOutcomes) {
        const projections = o.yearly_projection || (o as any).yearly_projections || [];
        const pt = projections.find((p: any) => (p.year_index || p.year) === y);
        if (pt) {
          totalBal += pt.closing_balance_inr;
          cumPayouts += pt.cumulative_interest_inr || pt.payout_received_inr || 0;
        } else if (projections.length > 0) {
          const lastPt = projections[projections.length - 1];
          totalBal += (lastPt.closing_balance_inr || o.maturity_amount_inr || o.allocated_amount_inr || 0);
        } else {
          totalBal += (o.maturity_amount_inr || o.allocated_amount_inr || 0);
        }
      }
      const combinedVal = Math.round(totalBal + cumPayouts);
      pts.push({
        year_index: y,
        calendar_year: startYr + y,
        portfolio_value_inr: combinedVal,
        total_portfolio_value_inr: combinedVal,
        portfolio_balance_inr: Math.round(totalBal),
        active_schemes_value_inr: Math.round(totalBal),
        cumulative_payouts_inr: Math.round(cumPayouts),
        events: [],
      });
    }
    return pts;
  }, [financialSummary, allocatedOutcomes, totalInvestment]);

  // Scheme count strictly matches the actual number of schemes rendered in the primary plan
  // 1. Status: NEED_MORE_INFO
  if (result.status === 'NEED_MORE_INFO') {
    const firstQ = result.clarifying_questions && result.clarifying_questions.length > 0
      ? result.clarifying_questions[0]
      : null;

    if (firstQ) {
      return (
        <AdaptiveQuestionCard
          question={firstQ}
          onSubmitAnswer={(answer, q) => {
            if (onAnswerClarification) {
              onAnswerClarification(answer, q);
            }
          }}
          onBackToQuestionnaire={onResetQuestionnaire}
          isSubmitting={isSubmittingClarification}
        />
      );
    }
  }

  // 2. Status: NO_ELIGIBLE_SCHEMES (Authoritative statutory empty state)
  if (result.status === 'NO_ELIGIBLE_SCHEMES') {
    return (
      <div className="dn-rec-container">
        <div className="dn-rec-empty-card" role="region" aria-label="Statutory Eligibility Notice">
          <div className="dn-rec-empty-icon" aria-hidden="true">
            <AlertTriangle size={32} color="var(--dn-slate)" />
          </div>
          <span className="dn-badge-gray">Statutory Eligibility Notice</span>
          <h2 className="dn-rec-empty-title">No Statutorily Eligible Postal Schemes Found</h2>
          <p className="dn-rec-empty-desc">
            Based on mandatory statutory rules (such as residency requirements or entry age criteria),
            no postal savings scheme is currently eligible for the specified profile. All postal savings schemes
            require statutory eligibility criteria to be satisfied before an account can be opened.
          </p>
          <div style={{ display: 'flex', justifyContent: 'center', gap: '1rem', flexWrap: 'wrap', marginTop: '1.5rem' }}>
            <button
              type="button"
              className="dn-btn-primary"
              onClick={onResetQuestionnaire}
            >
              <Edit3 size={15} /> Adjust Profile Requirements
            </button>
            <button
              type="button"
              className="dn-btn-secondary"
              onClick={onOpenSchemes}
            >
              <ExternalLink size={15} /> Browse Postal Scheme Catalog
            </button>
          </div>
        </div>
      </div>
    );
  }

  // 3. Status: NO_FINANCIALLY_FEASIBLE_SCHEMES (Authoritative financial capacity empty state)
  if (result.status === 'NO_FINANCIALLY_FEASIBLE_SCHEMES') {
    return (
      <div className="dn-rec-container">
        <div className="dn-rec-empty-card" role="region" aria-label="Financial Capacity Notice">
          <div className="dn-rec-empty-icon" aria-hidden="true">
            <AlertTriangle size={32} color="var(--dn-slate)" />
          </div>
          <span className="dn-badge-gray">Financial Capacity Notice</span>
          <h2 className="dn-rec-empty-title">Investment Amount Outside Permissible Scheme Limits</h2>
          <p className="dn-rec-empty-desc">
            You are statutorily eligible for postal savings schemes, but the specified investment amount
            does not satisfy minimum deposit thresholds or exceeds statutory maximum limits for available schemes.
          </p>
          <div style={{ display: 'flex', justifyContent: 'center', gap: '1rem', flexWrap: 'wrap', marginTop: '1.5rem' }}>
            <button
              type="button"
              className="dn-btn-primary"
              onClick={onResetQuestionnaire}
            >
              <Edit3 size={15} /> Adjust Investment Amount
            </button>
            <button
              type="button"
              className="dn-btn-secondary"
              onClick={onOpenSchemes}
            >
              <ExternalLink size={15} /> Browse Postal Scheme Catalog
            </button>
          </div>
        </div>
      </div>
    );
  }

  // 4. Safe recovery fallback for unexpected legacy NO_MATCH
  if (result.status === 'NO_MATCH') {
    return (
      <div className="dn-rec-container">
        <div className="dn-rec-empty-card" role="region" aria-label="Review Preferences">
          <div className="dn-rec-empty-icon" aria-hidden="true">
            <AlertTriangle size={32} color="var(--dn-slate)" />
          </div>
          <span className="dn-badge-gray">Advisory Notice</span>
          <h2 className="dn-rec-empty-title">Unable to Generate Direct Recommendation</h2>
          <p className="dn-rec-empty-desc">
            Your preferences could not be matched directly to a primary postal scheme.
            Please review your investment duration, liquidity preference, or amount.
          </p>
          <div style={{ display: 'flex', justifyContent: 'center', gap: '1rem', flexWrap: 'wrap', marginTop: '1.5rem' }}>
            <button
              type="button"
              className="dn-btn-primary"
              onClick={onResetQuestionnaire}
            >
              <Edit3 size={15} /> Adjust Preferences
            </button>
            <button
              type="button"
              className="dn-btn-secondary"
              onClick={onOpenSchemes}
            >
              <ExternalLink size={15} /> Browse Postal Scheme Catalog
            </button>
          </div>
        </div>
      </div>
    );
  }

  const totalSchemesCount = allocatedOutcomes.length;

  // Extract ordered priorities from candidate positive drivers or assumptions if available
  const policyAssumptions = allocation?.policy_assumptions || {};
  const orderedPriorities = policyAssumptions.priority_order || [];

  return (
    <div className="dn-rec-container">
      {/* ────────────────────────────────────
          1. YOUR DAKNIVESH PLAN / RECOMMENDATIONS — EXECUTIVE HEADER
          ──────────────────────────────────── */}
      <div className="dn-plan-hero-header">
        <div className="dn-hero-tag-row">
          <span className="dn-rec-top-tag">
            <Sparkles size={14} style={{ display: 'inline', marginRight: '4px' }} />
            {isCapacityMode ? 'Personalized Scheme Selection' : 'Personalized Investment Plan'}
          </span>
          <span className="dn-badge-socsec">Official Postal Schemes</span>
        </div>

        <h1 className="dn-rec-page-title" style={{ marginTop: '0.5rem' }}>
          {isCapacityMode ? 'Your DakNivesh Recommendations' : 'Your DakNivesh Plan'}
        </h1>
        <p className="dn-rec-page-desc">
          {isCapacityMode
            ? 'Based on your age, profile context, and stated priorities, DakNivesh has evaluated statutorily eligible Indian Post Office schemes and their maximum capacity headroom.'
            : 'Based on your age, profile context, liquidity requirement, and stated priorities, DakNivesh has constructed a personalized, optimized investment plan across verified Indian Post Office schemes.'}
        </p>

        {result.status === 'ELIGIBLE_WITH_TRADEOFFS' && (
          <div
            style={{
              marginTop: '1rem',
              padding: '1rem 1.25rem',
              borderRadius: '10px',
              backgroundColor: '#fffbeb',
              border: '1.5px solid #fde68a',
              borderLeft: '5px solid #f59e0b',
              display: 'flex',
              alignItems: 'flex-start',
              gap: '0.75rem',
            }}
            role="note"
          >
            <div style={{ color: '#b45309', fontWeight: 700, fontSize: '0.92rem', whiteSpace: 'nowrap' }}>
              ℹ️ Horizon & Tax Trade-Off Advisory:
            </div>
            <div style={{ color: '#92400e', fontSize: '0.88rem', lineHeight: '1.4' }}>
              You indicated a short-term horizon (1–3 Years) alongside Section 80C Tax Benefits. Under Government of India Post Office rules, 1–3 year deposits do not qualify for Section 80C tax deductions. To satisfy your tax-saving and return priorities, the top-ranked schemes (NSC and 5-Year TD) require a 5-year statutory tenure. Full duration trade-offs are detailed on each scheme card below.
            </div>
          </div>
        )}

        {/* Top Executive Stats Card */}
        <div className="dn-plan-executive-banner" style={{ marginTop: '1.5rem' }}>
          <div className="dn-exec-stat">
            <span className="dn-exec-label">Total Investment</span>
            <div className="dn-exec-value primary">
              ₹{formatIndianCurrency(totalInvestment)}
            </div>
          </div>

          <div className="dn-exec-divider" />

          <div className="dn-exec-stat">
            <span className="dn-exec-label">Recommended Schemes</span>
            <div className="dn-exec-value">
              {totalSchemesCount} {totalSchemesCount === 1 ? 'Scheme' : 'Schemes'}
            </div>
          </div>

          {financialSummary?.max_horizon_years ? (
            <>
              <div className="dn-exec-divider" />
              <div className="dn-exec-stat">
                <span className="dn-exec-label">Portfolio Horizon</span>
                <div className="dn-exec-value">
                  {financialSummary.max_horizon_years} {financialSummary.max_horizon_years === 1 ? 'Year' : 'Years'}
                </div>
              </div>
            </>
          ) : null}

          <div className="dn-exec-divider" />

          <div className="dn-exec-stat">
            <span className="dn-exec-label">Allocation Mode</span>
            <div className="dn-exec-value" style={{ fontSize: '1rem' }}>
              {allocation?.allocation_status === 'FULLY_ALLOCATED' ? 'Fully Allocated' : isCapacityMode ? 'Capacity Evaluation' : 'Optimized'}
            </div>
          </div>
        </div>
      </div>

      {/* ────────────────────────────────────
          2. YOUR PROFILE SUMMARY
          ──────────────────────────────────── */}
      <UserProfileSummary
        userProfile={userProfile}
        totalInvestment={totalInvestment}
        onEditParameters={onResetQuestionnaire}
      />

      {/* ────────────────────────────────────
          3. RECOMMENDED SCHEMES & ALLOCATION
          ──────────────────────────────────── */}
      <div style={{ marginTop: '2.5rem' }}>
        <div className="dn-section-title-row" style={{ marginBottom: '1rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
            <Layers size={22} color="var(--dn-red)" />
            <h2 style={{ margin: 0, fontSize: '1.35rem', fontWeight: 800, color: 'var(--dn-navy)' }}>
              {!isCapacityMode
                ? (allocatedOutcomes.length >= 2 ? `Your Recommended Portfolio (${allocatedOutcomes.length} Schemes)` : 'Your Recommended Scheme')
                : 'Recommended Schemes'}
            </h2>
          </div>
          <span className="dn-badge-socsec">
            {!isCapacityMode
              ? (allocatedOutcomes.length >= 2 ? 'Multi-Scheme Portfolio' : 'Optimal Plan')
              : 'Personalized Selection'}
          </span>
        </div>

        {allocation && (
          <AllocationBreakdown
            totalInvestment={totalInvestment}
            allocations={allocationsList}
            allocationExplanation={allocation.allocation_explanation}
            isCapacityMode={isCapacityMode}
            candidates={candidates}
          />
        )}

        {allocatedOutcomes.length > 0 ? (
          <div className="dn-outcomes-list-grid" style={{ marginTop: '1.5rem' }}>
            {allocatedOutcomes.map((outcome, idx) => {
              const alloc = allocationsList.find((a) => a.scheme_id === outcome.scheme_id);
              const cand = candidates.find((c) => c.scheme_id === outcome.scheme_id);
              const schemeRank = cand?.rank ?? (idx + 1);
              return (
                <SchemeOutcomeCard
                  key={outcome.scheme_id}
                  outcome={outcome}
                  allocation={alloc}
                  candidate={cand}
                  rank={schemeRank}
                  isCapacityMode={isCapacityMode}
                  isMultiScheme={!isCapacityMode && allocatedOutcomes.length >= 2}
                  userHorizon={userProfile?.comfortableHorizon}
                  userHorizonYears={
                    userProfile?.comfortableHorizon === '1_TO_3_YEARS'
                      ? 3
                      : userProfile?.comfortableHorizon === '3_TO_5_YEARS'
                      ? 5
                      : userProfile?.comfortableHorizon === '5_TO_10_YEARS'
                      ? 10
                      : userProfile?.comfortableHorizon === '10_PLUS_YEARS'
                      ? 15
                      : undefined
                  }
                  onSelectScheme={onSelectScheme}
                />
              );
            })}
          </div>
        ) : (
          <div
            className="dn-rec-empty-box"
            style={{
              marginTop: '1.5rem',
              padding: '1.5rem',
              textAlign: 'center',
              background: '#F8FAFC',
              border: '1px solid #E2E8F0',
              borderRadius: '8px',
            }}
          >
            <p style={{ margin: 0, color: 'var(--dn-slate)' }}>
              No matching schemes could be recommended for this investment amount and criteria.
            </p>
          </div>
        )}
      </div>

      {/* ────────────────────────────────────
          3b. EVALUATED COMPARISON SCHEMES (ZERO ALLOCATION)
          ──────────────────────────────────── */}
      {unallocatedOutcomes.length > 0 && (
        <div style={{ marginTop: '2.5rem' }}>
          <div className="dn-section-title-row" style={{ marginBottom: '0.6rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
              <FileText size={22} color="var(--dn-slate)" />
              <h2 style={{ margin: 0, fontSize: '1.25rem', fontWeight: 800, color: 'var(--dn-navy)' }}>
                Evaluated Comparison Schemes
              </h2>
            </div>
            <span className="dn-badge-gray">Zero Capital Allocated</span>
          </div>
          <p style={{ margin: '0 0 1rem 0', color: 'var(--dn-slate)', fontSize: '0.9rem' }}>
            These schemes passed statutory eligibility and suitability evaluation, but received ₹0 allocation in your optimized portfolio because your top-ranked selection accommodated your investment criteria more efficiently.
          </p>

          <div className="dn-outcomes-list-grid">
            {unallocatedOutcomes.map((outcome, idx) => {
              const alloc = allocationsList.find((a) => a.scheme_id === outcome.scheme_id);
              const cand = candidates.find((c) => c.scheme_id === outcome.scheme_id);
              const schemeRank = cand?.rank ?? (allocatedOutcomes.length + idx + 1);
              return (
                <SchemeOutcomeCard
                  key={outcome.scheme_id}
                  outcome={outcome}
                  allocation={alloc}
                  candidate={cand}
                  rank={schemeRank}
                  isCapacityMode={isCapacityMode}
                  isMultiScheme={true}
                  userHorizon={userProfile?.comfortableHorizon}
                  userHorizonYears={
                    userProfile?.comfortableHorizon === '1_TO_3_YEARS'
                      ? 3
                      : userProfile?.comfortableHorizon === '3_TO_5_YEARS'
                      ? 5
                      : userProfile?.comfortableHorizon === '5_TO_10_YEARS'
                      ? 10
                      : userProfile?.comfortableHorizon === '10_PLUS_YEARS'
                      ? 15
                      : undefined
                  }
                  onSelectScheme={onSelectScheme}
                />
              );
            })}
          </div>
        </div>
      )}

      {/* ────────────────────────────────────
          4. HOW YOUR MONEY GROWS (AGGREGATE PORTFOLIO CHART)
          Rendered ONLY when 2 or more schemes are allocated.
          Single-scheme portfolios rely exclusively on the individual scheme growth graph above.
          ──────────────────────────────────── */}
      {!isCapacityMode && activeAllocations.length >= 2 && effectiveTimeline && effectiveTimeline.length > 0 && (
        <div style={{ marginTop: '2.5rem' }}>
          <div className="dn-section-title-row" style={{ marginBottom: '1rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
              <TrendingUp size={22} color="var(--dn-red)" />
              <h2 style={{ margin: 0, fontSize: '1.35rem', fontWeight: 800, color: 'var(--dn-navy)' }}>
                How Your Combined Portfolio Grows
              </h2>
            </div>
            <span className="dn-badge-gray">Combined Portfolio Growth</span>
          </div>

          <PortfolioGrowthChart
            timeline={effectiveTimeline}
            milestones={financialSummary?.milestone_valuations || []}
          />
        </div>
      )}

      {/* ────────────────────────────────────
          5. WHAT HAPPENS AT MATURITY & KEY MILESTONES
          ──────────────────────────────────── */}
      {financialSummary && (
        <div style={{ marginTop: '2.5rem' }}>
          <div className="dn-section-title-row" style={{ marginBottom: '1rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
              <Clock size={22} color="var(--dn-red)" />
              <h2 style={{ margin: 0, fontSize: '1.35rem', fontWeight: 800, color: 'var(--dn-navy)' }}>
                What Happens at Maturity
              </h2>
            </div>
            <span className="dn-badge-gray">Lifecycle & Milestones</span>
          </div>

          <PortfolioTimelineView
            events={financialSummary.portfolio_events}
            milestones={financialSummary.milestone_valuations}
            totalInvestment={totalInvestment}
            schemesCount={totalSchemesCount}
          />
        </div>
      )}

      {/* ────────────────────────────────────
          6. WHY THIS PLAN? RATIONALE & TRADE-OFFS
          ──────────────────────────────────── */}
      <div style={{ marginTop: '2.5rem' }}>
        <PlanRationaleSection
          candidates={candidates}
          allocations={allocationsList}
          orderedPriorities={orderedPriorities}
        />
      </div>

      {/* ────────────────────────────────────
          7. INTERACTIVE POST OFFICE CHECKLIST
          ──────────────────────────────────── */}
      <div style={{ marginTop: '2.5rem' }}>
        <PostOfficeChecklist
          recommendedSchemeName={activeAllocations[0]?.scheme_name || effectiveOutcomes[0]?.scheme_name || 'Post Office Savings'}
          schemeId={activeAllocations[0]?.scheme_id || effectiveOutcomes[0]?.scheme_id || 'PO_SB'}
        />
      </div>

      {/* ────────────────────────────────────
          8. REVIEW OR CHANGE INPUTS
          ──────────────────────────────────── */}
      <div className="dn-edit-info-box" style={{ marginTop: '2.5rem' }}>
        <div>
          <h4 className="dn-edit-info-title">Review or change your investment parameters</h4>
          <p className="dn-edit-info-desc">
            Need to change your total investment amount, time horizon, or priorities? You can adjust your inputs at any time to generate a revised plan.
          </p>
        </div>
        <button
          type="button"
          className="dn-btn-secondary"
          onClick={onResetQuestionnaire}
        >
          <Edit3 size={15} /> Edit My Parameters
        </button>
      </div>

      {/* ────────────────────────────────────
          9. ASSUMPTIONS & METHODOLOGY (COLLAPSED DRAWER)
          ──────────────────────────────────── */}
      <div style={{ marginTop: '2.5rem' }}>
        <AssumptionsMethodologySection
          summary={financialSummary}
          allocation={allocation}
          asOfPolicyDate={result.as_of_policy_date}
        />
      </div>

      {/* ────────────────────────────────────
          10. STATUTORY LEGAL NOTICE
          ──────────────────────────────────── */}
      <div className="dn-rec-disclaimer-box" role="note" style={{ marginTop: '2rem' }}>
        <strong>Statutory Notice:</strong> {result.disclaimer}{' '}
        Small savings interest rates are reviewed quarterly by the Ministry of Finance, Government of India, and are subject to official Gazette notifications. Dak Nivesh is an independent decision-support platform and does not offer financial guarantees or act as an official government transaction portal.
      </div>
    </div>
  );
};

