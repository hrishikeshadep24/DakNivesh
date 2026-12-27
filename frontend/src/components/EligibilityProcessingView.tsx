import React from 'react';
import { ShieldCheck, CheckCircle2, Circle } from 'lucide-react';

interface EligibilityProcessingViewProps {
  onCancel?: () => void;
}

export const EligibilityProcessingView: React.FC<EligibilityProcessingViewProps> = ({ onCancel }) => {
  return (
    <div className="dn-wizard-container dn-animate-in">
      <div className="dn-eligibility-processing-card" role="status" aria-live="polite">
        <div className="dn-processing-icon-wrapper" aria-hidden="true">
          <ShieldCheck size={36} className="dn-processing-icon" />
        </div>

        <h2 className="dn-processing-title">Checking your eligibility</h2>
        <p className="dn-processing-desc">
          We're reviewing the details you provided against statutory criteria set by the Government of India for postal savings and insurance schemes.
        </p>

        <div className="dn-processing-steps">
          <div className="dn-processing-step completed">
            <CheckCircle2 size={18} className="dn-step-status-icon completed" />
            <span>Profile information captured</span>
          </div>
          <div className="dn-processing-step active">
            <div className="dn-step-spinner" />
            <span>Evaluating statutory eligibility requirements</span>
          </div>
          <div className="dn-processing-step pending">
            <Circle size={18} className="dn-step-status-icon pending" />
            <span>Preparing eligible scheme options</span>
          </div>
        </div>

        <div className="dn-processing-reassurance">
          🛡️ <strong>Statutory Evaluation:</strong> Matching your age, residence, and objective against official postal scheme rules.
        </div>

        {onCancel && (
          <div style={{ marginTop: '1.5rem', textAlign: 'center' }}>
            <button
              type="button"
              className="dn-btn-secondary"
              style={{ fontSize: '0.85rem', padding: '0.4rem 1rem', minHeight: '34px' }}
              onClick={onCancel}
            >
              Cancel
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
