-- Dak Nivesh: Staging, Conflicts, and Audit Log DDL
-- File: schemas/sql/03_audit_and_conflicts.sql

-- Isolated Staging Queue: Scrapers/Parsers write here only. Never to operational tables.
CREATE TABLE IF NOT EXISTS staged_policy_proposals (
    proposal_id BIGSERIAL PRIMARY KEY,
    target_entity VARCHAR(50) NOT NULL CHECK (target_entity IN ('PARAMETER', 'RULE', 'SCHEME')),
    entity_key VARCHAR(80) NOT NULL,
    scheme_id VARCHAR(50) NOT NULL REFERENCES schemes(scheme_id),
    proposed_effective_from DATE NOT NULL,
    proposed_effective_to DATE,
    proposed_value_numeric NUMERIC(15, 4),
    proposed_value_text TEXT,
    proposed_value_json JSONB,
    source_document_id VARCHAR(64) NOT NULL REFERENCES source_documents(document_id),
    citation_ref VARCHAR(255) NOT NULL,
    extraction_confidence NUMERIC(3, 2) NOT NULL,
    raw_extracted_text TEXT NOT NULL,
    review_status VARCHAR(30) NOT NULL DEFAULT 'PENDING_HUMAN_REVIEW' CHECK (
        review_status IN ('PENDING_HUMAN_REVIEW', 'APPROVED_AND_PROMOTED', 'REJECTED_HALLUCINATION', 'REJECTED_DUPLICATE', 'CONFLICT_RAISED')
    ),
    reviewer_comments TEXT,
    reviewed_by VARCHAR(100),
    reviewed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Non-silent Conflict Tracking Register
CREATE TABLE IF NOT EXISTS policy_conflicts (
    conflict_id BIGSERIAL PRIMARY KEY,
    scheme_id VARCHAR(50) NOT NULL REFERENCES schemes(scheme_id),
    parameter_key VARCHAR(80) NOT NULL,
    conflicting_effective_date DATE NOT NULL,
    record_id_source_a BIGINT REFERENCES scheme_parameters_temporal(parameter_record_id),
    record_id_source_b BIGINT REFERENCES scheme_parameters_temporal(parameter_record_id),
    conflict_type VARCHAR(50) NOT NULL CHECK (
        conflict_type IN ('NUMERICAL_VALUE_MISMATCH', 'RULE_LOGIC_CONTRADICTION', 'TEMPORAL_WINDOW_OVERLAP', 'SOURCE_HIERARCHY_TIE')
    ),
    description TEXT NOT NULL,
    resolution_state VARCHAR(30) NOT NULL DEFAULT 'ACTIVE_CONFLICT_BLOCKING' CHECK (
        resolution_state IN ('ACTIVE_CONFLICT_BLOCKING', 'RESOLVED_BY_CORRIGENDUM', 'RESOLVED_BY_HIGHER_TIER', 'WAIVED_BENEFICIAL_TO_CITIZEN')
    ),
    resolution_notes TEXT,
    resolved_by VARCHAR(100),
    resolved_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Immutable Event Sourced Audit Log
CREATE TABLE IF NOT EXISTS policy_change_audit_log (
    audit_id BIGSERIAL PRIMARY KEY,
    event_type VARCHAR(50) NOT NULL CHECK (
        event_type IN ('PROPOSAL_PROMOTED', 'RECORD_SUPERSEDED', 'CONFLICT_OPENED', 'STATUS_TRANSITION', 'MANUAL_CORRECTION')
    ),
    entity_name VARCHAR(100) NOT NULL,
    entity_id VARCHAR(100) NOT NULL,
    old_state JSONB,
    new_state JSONB,
    triggered_by VARCHAR(100) NOT NULL,
    provenance_doc_id VARCHAR(64) REFERENCES source_documents(document_id),
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
