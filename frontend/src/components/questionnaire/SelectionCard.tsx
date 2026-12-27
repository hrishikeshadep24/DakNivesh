import React from 'react';

interface SelectionCardProps {
  id: string;
  title: string;
  description?: string;
  icon?: React.ReactNode;
  selected: boolean;
  onClick: () => void;
  badge?: string;
  ariaLabel?: string;
}

export const SelectionCard: React.FC<SelectionCardProps> = ({
  id,
  title,
  description,
  icon,
  selected,
  onClick,
  badge,
  ariaLabel,
}) => {
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      onClick();
    }
  };

  return (
    <div
      role="radio"
      aria-checked={selected}
      aria-label={ariaLabel || title}
      tabIndex={0}
      id={`selection-card-${id}`}
      className={`dn-selection-card ${selected ? 'selected' : ''}`}
      onClick={onClick}
      onKeyDown={handleKeyDown}
    >
      {icon && (
        <div className="dn-selection-icon" aria-hidden="true">
          {icon}
        </div>
      )}
      <div className="dn-selection-body">
        <div className="dn-selection-title">
          <span>{title}</span>
          {badge && (
            <span
              style={{
                fontSize: '0.7rem',
                fontWeight: 700,
                color: 'var(--dn-red)',
                background: 'var(--dn-red-light)',
                padding: '0.15rem 0.5rem',
                borderRadius: 'var(--radius-xs)',
              }}
            >
              {badge}
            </span>
          )}
        </div>
        {description && <div className="dn-selection-desc">{description}</div>}
      </div>
      <div className="dn-selection-radio-indicator" aria-hidden="true">
        {selected && <div className="dn-selection-radio-dot" />}
      </div>
    </div>
  );
};
