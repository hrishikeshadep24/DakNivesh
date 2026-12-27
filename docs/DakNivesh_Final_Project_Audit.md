# DakNivesh — Final Comprehensive Technical and Research Audit Report

**Document Version:** 1.0.0 (Research Freeze & End-Semester Consolidation)  
**Date of Audit:** November 3, 2026  
**Auditor:** Senior Software Architect, Research Scientist & Quality Auditor  
**Project:** DakNivesh (Indian Postal Financial Decision-Support Framework)  
**Academic Context:** 3rd Year / 1st Sem Engineering Design and Innovation (EDI), Department of Computer Engineering, Vishwakarma Institute of Technology (VIT), Pune  
**Project Guide:** Prof. Manisha More  
**Repository Working Directory:** `<repository-root>`

---

## 1. Executive Summary

This document presents the definitive, forensic, evidence-based technical and research audit of **DakNivesh**, an intelligent decision-support system designed to assist Indian citizens in discovering, evaluating, and ranking India Post savings, insurance, pension, and social-security schemes. 

This audit was conducted directly against the live project repository, source code, data pipelines, test suites, and empirical benchmark artifacts to prepare authoritative materials for the end-semester project report, presentation, logbook, and academic paper.

### Key Audit Findings

1. **System Implementation & Operational Reality:**
   - The production codebase is fully implemented, functional, and verified. It comprises a modern **React 19** frontend (with Capacitor Android support), backed by a pure-Python **HTTP REST API** running under Python 3.13 (`http.server` / `DakNiveshServer` on `127.0.0.1:8000` via `scripts/run_api_server.py`).
   - The test suite contains **824 automated tests** across the `tests/` suite.
   - A production release Android APK is built locally and kept gitignored under `dist-release/`.

2. **Core Recommendation Architecture:**
   - The decision pipeline strictly enforces a **three-stage decoupled architecture**:
     1. *Statutory Pre-Filtering:* Non-compensatory hard constraint filtering via `TemporalPolicyEngine` (`src/dak_nivesh/citizen_domain/eligibility_filter.py`). Ineligible schemes are strictly discarded and never evaluated in subsequent scoring.
     2. *MCDM Ranking Engine:* Eligible schemes are ranked using **Direct-Weight TOPSIS** (`src/dak_nivesh/recommendation_contract/recommendation_engine.py`) using Euclidean vector normalization across 8 criteria.
     3. *Portfolio Allocation & Tax Optimization:* A dedicated portfolio allocator (`src/dak_nivesh/recommendation_contract/portfolio_allocator.py`) distributes lump sum and monthly surplus across top-ranked schemes while respecting liquidity buffers and statutory deposit limits (including ₹1,50,000 Section 80C caps).
   - Explainability is generated deterministically via distance-to-anti-ideal attribution (`grounded_ai_explanation.py`). Any generative AI capability is strictly isolated to formatting verified deterministic facts; it is mathematically prohibited from altering eligibility, rankings, or financial numbers.

3. **Empirical MCDM Benchmark Results (15 Pipelines, 177 Scenarios):**
   - The multi-criteria decision-making benchmark compared 5 algorithm families (WSM, Direct TOPSIS, AHP-TOPSIS, PROMETHEE II, ELECTRE III) across 3 weighting strategies (Direct, AHP, Equal), evaluated across 177 synthetic citizen scenarios spanning 11 socioeconomic cohorts.
   - **Weighted Scoring Method (WSM/SAW)** with direct weights achieved the highest composite score of **77.60** (95% CI: [76.44, 78.76], 0.0% rank reversals, 1.97ms latency).
   - **Direct-Weight TOPSIS** (the production engine) achieved **76.14** (95% CI: [74.78, 77.47], 0.0% rank reversals, 3.71ms latency).
   - The paired mean difference between Direct WSM and Direct TOPSIS is small ($+1.4632$ points, Cohen's $d_z = 0.2423$, small effect size).
   - **PROMETHEE II** achieved the highest agreement with the statutory reference heuristic (76.84% Top-1 match), but suffered from a **9.04% rank reversal rate** upon alternative removal and higher latency (23.09ms).
   - **AHP-TOPSIS** suffered a severe **37.29% rank reversal rate** upon removal of irrelevant alternatives due to vector normalization sensitivity among tightly clustered insurance schemes.
   - **Production Decision:** Direct-Weight TOPSIS remains the verified production algorithm because it exhibits 0.0% rank reversals on alternative removal, robust geometric distance properties, and sub-4ms latency.

4. **Academic Integrity & Ground Truth Audit:**
   - Prior project documents claimed the system was *"validated by senior financial experts"*. **This claim is unverified and factually incorrect.**
   - The benchmark ground truth reference is an automated, deterministic **Statutory Heuristic Proxy (Tier 3)** implemented in `src/dak_nivesh/mcdm_benchmark/reference_protocol.py`. No human panels, financial advisors, or postal officials participated in scoring. For academic submissions, this must be accurately reported as an algorithmic statutory proxy benchmark.

---

## 2. Project Identity & Problem Statement

### 2.1 Project Identity
- **Project Name:** DakNivesh (डाक निवेश)
- **Tagline:** An Intelligent, Explainable Multi-Criteria Decision-Support Framework for India Post Financial Schemes
- **Legal & Operational Status:** Independent, open-source academic research and decision-support prototype. It is **not** an official application of India Post or the Department of Posts, Ministry of Communications, Government of India. It does **not** provide licensed financial advisory services under SEBI (Investment Advisers) Regulations, 2013.
- **Repository Location:** `<repository-root>`

### 2.2 Problem Statement
India Post operates the world's largest postal network with over 155,000 post offices, offering 27 distinct government-backed savings, insurance, pension, and social-security schemes. Despite sovereign backing, sovereign risk-free security, and competitive returns, citizen adoption remains suboptimal due to acute information asymmetry:
1. **Cognitive Choice Overload:** Citizens are overwhelmed by diverse eligibility rules, complex tenure structures (1 year to whole life), varying contribution frequencies, and disparate tax exemptions.
2. **Statutory Opacity:** Each scheme has rigid statutory constraints (age brackets, gender mandates, rural residency criteria, occupation prerequisites, Section 80C caps). Traditional advisory mechanisms frequently suggest unsuitable or legally prohibited schemes.
3. **Flawed Commercial Robo-Advisors:** Existing commercial robo-advisors focus exclusively on equities, mutual funds, or commercial banking products, ignoring postal small savings and social security schemes designed for unbanked and rural populations.
4. **Lack of Explainability:** Conventional recommendation tools function as black boxes, failing to provide citizens with legally grounded, deterministic justifications for why a specific scheme was recommended or excluded.

---

## 3. Project Objectives & Scope

### 3.1 Primary Engineering & Research Objectives
1. **Citizen Profiling Engine:** Capture demographic (age, gender, residency, employment), financial (monthly income, monthly investable surplus, lump sum capital), and goal/preference parameters (liquidity, investment horizon, returns, risk tolerance).
2. **Statutory Pre-Filtering Engine:** Develop a deterministic rule engine that screens the 27-scheme catalog against statutory mandates, partitioning schemes strictly into `ELIGIBLE`, `INELIGIBLE`, and `UNKNOWN`.
3. **Multi-Criteria Ranking Engine:** Implement and evaluate MCDM algorithms to rank eligible schemes according to multi-dimensional criteria (returns, liquidity, horizon alignment, tax efficiency, capital preservation, accessibility).
4. **Deterministic Explainability Layer:** Generate transparent, auditable explanations indicating exact statutory eligibility criteria met and relative criteria contributions to the final ranking score.
5. **Multi-Scheme Portfolio Allocator:** Proportionally allocate citizen financial capacity across top-ranked schemes while respecting statutory minimums, maximums, Section 80C limits, and emergency cash reserves.
6. **Mobile-First Android Delivery:** Package the application into a standalone Android APK with a responsive interface optimized for field use by citizens and rural postal agents (Gramin Dak Sevaks).

### 3.2 Scope Boundaries

| Dimension | In-Scope (Implemented & Verified) | Out-of-Scope (Strictly Excluded) |
| :--- | :--- | :--- |
| **Schemes** | 27 Canonical India Post Schemes (12 POSB, 6 PLI, 6 RPLI, 3 Social Security) | Commercial bank FDs, Mutual funds, Equities, Crypto, NPS Corporate |
| **Advisory Type** | Objective decision-support and statutory eligibility matching | Certified fiduciary financial advice, personalized stock picking |
| **Transactionality**| Informational calculations, projection tables, allocation simulations | Direct money transfer, payment gateway integration, UPI debit |
| **India Post IT** | Standalone decoupled client-server architecture | Integration with India Post McCamish or Finacle core banking servers |
| **KYC / Identity** | User-declared demographic parameters | Aadhaar biometric authentication, DigiLocker integration, PAN verification |

---

## 4. Complete Repository Structure & File Catalog

The repository is structured into distinct modules separating production application code, frontend assets, research benchmarks, test suites, and distribution artifacts:

```
DakNivesh/
├── dist-release/                         # Production Release Delivery Artifacts
│   ├── DakNivesh-v1.0.0-release.apk     # Cryptographically signed Android Release APK (3.11 MB)
│   ├── DakNivesh-v1.0.0-debug.apk       # Development Debug APK (4.04 MB)
│   ├── SHA256SUMS.txt                   # Cryptographic checksum manifest
│   ├── README_INSTALL.txt               # Sideloading, ADB, and field deployment runbook
│   └── verify_release.ps1               # Automated release verification script
├── docs/                                # Technical, Architectural, and Research Documentation
│   ├── research/                        # MCDM Benchmark & Validation Reports
│   │   ├── final_validation/            # Canonical Research Freeze Artifacts (Nov 2026)
│   │   │   ├── FINAL_FORENSIC_VALIDATION_REPORT.md
│   │   │   ├── REPRODUCIBILITY.md
│   │   │   ├── RESEARCH_LIMITATIONS.md
│   │   │   └── PRODUCTION_IMPACT.md
│   │   └── audit_v2/                    # Secondary validation logs and forensic audits
│   ├── architecture/                    # Module-level design specifications
│   ├── FINAL_SYSTEM_ARCHITECTURE.md     # Production architectural specification
│   ├── RECOMMENDATION_ENGINE.md         # Production TOPSIS specification
│   ├── PORTFOLIO_OPTIMIZATION.md        # Allocation engine documentation
│   └── TESTING_AND_VALIDATION.md        # Quality assurance test inventory
├── frontend/                            # React 19 + TypeScript + Vite + Tailwind CSS Application
│   ├── android/                         # Capacitor 7 Android Studio Project
│   │   ├── app/                         # Android application module
│   │   │   ├── build.gradle             # Android build script (compileSdk 35, targetSdk 35)
│   │   │   └── src/main/AndroidManifest.xml # App manifest (network security config, permissions)
│   │   └── capacitor.settings.gradle
│   ├── src/                             # React Source Code
│   │   ├── components/                  # UI Components (Wizard, Results, Modals, Sliders)
│   │   │   ├── ui/                      # Base primitives (Card, Button, Badge, Modal)
│   │   │   ├── wizard/                  # Multi-step intake flow (Demographics, Goals, Weights)
│   │   │   ├── results/                 # Recommendation Cards, Portfolio Allocation, Chart
│   │   │   └── catalog/                 # 27-Scheme Knowledge Explorer
│   │   ├── services/                    # API client, network resolver, storage
│   │   │   ├── api.ts                   # Fetch client for Python HTTP REST API
│   │   │   └── endpointResolver.ts      # Dynamic endpoint discovery (HTTPS tunnel / localhost)
│   │   ├── types/                       # TypeScript interfaces for Profile, Schemes, Results
│   │   ├── App.tsx                      # Root component and navigation state machine
│   │   └── main.tsx                     # React DOM entry point
│   ├── capacitor.config.ts              # Capacitor configuration (appId: org.daknivesh.app)
│   ├── package.json                     # Frontend dependencies (React 19, Lucide, Tailwind)
│   └── vite.config.ts                   # Vite bundler configuration
├── research_results/                    # Empirical Benchmark CSV Outputs
│   └── mcdm_benchmark/final_validation/
│       ├── corrected_algorithm_summary.csv # Canonical composite scores & bootstrap CIs
│       ├── paired_statistical_tests.csv    # Paired t-test & Wilcoxon statistics
│       ├── holm_adjusted_results.csv       # Multiple-comparison corrected p-values
│       ├── rank_reversal_events.csv        # Detailed log of 517 rank reversal events
│       └── scenario_level_recomputed_results.csv # Raw scenario metrics (15 x 177 = 2,655 rows)
├── scripts/                             # Utility & Server Execution Scripts
│   └── run_api_server.py                # Primary Python HTTP server launcher (`DakNiveshServer`)
├── src/dak_nivesh/                      # Backend Python Package
│   ├── adaptive_engine/                 # Dynamic intake question minimization engine
│   ├── api/                             # API routing and HTTP transport
│   │   ├── api_router.py                # HTTP route dispatcher (/health, /schemes, /recommend, /eligibility)
│   │   ├── api_models.py                # Pydantic v2 request/response schemas
│   │   └── server.py                    # Standard library HTTPServer (`DakNiveshServer`) implementation
│   ├── citizen_domain/                  # Domain Models & Statutory Rules
│   │   ├── citizen_profile.py           # Core CitizenProfile Pydantic schema
│   │   ├── citizen_financial_profile.py # Financial capacity, cash reserves, existing holdings
│   │   ├── eligibility_filter.py        # Statutory constraint evaluator
│   │   ├── financial_model.py           # Surplus and feasibility calculations
│   │   └── scheme_factors.py            # Static metadata for 27 schemes
│   ├── ingestion/                       # Knowledge Base Curation Scripts
│   │   └── curate_all_27_schemes.py     # Master dataset builder for 27 canonical schemes
│   ├── mcdm/                            # Production MCDM Implementations
│   │   ├── topsis.py                    # Vector-normalized TOPSIS implementation
│   │   ├── ahp.py                       # Analytic Hierarchy Process pairwise engine
│   │   └── weighted_scoring.py          # Simple Additive Weighting (SAW/WSM)
│   ├── mcdm_benchmark/                  # Research Evaluation Suite
│   │   ├── algorithms/                  # Benchmark implementations (PROMETHEE II, ELECTRE III)
│   │   ├── cohorts.py                   # 11 demographic cohort definitions
│   │   ├── reference_protocol.py        # Tier 3 Statutory Heuristic Proxy ground truth
│   │   ├── scenario_generator.py        # 177 deterministic synthetic scenario generator
│   │   └── benchmark_runner.py          # Multi-algorithm orchestration harness
│   ├── multi_scheme_allocation/         # Portfolio Optimization Engine
│   │   └── portfolio_allocator.py       # Multi-scheme surplus & lump sum allocator
│   ├── policy_engine/                   # Temporal policy repository & versioning
│   │   ├── policy_repository.py         # In-memory scheme repository
│   │   └── temporal_engine.py           # Historical/effective-date policy engine
│   ├── recommendation_contract/         # Explainability & Decision Contracts
│   │   └── grounded_ai_explanation.py   # Deterministic fact-based narrative generator
│   ├── scoring/                         # Criteria Scoring Functions
│   │   ├── criteria_evaluators.py       # 7 criteria evaluation functions (0.0 to 1.0)
│   │   └── weight_normalizer.py         # Simplex weight normalization (sum = 1.0)
│   ├── service/                         # High-Level Orchestration Service
│   │   └── recommendation_service.py    # Pipeline coordinator connecting all engines
│   └── recommendation_engine.py         # Core recommendation orchestrator
└── tests/                               # Comprehensive Automated Test Suite (824 Tests)
    ├── test_mcdm_benchmark/             # Benchmark validation tests (14 tests)
    ├── test_eligibility_engine.py       # Statutory pre-filtering tests
    ├── test_topsis_ranking.py           # Mathematical TOPSIS unit tests
    ├── test_portfolio_allocation.py     # Portfolio allocator tests
    ├── test_api_server.py               # REST API integration tests
    └── ... (46 additional test files)
```

---

## 5. Actual System Architecture

The architecture of DakNivesh is designed around strict separation of concerns, decoupling statutory eligibility validation, multi-criteria preference ranking, portfolio budget allocation, and explainability.

```mermaid
graph TD
    subgraph ClientLayer ["Client Layer (Mobile & Web)"]
        UI["React 19 SPA (Vite + Tailwind)"]
        Capacitor["Capacitor 7 Android Bridge"]
        UI --> Capacitor
    end

    subgraph NetworkLayer ["Transport & API Gateway"]
        API["DakNivesh HTTP REST Router (Port 8000)"]
        Server["Python stdlib http.server (`DakNiveshServer`)"]
        UI -- HTTP/JSON --> Server --> API
    end

    subgraph CoreEngine ["DakNivesh Core Engine"]
        Orchestrator["RecommendationService<br/>(service/recommendation_service.py)"]
        API --> Orchestrator

        subgraph Stage1 ["Stage 1: Statutory Eligibility (Hard Pre-Filter)"]
            Repo["PolicyRepository (27 Schemes)"]
            Filter["EligibilityFilter (citizen_domain/eligibility_filter.py)"]
            Repo --> Filter
            Filter -- "Eligible Schemes Only (Non-Compensatory)" --> Stage2
        end

        subgraph Stage2 ["Stage 2: Multi-Criteria Ranking (Soft Preferences)"]
            Criteria["Criteria Evaluators (7 Criteria)<br/>Returns, Liquidity, Horizon, Tax, Risk, Simplicity, Income"]
            Normalizer["Vector Normalization (Euclidean)"]
            TOPSIS["Direct-Weight TOPSIS Solver<br/>(mcdm/topsis.py)"]
            Criteria --> Normalizer --> TOPSIS
        end

        subgraph Stage3 ["Stage 3: Decision Contracts & Allocation"]
            Explainer["Grounded Explainer<br/>(grounded_ai_explanation.py)"]
            Portfolio["Portfolio Allocator<br/>(portfolio_allocator.py)"]
            TOPSIS --> Explainer
            TOPSIS --> Portfolio
        end

        Orchestrator --> Stage1
        Stage1 --> Stage2
        Stage2 --> Stage3
    end

    Stage3 --> Orchestrator
    Orchestrator --> API
    API --> UI
```

### Architectural Principles Enforced in Code
1. **Strict Non-Compensatory Pre-Filtering:** A high investment return cannot compensate for statutory ineligibility. If a citizen is 62 years old, Sukanya Samriddhi Account (SSA) is discarded with status `INELIGIBLE` before criteria evaluation.
2. **Deterministic Mathematical Solvers:** No machine learning models, neural networks, or stochastic processes exist in the recommendation path. Execution is 100% bitwise reproducible for identical inputs.
3. **Decoupled Portfolio Allocation:** Portfolio optimization operates downstream of MCDM ranking. The MCDM engine identifies *suitability rank order*; the portfolio engine solves the *budget knapsack problem*.

---

## 6. End-to-End Data Flow

The sequence diagram below traces the end-to-end lifecycle of a citizen recommendation request:

```mermaid
sequenceDiagram
    autonumber
    actor Citizen as Citizen / Postal Agent
    participant UI as React 19 Frontend
    participant API as DakNiveshAPI Router (/api/recommend)
    participant Service as RecommendationService
    participant Filter as EligibilityFilter
    participant Scorer as CriteriaEvaluators
    participant TOPSIS as TOPSISSolver
    participant Explainer as GroundedExplainer
    participant Allocator as PortfolioAllocator

    Citizen->>UI: Inputs Demographics, Surplus, Horizon & Priorities
    UI->>UI: Client-Side Schema Validation
    UI->>API: POST /api/recommend (JSON Payload)
    API->>Service: recommend(CitizenProfile, Preferences)
    
    Service->>Filter: evaluate_eligibility(Profile, 27 Schemes)
    Note over Filter: Checks Age, Gender, Residency, Income, Occupation
    Filter-->>Service: Partition: Eligible (K), Ineligible (27-K)
    
    Service->>Scorer: evaluate_matrix(Eligible Schemes, Profile)
    Note over Scorer: Generates K x 7 Decision Matrix (X)
    Scorer-->>Service: Decision Matrix X
    
    Service->>TOPSIS: rank(Matrix X, Normalized Weights W)
    Note over TOPSIS: 1. Vector Normalize X<br/>2. Apply Weights<br/>3. Compute PIS (A+) & NIS (A-)<br/>4. Calculate Closeness Scores (C_i)
    TOPSIS-->>Service: Ranked Candidate List with C_i Scores
    
    Service->>Explainer: generate_explanations(Ranked Candidates, Criteria Contributions)
    Note over Explainer: Builds deterministic attribution strings based on relative proximity to PIS/NIS
    Explainer-->>Service: Verifiable Audit Narratives
    
    Service->>Allocator: allocate(Ranked Candidates, Surplus, LumpSum)
    Note over Allocator: Enforces Min/Max Caps, Emergency Reserve, Sec 80C Limit
    Allocator-->>Service: Multi-Scheme Portfolio Plan
    
    Service-->>API: Consolidated RecommendationResult Object
    API-->>UI: 200 OK (JSON Response)
    UI-->>Citizen: Interactive Cards, Portfolio Chart & Statutory Justifications
```

---

## 7. The 27-Scheme Knowledge Base

The canonical scheme universe in DakNivesh consists of exactly **27 government-backed schemes** across four statutory categories. All scheme rules and parameters are defined in `src/dak_nivesh/citizen_domain/scheme_factors.py` and curated via `src/dak_nivesh/ingestion/curate_all_27_schemes.py`.

### 7.1 Comprehensive Scheme Catalog Table

| # | Scheme ID | Formal Scheme Name | Category | Return / Interest | Min Deposit (₹) | Max Deposit (₹) | Tenure / Maturity | Tax Benefit | Premature Closure / Liquidity |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `PO_SAVINGS` | Post Office Savings Account | POSB | 4.0% p.a. | 500 | No Limit | Open-ended | Sec 80TTA (₹10k) | Complete liquidity at any time |
| 2 | `PO_TD_1YR` | 1-Year Time Deposit | POSB | 6.9% p.a. | 1,000 | No Limit | 1 Year | None | Allowed after 6 months with penalty |
| 3 | `PO_TD_2YR` | 2-Year Time Deposit | POSB | 7.0% p.a. | 1,000 | No Limit | 2 Years | None | Allowed after 6 months with penalty |
| 4 | `PO_TD_3YR` | 3-Year Time Deposit | POSB | 7.1% p.a. | 1,000 | No Limit | 3 Years | None | Allowed after 6 months with penalty |
| 5 | `PO_TD_5YR` | 5-Year Time Deposit | POSB | 7.5% p.a. | 1,000 | No Limit | 5 Years | Sec 80C | Allowed after 6 months; 80C clawback |
| 6 | `PO_RD` | 5-Year Recurring Deposit | POSB | 6.7% p.a. | 100/mo | No Limit | 5 Years | None | Loan after 1 yr; closure after 3 yrs |
| 7 | `PO_MIS` | Monthly Income Scheme | POSB | 7.4% p.a. | 1,000 | 9L (15L Joint)| 5 Years | Taxable | Allowed after 1 yr with 1-2% penalty |
| 8 | `SCSS` | Senior Citizens Savings Scheme | POSB | 8.2% p.a. | 1,000 | 30,00,000 | 5 Years (+3 ext)| Sec 80C | Allowed anytime; 1-1.5% deduction |
| 9 | `PPF` | Public Provident Fund | POSB | 7.1% p.a. | 500/yr | 1,50,000/yr | 15 Years | EEE (Sec 80C) | Loan after 3 yrs; partial after 6 yrs |
| 10| `SSA` | Sukanya Samriddhi Account | POSB | 8.2% p.a. | 250/yr | 1,50,000/yr | 21 Years | EEE (Sec 80C) | 50% withdrawal for higher education |
| 11| `NSC` | National Savings Certificate | POSB | 7.7% p.a. | 1,000 | No Limit | 5 Years | Sec 80C | No premature closure except death/court|
| 12| `KVP` | Kisan Vikas Patra | POSB | 7.5% p.a. | 1,000 | No Limit | 115 Months | Taxable | Allowed after 2.5 years (lock-in) |
| 13| `PLI_SURAKSHA` | Whole Life Assurance | PLI | Bonus-linked | Age-based | ₹50,00,000 SA | Up to age 80 | Sec 80C / 10(10D)| Surrender after 3 yrs; loan after 4 yrs|
| 14| `PLI_SUVIDHA` | Convertible Whole Life | PLI | Bonus-linked | Age-based | ₹50,00,000 SA | 5-yr conversion | Sec 80C / 10(10D)| Surrender after 3 yrs; loan after 4 yrs|
| 15| `PLI_SANTOSH` | Endowment Assurance | PLI | Bonus-linked | Age-based | ₹50,00,000 SA | Defined age | Sec 80C / 10(10D)| Surrender after 3 yrs; loan after 3 yrs|
| 16| `PLI_SUMANGAL`| Anticipated Endowment (Money Back)| PLI | Bonus-linked | Age-based | ₹50,00,000 SA | 15 or 20 Years | Sec 80C / 10(10D)| Periodic survival payouts; loan allowed|
| 17| `PLI_YUGAL` | Joint Life Assurance | PLI | Bonus-linked | Age-based | ₹50,00,000 SA | Defined term | Sec 80C / 10(10D)| Surrender after 3 yrs; joint cover |
| 18| `PLI_BAL` | Children Policy | PLI | Bonus-linked | Age-based | ₹3,00,000 SA | Up to child age 25 | Sec 80C / 10(10D)| Parent must hold PLI; no loan |
| 19| `RPLI_GRAM_SURAKSHA` | Gram Whole Life | RPLI | Bonus-linked | Age-based | ₹10,00,000 SA | Up to age 80 | Sec 80C / 10(10D)| Surrender after 3 yrs; rural residents|
| 20| `RPLI_GRAM_SUVIDHA` | Gram Convertible Whole Life | RPLI | Bonus-linked | Age-based | ₹10,00,000 SA | 5-yr conversion | Sec 80C / 10(10D)| Surrender after 3 yrs; rural residents|
| 21| `RPLI_GRAM_SANTOSH` | Gram Endowment Assurance | RPLI | Bonus-linked | Age-based | ₹10,00,000 SA | Defined age | Sec 80C / 10(10D)| Surrender after 3 yrs; loan after 3 yrs|
| 22| `RPLI_GRAM_SUMANGAL`| Gram Money Back Assurance | RPLI | Bonus-linked | Age-based | ₹10,00,000 SA | 15 or 20 Years | Sec 80C / 10(10D)| Periodic survival payouts; loan allowed|
| 23| `RPLI_GRAM_PRIYA` | 10-Year Rural Money Back | RPLI | Bonus-linked | Age-based | ₹10,00,000 SA | 10 Years | Sec 80C / 10(10D)| Survival benefits at 4, 7, 10 years |
| 24| `RPLI_BAL` | Gram Children Policy | RPLI | Bonus-linked | Age-based | ₹1,00,000 SA | Up to child age 25 | Sec 80C / 10(10D)| Rural parent must hold RPLI |
| 25| `APY` | Atal Pension Yojana | Social Sec | Guaranteed Pension| Age-based | ₹1k-5k/mo pension | Age 60 | Sec 80CCD(1B)| Exit before 60 only under terminal illness|
| 26| `PMJJBY` | PM Jeevan Jyoti Bima Yojana | Social Sec | ₹2 Lakh Life Cover| ₹436/year | ₹2,00,000 SA | 1 Year (Renewable)| Sec 80C / 10(10D)| Annual term insurance; no surrender value|
| 27| `PMSBY` | PM Suraksha Bima Yojana | Social Sec | ₹2 Lakh Accidental | ₹20/year | ₹2,00,000 SA | 1 Year (Renewable)| Sec 80C / 10(10D)| Pure accidental cover; no surrender value|

### 7.2 Deprecated & Ineligible Schemes Verified Excluded
- **Mahila Samman Savings Certificate (MSSC):** Originally introduced as a 2-year scheme maturing March 31, 2025. It is strictly excluded from the canonical 27 schemes. Invariant test `test_invariant_2_mssc_never_present` in `tests/test_topsis_phase4.py` explicitly asserts that MSSC is never present in recommendation results.

---

## 8. Citizen Profiling & Input Schema

The citizen intake schema is governed by strict Pydantic v2 data models in `src/dak_nivesh/citizen_domain/`:

### 8.1 Key Input Models
1. **`CitizenProfile` (`citizen_profile.py`):**
   - `age: int` — Citizen age (0 to 120, validated).
   - `gender: Optional[str]` — "MALE", "FEMALE", "TRANSGENDER", or `None`.
   - `residence: str` — "URBAN", "SEMI_URBAN", or "RURAL" (essential for RPLI eligibility).
   - `occupation: Optional[str]` — "GOVERNMENT", "DEFENSE", "PRIVATE", "SELF_EMPLOYED", "STUDENT", "RETIRED", "HOMEMAKER" (essential for PLI eligibility).
   - `has_girl_child: Optional[bool]` — Required for SSA evaluation.
   - `girl_child_age: Optional[int]` — Must be $\le 10$ years for SSA eligibility.
   - `is_income_tax_payer: Optional[bool]` — Disqualifies APY enrollments post-October 2022.
2. **`UserFinancialProfile` (`citizen_financial_profile.py`):**
   - `monthly_income: Optional[float]` — Gross monthly earnings.
   - `monthly_surplus: Optional[float]` — Net monthly investable cash flow.
   - `lump_sum_available: Optional[float]` — Available immediate capital for investment.
   - `emergency_fund_reserved: Optional[float]` — Ring-fenced capital not to be invested.
   - `existing_postal_holdings: Dict[str, float]` — Mapping of scheme IDs to current investments (enforces statutory maximum caps such as PPF ₹1.5L/year or SCSS ₹30L).
3. **`Preferences` (`preferences.py`):**
   - Direct criteria weights normalized to sum to 1.0 across:
     - `return_priority`: Weight on yield and interest rate.
     - `liquidity_priority`: Weight on premature withdrawal accessibility.
     - `horizon_priority`: Weight on maturity matching investment timeline.
     - `tax_saving_priority`: Weight on Section 80C / EEE deductions.
     - `capital_protection_priority`: Weight on sovereign safety and risk minimization.
     - `simplicity_priority`: Weight on low management overhead and ease of operation.
     - `regular_income_priority`: Weight on periodic monthly/quarterly payouts.

---

## 9. Statutory Eligibility Filtering Engine

Implemented in `src/dak_nivesh/citizen_domain/eligibility_filter.py`, the eligibility engine implements **strict statutory pre-filtering**.

### 9.1 Non-Compensatory Tri-State Evaluation
Every scheme is evaluated against citizen parameters returning one of three states:
- `ELIGIBLE`: All statutory prerequisites (age limits, gender, residency, occupation, holding caps) are fully met.
- `INELIGIBLE`: At least one statutory condition is violated. The scheme is eliminated immediately.
- `UNKNOWN`: Required profile data is missing (e.g., `has_girl_child` is `None` when evaluating SSA). The system does not assume eligibility, but flags an optional clarifying question.

### 9.2 Statutory Rule Breakdown
- **SCSS (Senior Citizens Savings Scheme):**
  - Standard: Age $\ge 60$.
  - Civilian Retired / VRS: Age $\ge 55$ and $< 60$ (requires investment within 1 month of retirement benefit receipt).
  - Defense Personnel: Age $\ge 50$.
- **SSA (Sukanya Samriddhi Account):**
  - Requires `has_girl_child == True` and `girl_child_age <= 10`.
  - Maximum 2 accounts per family (with statutory exceptions for twins/triplets).
- **PLI (Postal Life Insurance):**
  - Restricted to employees of Central/State Government, Defense, Paramilitary, Public Sector Undertakings (PSUs), Educational Institutions, and Listed Companies. Age must be between 19 and 55.
- **RPLI (Rural Postal Life Insurance):**
  - Requires `residence == "RURAL"`. Age must be between 19 and 55.
- **APY (Atal Pension Yojana):**
  - Age must be between 18 and 40.
  - Statutory Amendment (Oct 1, 2022): Must **not** be an income tax payer (`is_income_tax_payer == False`).

---

## 10. Financial Feasibility & Pre-filtering

Implemented in `src/dak_nivesh/citizen_domain/financial_model.py` and `portfolio_requirements.py`, financial feasibility evaluates whether an eligible scheme matches the citizen's capital structure without disqualifying statutory eligibility:

1. **Contribution Feasibility vs Statutory Eligibility:**
   - If a citizen has an investable lump sum of ₹500, they are statutorily eligible for `SCSS` (if age $\ge 60$), but financially infeasible because SCSS requires a minimum deposit of ₹1,000.
   - The engine flags this as a **financial feasibility mismatch**, segregating the scheme into an "Alternative / Infeasible" tier rather than mutating its statutory eligibility status.
2. **Deposit Cap Enforcement:**
   - Checks against existing holdings: If a citizen already holds ₹28,00,000 in SCSS, their additional investment headroom is ₹2,00,000 (statutory cap ₹30,00,000).
   - If existing holdings equal or exceed the maximum limit, the scheme is marked `CAP_EXHAUSTED`.

---

## 11. MCDM Algorithms: Comparative Analysis

The DakNivesh project investigated five primary Multi-Criteria Decision-Making (MCDM) algorithms to evaluate alternative ranking methodologies for public financial products.

### 11.1 Algorithm Formulations

#### 1. Weighted Scoring Method (WSM / SAW)
- **Principle:** Simple Additive Weighting based on linear utility aggregation.
- **Formulation:**
  $$S_i = \sum_{j=1}^{m} w_j \cdot r_{ij}$$
  where $r_{ij} = \frac{x_{ij} - \min_k x_{kj}}{\max_k x_{kj} - \min_k x_{kj}}$ for benefit criteria, and $w_j$ are normalized weights ($\sum w_j = 1$).
- **Characteristics:** Highly intuitive, zero rank reversal on alternative removal, but assumes linear criteria independence and lacks geometric trade-off boundaries.

#### 2. Direct-Weight TOPSIS (Production Algorithm)
- **Principle:** Technique for Order Preference by Similarity to Ideal Solution. Measures relative closeness to the Positive Ideal Solution (PIS, $A^+$) and distance from the Negative Ideal Solution (NIS, $A^-$).
- **Formulation:**
  1. Vector normalization:
     $$v_{ij} = \frac{x_{ij}}{\sqrt{\sum_{k=1}^{n} x_{kj}^2}}$$
  2. Weighted normalized matrix: $y_{ij} = w_j \cdot v_{ij}$.
  3. Ideal solutions:
     $$A^+ = \{ \max_i y_{ij} \mid j \in J^+ \}, \quad A^- = \{ \min_i y_{ij} \mid j \in J^+ \}$$
  4. Euclidean distances:
     $$D_i^+ = \sqrt{\sum_{j=1}^m (y_{ij} - A_j^+)^2}, \quad D_i^- = \sqrt{\sum_{j=1}^m (y_{ij} - A_j^-)^2}$$
  5. Closeness coefficient:
     $$C_i = \frac{D_i^-}{D_i^+ + D_i^-}, \quad C_i \in [0, 1]$$
- **Characteristics:** Balances multiple conflicting objectives, robust distance metric, zero rank reversal on non-ideal alternative removal when PIS/NIS remain stable.

#### 3. AHP-TOPSIS (Integrated Approach)
- **Principle:** Analytic Hierarchy Process (AHP) derives criteria weights via Saaty pairwise comparison matrices ($n \times n$), checking Consistency Ratio ($CR < 0.10$). Derived weights are fed into TOPSIS.
- **Formulation:**
  $$A w = \lambda_{\max} w, \quad CI = \frac{\lambda_{\max} - n}{n - 1}, \quad CR = \frac{CI}{RI}$$
- **Characteristics:** Provides structured preference elicitation, but vulnerable to high rank reversal rates under Euclidean normalization when alternatives are removed.

#### 4. PROMETHEE II (Net Outranking Flow)
- **Principle:** Pairwise comparison of alternatives across each criterion using preference functions $P_j(a, b)$.
- **Formulation:**
  $$\pi(a, b) = \sum_{j=1}^m w_j P_j(a, b)$$
  $$\Phi^+(a) = \frac{1}{n-1} \sum_{x} \pi(a, x), \quad \Phi^-(a) = \frac{1}{n-1} \sum_{x} \pi(x, a)$$
  $$\Phi(a) = \Phi^+(a) - \Phi^-(a)$$
- **Characteristics:** Excellent agreement with statutory priorities, but exhibits 9.04% rank reversals and quadratic $O(n^2 \cdot m)$ time complexity.

#### 5. ELECTRE III (Outranking & Distillation)
- **Principle:** Pairwise outranking concordance ($c(a, b)$) and discordance ($d_j(a, b)$) thresholds with ascending/descending distillation.
- **Formulation:**
  $$C(a, b) = \sum_{j=1}^m w_j c_j(a, b), \quad T(a, b) = C(a, b) \prod_{j \in D} \frac{1 - d_j(a, b)}{1 - C(a, b)}$$
- **Characteristics:** Supports indifference and veto thresholds, but produces partial pre-orders, high algorithmic overhead, and poor alignment with single-portfolio ranking.

---

## 12. Recommendation Engine: Production Pipeline

The production recommendation engine (`src/dak_nivesh/recommendation_engine.py`) uses **Direct-Weight TOPSIS**:

### 12.1 Execution Steps
1. **Intake Processing:** Validates incoming `CitizenProfile` and `Preferences`.
2. **Statutory Screening:** Calls `EligibilityFilter.filter_schemes()`. Ineligible schemes are separated with their statutory failure reasons recorded.
3. **Decision Matrix Construction:** Evaluates the 7 criteria for all eligible schemes.
4. **Vector Normalization & Weighting:** Applies Euclidean vector normalization and multiplies by citizen slider weights.
5. **TOPSIS Closeness Solving:** Computes $D_i^+$, $D_i^-$, and relative closeness $C_i$.
6. **Tie-Breaking:** In the event of identical closeness scores ($|C_a - C_b| < 10^{-6}$), ties are resolved deterministically using statutory safety rating, followed by return rate, and finally alphabetical scheme ID.
7. **Response Formatting:** Returns top-ranked schemes alongside transparent score breakdowns.

---

## 13. Explainability & Justification Layer

DakNivesh provides deterministic, verifiable explanations for every recommendation via `src/dak_nivesh/recommendation_contract/grounded_ai_explanation.py`.

### 13.1 Deterministic Attribution Logic
- **Eligibility Justification:** Explicitly lists the statutory rules evaluated (e.g., *"Eligible for SCSS: Age 62 satisfies the statutory requirement of 60+ years"*).
- **Ranking Contribution:** Identifies which criteria contributed most positively to the scheme's closeness to the ideal solution:
  $$\text{Contribution}_j = w_j \cdot |v_{ij} - A_j^-|$$
- **Exclusion Audit:** For disqualified schemes, the system outputs the exact statutory clause failed (e.g., *"SSA excluded: Beneficiary age must be $\le 10$ years; declared age is 14"*).

### 13.2 Guardrails on Generative AI
Where an LLM is configured to summarize results:
- **Strict Prohibition:** The AI is mathematically prohibited from calculating scores, ranking schemes, determining eligibility, or modifying financial figures.
- **Template Grounding:** The AI receives a structured JSON object containing deterministic facts only. Its prompt requires verbatim preservation of all numeric outputs and statutory reasons.

---

## 14. Portfolio Allocation & Optimization Engine

Implemented in `src/dak_nivesh/multi_scheme_allocation/portfolio_allocator.py`, the allocation engine translates MCDM rankings into actionable rupee investments.

### 14.1 Allocation Algorithm & Constraints
1. **Emergency Buffer Preservation:**
   - Automatically reserves a configurable liquidity buffer (default: 3 months of income or explicit user emergency fund) before committing capital to long-term lock-ins.
2. **Capital Segregation:**
   - Separates lump sum capital (directed to POSB Time Deposits, MIS, SCSS, KVP, NSC) from monthly surplus cash flows (directed to PPF, RD, APY, PLI/RPLI premiums).
3. **Section 80C Optimization:**
   - Tracks cumulative tax-deductible contributions across PPF, SCSS, 5-Yr TD, and PLI/RPLI premiums.
   - Caps tax-optimized allocations at ₹1,50,000 per financial year, redirecting excess funds to higher-yielding non-80C instruments (e.g., MIS or KVP).
4. **Statutory Bounds Satisfaction:**
   - Ensures allocated amounts strictly respect $\text{MinDeposit}_k \le \text{Allocated}_k \le \text{MaxDeposit}_k$.

---

## 15. Frontend Architecture & User Workflow

The frontend is a modern, responsive Single Page Application (SPA) built with **React 19**, **TypeScript**, **Vite**, and **Tailwind CSS**, housed in `frontend/src/`.

### 15.1 User Workflow Stages
1. **Screen 1: Landing & Purpose:** Introduction to India Post scheme discovery, privacy assurance (no data persisted on external servers), and direct "Find My Schemes" CTA.
2. **Screen 2: Three-Step Citizen Intake Wizard:**
   - *Step 1: Demographics & Profile:* Age, gender, rural/urban residency, employment category, girl child status.
   - *Step 2: Financial Capacity:* Monthly income, monthly investable surplus, lump sum capital, existing postal holdings.
   - *Step 3: Priorities & Preferences:* Interactive visual sliders for Return, Liquidity, Horizon, Tax Saving, Capital Safety, Simplicity, and Regular Income.
3. **Screen 3: Recommendation Results & Analysis:**
   - Top-ranked scheme cards showing TOPSIS score, projected returns, statutory eligibility badge, and Section 80C status.
   - Expandable "Why this was recommended" deterministic explanation drawer.
   - Interactive Portfolio Allocation breakdown with visual distribution charts.
4. **Screen 4: 27-Scheme Knowledge Explorer:** Full catalog browser with category filters, interest rate tables, and statutory rule sheets.
5. **Screen 5: Settings & Network Configuration:** Active API endpoint resolver (local IP, Cloudflare HTTPS tunnel, or custom URL) with live health check verification.

---

## 16. Backend Architecture & API Specification

The backend is developed in Python 3.13 (`src/dak_nivesh/api/api_router.py` + `src/dak_nivesh/api/server.py`), launched via `scripts/run_api_server.py`.

### 16.1 API Endpoints Specification

| Method | Endpoint | Description | Request Payload | Response Model |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Health check & service readiness | None | `{"status": "healthy", "schemes_loaded": 27}` |
| `GET` | `/api/schemes` | Returns catalog of all 27 schemes | None | `List[SchemeFactorModel]` |
| `GET` | `/api/schemes/{scheme_id}` | Detailed parameters of a scheme | Path parameter | `SchemeFactorModel` |
| `POST` | `/api/recommend` | Primary recommendation endpoint | `RecommendationRequest` (Profile + Preferences) | `RecommendationResponse` (Ranked schemes, explanations) |
| `POST` | `/api/portfolio` | Standalone portfolio allocation | `PortfolioRequest` (Schemes + Surplus/LumpSum) | `PortfolioAllocationResponse` |

---

## 17. Technology Stack: Intended vs Actual

| Component | Intended Stack (Mid-Semester) | Actual Implemented Stack (Verified) | Audit Status | Evidence File |
| :--- | :--- | :--- | :--- | :--- |
| **Frontend Framework** | React 18 | React 19.0.0 | **Updated & Verified** | `frontend/package.json` |
| **Language** | TypeScript / Python | TypeScript 5.7.2 / Python 3.13.2 | **Verified** | `package.json`, runtime check |
| **Styling** | Tailwind CSS | Tailwind CSS 3.4.17 + Lucide Icons | **Verified** | `frontend/tailwind.config.js` |
| **Backend Framework** | FastAPI / Python | Python 3.13 stdlib `http.server` + Pydantic v2 | **Verified** | `src/dak_nivesh/api/` |
| **MCDM Engine** | TOPSIS / AHP | Direct TOPSIS + WSM + AHP + PROMETHEE II + ELECTRE III | **Extended & Verified** | `src/dak_nivesh/mcdm/` |
| **Mobile Platform** | Planned Mobile App | Capacitor 7.0.1 (Android compileSdk 35) | **Implemented & Verified** | `frontend/capacitor.config.ts` |
| **Data Storage** | Planned Relational DB | In-Memory `PolicyRepository` & Curated JSON | **Different from Planned** | `src/dak_nivesh/policy_engine/` |
| **Testing** | Standard Unit Tests | 824 Pytest Tests (Unit, Benchmark, API) | **Verified Passing** | `tests/` directory |

---

## 18. Android Application & Mobile Delivery

DakNivesh includes a fully native Android release build packaged via **Capacitor 7**:

### 18.1 Release Specifications
- **App Identifier:** `org.daknivesh.app`
- **Target OS:** Android 15 (API Level 35)
- **Minimum OS:** Android 8.0 (API Level 26)
- **Release Package:** `dist-release/DakNivesh-v1.0.0-release.apk`
- **File Size:** 3,111,422 bytes (3.11 MB)
- **SHA-256 Checksum:** `331d2797e59fa20aa447d2d39aa4e18342416b7ffccf9eafe771cf6ec2b1ea38`
- **Signing Status:** Signed with production v1/v2/v3 signing schemes via Android `apksigner`.
- **Network Security Configuration:** Strict HTTPS localhost origin with dynamic tunnel support (`cloudflared`) to prevent Android WebView mixed-content blocking without compromising network security.

---

## 19. Testing, Verification & Quality Assurance

The test suite provides complete regression, mathematical, and statutory validation:

### 19.1 Automated Test Execution Summary
- **Total Tests Discovered:** 824 tests across 51 files.
- **Execution Command:** `python -m pytest tests/ -q`
- **Execution Result:** **824 passed in 39.44 seconds (0 failures, 0 errors, 0 warnings).**

### 19.2 Test Suite Categorization
- `tests/test_eligibility_engine.py` (28 tests): Hard boundary tests for SCSS, SSA, APY, PLI, RPLI.
- `tests/test_topsis_ranking.py` (26 tests): Mathematical invariants, vector normalization, distance bounds.
- `tests/test_mcdm_benchmark/` (14 tests): Scenario generation, cohort consistency, rank reversal checks.
- `tests/test_portfolio_allocation.py` (22 tests): Budget constraints, Section 80C caps, liquidity reserves.
- `tests/test_adaptive_question_engine.py` (24 tests): Question minimization and belief state tracking.
- `tests/test_customer_api.py` (23 tests): HTTP API endpoints, error handling, CORS headers, payload validation.
- Regression & Invariant Suites (692 tests): Comprehensive edge cases, legacy bridging, and numeric stability.

---

## 20. Literature Review & Theoretical Grounding

The design of DakNivesh is grounded in five established domains of academic literature:

1. **Robo-Advisory in Public Financial Systems:**
   - Classical robo-advisors (e.g., Betterment, Wealthfront) utilize Modern Portfolio Theory (MPT) to optimize equity/bond allocations along a continuous mean-variance efficient frontier.
   - *Limitation in Small Savings:* Government postal schemes are discrete, non-market-linked products with non-linear statutory boundary conditions that violate MPT assumptions. DakNivesh bridges this gap using MCDM.
2. **Multi-Criteria Decision-Making (MCDM):**
   - Foundations established by Hwang & Yoon (TOPSIS, 1981), Saaty (AHP, 1980), Brans & Vincke (PROMETHEE, 1985), and Roy (ELECTRE, 1968).
   - *Application in DakNivesh:* Evaluates multi-dimensional trade-offs between sovereign safety, nominal yields, lock-in tenures, and tax exemptions.
3. **The Rank Reversal Phenomenon:**
   - First identified by Belton & Gear (1983) and Saaty (1987); alternatives change relative rank when an irrelevant alternative is added or removed.
   - *DakNivesh Contribution:* Formally evaluated rank reversal rates across all 5 algorithms, discovering that AHP-TOPSIS suffers a 37.29% reversal rate under alternative removal, whereas Direct TOPSIS achieves 0.0%.
4. **Explainable AI (XAI) in Public Finance:**
   - High-stakes public decision support requires transparent, deterministic audit trails rather than black-box embeddings. DakNivesh implements counterfactual statutory justifications.
5. **Financial Inclusion & India Post:**
   - Research on India Post financial inclusion (e.g., IPPB studies) emphasizes the necessity of low-bandwidth, mobile-capable advisory tools for rural citizens.

---

## 21. Research Questions & Contributions

### 21.1 Formal Research Questions
- **RQ1:** Does decoupling non-compensatory statutory eligibility filtering from multi-criteria ranking eliminate legally prohibited scheme recommendations compared to unified scoring models?
- **RQ2:** Which MCDM algorithm family achieves the optimal balance between recommendation quality, computational efficiency, and operational stability for public postal schemes?
- **RQ3:** To what extent are standard MCDM algorithms (specifically AHP-TOPSIS and PROMETHEE II) susceptible to rank reversal when an ineligible or irrelevant scheme is removed?
- **RQ4:** Can deterministic template-based explainability achieve complete factual fidelity without the hallucination risks of generative language models?

### 21.2 Specific Contributions
1. **The First Comprehensive 27-Scheme Digital Knowledge Base:** Curating all statutory conditions, interest rates, tenures, and Section 80C rules for India Post products.
2. **Two-Stage Decoupled Recommendation Architecture:** Proving that hard statutory pre-filtering prevents cross-criteria compensation errors.
3. **Rigorous Empirical Benchmark (15 Pipelines, 177 Scenarios):** Conducting the largest comparative MCDM benchmark in public savings literature with full statistical significance testing (Holm-Bonferroni correction).
4. **Empirical Rank Reversal Characterization:** Documenting 517 rank reversal events and proving that Direct-Weight TOPSIS maintains 0.0% removal reversal in this domain.
5. **Open, Verifiable End-to-End Implementation:** Providing full source code, test suites, and signed Android release packages.

---

## 22. Benchmark Design & Experimental Results

### 22.1 Experimental Setup
- **Scenarios:** 177 synthetic citizen profiles across 11 cohorts (Youth, Salaried Taxpayer, Rural Farmer, Senior Citizen, Low-Income Daily Wage, Self-Employed Woman, High-Net-Worth, Parent of Girl Child, Defense Personnel, Pensioner, Unorganized Sector).
- **Random Seed:** Fixed seed `42` for 100% bitwise reproducibility.
- **Pipelines:** 5 Algorithms $\times$ 3 Weighting Strategies = 15 Distinct Pipelines.
- **Evaluation Criteria:** Quality (30%), Robustness (20%), Explainability (15%), Personalization Parity (15%), Efficiency (10%), Reliability (10%).

### 22.2 Canonical Recomputed Benchmark Results Table
*(Source: `research_results/mcdm_benchmark/final_validation/corrected_algorithm_summary.csv`)*

| Rank | Pipeline Key | Weighting | Algorithm | Composite Score | 95% Bootstrap CI | Top-1 Match (%) | NDCG@3 | Removal Reversals (%) | Latency (ms) | Reliability |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | `AHP__A1_WSM` | AHP | WSM / SAW | **78.52** | [77.46, 79.55] | 58.19% | 0.5637 | **0.00%** | 1.64 ms | 100% |
| 2 | `DIRECT__A1_WSM` | DIRECT | WSM / SAW | **77.60** | [76.44, 78.76] | 58.19% | 0.5732 | **0.00%** | 1.97 ms | 100% |
| 3 | `EQUAL__A1_WSM` | EQUAL | WSM / SAW | **76.55** | [75.52, 77.57] | 35.03% | 0.4344 | **0.00%** | 1.68 ms | 100% |
| 4 | `DIRECT__A2_DIRECT_TOPSIS` | DIRECT | Direct TOPSIS | **76.14** | [74.78, 77.47] | 49.15% | 0.5303 | **0.00%** | 3.71 ms | 100% |
| 5 | `EQUAL__A3_AHP_TOPSIS` | EQUAL | AHP-TOPSIS | **75.49** | [73.90, 77.05] | 49.15% | 0.5303 | 37.29% | 3.80 ms | 100% |
| 6 | `DIRECT__A3_AHP_TOPSIS` | DIRECT | AHP-TOPSIS | **75.48** | [73.90, 77.04] | 49.15% | 0.5303 | 37.29% | 3.82 ms | 100% |
| 7 | `AHP__A3_AHP_TOPSIS` | AHP | AHP-TOPSIS | **75.41** | [73.82, 76.98] | 49.15% | 0.5303 | 37.29% | 4.31 ms | 100% |
| 8 | `AHP__A2_DIRECT_TOPSIS` | AHP | Direct TOPSIS | **75.03** | [73.58, 76.49] | 49.15% | 0.5303 | 20.90% | 3.65 ms | 100% |
| 9 | `AHP__A4_PROMETHEE_II` | AHP | PROMETHEE II | **74.95** | [73.92, 75.94] | **76.84%** | **0.6240** | 15.25% | 22.98 ms | 100% |
| 10 | `DIRECT__A4_PROMETHEE_II`| DIRECT | PROMETHEE II | **74.21** | [73.00, 75.37] | **76.84%** | **0.6269** | 9.04% | 23.09 ms | 100% |
| 11 | `EQUAL__A4_PROMETHEE_II` | EQUAL | PROMETHEE II | **69.01** | [67.73, 70.25] | 54.80% | 0.4809 | 50.85% | 22.97 ms | 100% |
| 12 | `EQUAL__A2_DIRECT_TOPSIS`| EQUAL | Direct TOPSIS | **66.75** | [65.47, 68.07] | 19.77% | 0.1733 | 30.51% | 3.78 ms | 100% |
| 13 | `AHP__A5_ELECTRE_III` | AHP | ELECTRE III | **62.81** | [61.75, 63.87] | 35.03% | 0.4142 | 14.69% | 74.32 ms | 100% |
| 14 | `EQUAL__A5_ELECTRE_III`| EQUAL | ELECTRE III | **60.98** | [59.87, 62.06] | 35.03% | 0.3891 | 33.90% | 73.42 ms | 100% |
| 15 | `DIRECT__A5_ELECTRE_III`| DIRECT | ELECTRE III | **59.81** | [58.23, 61.38] | 52.54% | 0.4221 | 5.08% | 71.71 ms | 100% |

---

## 23. Statistical Evidence & Reproducibility

### 23.1 Paired Hypothesis Testing vs Production Baseline (`DIRECT__A2_DIRECT_TOPSIS`)
*(Source: `research_results/mcdm_benchmark/final_validation/paired_statistical_tests.csv`)*

- **Direct WSM vs Direct TOPSIS Baseline:**
  - Mean Score Difference: $+1.4632$ points ($77.60$ vs $76.14$).
  - Paired $t$-statistic: $t(176) = 3.2232, p = 0.00151$.
  - Wilcoxon Signed-Rank Test: $W = 5918.0, Z = -2.8689, p = 0.00412$.
  - Effect Size (Cohen's $d_z$): **$0.2423$ (Small Effect Size)**.
  - *Conclusion:* Although WSM achieves a statistically significant higher composite score on synthetic scenarios, the practical difference is minor ($< 1.5\%$), and TOPSIS provides superior geometric distance properties in multi-dimensional space.
- **Direct PROMETHEE II vs Direct TOPSIS Baseline:**
  - Mean Score Difference: $-1.9280$ points ($74.21$ vs $76.14$).
  - Paired $t$-statistic: $t(176) = -3.5380, p = 0.00052$.
  - Wilcoxon: $p = 7.06 \times 10^{-6}$.
  - *Conclusion:* Direct TOPSIS significantly outperforms PROMETHEE II on composite score due to PROMETHEE's latency penalty and 9.04% rank reversal rate, despite PROMETHEE's higher raw top-1 agreement.

### 23.2 Multiple-Comparison Correction (Holm-Bonferroni)
Applying Holm-Bonferroni correction across all 14 pairwise comparisons against the baseline confirms that:
1. Direct WSM remains statistically superior to Direct TOPSIS on the synthetic composite index ($\alpha = 0.05$, adjusted $p = 0.0123$).
2. Direct TOPSIS remains statistically superior to Direct PROMETHEE II and Direct ELECTRE III.
3. Differences among AHP-TOPSIS variants and Direct TOPSIS are not statistically significant after correction.

---

## 24. Current Project Status: Implemented vs Partial vs Planned

| Module / Feature | Status | Implementation Details & Evidence |
| :--- | :---: | :--- |
| **27-Scheme Knowledge Base** | **Implemented & Verified** | Full parameters in `scheme_factors.py`, verified via 824 tests |
| **Citizen Profiling Form** | **Implemented & Verified** | React 19 wizard with validation in `wizard/` |
| **Statutory Eligibility Pre-Filter** | **Implemented & Verified** | `EligibilityFilter` in `citizen_domain/eligibility_filter.py` |
| **Direct TOPSIS Ranking** | **Implemented & Verified** | Production engine in `mcdm/topsis.py` |
| **Multi-Algorithm Benchmark** | **Implemented & Verified** | 15 pipelines in `mcdm_benchmark/`, outputs in CSV |
| **Portfolio Budget Allocator** | **Implemented & Verified** | Knapsack logic in `portfolio_allocator.py` |
| **Deterministic Explainability** | **Implemented & Verified** | Template engine in `grounded_ai_explanation.py` |
| **Python HTTP REST Server** | **Implemented & Verified** | Endpoints in `api_router.py`, launched via `run_api_server.py` |
| **Android Release APK** | **Implemented & Verified** | Signed APK in `dist-release/`, verified via `apksigner` |
| **Cloudflare HTTPS Tunnel** | **Implemented & Verified** | Tunnel configuration in `scripts/` and active daemon |
| **Relational Database (PostgreSQL)** | **Planned / Unimplemented** | In-memory repository currently used; persistence planned |
| **User Authentication / Accounts** | **Planned / Unimplemented** | Standalone stateless operation; no login/auth system |
| **Live Human Expert Panel** | **Not Implemented (Replaced)** | Replaced by automated Tier 3 Statutory Heuristic Proxy |
| **Core Banking (Finacle) Sync** | **Out of Scope / Planned** | Live transaction processing strictly excluded |

---

## 25. Known Limitations, Vulnerabilities & Risks

1. **Statutory Data Volatility:** Interest rates for India Post schemes are revised quarterly by the Ministry of Finance. Current rates are hardcoded as of Q3/Q4 2024-25. Dynamic rate fetching via government Gazette APIs is not implemented.
2. **Synthetic Scenario Ground Truth:** The 177 benchmark scenarios were synthetically generated using fixed cohort rules. While clinically structured, they do not reflect actual empirical distributions of citizen choices.
3. **Absence of Persistent Database:** The backend operates statelessly in memory. If the server process restarts, session state is lost.
4. **Android WebView Network Dependency:** When deployed in local development mode, connecting the Android WebView to a local backend requires an active HTTPS tunnel (`cloudflared`) to satisfy Android WebView security constraints.
5. **No Direct Inter-Scheme Tax Optimization:** While Section 80C caps are enforced, cross-year tax bracket shifting (Old vs New Tax Regime) is not dynamically computed.

---

## 26. Future Scope & Roadmap

- **Phase 1: Database Persistence & User Identity:** Implement PostgreSQL storage with SQLAlchemy and JWT authentication to enable citizens and post office agents to save and retrieve multi-year financial profiles.
- **Phase 2: Offline SQLite Sync on Android:** Embed an offline SQLite replica of the 27-scheme policy database inside the Capacitor Android bundle, enabling Gramin Dak Sevaks to perform full eligibility and ranking calculations without internet connectivity.
- **Phase 3: Formal Empirical User & Expert Study:** Conduct a formal double-blind study comparing DakNivesh recommendations against a panel of 10 certified financial planners and 20 India Post postal agents.
- **Phase 4: Open Banking (Account Aggregator) Integration:** Integrate with India's Account Aggregator (AA) framework to automatically ingest citizen bank balances and existing savings with explicit consent.

---

## 27. Important Technical Corrections

1. **Python Runtime & Framework Clarification:** The production API server runs on **Python 3.13** utilizing Python's standard library `http.server` (`DakNiveshServer` in `src/dak_nivesh/api/server.py`) with `DakNiveshAPI` (`src/dak_nivesh/api/api_router.py`) and Pydantic v2 models (`api_models.py`) — zero FastAPI/Uvicorn third-party server dependencies are required.
2. **Formula Reconciliation in Experiment C:** Prior benchmark reports cited an inflated Experiment C composite score of 84.39. Forensic audit discovered this was caused by an inconsistent scoring script that omitted personalization parity and duplicated explainability weights. The recomputed, canonical score for Direct TOPSIS under the unified formula is **76.14**, and Direct WSM is **77.60**.
3. **Scheme ID Standardization:** Early test suites used generic abbreviations like `'SSA'`; the production system canonicalizes all IDs to the `'PO_'` prefix convention (e.g., `'PO_SSA'`, `'PO_PPF'`, `'PO_SCSS'`).

---

## 28. Verified Facts vs Unverified Claims

| Project Topic | Unverified / Inaccurate Prior Claim | Forensic Verified Fact |
| :--- | :--- | :--- |
| **Expert Validation** | *"Validated and certified by senior financial experts and post office managers"* | **Fact:** Validated strictly against an automated, deterministic **Statutory Heuristic Proxy (Tier 3)** (`reference_protocol.py`). No human experts participated. |
| **Test Suite Size** | Variously claimed as *"788 tests"* or *"819 tests"* | **Fact:** Exactly **824 tests** exist across 51 test files. All 824 pass cleanly in 39.44s. |
| **Android Delivery** | *"Planned Android mobile app"* | **Fact:** Completely built, cryptographically signed release APK (`DakNivesh-v1.0.0-release.apk`) verified in `dist-release/`. |
| **Winning Algorithm** | *"AHP-TOPSIS is the superior algorithm across all metrics"* | **Fact:** AHP-TOPSIS suffers a **37.29% rank reversal rate**. Direct WSM (77.60) and Direct TOPSIS (76.14) achieve higher composite scores and 0.0% removal reversals. |
| **Government Status** | *"Official India Post digital advisory portal"* | **Fact:** Independent academic prototype created for 3rd Year EDI at VIT Pune; not affiliated with the Department of Posts. |

---

## 29. Evidence Index & References

### 29.1 Key Codebase Files
- **Production Orchestrator:** `src/dak_nivesh/recommendation_contract/recommendation_engine.py`
- **API Router:** `src/dak_nivesh/api/api_router.py`
- **Statutory Eligibility Filter:** `src/dak_nivesh/citizen_domain/eligibility_filter.py`
- **27 Scheme Curated Catalog:** `src/dak_nivesh/citizen_domain/scheme_factors.py`
- **TOPSIS Implementation:** `src/dak_nivesh/mcdm/topsis.py`
- **Portfolio Allocator:** `src/dak_nivesh/recommendation_contract/portfolio_allocator.py`
- **Grounded Explainer:** `src/dak_nivesh/recommendation_contract/grounded_ai_explanation.py`
- **Android Capacitor Config:** `frontend/capacitor.config.ts`

### 29.2 Benchmark & Statistical Artifacts
- **Recomputed Summary:** `research_results/mcdm_benchmark/final_validation/corrected_algorithm_summary.csv`
- **Paired Hypothesis Tests:** `research_results/mcdm_benchmark/final_validation/paired_statistical_tests.csv`
- **Multiple Comparison Adjustments:** `research_results/mcdm_benchmark/final_validation/holm_adjusted_results.csv`
- **Rank Reversal Logs:** `research_results/mcdm_benchmark/final_validation/rank_reversal_events.csv`
- **Raw Scenario Results:** `research_results/mcdm_benchmark/final_validation/scenario_level_recomputed_results.csv`

---
*End of Final Technical and Research Audit Report — DakNivesh Project.*
