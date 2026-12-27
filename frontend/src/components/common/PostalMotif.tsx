import React from 'react';

interface PostalMotifProps {
  variant?: 'hero' | 'divider' | 'card' | 'glow';
  className?: string;
  opacity?: number;
}

export const PostalMotif: React.FC<PostalMotifProps> = ({
  variant = 'hero',
  className = '',
  opacity = 0.8,
}) => {
  if (variant === 'divider') {
    return (
      <div className={`dn-postal-divider ${className}`} aria-hidden="true" style={{ opacity }}>
        <svg viewBox="0 0 1200 40" fill="none" xmlns="http://www.w3.org/2000/svg" className="w-full h-auto">
          <defs>
            <linearGradient id="dn-line-grad" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#D71920" stopOpacity="0" />
              <stop offset="30%" stopColor="#D71920" stopOpacity="0.4" />
              <stop offset="50%" stopColor="#FFD400" stopOpacity="0.8" />
              <stop offset="70%" stopColor="#8B1235" stopOpacity="0.4" />
              <stop offset="100%" stopColor="#8B1235" stopOpacity="0" />
            </linearGradient>
          </defs>
          <path
            d="M0 20 Q 300 35 600 20 T 1200 20"
            stroke="url(#dn-line-grad)"
            strokeWidth="1.5"
            strokeLinecap="round"
          />
          <circle cx="600" cy="20" r="3" fill="#FFD400" />
        </svg>
      </div>
    );
  }

  if (variant === 'card') {
    return (
      <div className={`dn-postal-card-motif ${className}`} aria-hidden="true" style={{ opacity }}>
        <svg viewBox="0 0 100 60" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path
            d="M0 50 Q 50 10 100 30"
            stroke="#FFD400"
            strokeWidth="1.2"
            strokeDasharray="2 2"
            opacity="0.6"
          />
        </svg>
      </div>
    );
  }

  // Default 'hero' abstract flowing motif
  return (
    <div className={`dn-hero-motif-container ${className}`} aria-hidden="true" style={{ opacity }}>
      <svg
        viewBox="0 0 800 500"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="dn-hero-svg-lines"
      >
        <defs>
          <linearGradient id="hero-gold-flow" x1="0%" y1="100%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#D71920" stopOpacity="0.15" />
            <stop offset="40%" stopColor="#8B1235" stopOpacity="0.3" />
            <stop offset="75%" stopColor="#FFD400" stopOpacity="0.65" />
            <stop offset="100%" stopColor="#FFD400" stopOpacity="0.9" />
          </linearGradient>
          <linearGradient id="hero-subtle-flow" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#8B1235" stopOpacity="0.25" />
            <stop offset="50%" stopColor="#D71920" stopOpacity="0.2" />
            <stop offset="100%" stopColor="#FFD400" stopOpacity="0.4" />
          </linearGradient>
        </defs>

        {/* Dynamic postal path 1 */}
        <path
          d="M 40 420 C 180 410, 240 280, 420 260 C 580 240, 680 120, 760 80"
          stroke="url(#hero-gold-flow)"
          strokeWidth="2.5"
          strokeLinecap="round"
          className="dn-path-flow"
        />

        {/* Dynamic postal path 2 - dashed route */}
        <path
          d="M 80 460 C 220 440, 300 320, 470 300 C 620 280, 710 180, 780 130"
          stroke="#FFD400"
          strokeWidth="1.2"
          strokeDasharray="4 6"
          opacity="0.5"
        />

        {/* Dynamic postal path 3 - counter curve */}
        <path
          d="M 120 490 C 280 470, 340 370, 520 340 C 670 310, 730 220, 790 170"
          stroke="url(#hero-subtle-flow)"
          strokeWidth="1"
          opacity="0.4"
        />

        {/* Milestone node points */}
        <circle cx="420" cy="260" r="4" fill="#8B1235" stroke="#FFD400" strokeWidth="1.5" />
        <circle cx="760" cy="80" r="5" fill="#D71920" stroke="#FFD400" strokeWidth="2" />
      </svg>
    </div>
  );
};
