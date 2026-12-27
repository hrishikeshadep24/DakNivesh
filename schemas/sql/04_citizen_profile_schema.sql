-- Dak Nivesh: Dedicated Secure Citizen Profile Database Schema
-- File: schemas/sql/04_citizen_profile_schema.sql
-- 
-- ARCHITECTURAL SECURITY NOTE:
-- This schema resides in an entirely separate database/service (dak_nivesh_citizen_db)
-- isolated from the statutory policy knowledge database (dak_nivesh_policy_db).
-- The recommendation engine reads from both databases, but citizen services have
-- ZERO write permissions to the policy database. Under no circumstances can citizen
-- inputs mutate, overwrite, or influence official policy facts.

-- 1. Consent & Privacy Ledger (Mandatory before storing or retrieving returning user data)
CREATE TABLE IF NOT EXISTS citizen_consent_records (
    consent_id VARCHAR(64) PRIMARY KEY,
    citizen_id VARCHAR(64) NOT NULL,              -- Pseudonymized / Salted hash identifier
    consent_granted BOOLEAN NOT NULL DEFAULT FALSE,
    consent_version VARCHAR(20) NOT NULL,
    purpose TEXT NOT NULL,                         -- e.g., 'PERSONALIZED_SCHEME_RECOMMENDATIONS'
    granted_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,  -- Retention horizon (e.g., 90 days or explicit user revocation)
    revoked_at TIMESTAMP WITH TIME ZONE,
    ip_hash VARCHAR(64)
);

CREATE INDEX IF NOT EXISTS idx_citizen_consent_lookup 
ON citizen_consent_records (citizen_id, consent_granted, expires_at);

-- 2. Core Citizen Profile (Only attributes necessary for postal scheme personalization)
CREATE TABLE IF NOT EXISTS citizen_profiles (
    citizen_id VARCHAR(64) PRIMARY KEY,            -- Pseudonymized identifier
    consent_id VARCHAR(64) NOT NULL REFERENCES citizen_consent_records(consent_id),
    
    -- Demographics strictly required for postal eligibility
    age_years INTEGER CHECK (age_years BETWEEN 0 AND 120),
    gender VARCHAR(20) CHECK (gender IN ('FEMALE', 'MALE', 'TRANSGENDER', 'PREFER_NOT_TO_SAY')),
    pincode VARCHAR(10),
    is_rural_resident BOOLEAN,                     -- Critical for Rural PLI (RPLI) eligibility
    occupation_category VARCHAR(50) CHECK (
        occupation_category IN ('GOVT_EMPLOYEE', 'DEFENSE', 'SEMI_GOVT', 'PRIVATE_SECTOR', 'PROFESSIONAL', 'SELF_EMPLOYED', 'FARMER', 'DAILY_WAGE_LABORER', 'UNEMPLOYED', 'STUDENT', 'HOMEMAKER')
    ),                                             -- Critical for PLI eligibility whitelist
    is_income_tax_payer BOOLEAN,                   -- Affects Atal Pension Yojana (APY) eligibility rules
    
    -- Family context (Only for targeted schemes like Sukanya Samriddhi)
    girl_children_under_10_count INTEGER DEFAULT 0 CHECK (girl_children_under_10_count >= 0),
    girl_children_ages INTEGER[],
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 3. Financial Goals (Target horizons, liquidity constraints)
CREATE TABLE IF NOT EXISTS citizen_financial_goals (
    goal_id BIGSERIAL PRIMARY KEY,
    citizen_id VARCHAR(64) NOT NULL REFERENCES citizen_profiles(citizen_id) ON DELETE CASCADE,
    goal_category VARCHAR(50) NOT NULL CHECK (
        goal_category IN ('RETIREMENT_SECURITY', 'GIRL_CHILD_FUTURE', 'CHILD_EDUCATION', 'WEALTH_ACCUMULATION', 'GUARANTEED_REGULAR_INCOME', 'LIFE_INSURANCE_COVER', 'EMERGENCY_BUFFER')
    ),
    target_amount_inr NUMERIC(15, 2),
    investment_horizon_years INTEGER CHECK (investment_horizon_years >= 1),
    monthly_disposable_inr NUMERIC(15, 2) CHECK (monthly_disposable_inr >= 0),
    lump_sum_available_inr NUMERIC(15, 2) CHECK (lump_sum_available_inr >= 0),
    priority_level VARCHAR(20) DEFAULT 'PRIMARY' CHECK (priority_level IN ('PRIMARY', 'SECONDARY', 'OPTIONAL')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 4. Existing Postal & Financial Investments (Prevent exceeding statutory caps)
-- Example: PPF limit of ₹1.5 Lakh/year across all accounts, SCSS ₹30 Lakh cap, SSA max 2 girls
CREATE TABLE IF NOT EXISTS citizen_existing_investments (
    investment_id BIGSERIAL PRIMARY KEY,
    citizen_id VARCHAR(64) NOT NULL REFERENCES citizen_profiles(citizen_id) ON DELETE CASCADE,
    scheme_code VARCHAR(30) NOT NULL,              -- References scheme short_code (e.g. 'PPF', 'SSA', 'SCSS', 'PLI')
    existing_annual_deposit_inr NUMERIC(15, 2) DEFAULT 0,
    cumulative_balance_inr NUMERIC(15, 2) DEFAULT 0,
    accounts_count INTEGER DEFAULT 1,
    opened_date DATE,
    notes TEXT,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 5. Previous Answers to System Clarifications (Cached answers to 'ASK' questions)
-- Avoids repeatedly grilling returning users for already answered questions
CREATE TABLE IF NOT EXISTS citizen_previous_answers (
    answer_id BIGSERIAL PRIMARY KEY,
    citizen_id VARCHAR(64) NOT NULL REFERENCES citizen_profiles(citizen_id) ON DELETE CASCADE,
    question_key VARCHAR(80) NOT NULL,             -- e.g., 'has_completed_defense_service', 'is_rural_branch_accessible'
    question_text TEXT NOT NULL,
    answer_value JSONB NOT NULL,                   -- Typed boolean, numeric, or string answer
    answered_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    CONSTRAINT uq_citizen_question UNIQUE (citizen_id, question_key)
);

-- 6. Citizen Preferences (Subjective suitability preferences)
CREATE TABLE IF NOT EXISTS citizen_preferences (
    citizen_id VARCHAR(64) PRIMARY KEY REFERENCES citizen_profiles(citizen_id) ON DELETE CASCADE,
    risk_appetite VARCHAR(20) DEFAULT 'CONSERVATIVE' CHECK (risk_appetite IN ('VERY_CONSERVATIVE', 'CONSERVATIVE', 'MODERATE')),
    liquidity_priority VARCHAR(20) DEFAULT 'MEDIUM' CHECK (liquidity_priority IN ('HIGH_LIQUIDITY', 'MEDIUM', 'LOCK_IN_ACCEPTABLE')),
    payout_preference VARCHAR(30) DEFAULT 'MATURITY_LUMP_SUM' CHECK (payout_preference IN ('MATURITY_LUMP_SUM', 'MONTHLY_PENSION_INCOME', 'QUARTERLY_PAYOUT')),
    avoid_market_linkage BOOLEAN DEFAULT TRUE,     -- Prefer sovereign guaranteed post office return
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 7. Previous Recommendation & Query Audit Snapshots (Session History for Returning Users)
CREATE TABLE IF NOT EXISTS citizen_recommendation_history (
    session_id VARCHAR(64) PRIMARY KEY,
    citizen_id VARCHAR(64) NOT NULL REFERENCES citizen_profiles(citizen_id) ON DELETE CASCADE,
    evaluation_timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    as_of_policy_date DATE NOT NULL,               -- Statutory date evaluated against
    decision_state VARCHAR(20) NOT NULL CHECK (decision_state IN ('RECOMMEND', 'ASK', 'ABSTAIN_ESCALATE')),
    uncertainty_breakdown JSONB NOT NULL,          -- { "policy": [], "user_info": [], "suitability": [] }
    recommended_schemes JSONB,                     -- Ranked recommendations with citations
    unanswered_questions JSONB,                    -- Open 'ASK' questions if state was ASK
    abstain_reasons JSONB,                         -- Escalation reasons if state was ABSTAIN_ESCALATE
    user_acknowledged BOOLEAN DEFAULT FALSE
);

CREATE INDEX IF NOT EXISTS idx_rec_history_citizen 
ON citizen_recommendation_history (citizen_id, evaluation_timestamp DESC);
