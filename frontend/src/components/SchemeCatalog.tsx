import React, { useState } from 'react';
import type { SchemeSummary } from '../services/api';
import { SchemeModal } from './SchemeModal';
import {
  Search,
  ArrowRight,
  Shield,
  Percent,
  Sparkles,
} from 'lucide-react';

export type ExplorerCategory = 'ALL' | 'SAVINGS' | 'PLI' | 'RPLI' | 'SOC_SEC';

interface SchemeCatalogProps {
  schemes: SchemeSummary[];
  loading: boolean;
  selectedScheme: SchemeSummary | null;
  onSelectScheme: (id: string) => void;
  onCloseModal: () => void;
  onStartQuestionnaire?: () => void;
}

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

const getSchemeShortDesc = (scheme: SchemeSummary): string => {
  const id = scheme.scheme_id;
  if (id === 'PO_PPF') return '15-year long-term compounding savings with complete triple tax exemption (EEE).';
  if (id === 'PO_SCSS') return 'Sovereign quarterly income deposit scheme specifically for citizens aged 60 and above.';
  if (id === 'PO_SSA') return 'High-return dedicated welfare deposit account for daughters aged 10 and below.';
  if (id === 'PO_NSC') return '5-year fixed sovereign savings certificate with annual compounding interest.';
  if (id === 'PO_KVP') return 'Sovereign certificate designed to double invested capital over a fixed statutory tenure.';
  if (id === 'PO_MIS') return 'Monthly interest payout deposit for steady recurring income.';
  if (id.startsWith('PO_TD_')) return `Fixed-term sovereign deposit for ${scheme.statutory_tenure_years || 1} year(s) with quarterly compounded returns.`;
  if (id === 'PO_RD') return 'Systematic 5-year monthly recurring deposit with sovereign-backed compounding.';
  if (id === 'PO_SB') return 'Core Post Office liquid savings facility with basic interest and branch access.';
  if (id === 'PLI_SURAKSHA') return 'Whole life insurance up to age 80 with high actuarial bonus payouts on maturity or death.';
  if (id === 'PLI_SUVIDHA') return 'Whole life insurance with option to convert into an endowment assurance after 5 years.';
  if (id === 'PLI_SANTOSH') return 'Guaranteed life coverage with predetermined maturity term and accrued bonuses.';
  if (id === 'PLI_SUMANGAL') return 'Money-back life insurance policy with periodic cash survival payouts.';
  if (id === 'PLI_YUGAL_SURAKSHA') return 'Joint life insurance covering husband and wife under a single unified policy.';
  if (id === 'PLI_BAL_JEEVAN_BIMA') return 'Life insurance coverage for children of existing PLI policyholders.';
  if (id === 'RPLI_GRAM_SURAKSHA') return 'Sovereign life cover for rural residents up to age 80 with annual bonus accrual.';
  if (id === 'RPLI_GRAM_SUVIDHA') return 'Rural whole life insurance with flexibility to convert to an endowment policy.';
  if (id === 'RPLI_GRAM_SANTOSH') return 'Guaranteed life protection and bonus accumulation tailored for rural households.';
  if (id === 'RPLI_GRAM_SUMANGAL') return 'Rural money-back policy offering periodic returns and comprehensive life cover.';
  if (id === 'RPLI_GRAM_PRIYA') return '10-year rural life insurance with survival returns at years 4, 7, and 10.';
  if (id === 'RPLI_BAL_JEEVAN_BIMA') return 'Life insurance coverage for children of rural Indian residents.';
  if (id === 'SOC_SEC_APY') return 'Guaranteed lifelong monthly pension (₹1K–₹5K) for citizens aged 18–40.';
  if (id === 'SOC_SEC_PMJJBY') return 'Statutory central life insurance providing ₹2 Lakhs cover for any cause of death.';
  if (id === 'SOC_SEC_PMSBY') return 'Central accidental insurance providing ₹2 Lakhs coverage for death/disability.';
  return 'Government of India administered postal scheme under statutory guidelines.';
};

const getSchemeBackingTag = (schemeId: string): string => {
  if (schemeId.startsWith('PO_')) return 'Sovereign Deposit';
  if (schemeId.startsWith('PLI_')) return 'Govt. Life Insurance';
  if (schemeId.startsWith('RPLI_')) return 'Rural Govt. Insurance';
  if (schemeId === 'SOC_SEC_APY') return 'Govt. Pension';
  return 'Central Social Security';
};

export const SchemeCatalog: React.FC<SchemeCatalogProps> = ({
  schemes,
  loading,
  selectedScheme,
  onSelectScheme,
  onCloseModal,
  onStartQuestionnaire,
}) => {
  const [selectedCategory, setSelectedCategory] = useState<ExplorerCategory>('ALL');
  const [searchQuery, setSearchQuery] = useState<string>('');

  // Dynamic counts derived directly from catalogue
  const totalCount = schemes.length;
  const savingsCount = schemes.filter((s) => s.scheme_id.startsWith('PO_')).length;
  const pliCount = schemes.filter((s) => s.scheme_id.startsWith('PLI_')).length;
  const rpliCount = schemes.filter((s) => s.scheme_id.startsWith('RPLI_')).length;
  const socSecCount = schemes.filter((s) => s.scheme_id.startsWith('SOC_SEC_')).length;

  const categories = [
    { id: 'ALL' as const, label: `All Schemes (${totalCount})`, icon: '📋' },
    { id: 'SAVINGS' as const, label: `Savings & Deposits (${savingsCount})`, icon: '💰' },
    { id: 'PLI' as const, label: `Postal Life Insurance (${pliCount})`, icon: '🛡️' },
    { id: 'RPLI' as const, label: `Rural Life Insurance (${rpliCount})`, icon: '🌾' },
    { id: 'SOC_SEC' as const, label: `Social Security (${socSecCount})`, icon: '🏛️' },
  ];

  const filteredSchemes = schemes.filter((s) => {
    // 1. Text Search (Matches name, ID, abbreviations, goals, and aliases)
    if (searchQuery.trim()) {
      const q = searchQuery.trim().toLowerCase();
      const idLower = s.scheme_id.toLowerCase();
      const nameLower = s.scheme_name.toLowerCase();
      const matchesId = idLower.includes(q);
      const matchesName = nameLower.includes(q);
      const matchesGoals = s.primary_goals?.some((g) => g.toLowerCase().includes(q)) ?? false;

      // Recognized abbreviation / keyword aliases
      let matchesAlias = false;
      if (q === 'ppf' && idLower === 'po_ppf') matchesAlias = true;
      if (q === 'scss' && idLower === 'po_scss') matchesAlias = true;
      if ((q === 'senior' || q === 'elderly') && (idLower === 'po_scss' || idLower === 'soc_sec_apy')) matchesAlias = true;
      if ((q === 'ssa' || q === 'sukanya' || q === 'daughter' || q === 'girl') && idLower === 'po_ssa') matchesAlias = true;
      if (q === 'nsc' && idLower === 'po_nsc') matchesAlias = true;
      if (q === 'kvp' && idLower === 'po_kvp') matchesAlias = true;
      if (q === 'mis' && idLower === 'po_mis') matchesAlias = true;
      if (q === 'rd' && idLower === 'po_rd') matchesAlias = true;
      if ((q === 'td' || q === 'time deposit' || q === 'fixed') && idLower.startsWith('po_td_')) matchesAlias = true;
      if ((q === 'apy' || q === 'atal' || q === 'pension') && idLower === 'soc_sec_apy') matchesAlias = true;
      if (q === 'pmjjby' && idLower === 'soc_sec_pmjjby') matchesAlias = true;
      if (q === 'pmsby' && idLower === 'soc_sec_pmsby') matchesAlias = true;
      if ((q === 'tax' || q === '80c') && !!s.is_tax_saving_80c) matchesAlias = true;
      if ((q === 'insurance' || q === 'life' || q === 'bima') && (idLower.startsWith('pli_') || idLower.startsWith('rpli_') || idLower.includes('pmjjby') || idLower.includes('pmsby'))) matchesAlias = true;
      if (q === 'pli' && idLower.startsWith('pli_')) matchesAlias = true;
      if (q === 'rpli' && idLower.startsWith('rpli_')) matchesAlias = true;

      if (!matchesId && !matchesName && !matchesGoals && !matchesAlias) return false;
    }

    // 2. Canonical Category Filter
    if (selectedCategory === 'ALL') return true;
    if (selectedCategory === 'SAVINGS') return s.scheme_id.startsWith('PO_');
    if (selectedCategory === 'PLI') return s.scheme_id.startsWith('PLI_');
    if (selectedCategory === 'RPLI') return s.scheme_id.startsWith('RPLI_');
    if (selectedCategory === 'SOC_SEC') return s.scheme_id.startsWith('SOC_SEC_');
    return true;
  });

  return (
    <div className="dn-catalog-container">
      {/* Top Header */}
      <div className="dn-catalog-header">
        <div>
          <span className="dn-rec-top-tag">Scheme Explorer</span>
          <h1 className="dn-catalog-title">Official Postal Schemes Catalogue</h1>
          <p className="dn-catalog-desc">
            Browse and inspect all {totalCount} verified Government of India savings, insurance, and social security programmes.
          </p>
        </div>
        {onStartQuestionnaire && (
          <button
            type="button"
            className="dn-btn-primary"
            onClick={onStartQuestionnaire}
          >
            <Sparkles size={16} /> Find schemes for my situation
          </button>
        )}
      </div>

      {/* Search Bar & Filter Controls */}
      <div className="dn-catalog-controls">
        <div className="dn-catalog-search-wrapper">
          <Search size={18} className="dn-catalog-search-icon" aria-hidden="true" />
          <input
            type="text"
            className="dn-catalog-search-input"
            placeholder="Search schemes by name, abbreviation (PPF, NSC, APY, PLI...), or keyword..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            aria-label="Search schemes"
          />
          {searchQuery && (
            <button
              type="button"
              className="dn-search-clear-btn"
              onClick={() => setSearchQuery('')}
              aria-label="Clear search query"
            >
              ✕
            </button>
          )}
        </div>

        {/* Category Filter Pills */}
        <div className="dn-catalog-filter-bar" role="tablist" aria-label="Scheme Categories">
          {categories.map((cat) => (
            <button
              key={cat.id}
              type="button"
              className={`dn-catalog-filter-btn ${selectedCategory === cat.id ? 'active' : ''}`}
              onClick={() => setSelectedCategory(cat.id)}
              role="tab"
              aria-selected={selectedCategory === cat.id}
            >
              <span>{cat.icon}</span>
              <span>{cat.label}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Loading State */}
      {loading ? (
        <div className="loading-box" role="status" aria-live="polite">
          <div className="loading-spinner" aria-hidden="true" />
          <div className="loading-title">Loading Postal Catalog...</div>
          <div className="loading-subtext">Fetching point-in-time Gazette parameters</div>
        </div>
      ) : filteredSchemes.length === 0 ? (
        /* Empty Search Result State */
        <div className="dn-catalog-empty-card" role="region" aria-label="No Schemes Found">
          <div className="dn-catalog-empty-icon" aria-hidden="true">
            <Search size={28} color="var(--dn-slate)" />
          </div>
          <h3 className="dn-catalog-empty-title">No schemes matched your search</h3>
          <p className="dn-catalog-empty-desc">
            We couldn't find any postal schemes matching "{searchQuery}" under the selected category. Try searching by full name, common acronym (e.g. PPF, SCSS, APY), or clear your filter.
          </p>
          <button
            type="button"
            className="dn-btn-secondary"
            onClick={() => {
              setSelectedCategory('ALL');
              setSearchQuery('');
            }}
          >
            Clear Search & Reset Filters
          </button>
        </div>
      ) : (
        /* Scheme Cards Grid */
        <div className="dn-catalog-grid">
          {filteredSchemes.map((s) => {
            const catBadge = getSchemeCategoryBadge(s.scheme_id);
            const isPliOrRpli = s.scheme_id.startsWith('PLI_') || s.scheme_id.startsWith('RPLI_');
            const isApy = s.scheme_id === 'SOC_SEC_APY';
            const isRiskInsurance = s.scheme_id === 'SOC_SEC_PMJJBY' || s.scheme_id === 'SOC_SEC_PMSBY';

            return (
              <div
                key={s.scheme_id}
                className="dn-catalog-card"
                onClick={() => onSelectScheme(s.scheme_id)}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    onSelectScheme(s.scheme_id);
                  }
                }}
                aria-label={`View details for ${s.scheme_name}`}
              >
                {/* Card Header & Category Tag */}
                <div className="dn-catalog-card-header">
                  <span className={`dn-cat-badge-sm ${catBadge.badgeClass}`}>
                    {catBadge.icon} {catBadge.label}
                  </span>
                  {s.is_tax_saving_80c && (
                    <span className="dn-badge-tax-sm" title="Eligible for tax deduction under Section 80C">
                      <Percent size={12} /> 80C
                    </span>
                  )}
                </div>

                {/* Scheme Title */}
                <h3 className="dn-catalog-card-title">{s.scheme_name}</h3>

                {/* Short Plain-Language Purpose */}
                <p className="dn-catalog-card-desc">{getSchemeShortDesc(s)}</p>

                {/* Key Spec Highlight Row */}
                <div className="dn-catalog-card-spec-box">
                  {s.interest_rate_nominal !== null && s.interest_rate_nominal !== undefined ? (
                    <div className="dn-spec-item">
                      <span className="dn-spec-label">Current Rate</span>
                      <span className="dn-spec-value rate">{s.interest_rate_nominal.toFixed(2)}% p.a.</span>
                    </div>
                  ) : isPliOrRpli ? (
                    <div className="dn-spec-item">
                      <span className="dn-spec-label">Benefit Type</span>
                      <span className="dn-spec-value bonus">Life Cover + Bonus</span>
                    </div>
                  ) : isApy ? (
                    <div className="dn-spec-item">
                      <span className="dn-spec-label">Guaranteed Pension</span>
                      <span className="dn-spec-value pension">₹1K – ₹5K / mo</span>
                    </div>
                  ) : isRiskInsurance ? (
                    <div className="dn-spec-item">
                      <span className="dn-spec-label">Risk Cover</span>
                      <span className="dn-spec-value cover">₹2,00,000</span>
                    </div>
                  ) : (
                    <div className="dn-spec-item">
                      <span className="dn-spec-label">Structure</span>
                      <span className="dn-spec-value">{s.payout_nature.replace(/_/g, ' ')}</span>
                    </div>
                  )}

                  <div className="dn-spec-item">
                    <span className="dn-spec-label">Tenure</span>
                    <span className="dn-spec-value">
                      {s.statutory_tenure_years ? `${s.statutory_tenure_years} Yrs` : 'Open'}
                    </span>
                  </div>

                  <div className="dn-spec-item">
                    <span className="dn-spec-label">Lock-in</span>
                    <span className="dn-spec-value">
                      {s.lock_in_years ? `${s.lock_in_years} Yrs` : 'None'}
                    </span>
                  </div>
                </div>

                {/* Card Footer Feature Badges & Action */}
                <div className="dn-catalog-card-footer">
                  <div className="dn-catalog-card-tags">
                    {s.has_regular_income && (
                      <span className="dn-tag-regular">Regular Income</span>
                    )}
                    <span className="dn-tag-sovereign">
                      <Shield size={11} /> {getSchemeBackingTag(s.scheme_id)}
                    </span>
                  </div>
                  <div className="dn-catalog-card-action">
                    <span>View Details</span>
                    <ArrowRight size={14} />
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Scheme Detail Modal Popup */}
      <SchemeModal
        scheme={selectedScheme}
        onClose={onCloseModal}
        onStartQuestionnaire={onStartQuestionnaire}
      />
    </div>
  );
};
