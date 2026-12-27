import React from 'react';
import type { PolicyMetadataResponse } from '../services/api';

interface PolicyViewProps {
  policyMeta: PolicyMetadataResponse | null;
  loading: boolean;
}

export const PolicyView: React.FC<PolicyViewProps> = ({ policyMeta, loading }) => {
  return (
    <div className="form-card" style={{ maxWidth: '820px' }}>
      <span className="hero-pill">Official Audit Metadata</span>
      <h2 style={{ fontSize: '1.6rem', fontWeight: 800, color: 'var(--text-main)', marginBottom: '0.5rem' }}>
        Policy Knowledge Base Status
      </h2>
      <p style={{ color: 'var(--text-muted)', fontSize: '0.95rem', marginBottom: '1.5rem' }}>
        Dak Nivesh recommendations are evaluated strictly against verified statutory Gazette of India records.
      </p>

      {loading ? (
        <div className="loading-box">
          <div className="loading-spinner" aria-hidden="true" />
          <div className="loading-title">Loading Policy Metadata...</div>
          <div className="loading-subtext">Verifying repository status</div>
        </div>
      ) : policyMeta ? (
        <div>
          <div className="char-grid">
            <div className="char-item">
              <div className="char-item-label">Catalog Status</div>
              <div className="char-item-val" style={{ color: 'var(--success-color)' }}>
                {policyMeta.catalog_status}
              </div>
            </div>
            <div className="char-item">
              <div className="char-item-label">Effective Policy Date</div>
              <div className="char-item-val">{policyMeta.as_of_policy_date}</div>
            </div>
            <div className="char-item">
              <div className="char-item-label">Canonical Schemes</div>
              <div className="char-item-val">{policyMeta.canonical_schemes_count} Active</div>
            </div>
            <div className="char-item">
              <div className="char-item-label">Verified Temporal Parameters</div>
              <div className="char-item-val">{policyMeta.verified_temporal_parameters_count} Records</div>
            </div>
          </div>

          <div style={{ background: 'var(--bg-subtle)', padding: '1.25rem', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-subtle)', marginTop: '1.5rem', textAlign: 'left' }}>
            <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: 'var(--text-main)', marginBottom: '0.5rem' }}>
              Production Recommendation Contract
            </h3>
            <div style={{ fontSize: '0.875rem', color: 'var(--text-muted)', lineHeight: 1.6 }}>
              • <strong>Weight Derivation Strategy:</strong> {policyMeta.default_recommendation_strategy.weight_method}
              <br />
              • <strong>Decision Algorithm:</strong> {policyMeta.default_recommendation_strategy.ranking_algorithm}
              <br />
              • <strong>Contract Guarantee:</strong>{' '}
              {policyMeta.default_recommendation_strategy.single_output_contract ? 'Strict Single Output (Primary + Subordinate)' : 'Multi-winner'}
            </div>
          </div>
        </div>
      ) : (
        <div style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)' }}>
          No policy metadata available.
        </div>
      )}
    </div>
  );
};
