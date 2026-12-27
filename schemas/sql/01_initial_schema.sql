-- Dak Nivesh: Core Schemes and Sources DDL
-- File: schemas/sql/01_initial_schema.sql

CREATE TABLE IF NOT EXISTS scheme_categories (
    category_id VARCHAR(50) PRIMARY KEY,           -- e.g., 'CAT_SAVINGS', 'CAT_INSURANCE_PLI', 'CAT_RPLI', 'CAT_PENSION'
    name VARCHAR(100) NOT NULL,
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS schemes (
    scheme_id VARCHAR(50) PRIMARY KEY,             -- e.g., 'PO_SSA', 'PO_PPF', 'PO_SCSS', 'PLI_SURAKSHA', 'RPLI_GRAM_SURAKSHA'
    category_id VARCHAR(50) NOT NULL REFERENCES scheme_categories(category_id),
    name VARCHAR(150) NOT NULL,
    short_code VARCHAR(30) NOT NULL UNIQUE,
    governing_body VARCHAR(100) NOT NULL,          -- e.g., 'Ministry of Finance (DEA)', 'Department of Posts'
    statutory_act VARCHAR(200),                    -- e.g., 'Government Savings Promotion Act, 1873'
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sources (
    source_id VARCHAR(50) PRIMARY KEY,              -- e.g., 'SRC_GAZETTE_OF_INDIA', 'SRC_DOP_OFFICIAL'
    name VARCHAR(150) NOT NULL,
    source_tier VARCHAR(30) NOT NULL CHECK (
        source_tier IN ('TIER_1_STATUTORY', 'TIER_2_OFFICIAL_PORTAL', 'TIER_3_GOV_AUXILIARY', 'TIER_4_AGENCY', 'TIER_5_THIRD_PARTY')
    ),
    authority_type VARCHAR(100) NOT NULL,          -- e.g., 'Central Government', 'Directorate of Postal Life Insurance'
    base_url TEXT,
    trust_weight NUMERIC(3, 2) NOT NULL CHECK (trust_weight BETWEEN 0.00 AND 1.00),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS source_documents (
    document_id VARCHAR(64) PRIMARY KEY,           -- SHA-256 hash or deterministic slug
    source_id VARCHAR(50) NOT NULL REFERENCES sources(source_id),
    document_title VARCHAR(255) NOT NULL,
    document_type VARCHAR(50) NOT NULL CHECK (
        document_type IN ('GAZETTE_NOTIFICATION', 'OFFICE_MEMORANDUM', 'CIRCULAR', 'WEBPAGE_SNAPSHOT', 'POSB_MANUAL_CHAPTER')
    ),
    notification_number VARCHAR(100),              -- e.g., 'G.S.R. 286(E)', 'F.No. 1/4/2023-NS'
    publication_date DATE,
    source_url TEXT NOT NULL,
    storage_path TEXT,                             -- Local archive path to raw PDF/snapshot
    sha256_checksum VARCHAR(64) NOT NULL,          -- Cryptographic hash of stored document
    fetched_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
