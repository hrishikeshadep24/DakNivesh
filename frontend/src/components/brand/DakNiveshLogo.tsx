import React from 'react';

interface DakNiveshLogoProps {
  size?: 'sm' | 'md' | 'lg';
  showSubtitle?: boolean;
  inverse?: boolean;
  onClick?: () => void;
}

export const DakNiveshLogo: React.FC<DakNiveshLogoProps> = ({
  size = 'md',
  showSubtitle = true,
  inverse = false,
  onClick,
}) => {
  const isSmall = size === 'sm';
  const isLarge = size === 'lg';

  const markSize = isSmall ? 32 : isLarge ? 48 : 40;

  return (
    <div
      className={`dn-logo-wrapper ${onClick ? 'interactive' : ''}`}
      onClick={onClick}
      role={onClick ? 'button' : undefined}
      tabIndex={onClick ? 0 : undefined}
      onKeyDown={(e) => {
        if (onClick && (e.key === 'Enter' || e.key === ' ')) {
          e.preventDefault();
          onClick();
        }
      }}
      aria-label="Dak Nivesh Home"
    >
      <div
        className="dn-logo-mark"
        style={{
          width: markSize,
          height: markSize,
        }}
        aria-hidden="true"
      >
        <svg
          viewBox="0 0 40 40"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          className="dn-logo-svg"
          style={{ width: '100%', height: '100%' }}
        >
          {/* Base surface */}
          <rect width="40" height="40" rx="9" fill={inverse ? '#FFFFFF' : '#8B1235'} />
          
          {/* Flowing golden postal arc */}
          <path
            d="M 6 30 C 14 18, 26 12, 34 10"
            stroke="#FFD400"
            strokeWidth="2"
            strokeLinecap="round"
            strokeDasharray="1 0"
            opacity="0.9"
          />

          {/* Letter D */}
          <path
            d="M 12 13 V 27 M 12 13 H 17 C 21 13, 23 16, 23 20 C 23 24, 21 27, 17 27 H 12"
            stroke={inverse ? '#8B1235' : '#FCFCFA'}
            strokeWidth="2.4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          {/* Letter N stylized with postal forward angle */}
          <path
            d="M 23 27 V 17 L 30 27 V 17"
            stroke="#D71920"
            strokeWidth="2.4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          {/* Subtle golden destination accent dot */}
          <circle cx="30" cy="14" r="1.5" fill="#FFD400" />
        </svg>
      </div>

      <div className="dn-logo-text">
        <div
          className="dn-brand-title"
          style={{
            fontSize: isSmall ? '1.1rem' : isLarge ? '1.5rem' : '1.25rem',
            color: inverse ? '#FFFFFF' : 'var(--dn-navy, #172033)',
          }}
        >
          Dak Nivesh
        </div>
        {showSubtitle && (
          <div
            className="dn-brand-tagline"
            style={{
              color: inverse ? 'rgba(255, 255, 255, 0.75)' : 'var(--dn-slate, #667085)',
            }}
          >
            Postal Savings Decision Support
          </div>
        )}
      </div>
    </div>
  );
};
