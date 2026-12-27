import React, { useState } from 'react';
import { api, resolveApiBaseUrl } from '../services/api';
import { Settings, CheckCircle2, AlertCircle, RefreshCw } from 'lucide-react';

interface EndpointSettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const EndpointSettingsModal: React.FC<EndpointSettingsModalProps> = ({ isOpen, onClose }) => {
  const [url, setUrl] = useState<string>(api.getBaseUrl());
  const [testing, setTesting] = useState<boolean>(false);
  const [testResult, setTestResult] = useState<{ success: boolean; message: string } | null>(null);

  if (!isOpen) return null;

  const handleTestAndSave = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const cleanUrl = url.trim().replace(/\/$/, '');
      api.setBaseUrl(cleanUrl);
      const health = await api.checkHealth();
      setTestResult({
        success: true,
        message: `Connected successfully! Status: ${health.status} (v${health.version})`,
      });
    } catch (err: any) {
      setTestResult({
        success: false,
        message: err.message || 'Failed to connect to the specified API endpoint.',
      });
    } finally {
      setTesting(false);
    }
  };

  const handleReset = () => {
    api.resetBaseUrl();
    const defaultUrl = resolveApiBaseUrl();
    setUrl(defaultUrl);
    setTestResult({
      success: true,
      message: `Reset to default: ${defaultUrl}`,
    });
  };

  return (
    <div
      className="modal-overlay"
      role="presentation"
      onClick={onClose}
    >
      <div
        className="dn-modal-card"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
        aria-labelledby="endpoint-settings-title"
        style={{ maxWidth: '480px', width: '92%', padding: '1.5rem', maxHeight: '90vh', overflowY: 'auto' }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1rem' }}>
          <Settings size={22} style={{ color: 'var(--primary-color)' }} />
          <h2 id="endpoint-settings-title" style={{ margin: 0, fontSize: '1.2rem', fontWeight: 700 }}>
            Backend API Configuration
          </h2>
        </div>

        <p style={{ fontSize: '0.875rem', color: 'var(--text-muted)', marginBottom: '1rem' }}>
          Configure the target backend server URL for this application. On Android emulators, <code>http://10.0.2.2:8000</code> connects to the host machine.
        </p>

        <div style={{ marginBottom: '1.25rem' }}>
          <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: '0.35rem' }}>
            API Base URL:
          </label>
          <input
            type="text"
            className="dn-input"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="e.g. https://api.daknivesh.app or http://10.0.2.2:8000"
            style={{ width: '100%', boxSizing: 'border-box' }}
          />
        </div>

        {testResult && (
          <div
            style={{
              padding: '0.75rem',
              borderRadius: '6px',
              fontSize: '0.85rem',
              marginBottom: '1rem',
              display: 'flex',
              alignItems: 'center',
              gap: '0.5rem',
              backgroundColor: testResult.success ? '#e6f4ea' : '#fce8e6',
              color: testResult.success ? '#137333' : '#c5221f',
            }}
          >
            {testResult.success ? <CheckCircle2 size={18} /> : <AlertCircle size={18} />}
            <span>{testResult.message}</span>
          </div>
        )}

        <div style={{ display: 'flex', justifyContent: 'space-between', gap: '0.5rem', flexWrap: 'wrap' }}>
          <button
            type="button"
            className="dn-btn-secondary"
            onClick={handleReset}
            style={{ fontSize: '0.85rem' }}
          >
            <RefreshCw size={14} style={{ marginRight: '0.35rem' }} /> Reset Default
          </button>
          <div style={{ display: 'flex', gap: '0.5rem' }}>
            <button
              type="button"
              className="dn-btn-secondary"
              onClick={onClose}
              style={{ fontSize: '0.85rem' }}
            >
              Close
            </button>
            <button
              type="button"
              className="dn-btn-primary"
              onClick={handleTestAndSave}
              disabled={testing}
              style={{ fontSize: '0.85rem' }}
            >
              {testing ? 'Testing...' : 'Test & Save'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
