import React from 'react';

interface QuestionCardProps {
  stepBadge?: string;
  title: string;
  subtitle?: string;
  children: React.ReactNode;
  className?: string;
}

export const QuestionCard: React.FC<QuestionCardProps> = ({
  stepBadge,
  title,
  subtitle,
  children,
  className = '',
}) => {
  return (
    <div className={`dn-question-card dn-animate-in ${className}`}>
      <div className="dn-question-header">
        {stepBadge && <div className="dn-question-step-badge">{stepBadge}</div>}
        <h2 className="dn-question-title">{title}</h2>
        {subtitle && <p className="dn-question-subtitle">{subtitle}</p>}
      </div>
      {children}
    </div>
  );
};
