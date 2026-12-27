import React, { useState } from 'react';
import type { PriorityTagId, QuestionnaireState } from '../../types/questionnaire';
import { PRIORITY_TAGS } from '../../types/questionnaire';
import { QuestionCard } from './QuestionCard';
import {
  GripVertical,
  ArrowUp,
  ArrowDown,
  ArrowLeft,
  Sparkles,
  Check,
  CheckCircle2,
  ListOrdered,
} from 'lucide-react';

interface Screen3Props {
  state: QuestionnaireState;
  onChange: (patch: Partial<QuestionnaireState>) => void;
  onSubmit: () => void;
  onPrev: () => void;
  loading: boolean;
  validationError: string | null;
  setValidationError: (msg: string | null) => void;
}

export const Screen3YourPriorities: React.FC<Screen3Props> = ({
  state,
  onChange,
  onSubmit,
  onPrev,
  loading,
  validationError,
  setValidationError,
}) => {
  const [draggedIndex, setDraggedIndex] = useState<number | null>(null);
  const [dragOverIndex, setDragOverIndex] = useState<number | null>(null);

  const togglePriority = (id: PriorityTagId) => {
    const isCurrentlySelected = state.selectedPriorities.includes(id);
    let updatedSelected: PriorityTagId[];
    let updatedOrdered: PriorityTagId[];

    if (isCurrentlySelected) {
      updatedSelected = state.selectedPriorities.filter((item) => item !== id);
      updatedOrdered = state.orderedPriorities.filter((item) => item !== id);
    } else {
      updatedSelected = [...state.selectedPriorities, id];
      updatedOrdered = [...state.orderedPriorities, id];
    }

    onChange({
      selectedPriorities: updatedSelected,
      orderedPriorities: updatedOrdered,
    });

    if (validationError) setValidationError(null);
  };

  // Reorder list helper
  const moveItem = (fromIndex: number, toIndex: number) => {
    if (toIndex < 0 || toIndex >= state.orderedPriorities.length) return;
    const newItems = [...state.orderedPriorities];
    const [moved] = newItems.splice(fromIndex, 1);
    newItems.splice(toIndex, 0, moved);
    onChange({ orderedPriorities: newItems });
  };

  // HTML5 Drag & Drop handlers
  const handleDragStart = (index: number) => {
    setDraggedIndex(index);
  };

  const handleDragOver = (e: React.DragEvent, index: number) => {
    e.preventDefault();
    if (dragOverIndex !== index) {
      setDragOverIndex(index);
    }
  };

  const handleDrop = (e: React.DragEvent, dropIndex: number) => {
    e.preventDefault();
    if (draggedIndex !== null && draggedIndex !== dropIndex) {
      moveItem(draggedIndex, dropIndex);
    }
    setDraggedIndex(null);
    setDragOverIndex(null);
  };

  const handleDragEnd = () => {
    setDraggedIndex(null);
    setDragOverIndex(null);
  };

  const handleSubmitClick = () => {
    if (state.orderedPriorities.length === 0) {
      setValidationError('Please select at least one priority that matters to you.');
      return;
    }
    setValidationError(null);
    onSubmit();
  };

  return (
    <QuestionCard
      stepBadge="Step 3 of 3 • Your Priorities"
      title="What matters to you?"
      subtitle="Pick what matters, then arrange them in order of importance."
    >
      {validationError && (
        <div
          className="state-box error"
          style={{
            padding: '0.75rem 1rem',
            marginBottom: '1.5rem',
            borderLeft: '4px solid var(--dn-red)',
            background: '#ffffff',
            textAlign: 'left',
          }}
          role="alert"
          aria-live="polite"
        >
          <div style={{ fontWeight: 700, color: 'var(--dn-red)', fontSize: '0.9rem' }}>
            ⚠️ {validationError}
          </div>
        </div>
      )}

      {/* STEP 3A: SELECT PRIORITIES */}
      <div className="dn-question-section">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem' }}>
          <div>
            <label className="dn-section-label" id="select-priorities-label" style={{ marginBottom: '0.2rem' }}>
              Step 3A — Select your priorities
            </label>
            <p className="dn-section-subtext" style={{ marginBottom: '0.75rem' }}>
              Click to select all that apply. Selected tags will appear in the ordering section below.
            </p>
          </div>
          <span className="dn-badge-socsec" style={{ fontSize: '0.8rem', padding: '0.3rem 0.6rem' }}>
            {state.selectedPriorities.length} selected
          </span>
        </div>

        <div
          className="dn-priority-tag-grid"
          role="group"
          aria-labelledby="select-priorities-label"
        >
          {PRIORITY_TAGS.map((tag) => {
            const isSelected = state.selectedPriorities.includes(tag.id);
            return (
              <button
                key={tag.id}
                type="button"
                className={`dn-priority-tag ${isSelected ? 'selected' : ''}`}
                onClick={() => togglePriority(tag.id)}
                aria-pressed={isSelected}
              >
                <span className="dn-tag-icon" aria-hidden="true">
                  {tag.icon}
                </span>
                <span className="dn-tag-label">{tag.label}</span>
                {isSelected ? (
                  <Check size={16} className="dn-tag-check" />
                ) : (
                  <span className="dn-tag-plus">+</span>
                )}
              </button>
            );
          })}
        </div>
      </div>

      {/* STEP 3B: ARRANGE PRIORITIES (DRAGGABLE / REORDERABLE LIST) */}
      <div
        className="dn-question-section dn-priority-order-section"
        style={{
          marginTop: '2.5rem',
          padding: '1.5rem',
          backgroundColor: '#ffffff',
          borderRadius: 'var(--radius-md)',
          border: '1.5px solid var(--dn-border)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.25rem' }}>
          <ListOrdered size={20} color="var(--dn-red)" />
          <label className="dn-section-label" style={{ marginBottom: 0 }}>
            Step 3B — Arrange your priorities
          </label>
        </div>
        <p className="dn-section-subtext" style={{ marginBottom: '1.25rem' }}>
          Drag to tell us what matters most. <strong>#1 has the highest weight</strong> when ranking schemes.
        </p>

        {state.orderedPriorities.length === 0 ? (
          <div
            style={{
              padding: '2rem 1.5rem',
              textAlign: 'center',
              backgroundColor: 'var(--dn-cream-surface)',
              borderRadius: 'var(--radius-sm)',
              border: '1px dashed var(--dn-border)',
              color: 'var(--dn-slate)',
            }}
          >
            <Sparkles size={24} style={{ margin: '0 auto 0.5rem auto', color: 'var(--dn-gold-dark)' }} />
            <div style={{ fontWeight: 600, color: 'var(--dn-navy)' }}>No priorities selected yet</div>
            <div style={{ fontSize: '0.85rem', marginTop: '0.25rem' }}>
              Select one or more priority tags above to rank what matters most to you.
            </div>
          </div>
        ) : (
          <div className="dn-priority-reorder-list" role="list" aria-label="Priorities ranking">
            {state.orderedPriorities.map((id, index) => {
              const tag = PRIORITY_TAGS.find((t) => t.id === id);
              if (!tag) return null;
              const isFirst = index === 0;
              const isLast = index === state.orderedPriorities.length - 1;
              const isDragging = draggedIndex === index;
              const isDragOver = dragOverIndex === index;

              return (
                <div
                  key={id}
                  draggable
                  onDragStart={() => handleDragStart(index)}
                  onDragOver={(e) => handleDragOver(e, index)}
                  onDrop={(e) => handleDrop(e, index)}
                  onDragEnd={handleDragEnd}
                  className={`dn-priority-reorder-item ${isDragging ? 'dragging' : ''} ${
                    isDragOver ? 'drag-over' : ''
                  }`}
                  role="listitem"
                >
                  <div className="dn-reorder-handle" title="Drag to reorder" aria-label="Drag handle">
                    <GripVertical size={18} className="dn-grip-icon" />
                  </div>

                  <div className="dn-reorder-rank" aria-label={`Rank ${index + 1}`}>
                    {index + 1}
                  </div>

                  <div className="dn-reorder-content">
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
                      <span className="dn-reorder-icon">{tag.icon}</span>
                      <strong className="dn-reorder-title">{tag.label}</strong>
                      {isFirst && (
                        <span className="dn-badge-highest-weight">
                          ★ Highest Weight
                        </span>
                      )}
                    </div>
                    <div className="dn-reorder-desc">{tag.description}</div>
                  </div>

                  {/* Accessible up/down reorder buttons (essential for mobile & keyboards) */}
                  <div className="dn-reorder-arrows" aria-label="Move priority">
                    <button
                      type="button"
                      disabled={isFirst}
                      onClick={() => moveItem(index, index - 1)}
                      className="dn-reorder-btn"
                      title="Move up"
                      aria-label={`Move ${tag.label} up`}
                    >
                      <ArrowUp size={15} />
                    </button>
                    <button
                      type="button"
                      disabled={isLast}
                      onClick={() => moveItem(index, index + 1)}
                      className="dn-reorder-btn"
                      title="Move down"
                      aria-label={`Move ${tag.label} down`}
                    >
                      <ArrowDown size={15} />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}

        <div className="dn-reorder-hint" style={{ marginTop: '1rem', fontSize: '0.8rem', color: 'var(--dn-slate)' }}>
          💡 Tip: You can drag items or click the ↑ / ↓ arrows on mobile to change ranking order.
        </div>
      </div>

      {/* Trust Guarantee */}
      <div className="dn-trust-reassurance" style={{ marginTop: '2rem' }}>
        <CheckCircle2 size={20} color="var(--dn-red)" style={{ flexShrink: 0, marginTop: '2px' }} />
        <p>
          <strong>Unbiased Statutory Evaluation:</strong> Dak Nivesh runs Direct Multi-Criteria Decision Analysis (TOPSIS) over all 27 verified Indian post office products. Zero third-party sponsorships.
        </p>
      </div>

      {/* Navigation */}
      <div className="dn-wizard-nav" style={{ marginTop: '2.5rem' }}>
        <button type="button" className="dn-btn-secondary" onClick={onPrev} disabled={loading}>
          <ArrowLeft size={16} /> Back
        </button>
        <button
          type="button"
          className="dn-btn-primary dn-btn-lg"
          onClick={handleSubmitClick}
          disabled={loading || state.orderedPriorities.length === 0}
          style={{ minWidth: '240px' }}
        >
          {loading ? (
            <>Evaluating Schemes...</>
          ) : (
            <>
              See Recommended Plans <Sparkles size={18} />
            </>
          )}
        </button>
      </div>
    </QuestionCard>
  );
};
