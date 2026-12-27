import React from 'react';
import { PostalMotif } from './common/PostalMotif';
import {
  ArrowRight,
  ShieldCheck,
  Scale,
  Sparkles,
  UserCheck,
  CheckCircle2,
  SlidersHorizontal,
  FileCheck2,
  Lock,
  Compass,
  ChevronRight,
} from 'lucide-react';

interface LandingPageProps {
  onStartQuestionnaire: () => void;
  onExploreSchemes: () => void;
}

export const LandingPage: React.FC<LandingPageProps> = ({
  onStartQuestionnaire,
  onExploreSchemes,
}) => {
  return (
    <div className="dn-landing-page">
      {/* 1. HERO SECTION */}
      <section className="dn-hero" aria-labelledby="hero-heading">
        {/* Subtle postal flowing curve background */}
        <PostalMotif variant="hero" opacity={0.65} />

        <div className="dn-hero-content">
          {/* Subtle pill tag */}
          <div className="dn-pill-badge">
            <span className="dn-pill-dot" />
            <span>Independent Citizen Decision Support</span>
          </div>

          <h1 id="hero-heading" className="dn-hero-title">
            Make your savings decision simpler.
          </h1>

          <p className="dn-hero-subtitle">
            Tell us about your goals and priorities. Dak Nivesh helps you understand eligible
            postal savings options and explains why they may fit your needs.
          </p>

          <div className="dn-hero-actions">
            <button
              type="button"
              className="dn-btn-primary dn-btn-lg"
              onClick={onStartQuestionnaire}
            >
              <span>Get Started</span>
              <ArrowRight size={18} aria-hidden="true" />
            </button>
            <button
              type="button"
              className="dn-btn-secondary dn-btn-lg"
              onClick={onExploreSchemes}
            >
              <Compass size={18} aria-hidden="true" />
              <span>Explore Schemes</span>
            </button>
          </div>

          {/* Abstract Decision Journey Visual: profile → eligibility → comparison → recommendation */}
          <div className="dn-journey-preview" aria-label="Decision journey overview">
            <div className="dn-journey-step-pill">
              <div className="dn-journey-icon dn-journey-icon-red">
                <UserCheck size={16} />
              </div>
              <div className="dn-journey-text">
                <span className="dn-journey-label">Step 1</span>
                <span className="dn-journey-val">Citizen Profile</span>
              </div>
            </div>

            <div className="dn-journey-arrow" aria-hidden="true">→</div>

            <div className="dn-journey-step-pill">
              <div className="dn-journey-icon dn-journey-icon-slate">
                <ShieldCheck size={16} />
              </div>
              <div className="dn-journey-text">
                <span className="dn-journey-label">Step 2</span>
                <span className="dn-journey-val">Statutory Eligibility</span>
              </div>
            </div>

            <div className="dn-journey-arrow" aria-hidden="true">→</div>

            <div className="dn-journey-step-pill">
              <div className="dn-journey-icon dn-journey-icon-burgundy">
                <SlidersHorizontal size={16} />
              </div>
              <div className="dn-journey-text">
                <span className="dn-journey-label">Step 3</span>
                <span className="dn-journey-val">Priority Ranking</span>
              </div>
            </div>

            <div className="dn-journey-arrow" aria-hidden="true">→</div>

            <div className="dn-journey-step-pill highlighted">
              <div className="dn-journey-icon dn-journey-icon-gold">
                <Sparkles size={16} />
              </div>
              <div className="dn-journey-text">
                <span className="dn-journey-label">Result</span>
                <span className="dn-journey-val">Explainable Match</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 2. TRUST / VALUE PROPOSITION (3 ELEGANT PILLARS) */}
      <section className="dn-trust-section" aria-labelledby="trust-heading">
        <div className="dn-section-header">
          <span className="dn-section-kicker">Guiding Principles</span>
          <h2 id="trust-heading" className="dn-section-title">
            Built for clarity, trust, and citizen dignity
          </h2>
          <p className="dn-section-desc">
            No commissions, no dark patterns, and no commercial bias. Every recommendation is anchored directly in verified statutory rules.
          </p>
        </div>

        <div className="dn-trust-grid">
          {/* Pillar 1 */}
          <div className="dn-trust-card">
            <div className="dn-trust-card-header">
              <div className="dn-trust-icon-wrap dn-icon-red">
                <ShieldCheck size={24} />
              </div>
              <span className="dn-trust-accent-line" />
            </div>
            <h3 className="dn-trust-title">Eligibility first</h3>
            <p className="dn-trust-text">
              Check statutory eligibility before recommendations. We verify age, residency, and occupational qualifications under official gazette notifications so you only see viable options.
            </p>
          </div>

          {/* Pillar 2 */}
          <div className="dn-trust-card">
            <div className="dn-trust-card-header">
              <div className="dn-trust-icon-wrap dn-icon-burgundy">
                <Scale size={24} />
              </div>
              <span className="dn-trust-accent-line" />
            </div>
            <h3 className="dn-trust-title">Transparent comparisons</h3>
            <p className="dn-trust-text">
              Compare options against your stated priorities. We objectively evaluate returns, tenure lock-in, liquidity, and regular payout structures without arbitrary scoring black boxes.
            </p>
          </div>

          {/* Pillar 3 */}
          <div className="dn-trust-card">
            <div className="dn-trust-card-header">
              <div className="dn-trust-icon-wrap dn-icon-gold">
                <Sparkles size={24} />
              </div>
              <span className="dn-trust-accent-line" />
            </div>
            <h3 className="dn-trust-title">Explainable recommendations</h3>
            <p className="dn-trust-text">
              Understand why an option appears in your results. Every suggested match provides plain-language rationale alongside crucial statutory trade-offs you must consider.
            </p>
          </div>
        </div>
      </section>

      {/* 3. HOW IT WORKS (4 SEQUENCED STEPS) */}
      <section id="how-it-works" className="dn-how-section" aria-labelledby="how-heading">
        <div className="dn-section-header">
          <span className="dn-section-kicker">Guided Decision Flow</span>
          <h2 id="how-heading" className="dn-section-title">
            How Dak Nivesh Works
          </h2>
          <p className="dn-section-desc">
            A simple, four-step journey designed to give you sovereign savings clarity in less than two minutes.
          </p>
        </div>

        <div className="dn-steps-container">
          {/* Subtle Connecting Line */}
          <div className="dn-steps-connector" aria-hidden="true" />

          <div className="dn-steps-grid">
            {/* Step 1 */}
            <div className="dn-step-card">
              <div className="dn-step-indicator">
                <span className="dn-step-number">01</span>
              </div>
              <h3 className="dn-step-title">Tell us about yourself</h3>
              <p className="dn-step-desc">
                Provide minimal details such as age, residency status, and primary life goal. No Aadhaar or phone numbers required.
              </p>
            </div>

            {/* Step 2 */}
            <div className="dn-step-card">
              <div className="dn-step-indicator">
                <span className="dn-step-number">02</span>
              </div>
              <h3 className="dn-step-title">Check eligibility</h3>
              <p className="dn-step-desc">
                Statutory criteria across all 27 canonical postal schemes are checked to separate eligible from ineligible accounts.
              </p>
            </div>

            {/* Step 3 */}
            <div className="dn-step-card">
              <div className="dn-step-indicator">
                <span className="dn-step-number">03</span>
              </div>
              <h3 className="dn-step-title">Compare suitable options</h3>
              <p className="dn-step-desc">
                Eligible schemes are evaluated multi-dimensionally against your liquidity preference, horizon, and payout needs.
              </p>
            </div>

            {/* Step 4 */}
            <div className="dn-step-card">
              <div className="dn-step-indicator">
                <span className="dn-step-number">04</span>
              </div>
              <h3 className="dn-step-title">Understand the recommendation</h3>
              <p className="dn-step-desc">
                Review your #1 primary match, see honest statutory trade-offs, and inspect secondary alternatives with a branch post office checklist.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* 4. SCHEME EXPLORER PREVIEW */}
      <section className="dn-preview-section" aria-labelledby="schemes-preview-heading">
        <div className="dn-section-header">
          <span className="dn-section-kicker">Canonical Postal Catalog</span>
          <h2 id="schemes-preview-heading" className="dn-section-title">
            Explore 27 Sovereign Postal Schemes
          </h2>
          <p className="dn-section-desc">
            From retail savings certificates and public provident funds to rural postal life insurance. Here is an illustrative preview:
          </p>
        </div>

        <div className="dn-preview-cards-grid">
          {/* Card 1: PPF */}
          <div className="dn-preview-card">
            <div className="dn-card-top-bar">
              <span className="dn-category-tag">Postal Savings</span>
              <span className="dn-gold-dot" />
            </div>
            <h3 className="dn-preview-card-title">Public Provident Fund (PPF)</h3>
            <p className="dn-preview-card-desc">
              Long-term disciplined wealth accumulation with triple tax-exempt (EEE) status backed by sovereign safety.
            </p>
            <div className="dn-preview-meta-row">
              <div className="dn-preview-meta-item">
                <span className="dn-meta-label">Tenure</span>
                <span className="dn-meta-value">15 Years</span>
              </div>
              <div className="dn-preview-meta-item">
                <span className="dn-meta-label">Tax Benefit</span>
                <span className="dn-meta-value">Section 80C</span>
              </div>
              <div className="dn-preview-meta-item">
                <span className="dn-meta-label">Risk</span>
                <span className="dn-meta-value">Zero (Sovereign)</span>
              </div>
            </div>
          </div>

          {/* Card 2: SCSS */}
          <div className="dn-preview-card">
            <div className="dn-card-top-bar">
              <span className="dn-category-tag">Senior Citizens</span>
              <span className="dn-gold-dot" />
            </div>
            <h3 className="dn-preview-card-title">Senior Citizen Savings Scheme</h3>
            <p className="dn-preview-card-desc">
              Guaranteed quarterly pension-like income for retirees aged 60+ seeking safe capital preservation.
            </p>
            <div className="dn-preview-meta-row">
              <div className="dn-preview-meta-item">
                <span className="dn-meta-label">Payout</span>
                <span className="dn-meta-value">Quarterly</span>
              </div>
              <div className="dn-preview-meta-item">
                <span className="dn-meta-label">Tenure</span>
                <span className="dn-meta-value">5 Years</span>
              </div>
              <div className="dn-preview-meta-item">
                <span className="dn-meta-label">Ceiling</span>
                <span className="dn-meta-value">₹30 Lakh</span>
              </div>
            </div>
          </div>

          {/* Card 3: PLI Suraksha */}
          <div className="dn-preview-card">
            <div className="dn-card-top-bar">
              <span className="dn-category-tag">Postal Life Insurance</span>
              <span className="dn-gold-dot" />
            </div>
            <h3 className="dn-preview-card-title">Whole Life Assurance (Suraksha)</h3>
            <p className="dn-preview-card-desc">
              High bonus life protection scheme with low premium costs for government and qualified professionals.
            </p>
            <div className="dn-preview-meta-row">
              <div className="dn-preview-meta-item">
                <span className="dn-meta-label">Coverage</span>
                <span className="dn-meta-value">Up to Age 80</span>
              </div>
              <div className="dn-preview-meta-item">
                <span className="dn-meta-label">Returns</span>
                <span className="dn-meta-value">Actuarial Bonus</span>
              </div>
              <div className="dn-preview-meta-item">
                <span className="dn-meta-label">Loan Facility</span>
                <span className="dn-meta-value">After 4 Years</span>
              </div>
            </div>
          </div>
        </div>

        <div className="dn-preview-disclaimer">
          <span>ℹ️ Note: Cards above are illustrative catalog examples. Your personalized eligibility and ranking will be calculated based on your actual age, residency, and stated life goals.</span>
        </div>

        <div className="dn-preview-cta">
          <button
            type="button"
            className="dn-btn-secondary"
            onClick={onExploreSchemes}
          >
            <span>Browse Complete 27 Schemes Catalog</span>
            <ChevronRight size={16} />
          </button>
        </div>
      </section>

      {/* 5. FINAL CTA (DEEP BURGUNDY MINIMAL SECTION) */}
      <section className="dn-final-cta-section" aria-labelledby="final-cta-heading">
        <div className="dn-final-cta-content">
          <div className="dn-final-cta-badge">
            <span>Free & Open Citizen Platform</span>
          </div>
          <h2 id="final-cta-heading" className="dn-final-cta-title">
            Find options that fit your goals.
          </h2>
          <p className="dn-final-cta-subtitle">
            Take two minutes to discover which postal savings and protection schemes match your situation, backed by official gazette rules.
          </p>
          <div className="dn-final-cta-actions">
            <button
              type="button"
              className="dn-btn-primary dn-btn-lg dn-btn-invert"
              onClick={onStartQuestionnaire}
            >
              <span>Get Started</span>
              <ArrowRight size={18} aria-hidden="true" />
            </button>
          </div>
          <div className="dn-final-cta-guarantees">
            <span className="dn-guarantee-item">
              <Lock size={14} /> Zero personal data stored
            </span>
            <span className="dn-guarantee-divider">•</span>
            <span className="dn-guarantee-item">
              <CheckCircle2 size={14} /> Verified statutory rules
            </span>
            <span className="dn-guarantee-divider">•</span>
            <span className="dn-guarantee-item">
              <FileCheck2 size={14} /> Post Office ready checklist
            </span>
          </div>
        </div>
      </section>
    </div>
  );
};
