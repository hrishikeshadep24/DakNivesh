import { useState } from 'react';
import { DEFAULT_POST_OFFICE_CHECKLIST } from '../types/citizen';
import type { PostOfficeChecklistItem } from '../types/citizen';

interface PostOfficeChecklistProps {
  recommendedSchemeName?: string;
  schemeId?: string;
}

export const PostOfficeChecklist: React.FC<PostOfficeChecklistProps> = ({
  recommendedSchemeName,
  schemeId,
}) => {
  const [checkedIds, setCheckedIds] = useState<Record<string, boolean>>({
    aadhaar: true,
    pan: false,
    photos: false,
    deposit: false,
  });

  const toggleCheck = (id: string) => {
    setCheckedIds((prev) => ({
      ...prev,
      [id]: !prev[id],
    }));
  };

  // Filter checklist items relevant to this scheme
  const isGirlChildScheme = schemeId === 'PO_SSA';
  const isSeniorScheme = schemeId === 'PO_SCSS';

  const relevantItems: PostOfficeChecklistItem[] = DEFAULT_POST_OFFICE_CHECKLIST.filter((item) => {
    if (item.id === 'age_proof' && !isGirlChildScheme) return false;
    if (item.id === 'retirement_proof' && !isSeniorScheme) return false;
    return true;
  });

  const handlePrint = () => {
    window.print();
  };

  return (
    <section className="checklist-container" aria-labelledby="checklist-heading">
      <div className="checklist-header">
        <div>
          <h3 id="checklist-heading" className="checklist-title">
            📋 What to Bring to Your Local Post Office
          </h3>
          <p className="checklist-subtitle">
            Prepare these essential KYC documents before visiting your nearest Post Office branch
            {recommendedSchemeName ? ` to open your ${recommendedSchemeName}` : ''}.
          </p>
        </div>
        <button
          type="button"
          className="btn-secondary"
          onClick={handlePrint}
          title="Print this document checklist for your branch visit"
        >
          🖨️ Print Checklist
        </button>
      </div>

      <div className="checklist-items-grid">
        {relevantItems.map((item) => {
          const isChecked = !!checkedIds[item.id];
          return (
            <div
              key={item.id}
              className={`checklist-item ${isChecked ? 'checked' : ''}`}
              onClick={() => toggleCheck(item.id)}
              role="checkbox"
              aria-checked={isChecked}
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  toggleCheck(item.id);
                }
              }}
            >
              <input
                type="checkbox"
                id={`check-${item.id}`}
                checked={isChecked}
                onChange={() => toggleCheck(item.id)}
                aria-labelledby={`label-${item.id}`}
                onClick={(e) => e.stopPropagation()}
              />
              <div className="checklist-item-body">
                <label id={`label-${item.id}`} htmlFor={`check-${item.id}`} className="checklist-item-title">
                  {item.title}
                  {item.mandatory && (
                    <span style={{ color: 'var(--primary-color)', marginLeft: '4px' }}>*</span>
                  )}
                </label>
                <div className="checklist-item-desc">{item.description}</div>
              </div>
            </div>
          );
        })}
      </div>

      <div style={{ marginTop: '1rem', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
        💡 <strong>Post Office Tip:</strong> Account opening form (Form 1) is available free of cost at the Post Office counter, or you can fill it directly in presence of the Postal Assistant.
      </div>
    </section>
  );
};
