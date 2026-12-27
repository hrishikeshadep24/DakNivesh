import React, { useState } from 'react';
import { DakNiveshLogo } from './brand/DakNiveshLogo';
import { Menu, X, ArrowRight, Settings } from 'lucide-react';

export type PageView = 'LANDING' | 'QUESTIONNAIRE' | 'SCREENING' | 'RESULT' | 'SCHEMES' | 'POLICY';

interface NavbarProps {
  currentPage: PageView;
  onNavigate: (page: PageView) => void;
  onStartQuestionnaire: () => void;
  onOpenSettings?: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  currentPage,
  onNavigate,
  onStartQuestionnaire,
  onOpenSettings,
}) => {
  const [mobileMenuOpen, setMobileMenuOpen] = useState<boolean>(false);

  const handleHowItWorksClick = () => {
    setMobileMenuOpen(false);
    if (currentPage === 'LANDING') {
      const el = document.getElementById('how-it-works');
      if (el) {
        el.scrollIntoView({ behavior: 'smooth' });
        return;
      }
    }
    onNavigate('LANDING');
    setTimeout(() => {
      const el = document.getElementById('how-it-works');
      if (el) {
        el.scrollIntoView({ behavior: 'smooth' });
      }
    }, 150);
  };

  const handleNav = (page: PageView) => {
    setMobileMenuOpen(false);
    onNavigate(page);
  };

  return (
    <>
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <header className="dn-navbar-header" role="banner">
        <div className="dn-navbar-container">
          {/* Brand Monogram & Title */}
          <div className="dn-navbar-left">
            <DakNiveshLogo
              size="md"
              showSubtitle={true}
              onClick={() => handleNav('LANDING')}
            />
          </div>

          {/* Desktop Navigation Links */}
          <nav className="dn-nav-menu" aria-label="Main Navigation">
            <button
              type="button"
              className={`dn-nav-link ${currentPage === 'LANDING' ? 'active' : ''}`}
              onClick={() => handleNav('LANDING')}
              aria-current={currentPage === 'LANDING' ? 'page' : undefined}
            >
              Home
            </button>
            <button
              type="button"
              className={`dn-nav-link ${currentPage === 'SCHEMES' ? 'active' : ''}`}
              onClick={() => handleNav('SCHEMES')}
              aria-current={currentPage === 'SCHEMES' ? 'page' : undefined}
            >
              Explore Schemes
            </button>
            <button
              type="button"
              className="dn-nav-link"
              onClick={handleHowItWorksClick}
            >
              How It Works
            </button>
            <button
              type="button"
              className={`dn-nav-link ${currentPage === 'POLICY' ? 'active' : ''}`}
              onClick={() => handleNav('POLICY')}
              aria-current={currentPage === 'POLICY' ? 'page' : undefined}
            >
              Policy & Gazette
            </button>
          </nav>

          {/* Right Action: Clean Primary CTA & Settings */}
          <div className="dn-navbar-right">
            {onOpenSettings && (
              <button
                type="button"
                className="dn-btn-secondary"
                style={{
                  padding: '0.5rem',
                  minHeight: '44px',
                  minWidth: '44px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  borderRadius: 'var(--radius-sm)',
                }}
                onClick={onOpenSettings}
                title="API Server Settings"
                aria-label="API Server Settings"
              >
                <Settings size={20} />
              </button>
            )}

            <button
              type="button"
              className="dn-btn-primary dn-nav-cta"
              onClick={() => {
                setMobileMenuOpen(false);
                onStartQuestionnaire();
              }}
            >
              <span>Get Started</span>
              <ArrowRight size={16} aria-hidden="true" />
            </button>

            {/* Mobile Hamburger Toggle */}
            <button
              type="button"
              className="dn-mobile-toggle"
              style={{
                minHeight: '44px',
                minWidth: '44px',
              }}
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              aria-expanded={mobileMenuOpen}
              aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
            >
              {mobileMenuOpen ? <X size={24} /> : <Menu size={24} />}
            </button>
          </div>
        </div>

        {/* Mobile Navigation Drawer */}
        {mobileMenuOpen && (
          <div className="dn-mobile-drawer" role="dialog" aria-modal="true">
            <nav className="dn-mobile-nav">
              <button
                type="button"
                className={`dn-mobile-link ${currentPage === 'LANDING' ? 'active' : ''}`}
                onClick={() => handleNav('LANDING')}
              >
                Home
              </button>
              <button
                type="button"
                className={`dn-mobile-link ${currentPage === 'SCHEMES' ? 'active' : ''}`}
                onClick={() => handleNav('SCHEMES')}
              >
                Explore Schemes
              </button>
              <button
                type="button"
                className="dn-mobile-link"
                onClick={handleHowItWorksClick}
              >
                How It Works
              </button>
              <button
                type="button"
                className={`dn-mobile-link ${currentPage === 'POLICY' ? 'active' : ''}`}
                onClick={() => handleNav('POLICY')}
              >
                Policy & Gazette
              </button>
              {onOpenSettings && (
                <button
                  type="button"
                  className="dn-mobile-link"
                  onClick={() => {
                    setMobileMenuOpen(false);
                    onOpenSettings();
                  }}
                  style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}
                >
                  <Settings size={16} /> API Server Settings
                </button>
              )}
              <div className="dn-mobile-cta-wrapper">
                <button
                  type="button"
                  className="dn-btn-primary w-full"
                  onClick={() => {
                    setMobileMenuOpen(false);
                    onStartQuestionnaire();
                  }}
                >
                  <span>Get Started →</span>
                </button>
              </div>
            </nav>
          </div>
        )}
      </header>
    </>
  );
};
