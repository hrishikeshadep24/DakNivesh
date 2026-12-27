-- Dak Nivesh: Temporal Parameters and Rules DDL
-- File: schemas/sql/02_temporal_parameters.sql

CREATE TABLE IF NOT EXISTS scheme_versions (
    version_id VARCHAR(50) PRIMARY KEY,            -- e.g., 'SSA_SCHEME_2019', 'SCSS_REVISION_2023'
    scheme_id VARCHAR(50) NOT NULL REFERENCES schemes(scheme_id),
    version_label VARCHAR(100) NOT NULL,
    effective_from DATE NOT NULL,
    effective_to DATE,                             -- NULL = current / indefinite
    summary_of_changes TEXT,
    source_document_id VARCHAR(64) NOT NULL REFERENCES source_documents(document_id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_scheme_version_dates CHECK (effective_to IS NULL OR effective_to > effective_from)
);

CREATE TABLE IF NOT EXISTS parameter_definitions (
    parameter_key VARCHAR(80) PRIMARY KEY,         -- e.g., 'interest_rate_nominal', 'min_annual_deposit', 'max_deposit_limit'
    name VARCHAR(150) NOT NULL,
    data_type VARCHAR(30) NOT NULL CHECK (
        data_type IN ('NUMERIC', 'DECIMAL_PERCENTAGE', 'CURRENCY_INR', 'INTEGER_MONTHS', 'INTEGER_DAYS', 'BOOLEAN', 'JSON_STRUCTURE')
    ),
    description TEXT,
    update_cadence VARCHAR(30) NOT NULL CHECK (
        update_cadence IN ('QUARTERLY', 'ANNUAL', 'IRREGULAR_GAZETTE', 'STATIC')
    )
);

-- Bi-temporal parameter values table
CREATE TABLE IF NOT EXISTS scheme_parameters_temporal (
    parameter_record_id BIGSERIAL PRIMARY KEY,
    scheme_id VARCHAR(50) NOT NULL REFERENCES schemes(scheme_id),
    parameter_key VARCHAR(80) NOT NULL REFERENCES parameter_definitions(parameter_key),
    
    -- Valid Time (Business Time) Interval: [effective_from, effective_to)
    effective_from DATE NOT NULL,
    effective_to DATE,
    
    -- Typed Value Payloads
    value_numeric NUMERIC(15, 4),
    value_text TEXT,
    value_json JSONB,
    
    -- Verification and Provenance Metadata
    verification_status VARCHAR(20) NOT NULL CHECK (
        verification_status IN ('VERIFIED', 'UNVERIFIED', 'CONFLICT', 'OUTDATED', 'NEEDS_REVIEW', 'UNKNOWN')
    ),
    source_document_id VARCHAR(64) NOT NULL REFERENCES source_documents(document_id),
    citation_ref VARCHAR(255) NOT NULL,            -- e.g., 'Paragraph 3, Table A, Page 2'
    verifier_identity VARCHAR(100) NOT NULL,
    
    -- System Time (Transaction Time)
    recorded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    superseded_at TIMESTAMP WITH TIME ZONE,
    
    CONSTRAINT chk_param_dates CHECK (effective_to IS NULL OR effective_to > effective_from)
);

CREATE INDEX IF NOT EXISTS idx_param_temporal_lookup 
ON scheme_parameters_temporal (scheme_id, parameter_key, effective_from, effective_to, verification_status);

CREATE TABLE IF NOT EXISTS scheme_rules (
    rule_id VARCHAR(50) PRIMARY KEY,               -- e.g., 'RULE_SSA_GIRL_CHILD_AGE', 'RULE_RPLI_RURAL_DOMICILE'
    scheme_id VARCHAR(50) NOT NULL REFERENCES schemes(scheme_id),
    rule_code VARCHAR(50) NOT NULL,
    rule_category VARCHAR(50) NOT NULL CHECK (
        rule_category IN ('ELIGIBILITY_AGE', 'ELIGIBILITY_GENDER', 'ELIGIBILITY_DOMICILE', 'ELIGIBILITY_OCCUPATION',
                          'DEPOSIT_LIMIT', 'PREMATURE_CLOSURE', 'LOAN_FACILITY', 'TAXATION_REGIME', 'NOMINATION')
    ),
    name VARCHAR(150) NOT NULL,
    description TEXT NOT NULL
);

-- Bi-temporal rules table
CREATE TABLE IF NOT EXISTS scheme_rules_temporal (
    rule_record_id BIGSERIAL PRIMARY KEY,
    rule_id VARCHAR(50) NOT NULL REFERENCES scheme_rules(rule_id),
    
    -- Valid Time
    effective_from DATE NOT NULL,
    effective_to DATE,
    
    -- Declarative AST Condition Expression
    condition_expression JSONB NOT NULL,
    failure_message TEXT NOT NULL,                 -- Plain explanation if rule fails
    ask_prompt TEXT,                               -- Plain question if parameter is missing in citizen profile
    
    -- Verification and Provenance
    verification_status VARCHAR(20) NOT NULL CHECK (
        verification_status IN ('VERIFIED', 'UNVERIFIED', 'CONFLICT', 'OUTDATED', 'NEEDS_REVIEW', 'UNKNOWN')
    ),
    source_document_id VARCHAR(64) NOT NULL REFERENCES source_documents(document_id),
    citation_ref VARCHAR(255) NOT NULL,
    verifier_identity VARCHAR(100) NOT NULL,
    
    -- System Time
    recorded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    superseded_at TIMESTAMP WITH TIME ZONE,
    
    CONSTRAINT chk_rule_dates CHECK (effective_to IS NULL OR effective_to > effective_from)
);

CREATE INDEX IF NOT EXISTS idx_rule_temporal_lookup 
ON scheme_rules_temporal (rule_id, effective_from, effective_to, verification_status);
