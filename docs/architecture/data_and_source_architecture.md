# Dak Nivesh: Data and Source Architecture Specification
**Phase 1: Foundation & Knowledge Architecture — Step 1 (Refined Baseline)**
**Document Version:** 1.1.0  
**Status:** ARCHITECTURAL SPECIFICATION & BASELINE DESIGN (REVIEWED)

---

## 1. Executive Summary & Core Mandates

**Dak Nivesh** is an eligibility-aware, suitability-aware financial recommendation system specifically designed for Indian Post Office savings schemes, Postal Life Insurance (PLI), Rural Postal Life Insurance (RPLI), and allied government social security schemes (e.g., Sukanya Samriddhi Yojana, PPF, SCSS, KVP, NSC, MIS, APY, PMJJBY, PMSBY).

This refined architecture establishes **two strictly segregated, decoupled database domains**:
1. **Policy Knowledge Domain (`dak_nivesh_policy_db`):** Public, statutory, bi-temporal, immutable, and citation-backed knowledge graph of official government financial rules.
2. **Citizen Profile Domain (`dak_nivesh_citizen_db`):** Secure, consent-governed, encrypted database retaining only the minimal attributes necessary for personalization across returning sessions.

### Fundamental Architectural Guardrails:
* **Absolute Database Separation:** Policy facts and citizen data reside in completely isolated schemas/databases with distinct credentials.
* **One-Way Read Barrier (Zero Policy Contamination):** The recommendation engine reads from both databases as a pure functional evaluator. **Citizen data services possess zero write permissions to the policy database.** Under no circumstances can citizen inputs, profile fields, or feedback modify or influence official policy facts.
* **Bi-Temporal Parameter & Rule Tracking:** Every parameter and rule maintains $[T_{\text{effective\_from}}, T_{\text{effective\_to}})$ valid-time intervals and immutable transaction timestamps. Old values are never overwritten.
* **Tripartite Uncertainty Separation:** Explicitly distinguishes **Policy Uncertainty**, **User-Information Uncertainty**, and **Recommendation/Suitability Uncertainty**.
* **Lightweight Admin/Developer Human Verification:** For the prototype phase, human verification is modeled as a fast, reproducible admin/developer review workflow (via CLI/verification script with cryptographic sign-off) rather than a complex multi-tier government bureaucratic approval chain.

---

## 2. Project Folder Structure

The directory structure enforces domain segregation, isolation of citizen data, and strict air-gapping of automated ingestion:

```text
DakNivesh/
├── .gitignore
├── README.md
├── docs/
│   ├── architecture/
│   │   ├── data_and_source_architecture.md     <-- Master architectural specification
│   │   ├── data_dictionary.md                  <-- Schema dictionary and attribute catalog
│   │   └── uncertainty_model.md                <-- Tripartite uncertainty taxonomy
│   └── research/
│       ├── literature_review_summary.md
│       └── gaps_and_contributions.md
├── config/
│   ├── sources_registry.yaml                   <-- Authoritative source registry & trust weights
│   ├── policy_rules_schema.json                <-- JSON Schema for declarative eligibility rules
│   └── parameters_schema.json                  <-- JSON Schema for temporal scheme parameters
├── data/
│   ├── raw_sources/                            <-- Cold storage for downloaded Gazette PDFs, circulars
│   │   ├── gazette_notifications/
│   │   ├── dop_circulars/
│   │   └── minfin_notifications/
│   ├── staged_proposals/                       <-- LLM/Scraper candidate proposals (Pending Review Queue)
│   └── seed_placeholders/                      <-- Structural skeletons (Zero fabricated values)
│       ├── scheme_categories.json              <-- Canonical category hierarchy
│       └── schemes_master.json                 <-- Canonical schemes master list
├── schemas/
│   ├── sql/
│   │   ├── 01_initial_schema.sql               <-- Policy DB: Categories, schemes, sources, documents
│   │   ├── 02_temporal_parameters.sql          <-- Policy DB: Bi-temporal parameter & rule tables
│   │   ├── 03_audit_and_conflicts.sql          <-- Policy DB: Staging queue, conflict register, audit log
│   │   └── 04_citizen_profile_schema.sql       <-- Citizen DB: Consent, profiles, goals, history
│   └── pydantic/
│       ├── common.py                           <-- Enums (VerificationStatus, SourceTier, DecisionState, UncertaintyType)
│       ├── source_models.py                    <-- Source documents, citations, provenance
│       ├── scheme_models.py                    <-- Schemes, versions, category models
│       ├── temporal_models.py                  <-- Temporal validity intervals & parameter values
│       ├── rule_models.py                      <-- Declarative rule AST & condition expressions
│       └── citizen_models.py                   <-- Secure citizen profile domain & returning user context
├── src/
│   └── dak_nivesh/
│       ├── core/                               <-- Custom scalar types, date ranges, domain errors
│       ├── knowledge/                          <-- Policy Knowledge Engine (Temporal & Conflict resolution)
│       ├── citizen_domain/                     <-- Citizen Profile Service (Consent, caching, personalization)
│       ├── ingestion/                          <-- Air-gapped scrapers & pre-validation filters
│       ├── admin_verification/                 <-- Admin/Developer prototype review CLI & sign-off tooling
│       └── recommendation_contract/            <-- Tri-State decision engine & uncertainty aggregator
└── tests/
    ├── test_temporal_engine.py                 <-- Validates effective date windows & point-in-time queries
    ├── test_conflict_detection.py              <-- Verifies conflicting sources raise CONFLICT state
    ├── test_provenance_enforcement.py          <-- Ensures no parameter exists without valid source citation
    ├── test_separation_of_concerns.py          <-- Enforces zero leakage between citizen data and policy graph
    └── test_uncertainty_classification.py      <-- Verifies correct segregation of 3 uncertainty types
```

---

## 3. The Two Decoupled Data Domains

```
┌──────────────────────────────────────────────────┐      ┌──────────────────────────────────────────────────┐
│             POLICY KNOWLEDGE DOMAIN              │      │              CITIZEN PROFILE DOMAIN              │
│            (dak_nivesh_policy_db)                │      │             (dak_nivesh_citizen_db)              │
│  - Public, Statutory, Non-PII                   │      │  - Private, Confidential, Encrypted at Rest      │
│  - Bi-Temporal Parameters [from, to)             │      │  - Consent Ledger & Retention Horizon            │
│  - Declarative Eligibility Rule ASTs             │      │  - Minimal Profile Attributes                    │
│  - Gazette Notifications & Circulars             │      │  - Financial Goals & Horizons                    │
│  - Immutable Cryptographic Provenance            │      │  - Existing Postal Accounts (Cap checking)       │
│  - Verification Status FSM                       │      │  - Previous Answers to 'ASK' Prompts             │
│  - Air-gapped Staging & Conflict Register        │      │  - Risk & Liquidity Preferences                  │
│                                                  │      │  - Query Context & Historical Session Audits     │
└────────────────────────┬─────────────────────────┘      └────────────────────────┬─────────────────────────┘
                         │                                                         │
                         │ [READ-ONLY POLICY CONSUMPTION]                          │ [CONSENT-VERIFIED READ/WRITE]
                         │                                                         │
                         ▼                                                         ▼
         ┌─────────────────────────────────────────────────────────────────────────────────┐
         │                         RECOMMENDATION DECISION ENGINE                          │
         │                         (Stateless Functional Reducer)                          │
         │                                                                                 │
         │   Inputs:  1. As-Of Policy Date (Default: Current Date)                         │
         │            2. Verified Temporal Policy Snapshot                                 │
         │            3. Citizen Context (Loaded via Active Consent)                       │
         │                                                                                 │
         │   Evaluates: Eligibility Rules AST -> Suitability Matching -> Uncertainty Audit │
         │                                                                                 │
         │   Outputs: Tri-State Decision:                                                  │
         │            ├── RECOMMEND (Zero blocking uncertainties, suitability verified)    │
         │            ├── ASK (User-Information Uncertainty: targeted clarification)       │
         │            └── ABSTAIN_ESCALATE (Policy Uncertainty or Suitability Conflict)    │
         └─────────────────────────────────────────────────────────────────────────────────┘
```

### Citizen Profile Domain: Minimal Personalization Data Model
To support returning users safely without bloat or surveillance, `dak_nivesh_citizen_db` stores strictly:
1. **Consent Record (`citizen_consent_records`):** Explicit grant timestamp, scope (`PERSONALIZED_SCHEME_RECOMMENDATIONS`), and expiration/revocation timestamps.
2. **Profile Attributes (`citizen_profiles`):** Age, gender, pincode, rural residency flag (for RPLI), occupation category (for PLI eligibility whitelist), tax-payer status (for APY exclusion rules), and girl child ages under 10 (for Sukanya Samriddhi).
3. **Financial Goals (`citizen_financial_goals`):** Goal categories, target amount, horizon in years, monthly disposable savings, and lump sum available.
4. **Existing Investments (`citizen_existing_investments`):** Scheme codes, existing annual contributions, and account counts (to prevent statutory limit breaches such as PPF ₹1.5L/year or SCSS ₹30L lifetime).
5. **Previous Answers (`citizen_previous_answers`):** Caches user answers to previous `ASK` prompts (e.g., "Do you have access to a rural branch?") so returning citizens are not repeatedly interrogated.
6. **Preferences (`citizen_preferences`):** Risk appetite, liquidity needs, payout preferences (lump sum vs regular monthly income), and sovereign return preference.
7. **Query Context & Recommendation History (`citizen_recommendation_history`):** Historical session snapshots capturing the exact advice, uncertainty breakdown, and evaluated policy date for seamless continuation.

---

## 4. The Tripartite Uncertainty Model

A central research pillar of Dak Nivesh is the explicit, non-conflated handling of **three distinct types of uncertainty**:

```mermaid
graph TD
    subgraph Uncertainty_Taxonomy [Dak Nivesh Tripartite Uncertainty Architecture]
        PU["1. Policy Uncertainty (Statutory Domain)
        • CONFLICT across official sources
        • UNVERIFIED / NEEDS_REVIEW status
        • OUTDATED parameters
        • UNKNOWN legal edge-cases"]
        
        UU["2. User-Information Uncertainty (Citizen Domain)
        • Missing mandatory eligibility fields
        • Ambiguous rural vs urban jurisdiction
        • Unspecified girl child age
        • Unconfirmed tax-paying status"]
        
        SU["3. Recommendation / Suitability Uncertainty (Evaluation Domain)
        • Liquidity vs Return trade-offs
        • Lock-in penalty conflicts
        • Multi-goal capital allocation friction
        • Borderline risk profile vs scheme lock-in"]
    end

    PU -->|Forces Engine State| ABSTAIN["ABSTAIN_ESCALATE (Never guess policy)"]
    UU -->|Forces Engine State| ASK["ASK (Targeted plain clarification)"]
    SU -->|Forces Engine State| RANK["RECOMMEND with Suitability Trade-off Disclosures
    OR ABSTAIN_ESCALATE if high welfare hazard"]
```

### Detailed Uncertainty Matrix

| Uncertainty Type | Root Cause | Example Scenario | Engine Decision | Corrective Action |
| :--- | :--- | :--- | :--- | :--- |
| **Policy Uncertainty** | Incomplete, conflicting, or unverified statutory knowledge in `dak_nivesh_policy_db`. | Two gazette notifications conflict on SCSS premature withdrawal penalty; or interest rate is in `NEEDS_REVIEW` at quarter boundary. | **`ABSTAIN_ESCALATE`** | Escalate to human postmaster; log blocking conflict; do not guess. |
| **User-Information Uncertainty** | Missing or ambiguous citizen profile data in `dak_nivesh_citizen_db`. | System cannot determine if citizen qualifies for RPLI because `is_rural_resident` is null. | **`ASK`** | Prompt citizen with clear question; cache response in `citizen_previous_answers`. |
| **Suitability Uncertainty** | Citizen qualifies legally, but product features clash with financial horizon or emergency liquidity needs. | Low-income senior citizen qualifies for SCSS (5-year lock-in), but indicates high emergency liquidity priority. | **`ABSTAIN_ESCALATE`** or **`RECOMMEND` with explicit trade-off caveat** | Warn about liquidity penalty; recommend liquid POSB/TD blend before locking funds. |

---

## 5. Prototype Admin/Developer Verification Workflow

Rather than modeling a full government bureaucracy in Phase 1, human verification is structured as a **fast, auditable Admin/Developer verification workflow**:

```
[ Automated Ingestion / LLM Parser ]
                 │
                 ▼
  [ staged_policy_proposals Table ]
                 │
  (Automated Schema & Math Pre-Checks)
                 │
                 ▼
  [ Admin / Dev Review Queue CLI ]
  ┌────────────────────────────────────────────────────────┐
  │ $ python -m dak_nivesh.admin_verification review       │
  │ > Proposal ID: 104                                     │
  │ > Scheme: Sukanya Samriddhi Account (PO_SSA)           │
  │ > Param: interest_rate_nominal                         │
  │ > Proposed: 8.2% | Effective: 2024-04-01               │
  │ > Citation: Gazette GSR 286(E), Page 2, Para 4         │
  │ > Extracted Text: "...shall bear interest at 8.2%..."  │
  │ > Source Document: minfin_circular_q1_2024.pdf         │
  │ [A]pprove & Promote | [R]eject | [C]onflict | [S]kip   │
  └────────────────────────────────────────────────────────┘
                 │
   [A] Action Selected
                 │
                 ▼
  - Atomic Transaction to `scheme_parameters_temporal`
  - Status set to `VERIFIED`
  - Verifier logged: 'admin:dev_username'
  - Event recorded in `policy_change_audit_log`
```

This ensures zero barrier to rapid academic experimentation while maintaining absolute auditability and preventing any uninspected LLM output from reaching the production knowledge base.

---

## 6. Preservation of Core Architectural Principles

All foundational elements designed in Phase 1 Step 1 remain active:
1. **Bi-Temporal Point-in-Time Queries:** Queries evaluate $D_{\text{as\_of}} \in [T_{\text{effective\_from}}, T_{\text{effective\_to}})$ with zero overwriting of historical rules.
2. **5-Tier Source Hierarchy:** Tier 1 (Gazette/Acts) > Tier 2 (DoP/NSI portals) > Tier 3 (PIB) > Tier 4 (Agencies) > Tier 5 (Third-party aggregators).
3. **Non-Silent Conflict Resolution:** Competing values of equal tier trigger `policy_conflicts` and force `ABSTAIN_ESCALATE`.
4. **Mandatory Provenance Citations:** Every rule and parameter links to a verified `source_document_id`, paragraph/page citation, and cryptographic SHA-256 hash.
5. **Tri-State Decision Machine:** Strict separation of `RECOMMEND`, `ASK`, and `ABSTAIN_ESCALATE`.

---

## 7. Deliverables & Updated File Registry

1. **Architecture Documentation:**
   * [`docs/architecture/data_and_source_architecture.md`](data_and_source_architecture.md)
2. **Policy Knowledge Schema (DDL):**
   * [`schemas/sql/01_initial_schema.sql`](../../schemas/sql/01_initial_schema.sql) (Categories, schemes, sources, documents)
   * [`schemas/sql/02_temporal_parameters.sql`](../../schemas/sql/02_temporal_parameters.sql) (Bi-temporal parameters and eligibility rules)
   * [`schemas/sql/03_audit_and_conflicts.sql`](../../schemas/sql/03_audit_and_conflicts.sql) (Staging queue, conflict register, event log)
3. **Dedicated Citizen Profile Schema (DDL):**
   * [`schemas/sql/04_citizen_profile_schema.sql`](../../schemas/sql/04_citizen_profile_schema.sql) (Consent, profiles, goals, existing investments, previous answers, preferences, history)
4. **Pydantic Domain Models:**
   * [`schemas/pydantic/common.py`](../../schemas/pydantic/common.py) (Enums: DataState, SourceTier, DecisionState, UncertaintyType, AdminVerifierRole)
   * [`schemas/pydantic/source_models.py`](../../schemas/pydantic/source_models.py) (Sources, documents, citations)
   * [`schemas/pydantic/scheme_models.py`](../../schemas/pydantic/scheme_models.py) (Canonical schemes master)
   * [`schemas/pydantic/temporal_models.py`](../../schemas/pydantic/temporal_models.py) (Bi-temporal parameters)
   * [`schemas/pydantic/rule_models.py`](../../schemas/pydantic/rule_models.py) (Declarative rule ASTs)
   * [`schemas/pydantic/citizen_models.py`](../../schemas/pydantic/citizen_models.py) (Secure citizen profile domain with consent & returning user caching)
5. **Configuration & Placeholders:**
   * [`config/sources_registry.yaml`](../../config/sources_registry.yaml)
   * [`data/seed_placeholders/`](../../data/seed_placeholders)
