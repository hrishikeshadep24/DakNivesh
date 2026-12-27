# DakNivesh — Explainable Decision-Support System for Indian Post Office Savings Schemes

> **Important Statutory & Advisory Disclaimer:** DakNivesh is an independent academic and decision-support software system developed for Engineering Design and Innovation (EDI) research. **It is not an official portal or advisory service of India Post, the Department of Posts, or the Ministry of Finance, Government of India**, and does not constitute licensed investment advice under SEBI (Investment Advisers) Regulations, 2013. All outputs, maturity estimates, and allocations are statutory decision-support projections based on curated rule snapshots. Always verify current interest rates, tax rules, deposit ceilings, KYC requirements, and scheme rules against official Gazette notifications or your nearest Post Office branch before investing.

---

## Table of Contents

1. [Project Introduction](#1-project-introduction)
2. [Problem Statement](#2-problem-statement)
3. [Motivation](#3-motivation)
4. [Project Objectives](#4-project-objectives)
5. [Key Features](#5-key-features)
6. [System Architecture](#6-system-architecture)
7. [User Workflow](#7-user-workflow)
8. [Postal Savings Schemes Supported](#8-postal-savings-schemes-supported)
9. [Eligibility Filtering Methodology](#9-eligibility-filtering-methodology)
10. [TOPSIS Methodology](#10-topsis-methodology)
11. [Criteria and Ranking Explanation](#11-criteria-and-ranking-explanation)
12. [Investment Allocation Methodology](#12-investment-allocation-methodology)
13. [Financial Calculation Methodology](#13-financial-calculation-methodology)
14. [Technology Stack](#14-technology-stack)
15. [Repository Structure](#15-repository-structure)
16. [Backend Installation](#16-backend-installation)
17. [Frontend Installation](#17-frontend-installation)
18. [Environment Configuration](#18-environment-configuration)
19. [Instructions to Run the Application](#19-instructions-to-run-the-application)
20. [API Documentation](#20-api-documentation)
21. [Testing Instructions](#21-testing-instructions)
22. [Screenshots and Application Workflow](#22-screenshots-and-application-workflow)
23. [Limitations and Future Scope](#23-limitations-and-future-scope)

---

## 1. Project Introduction

**DakNivesh** (*डाक निवेश*) is a full-stack, deterministic, explainable Multi-Criteria Decision-Making (MCDM) and financial planning platform built for Indian Post Office small savings, postal life insurance, and sovereign social security schemes.

Rather than relying on ungrounded generative text or subjective goal cards to guess recommendations, DakNivesh evaluates a citizen's demographic eligibility, financial headroom, liquidity requirements, investment horizon, and priority rankings through:

1. **Temporal Gazette-grounded Knowledge Engine** covering **27 canonical Department of Posts / Government of India schemes**.
2. **Non-compensatory Statutory Eligibility & Horizon Filtering** using Kleene three-valued logic (`ELIGIBLE`, `INELIGIBLE`, `UNKNOWN`).
3. **Direct-Weight TOPSIS Multi-Criteria Ranking** across computable preference dimensions.
4. **Constrained Portfolio Optimization & Financial Outcome Projection** computing maturity values, periodic payouts, and statutory ceilings deterministically.
5. **Explainable Recommendation Generation** behind a terminology sanitization and grounding verification barrier.

---

## 2. Problem Statement

Indian Post Offices administer over two dozen sovereign financial instruments spanning demand savings, time/recurring deposits, senior citizen income deposits, girl-child savings, tax-saving certificates, life insurance (PLI/RPLI), and central social security schemes. Citizens frequently face three decision bottlenecks:

- **Statutory Rule Complexity:** Age brackets, occupation requirements (e.g., PLI public-sector/accredited-professional rules), rural residency (RPLI), girl-child age caps (SSA ≤ 10 years), NRI exclusions, and senior/VRS/Defense early-entry rules (SCSS) are scattered across Gazette notifications and circular updates.
- **Compensatory Scoring Failures in Generic Tools:** Applying naive weighted scores across all schemes allows high interest rates to mask statutory disqualification or horizon lock-in mismatches.
- **Single-Scheme & Arbitrary Allocations:** Statutory deposit caps (such as ₹1.5 lakh/year for PPF/SSA, ₹9 lakh single cap for MIS, or ₹30 lakh for SCSS) require constrained multi-scheme capital allocation rather than recommending a single incompatible scheme for larger portfolios.

---

## 3. Motivation

- Commercial robo-advisors concentrate primarily on market-linked mutual funds and equities, offering little to no rule-accurate support for sovereign India Post small savings instruments.
- Citizens planning conservative savings, retirement income, Section 80C tax deductions, or a daughter's education need transparent calculations backed by official Ministry of Finance and Department of Posts provisions.
- Treating eligibility, TOPSIS preference trade-offs, feasibility constraints, and scheme-specific interest compounding as separate auditable layers eliminates fabricated financial numbers and ensures recommendations remain legally faithful and reproducible.

---

## 4. Project Objectives

1. Encode and verify statutory parameters, eligibility rules, tax provisions, and source provenance for all **27 canonical India Post / sovereign schemes** as temporal records.
2. Separate hard non-compensatory statutory eligibility (`EligibilityFilter`) and financial feasibility headroom (`FinancialRecommendationAdapter`) upstream from preference ranking (`TOPSSolver`).
3. Rank eligible, horizon-feasible schemes transparently using **Direct-Weight TOPSIS** with dynamic criteria masking and weight normalization.
4. Derive system-computed multi-scheme capital allocations (`PortfolioAllocator`) without asking users to guess asset splits or subjective goal categories.
5. Compute accurate scheme-specific interest, maturity proceeds, and periodic payouts via dedicated statutory calculators (`CALCULATOR_REGISTRY`).
6. Provide clear, plain-language eligibility justifications, trade-offs, adaptive clarifying questions for missing statutory attributes, and growth visualizations through a responsive React web interface and Android Capacitor wrapper.

---

## 5. Key Features

- **27 Canonical Sovereign Schemes:** 12 National Small Savings / POSB schemes, 6 Postal Life Insurance (PLI) policies, 6 Rural Postal Life Insurance (RPLI) policies, and 3 Central Social Security schemes (`PMJJBY`, `PMSBY`, `APY`), strictly excluding discontinued/expired products such as `PO_MSSC`.
- **Three-Step Citizen Journey Without Subjective Goal Traps:** Captures demographic facts (`About You`), capital and liquidity needs (`Investment Details`), and priority ordering (`Investment Preferences`), letting the recommendation engine select suitable schemes and compute exact rupee allocations automatically.
- **Progressive Clarifying Questions (`NEED_MORE_INFO`):** When a missing attribute could unlock an impactful statutory scheme (e.g., VRS/Superannuation or Defense retirement status for citizens aged 50–59 for `PO_SCSS`, or girl child availability/age for `PO_SSA`), the engine pauses with a targeted single-attribute prompt while preserving existing inputs.
- **Automatic Single, Pair, or Triple Portfolio Allocation:** Evaluates feasible lump-sum combinations exhaustively, enforcing deposit multiples, statutory ceilings, Section 80C deductions, emergency liquidity buffers, and a fragmentation penalty to avoid unnecessary splitting.
- **Scheme-Specific Compounding & Informational Discipline:** Separately handles annual compounding (`PO_SSA`, `PO_PPF`, `PO_NSC`), statutory doubling (`PO_KVP`), quarterly compounded annual payout (`PO_TD_1YR`–`5YR`), monthly-deposit quarterly compounding (`PO_RD`), simple periodic payouts (`PO_MIS`, `PO_SCSS`), savings interest (`PO_SB`), and non-deposit actuarial/indemnity products (`PLI`, `RPLI`, `SOC_SEC_*`) without inventing synthetic deposit returns for insurance plans.
- **Multi-Algorithm MCDM Benchmark Suite:** Includes comparative benchmarks (`src/dak_nivesh/mcdm_benchmark/`) across WSM/SAW, Direct TOPSIS, AHP-TOPSIS, PROMETHEE II, and ELECTRE III over 177 synthetic scenarios across 11 cohorts.

---

## 6. System Architecture

DakNivesh uses a decoupled client-server architecture with deterministic backend decision stages and an API boundary guard that strips internal MCDM jargon (`TOPSIS`, eigenvalues, closeness coefficients, benchmark metrics) from customer-facing JSON responses.

```mermaid
flowchart TD
    subgraph Client ["Client Layer (React 19 + TypeScript + Vite 8 / Capacitor 6 Android)"]
        W1["Screen 1: About You<br/>(Demographics, Employment, Girl Child)"]
        W2["Screen 2: Investment Details<br/>(Amount, Horizon, Liquidity Need)"]
        W3["Screen 3: Investment Preferences<br/>(Ordered Priorities & Financial Needs)"]
        UI["Recommendation Dashboard<br/>(Cards, Allocation Breakdown, Growth Chart, Scheme Explorer)"]
        W1 --> W2 --> W3
    end

    subgraph API ["Python Stdlib HTTP API (DakNiveshServer + DakNiveshAPI)"]
        RT["Route Dispatcher<br/>(/api/health, /api/policy, /api/schemes,<br/>/api/validate-profile, /api/eligibility, /api/recommend)"]
        AUDIT["Pydantic Validation & Telemetry Boundary Audit"]
        RT --> AUDIT
    end

    subgraph Knowledge ["Temporal Policy & Knowledge Layer"]
        RAW["Curated Gazette & Circular Sources<br/>(config/sources_registry.yaml + data/raw_sources/)"]
        REPO["PolicyRepository & TemporalPolicyEngine"]
        RAW --> REPO
    end

    subgraph DecisionCore ["Deterministic Recommendation Core"]
        ELIG["1. Statutory Eligibility Filter (Kleene 3-Valued AST, 27 Schemes)"]
        FIN["2. Financial Feasibility Gate & Suitability / Horizon Constraints"]
        CRIT["3. Criteria Evaluator & Dynamic Weight Normalizer"]
        TOPSIS["4. Direct-Weight TOPSSolver (Euclidean Distance Closeness C_i)"]
        ALLOC["5. PortfolioAllocator (Exhaustive Singles / Pairs / Triples)"]
        CALC["6. FinancialOutcomeEngine (CALCULATOR_REGISTRY)"]
        EXP["7. Deterministic Explanation Generator"]
        ELIG --> FIN --> CRIT --> TOPSIS --> ALLOC --> CALC --> EXP
    end

    W3 -->|POST /api/recommend| RT
    REPO --> ELIG
    REPO --> CALC
    AUDIT --> DecisionCore
    EXP -->|Sanitized JSON| UI
```

---

## 7. User Workflow

The frontend wizard (`frontend/src/components/QuestionnaireWizard.tsx`) implements a focused 3-screen intake flow followed by an explainable recommendation dashboard:

1. **Screen 1 — About You (`Screen1AboutYou.tsx`)**:
   - **Age** (in completed years) and optional **Gender**.
   - **Employment Sector** (`GOVERNMENT`, `DEFENSE`, `PROFESSIONAL`, `PRIVATE`, `BUSINESS`, `FARMER`, `HOMEMAKER`, `STUDENT`, `RETIRED`, `OTHER`) — used strictly for statutory rules (e.g., PLI occupation eligibility and SCSS early-entry retirement checks).
   - **Retirement Qualifying Flags** (when age is 50–59 and retired/employment applies): VRS / Superannuation status (55+) and Defense retirement status (50+).
   - **Investing Focus & Girl Child Details**: Whether a daughter (girl child) is applicable and the girl child's age in completed years (relevant for Sukanya Samriddhi Account `PO_SSA`).

2. **Screen 2 — Investment Details (`Screen2YourInvestment.tsx`)**:
   - **Investment Amount** (in INR, entered directly or via quick-select amounts).
   - **Investment Horizon** (`LESS_THAN_1_YEAR`, `1_TO_3_YEARS`, `3_TO_5_YEARS`, `5_TO_10_YEARS`, `10_PLUS_YEARS`, mapped to statutory horizon bands).
   - **Early Money Need & Liquidity Requirement**: Whether the investor may need funds before maturity and required liquidity tier (`HIGH`, `MEDIUM`, `LOW`).

3. **Screen 3 — Investment Preferences (`Screen3YourPriorities.tsx`)**:
   - **Priority Selection & Drag/Order Ranking**: Users select and order what matters most (`Safety`, `Higher Returns`, `Easy Access / Liquidity`, `Tax Benefits (80C)`, `Regular Income`, `Long-Term Growth`, `Child Future`, `Predictable Returns`).
   - Ordered rank assigns descending baseline priority tiers (`[100, 85, 70, 55, 45, 35, 25, 15]`) which normalize dynamically without exposing raw mathematical weights to the user.

4. **Progressive Screening & Adaptive Follow-Up (`AdaptiveQuestionCard.tsx`)**:
   - If the engine returns `NEED_MORE_INFO` because a single statutory boolean/age (e.g., `has_girl_child`, `girl_child_age_years`, `is_retired_vrs_superannuation_55_plus`, `is_rural_resident`) materially determines access to a high-value scheme, the UI displays that targeted question cleanly and re-evaluates immediately on submission.

5. **Recommendation Output (`RecommendationView.tsx` & `components/plan/`)**:
   - **Primary Recommendation & Alternatives**: Displays recommended scheme details, statutory eligibility confirmation, why each scheme was selected, assumptions, and trade-offs.
   - **System-Computed Allocation Breakdown (`AllocationBreakdown.tsx`)**: Shows how capital is distributed across 1, 2, or 3 schemes (or unallocated/capacity mode if investment is capacity-based), along with each scheme's functional role (`Primary Growth`, `Capital Absorption`, `Liquidity Buffer`, `Regular Income`, `Tax Efficiency`) and capacity factor.
   - **Maturity, Interest & Growth Visualization (`SchemeOutcomeCard.tsx`, `PortfolioGrowthChart.tsx`, `PortfolioTimelineView.tsx`)**: Interactive chart and year-by-year table showing invested principal, cumulative interest, payouts, and maturity value.

---

## 8. Postal Savings Schemes Supported

All **27 canonical schemes** defined in [schemes_master.json](data/seed_placeholders/schemes_master.json) and curated in `src/dak_nivesh/ingestion/curate_ground_truth.py` & `curate_all_27_schemes.py`:

### 8.1 National Small Savings / POSB Schemes (12 Schemes)

> **Effective Date & Rate Source:** Small savings interest rates shown below are curated from **Ministry of Finance (DEA) Office Memorandum `F.No.1/4/2019-NS` dated `08.03.2024`** (effective **`01.01.2024`** for Q1 FY 2024–25; preceded by OM dated `29.12.2023` effective `01.10.2023` / `01.01.2024`) together with the **Government Savings Promotion General Rules / Scheme Rules 2019 (`G.S.R. 914(E)`–`922(E)` effective `12.12.2019`)** and **2023 amendments (`G.S.R. 238(E)` & `G.S.R. 240(E)` effective `01.04.2023`)**. Small savings rates are subject to quarterly Ministry of Finance review.

| Scheme ID | Scheme Name | Nominal Rate | Effective From | Statutory Tenure | Min / Max Deposit (INR) | Tax Treatment | Primary Citation |
| :--- | :--- | :---: | :---: | :--- | :--- | :--- | :--- |
| `PO_SB` | Post Office Savings Account | 4.0% | `2019-12-12` *(confirmed `08.03.2024`)* | Open-ended | ₹500 / No upper limit | Interest exempt up to ₹10,000 u/s 80TTA (₹50,000 u/s 80TTB for seniors) | `G.S.R. 915(E)`, `OM 08.03.2024` |
| `PO_TD_1YR` | National Savings Time Deposit (1 Year) | 6.9% | `2024-01-01` | 1 year | ₹1,000 / No upper limit | Taxable at slab rate | `G.S.R. 917(E)`, `OM 08.03.2024` |
| `PO_TD_2YR` | National Savings Time Deposit (2 Year) | 7.0% | `2024-01-01` | 2 years | ₹1,000 / No upper limit | Taxable at slab rate | `G.S.R. 917(E)`, `OM 08.03.2024` |
| `PO_TD_3YR` | National Savings Time Deposit (3 Year) | 7.1% | `2024-01-01` | 3 years | ₹1,000 / No upper limit | Taxable at slab rate | `G.S.R. 917(E)`, `OM 08.03.2024` |
| `PO_TD_5YR` | National Savings Time Deposit (5 Year) | 7.5% | `2024-01-01` | 5 years | ₹1,000 / No upper limit | Section 80C eligible; annual interest taxable | `G.S.R. 917(E)`, `OM 08.03.2024` |
| `PO_RD` | National Savings Recurring Deposit Account | 6.7% | `2023-10-01` | 5 years (monthly) | ₹100/mo / No upper limit | Taxable at slab rate | `G.S.R. 918(E)`, `OM 08.03.2024` |
| `PO_MIS` | National Savings Monthly Income Scheme | 7.4% | `2023-10-01` | 5 years | ₹1,000 / ₹9,00,000 (single)* | Monthly interest taxable | `G.S.R. 919(E)`, `G.S.R. 238(E)`, `OM 08.03.2024` |
| `PO_SCSS` | Senior Citizens Savings Scheme | 8.2% | `2023-10-01` | 5 years (+3 yr ext.) | ₹1,000 / ₹30,00,000 | Sec 80C principal; Sec 80TTB interest up to ₹50,000 | `G.S.R. 916(E)`, `G.S.R. 240(E)`, `OM 29.12.2023` & `08.03.2024` |
| `PO_PPF` | Public Provident Fund | 7.1% | `2023-10-01` | 15 years | ₹500/yr / ₹1,50,000/yr | EEE (Sec 80C + Sec 10(11)) | `G.S.R. 920(E)`, `OM 08.03.2024` |
| `PO_SSA` | Sukanya Samriddhi Account | 8.2% | `2024-01-01` | 21 years (15 yr dep.) | ₹250/yr / ₹1,50,000/yr | EEE (Sec 80C + Sec 10(11A)) | `G.S.R. 914(E)`, `OM 29.12.2023` & `08.03.2024` |
| `PO_NSC` | National Savings Certificate (VIII Issue) | 7.7% | `2023-10-01` | 5 years | ₹1,000 / No upper limit | Sec 80C on principal & years 1–4 deemed interest | `G.S.R. 921(E)`, `OM 08.03.2024` |
| `PO_KVP` | Kisan Vikas Patra | 7.5% | `2023-10-01` | 115 months (9 yr 7 mo) | ₹1,000 / No upper limit | Taxable on maturity | `G.S.R. 922(E)`, `OM 08.03.2024` |

*\*Note: `PO_MIS` joint accounts permit up to ₹15,00,000; DakNivesh enforces the conservative ₹9,00,000 single-holder ceiling unless joint structure is specified.*

### 8.2 Postal Life Insurance — PLI (6 Schemes)

> **Effective Date & Source:** Governed by **Post Office Life Insurance (POLI) Rules, 2011** (effective `2011-04-01`) with **actuarial bonus declarations effective `2023-04-01`**. Modelled as `INFORMATIONAL` indemnity/insurance plans (no fabricated deposit compounding).

| Scheme ID | Scheme Name | Min / Max Sum Assured (INR) | Declared Annual Bonus (per ₹1,000 SA) | Tax Benefit |
| :--- | :--- | :--- | :---: | :--- |
| `PLI_SURAKSHA` | Whole Life Assurance (Suraksha) | ₹20,000 / ₹50,00,000 | ₹76 | Section 80C eligible |
| `PLI_SUVIDHA` | Convertible Whole Life Assurance (Suvidha) | ₹20,000 / ₹50,00,000 | ₹76 | Section 80C eligible |
| `PLI_SANTOSH` | Endowment Assurance (Santosh) | ₹20,000 / ₹50,00,000 | ₹52 | Section 80C eligible |
| `PLI_SUMANGAL` | Anticipated Endowment Assurance (Sumangal) | ₹20,000 / ₹50,00,000 | ₹48 | Section 80C eligible |
| `PLI_YUGAL_SURAKSHA` | Joint Life Assurance (Yugal Suraksha) | ₹20,000 / ₹50,00,000 | ₹52 | Section 80C eligible |
| `PLI_BAL_JEEVAN_BIMA` | Children Policy (Bal Jeevan Bima) | ₹10,000 / ₹3,00,000 | ₹52 | Section 80C eligible |

### 8.3 Rural Postal Life Insurance — RPLI (6 Schemes)

> **Effective Date & Source:** Governed by **Rural Post Office Life Insurance Rules, 2011** (effective `2011-04-01`) with **bonus declarations effective `2023-04-01`**. Requires rural residence confirmation (`is_rural_resident`).

| Scheme ID | Scheme Name | Min / Max Sum Assured (INR) | Declared Annual Bonus (per ₹1,000 SA) | Tax Benefit |
| :--- | :--- | :--- | :---: | :--- |
| `RPLI_GRAM_SURAKSHA` | Rural Whole Life Assurance (Gram Suraksha) | ₹10,000 / ₹10,00,000 | ₹60 | Section 80C eligible |
| `RPLI_GRAM_SUVIDHA` | Rural Convertible Whole Life Assurance (Gram Suvidha) | ₹10,000 / ₹10,00,000 | ₹60 | Section 80C eligible |
| `RPLI_GRAM_SANTOSH` | Rural Endowment Assurance (Gram Santosh) | ₹10,000 / ₹10,00,000 | ₹48 | Section 80C eligible |
| `RPLI_GRAM_SUMANGAL` | Rural Anticipated Money-Back Assurance (Gram Sumangal) | ₹10,000 / ₹10,00,000 | ₹45 | Section 80C eligible |
| `RPLI_GRAM_PRIYA` | 10-Year RPLI (Gram Priya) | ₹10,000 / ₹10,00,000 | ₹45 | Section 80C eligible |
| `RPLI_BAL_JEEVAN_BIMA` | Children Policy - Rural (Bal Jeevan Bima) | ₹10,000 / ₹1,00,000 | ₹48 | Section 80C eligible |

### 8.4 Social Security & Pension Schemes (3 Schemes)

> **Effective Date & Source:** Governed by **Department of Financial Services (DFS) & PFRDA Guidelines** (`2015-06-01`, premium updates effective `2022-06-01`, APY income-taxpayer exclusion amendment effective `2022-10-01`).

| Scheme ID | Scheme Name | Statutory Rules & Key Terms | Source Effective Date |
| :--- | :--- | :--- | :--- |
| `SOC_SEC_PMJJBY` | Pradhan Mantri Jeevan Jyoti Bima Yojana | ₹2,00,000 life cover; ₹436/year premium; age 18–50 years with savings account | `2015-06-01` (₹436 eff. `2022-06-01`) |
| `SOC_SEC_PMSBY` | Pradhan Mantri Suraksha Bima Yojana | ₹2,00,000 accidental cover; ₹20/year premium; age 18–70 years | `2015-06-01` (₹20 eff. `2022-06-01`) |
| `SOC_SEC_APY` | Atal Pension Yojana | ₹1,000–₹5,000/mo guaranteed pension; age 18–40 years; **non-income-taxpayers only** | `2015-06-01` (taxpayer rule eff. `2022-10-01`) |

---

## 9. Eligibility Filtering Methodology

Before any suitability scoring or TOPSIS ranking executes, `EligibilityFilter` (`src/dak_nivesh/citizen_domain/eligibility_filter.py`) runs a **non-compensatory deterministic pre-filter** against the active `TemporalPolicyEngine` state as of `as_of_date`:

1. **Three-Valued Kleene Logic (`DeterministicRuleEvaluator`)**:
   - Rules are stored as structured AST predicates (`rule_evaluator.py`, without `eval`/`exec`) and resolve strictly into `ELIGIBLE`, `INELIGIBLE`, or `UNKNOWN`.
   - **`UNKNOWN` is never treated as `INELIGIBLE`:** When a deciding boolean/numeric field is missing (e.g., daughter's age `girl_child_age_years` when `has_girl_child=True`, or VRS/Defense flags for retired citizens aged 55–59), the scheme is held in `UNKNOWN` / missing-attribute state so an adaptive clarifying question can resolve it cleanly.
2. **Statutory Disqualification Gates**:
   - **NRI Exclusion:** Explicit `is_resident_indian = False` immediately excludes all 12 National Small Savings schemes and all 12 PLI/RPLI policies (producing `NO_ELIGIBLE_SCHEMES` when social security age/account rules are also unmet, such as age > 70).
   - **PO_SSA (Sukanya Samriddhi Account):** Guardian must be ≥ 18 years; must have an eligible girl child aged ≤ 10 completed years.
   - **PO_SCSS (Senior Citizens Savings Scheme):** Eligible at age ≥ 60, or age ≥ 55 under VRS/Superannuation, or age ≥ 50 for Defense retirement.
   - **PLI Occupation Gate:** Eligible categories include Government, Defense, Accredited Professionals, and notified corporate/scheduled organization roles under POLI Rules 2011; child policy (`PLI_BAL_JEEVAN_BIMA`) requires eligible parent + child age 5–20.
   - **Social Security Age/Tax Boundaries:** Strict inclusive/exclusive gates (`SOC_SEC_APY` 18–40 & non-taxpayer; `SOC_SEC_PMJJBY` 18–50; `SOC_SEC_PMSBY` 18–70).
3. **Downstream Hard Feasibility & Horizon Gates (Prior to TOPSIS Ranking)**:
   - **Financial Feasibility Gate (`FinancialRecommendationAdapter`):** Checks minimum deposit requirements, recurring-contribution vs. lump-sum matching, and insurance `NOT_MODELED` status so infeasible/under-minimum schemes cannot win ranking.
   - **Hard Horizon Feasibility Rule (`is_scheme_horizon_feasible`):** Excludes instruments whose statutory tenure/lock-in violates strict user horizon limits, or enters `ELIGIBLE_WITH_TRADEOFFS` with explicit trade-off explanations when only trade-off candidates remain.

---

## 10. TOPSIS Methodology

DakNivesh ranks eligible, feasible candidate schemes using **Direct-Weight TOPSIS (Technique for Order Preference by Similarity to Ideal Solution)** implemented in `src/dak_nivesh/mcdm/topsis.py` (`TOPSSolver`). When fewer than 2 candidates survive (`m < 2`), the engine triggers a deterministic `WEIGHTED_SCORING` fallback (`m = 1` receives closeness `0.5` / `50.0` in pure TOPSIS matrix form).

Given $m$ eligible schemes and $n$ active criteria with decision matrix $X = (x_{ij})$ ($x_{ij} \ge 0$) and normalized weights $\sum_{j=1}^n w_j = 1$:

1. **Vector Normalization (Euclidean):**

$$r_{ij} = \frac{x_{ij}}{\sqrt{\sum_{k=1}^{m} x_{kj}^2}}$$

*(with zero-denominator protection setting $r_{ij} = 0$ if all column entries are 0).*

2. **Weighted Normalized Decision Matrix:**

$$v_{ij} = w_j \cdot r_{ij}$$

3. **Positive-Ideal ($A^+$) and Negative-Ideal ($A^-$) Solutions:**

- For `BENEFIT` criteria (all 8 evaluated utility criteria default to higher-is-better normalized `[0, 100]` scores):

$$A_j^+ = \max_i v_{ij}, \qquad A_j^- = \min_i v_{ij}$$

- *(Solver also supports `COST` polarity if configured: $A_j^+ = \min_i v_{ij}$, $A_j^- = \max_i v_{ij}$).*

4. **Euclidean Separation Distances:**

$$D_i^+ = \sqrt{\sum_{j=1}^{n} (v_{ij} - A_j^+)^2}, \qquad D_i^- = \sqrt{\sum_{j=1}^{n} (v_{ij} - A_j^-)^2}$$

5. **Relative Closeness Coefficient ($C_i \in [0, 1]$):**

$$C_i = \frac{D_i^-}{D_i^+ + D_i^-}$$

*(if $D_i^+ + D_i^- = 0$, $C_i = 0.5$), scaled to `final_score = round(C_i * 100.0, 4)`, sorted descending with deterministic tie-breaking by `scheme_id`.*

**Why Direct TOPSIS?** Benchmark validation (`docs/research/audit_v2/`, `docs/research/final_validation/`) across 15 pipelines and 177 citizen scenarios demonstrated that Direct-Weight TOPSIS achieves **0.00% alternative-removal rank reversals** and sub-4 ms latency, unlike `AHP-TOPSIS` (37.29% rank reversal rate) or `PROMETHEE II` (9.04%–50.85% reversal rates).

---

## 11. Criteria and Ranking Explanation

`CriteriaEvaluator` (`src/dak_nivesh/scoring/criteria_evaluators.py`) scores every eligible scheme on a deterministic `[0, 100]` scale across **8 `PreferenceCriterion` dimensions**:

| Criterion Key | Frontend Priority Mapping | Meaning & Scoring Basis |
| :--- | :--- | :--- |
| `RETURN` | `Higher Returns` | Effective yield competitiveness across sovereign postal instruments |
| `LIQUIDITY` | `Easy Access / Liquidity` | Lock-in duration, premature withdrawal rules, and on-demand access |
| `TAX_BENEFIT` | `Tax Benefits (80C)` | Section 80C deduction eligibility, EEE tax status, and 80TTA/80TTB exemptions |
| `PAYOUT` | `Regular Income` | Periodic monthly (`PO_MIS`) / quarterly (`PO_SCSS`) / annual (`PO_TD_*`) cash flow alignment |
| `DURATION` | `Long-Term Growth` | Alignment between scheme statutory tenure and user's investment horizon |
| `FLEXIBILITY` | `Predictable Returns` | Withdrawal flexibility, fixed-rate predictability, loan facility, and partial access |
| `GOAL_ALIGNMENT` | `Child Future` / Profile fit | Structural match for specific objectives (e.g., `PO_SSA` for daughter's future, `PO_SCSS` for retirees) |
| `SAFETY` | `Maximum Safety` *(see note)* | Sovereign Union of India guarantee verification |

### Dynamic Weight Normalization & `SAFETY` Exclusion in Direct TOPSIS

- In `RecommendationEngine`, **`PreferenceCriterion.SAFETY` is excluded from Direct TOPSIS weighting** (`direct_topsis_criteria = [c for c in computable_criteria if c != PreferenceCriterion.SAFETY]`) because all 27 postal/central schemes carry uniform sovereign backing (`SAFETY = 100`), which would otherwise dilute the user's discriminating priorities without affecting ranking variance.
- Any missing/uncomputable criterion for a given citizen context is **dynamically masked** by `WeightNormalizer.normalize_weights(...)`, redistributing weight proportionally across active computable criteria so $\sum w_j = 1.0$.
- The API response translates numerical TOPSIS outputs into plain-language `positive_drivers` and `important_trade_offs` without leaking internal TOPSIS formulas, closeness scores, or benchmark metrics.

---

## 12. Investment Allocation Methodology

Investment allocations are **computed automatically by `PortfolioAllocator`** (`src/dak_nivesh/recommendation_contract/portfolio_allocator.py`) after TOPSIS ranking and candidate selection — users never specify arbitrary percentage splits:

1. **Candidate Universe & Pre-Filtering:**
   - Only schemes in the eligible, horizon-feasible lump-sum candidate set enter capital allocation (`CandidateSelector`).
   - Recurring-contribution schemes (`PO_RD`, `SOC_SEC_APY`) and unmodeled indemnity insurance (`PLI`, `RPLI`, `SOC_SEC_PMJJBY`, `SOC_SEC_PMSBY`) are separated from lump-sum allocation so fixed-horizon capital is never distorted by monthly-installment or insurance schedules (`is_capacity_mode` handles monthly capacity budgets separately).
2. **Liquidity Reserve Policy (`DakNiveshLiquidityPolicy`):**
   - `LOW` liquidity requirement: **0% reserve** (100% allocated to long-term compounding/income schemes).
   - `MEDIUM` liquidity requirement: **5%–25%** targeted liquidity reserve, scaled by `Easy Access` priority rank (`[0.80, 0.60, 0.425, 0.25, 0.15]`).
   - `HIGH` liquidity requirement: **20%–50%** targeted liquidity reserve.
   - `UNSPECIFIED`: **5%–20%** neutral range (10% default).
3. **Exhaustive Singles ($N=1$), Pairs ($N=2$), and Triples ($N=3$) Search:**
   - Evaluates feasible 1-, 2-, and 3-scheme portfolios across the full candidate pool while enforcing **minimum deposits**, **deposit multiples**, **statutory annual/account ceilings** (`PO_SSA` ₹1.5L, `PO_PPF` ₹1.5L, `PO_MIS` ₹9L, `PO_SCSS` ₹30L), and Section 80C tax headroom.
   - Multi-objective portfolio utility $V(P)$ balances effective yield, liquidity coverage, income satisfaction, and tax efficiency against an administrative complexity penalty (`FRAGMENTATION_PENALTY_RATE = 0.005` per extra scheme).
   - **Marginal Value Gate:** Pairs ($N=2$) and triples ($N=3$) are selected only when $\Delta V_2 > 0$ or $\Delta V_3 > 0$, preserving a clean single-scheme allocation when one scheme absorbs total capital without hitting ceilings or liquidity gaps.

---

## 13. Financial Calculation Methodology

`FinancialOutcomeEngine` (`src/dak_nivesh/financial_engine/engine.py`) dispatches each allocated scheme to its dedicated calculator in `CALCULATOR_REGISTRY`:

| Scheme / Family | Rate Type | Compounding / Payout Rule | Formula Basis & Verification |
| :--- | :--- | :--- | :--- |
| `PO_SSA` | Quarterly floating (8.2%) | Annual compounding over 21-year statutory maturity (15 yr deposit phase) | `Annual compounding over 21-year statutory account maturity`; EEE exempt |
| `PO_PPF` | Quarterly floating (7.1%) | Annual compounding over 15-year tenure | `Annual compounding over 15-year statutory tenure`; ₹1,00,000 lump sum grows to ₹2,79,796.33 |
| `PO_NSC` | Fixed at issue (7.7%) | Annual compounding, deemed reinvested for 5 years | $A = P(1 + r)^5$; ₹1,00,000 → ₹1,44,903.37 (`₹44,903.37` interest) |
| `PO_KVP` | Fixed at issue (7.5%) | Statutory doubling maturity at **115 months** | $A = 2P$ at 115 months (`₹1,00,000` → `₹2,00,000`) |
| `PO_TD_1YR` / `2YR` / `3YR` / `5YR` | Fixed at issue (6.9% / 7.0% / 7.1% / 7.5%) | Quarterly compounding with **annual simple payout** to savings account | Annual payout = $P((1 + r/4)^4 - 1)$; e.g. ₹1,00,000 in 1Y TD @ 6.9% → ₹7,185.90/yr, and in 5Y TD @ 7.5% → ₹7,713.59/yr (`₹38,567.95` 5-yr payouts + ₹1,00,000 principal) |
| `PO_RD` | Fixed at issue (6.7%) | Monthly installment with quarterly compounding over 60 months | `RECURRING_MONTHLY_DEPOSIT_QUARTERLY_COMPOUNDING`; ₹5,000/mo (₹3,00,000 principal) → ₹3,56,829.14 |
| `PO_MIS` | Fixed at issue (7.4%) | Simple monthly interest payout over 5 years, principal returned at maturity | Monthly payout $= P \cdot r / 12$; ₹1,00,000 → ₹616.67/mo (`₹37,000.20` total payouts + ₹1,00,000 principal) |
| `PO_SCSS` | Fixed at issue (8.2%) | Simple quarterly interest payout over 5 years, principal returned at maturity | Quarterly payout $= P \cdot r / 4$; ₹1,00,000 → ₹2,050/qtr (`₹41,000` total payouts + ₹1,00,000 principal) |
| `PO_SB` | Floating (4.0%) | Simple annual interest on minimum balance between 10th and month-end | Flexible on-demand reserve; ₹1,00,000 → ₹4,000/yr interest |
| `PLI_*`, `RPLI_*`, `SOC_SEC_*` | Informational | `FinancialCalculationStatus.INFORMATIONAL` (`INSURANCE_INDEMNITY` / `SOCIAL_SECURITY`) | Returns declared bonus rates, sum assured bounds, or annual premiums with **zero synthetic deposit compounding** |

*(All values verified directly against `CALCULATOR_REGISTRY` outputs in `src/dak_nivesh/financial_engine/`.)*

---

## 14. Technology Stack

| Layer | Technologies & Libraries | Notes |
| :--- | :--- | :--- |
| **Backend Runtime** | Python 3.13+, Standard Library `http.server` (`DakNiveshServer`), Pydantic v2 (`>=2.0`), PyYAML (`>=6.0`) | Zero external web framework required for API hosting; strictly typed schema validation |
| **MCDM & Analytics** | `numpy`, `scipy`, Custom TOPSIS / WSM / AHP / PROMETHEE II / ELECTRE III solvers | Vector normalization, sensitivity testing, Holm-Bonferroni research benchmarks |
| **Frontend Web App** | React 19 (`^19.2.8`), TypeScript (`~6.0.2`), Vite 8 (`^8.2.2`), `lucide-react`, Custom Responsive CSS (`App.css`) | Accessible Indian Postal visual theme, inline SVG growth charts, runtime API endpoint config modal |
| **Mobile Wrapper** | Capacitor 6 (`@capacitor/core`, `@capacitor/android`, `@capacitor/cli` `^6.2.3`) | Hybrid Android packaging in `frontend/android/` (Gradle / keystore gitignored) |
| **Testing & Linting** | `pytest` (`pytest.ini`), standalone `tests/edge_case_runner.py`, `oxlint`, `tsc -b` | 824 unit/integration tests + 21 boundary edge cases + strict TS/oxlint frontend checks |

---

## 15. Repository Structure

```text
DakNivesh/
├── config/
│   └── sources_registry.yaml           # 5-tier authoritative source hierarchy & trust policy
├── data/
│   ├── raw_sources/                    # Gazette notifications, DoP tax compendiums, MinFin OMs, POLI/RPLI text
│   └── seed_placeholders/              # Canonical 27-scheme master catalog & 7 scheme categories JSON
├── docs/
│   ├── api/                            # Customer API specification
│   ├── architecture/                   # Phase-wise eligibility, suitability, AHP, TOPSIS & ingestion specs
│   ├── archive/                        # Earlier blueprint & literature review artifacts
│   ├── final_report/                   # Complete project report DOCX/PDF & architecture figures
│   ├── frontend/                       # Web frontend documentation
│   ├── images/                         # Verified UI & mobile screenshots
│   ├── paper/                          # IEEE conference paper LaTeX source, bibliography & figures
│   ├── phase7/ .. phase10/             # Hardening, acceptance, UI redesign, and audit docs
│   └── research/                       # Empirical MCDM benchmark & forensic validation reports
├── frontend/
│   ├── android/                        # Capacitor Android project (local builds & keystores gitignored)
│   ├── public/ & index.html
│   ├── src/
│   │   ├── components/
│   │   │   ├── questionnaire/          # Screen 1 (About You), Screen 2 (Investment), Screen 3 (Priorities)
│   │   │   ├── plan/                   # AllocationBreakdown, PortfolioGrowthChart, SchemeOutcomeCard, Timeline
│   │   │   ├── AdaptiveQuestionCard.tsx
│   │   │   ├── EndpointSettingsModal.tsx
│   │   │   ├── LandingPage.tsx
│   │   │   ├── RecommendationView.tsx
│   │   │   ├── SchemeCatalog.tsx & SchemeModal.tsx
│   │   │   └── PolicyView.tsx
│   │   ├── services/api.ts             # Typed HTTP client with 4-tier endpoint resolution
│   │   ├── types/                      # citizen.ts & questionnaire.ts
│   │   └── utils/                      # questionnaireMapper.ts, indianCurrency.ts, schemeDisplayNames.ts
│   ├── capacitor.config.ts
│   ├── package.json
│   └── vite.config.ts
├── research_results/                   # Reproducible MCDM benchmark CSV/JSON & AUDIT_MANIFEST.json
├── schemas/
│   ├── pydantic/                       # Common, citizen, scheme, rule, source, staging, temporal schemas
│   └── sql/                            # Reference relational DDL (schema design)
├── scripts/
│   ├── run_api_server.py               # Live Python HTTP API server entrypoint (default 127.0.0.1:8000)
│   ├── run_customer_recommendation.py  # CLI recommendation runner
│   ├── run_final_mcdm_validation.py    # Benchmark validation script
│   ├── run_mcdm_comparison.py          # Multi-algorithm comparison runner
│   ├── run_mcdm_forensic_audit.py      # Rank-reversal & forensic audit generator
│   ├── run_research_evaluation.py      # Scenario evaluation exporter
│   └── build_complete_report.py        # Word report generator (with report_data.py)
├── src/dak_nivesh/
│   ├── adaptive_engine/                # Minimal clarifying-question selection engine
│   ├── api/                            # HTTPServer, DakNiveshAPI router, Pydantic request/response models
│   ├── citizen_domain/                 # CitizenProfile, eligibility_filter, suitability, scheme_factors
│   ├── financial_engine/               # FinancialOutcomeEngine & calculators/ for all schemes
│   ├── financial_feasibility/          # Product-type deposit/headroom feasibility evaluators
│   ├── ingestion/                      # SHA-256 DocumentManager, StagingManager, 27-scheme curators
│   ├── knowledge/                      # PolicyRepository, TemporalPolicyEngine, Kleene rule_evaluator
│   ├── mcdm/                           # TOPSSolver & AHP modules
│   ├── mcdm_benchmark/                 # WSM, TOPSIS, PROMETHEE II, ELECTRE III research benchmark suite
│   ├── multi_scheme_allocation/        # Auxiliary multi-scheme allocation utilities
│   ├── recommendation_contract/        # RecommendationEngine, CandidateSelector, PortfolioAllocator, Explainers
│   ├── research/                       # Evaluation, scenario catalog & sensitivity analysis
│   ├── scoring/                        # 8-criteria scoring, WeightNormalizer, weighted scorer
│   └── service/                        # CustomerRecommendationService facade
├── tests/                              # 824 automated pytest cases + edge_case_runner.py + run_22_scenarios.py
├── pytest.ini
├── requirements.txt
└── README.md
```

---

## 16. Backend Installation

**Prerequisites:** Python **3.10+** (verified on Python **3.13**) and `pip`.

```bash
# Clone the repository (or navigate to your local clone)
git clone https://github.com/hrishikeshadep24/DakNivesh.git
cd DakNivesh

# Create and activate a virtual environment
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

# Install backend & test dependencies
pip install -r requirements.txt
```

Core dependencies in [requirements.txt](requirements.txt): `pydantic>=2.0.0`, `PyYAML>=6.0`, `numpy>=1.26.0`, `scipy>=1.11.0`, and `pytest>=8.0.0`.

---

## 17. Frontend Installation

**Prerequisites:** Node.js **18+** and `npm`.

```bash
cd frontend
npm install
```

---

## 18. Environment Configuration

No external API keys, LLM tokens, or database credentials are required to run DakNivesh locally.

| Variable | Side | Default / Usage |
| :--- | :--- | :--- |
| `PYTHONPATH` | Backend | Set to `".;./src"` (PowerShell: `"$PWD;$PWD\src"`) when invoking scripts directly from the repo root. *(Pytest picks this up automatically via `pytest.ini`.)* |
| `VITE_API_BASE_URL` | Frontend | Optional build-time override for backend API origin. When unset, `frontend/src/services/api.ts` defaults to `http://127.0.0.1:8000` (or allows runtime configuration via the **Settings ⚙️** modal stored in `localStorage` under `dak_nivesh_api_base_url`). |

---

## 19. Instructions to Run the Application

### Step 1: Start the Backend API Server

**Windows (PowerShell) from repo root:**

```powershell
$env:PYTHONPATH="$PWD;$PWD\src"
python scripts/run_api_server.py --port 8000
```

**Linux / macOS (Bash) from repo root:**

```bash
PYTHONPATH=".:./src" python scripts/run_api_server.py --port 8000
```

The server binds `http://127.0.0.1:8000` by default (pass `--host 0.0.0.0` only if needed on a trusted LAN / Android emulator tunnel).

### Step 2: Start the Frontend Development Server

In a second terminal:

```bash
cd frontend
npm run dev
```

Open **`http://localhost:5173`** in your browser. Ensure the backend is running at `http://127.0.0.1:8000` (you can test connectivity anytime via the top-right **Settings ⚙️** icon).

### Optional Production Web Build & Preview

```bash
cd frontend
npm run build
npm run preview
```

---

## 20. API Documentation

Base URL: `http://127.0.0.1:8000` (`Content-Type: application/json`, UTF-8, CORS enabled). Full endpoint payloads are also documented in [docs/api/customer_api.md](docs/api/customer_api.md).

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service readiness, API version (`1.0.0`), and catalog status (`ONLINE_VERIFIED`) |
| `GET` | `/api/policy?as_of_date=YYYY-MM-DD` | Active policy date, canonical scheme count (`27`), verified temporal parameters & rules counts, active ranking strategy (`DIRECT_TOPSIS`) |
| `GET` | `/api/schemes?as_of_date=YYYY-MM-DD` | Metadata summary for all 27 canonical schemes (`scheme_id`, goals, nominal rates, tenure, lock-in, tax & payout flags) |
| `GET` | `/api/schemes/{scheme_id}?as_of_date=YYYY-MM-DD` | Detailed scheme record (`404 UNKNOWN_SCHEME` if unknown) |
| `POST` | `/api/validate-profile` | Validates citizen demographic and statutory fields (`profile` or `userProfile`) |
| `POST` | `/api/eligibility` | Evaluates statutory eligibility pool across all 27 canonical schemes |
| `POST` | `/api/recommend` | Runs the complete pipeline (eligibility → feasibility → suitability → TOPSIS → portfolio allocation → financial outcomes → sanitized explanation) |

### Example `POST /api/recommend` Request (Modern 3-Screen Contract)

```json
{
  "userProfile": {
    "age": 38,
    "employmentSector": "PRIVATE",
    "hasGirlChild": true,
    "girlChildAge": 6
  },
  "investmentProfile": {
    "totalAmount": 1000000,
    "horizonBand": "TEN_PLUS_YEARS",
    "needBeforeMaturity": false,
    "liquidityImportance": "LOW",
    "wantsRegularIncome": false
  },
  "preferences": {
    "priority_order": ["child_future", "higher_returns", "safety", "tax_benefits"],
    "selected_needs": ["child_future", "higher_returns", "safety", "tax_benefits"]
  }
}
```

Legacy `{ "profile", "goal", "preferences", "financial_profile" }` payloads from the wizard mapper are equally supported by `RecommendationRequest` (`src/dak_nivesh/api/api_models.py`). All responses pass through `DakNiveshAPI._audit_and_sanitize` to ensure zero internal research terms leak to citizen views.

---

## 21. Testing Instructions

### 1. Run Full Backend Pytest Suite (824 Tests)

From the repository root (configured automatically via [pytest.ini](pytest.ini)):

```bash
python -m pytest -q
```

### 2. Run 21-Case Boundary & Integration Runner

```powershell
$env:PYTHONPATH="$PWD;$PWD\src"
python tests/edge_case_runner.py
```

### 3. Run Frontend Linter & Production Type-Check Build

```bash
cd frontend
npm run lint
npm run build
```

---

## 22. Screenshots and Application Workflow

Verified mobile and web UI captures stored under [docs/images/](docs/images/) and [docs/paper/](docs/paper/):

| Screen / View | Preview | Description |
| :--- | :---: | :--- |
| **Landing & Guided Flow** | ![Landing Screen](docs/images/screen_landing_closed.png) | Citizen-friendly entry explaining the 4-stage flow: Profile → Statutory Eligibility → Priority Ranking → Explainable Match. |
| **Multi-Scheme Portfolio View** | ![Multi-Scheme Allocation](docs/paper/fig2_composite_interface.jpeg) | System-computed 3-scheme allocation (e.g., `PO_MIS` ₹9,00,000 + `PO_PPF` ₹1,50,000 + `PO_NSC` ₹19,50,000) showing statutory cap enforcement. |
| **Allocation Breakdown Card** | ![Allocation Breakdown](docs/images/ui_recommendation_results.png) | Explains why single- or multi-scheme allocations fit within statutory limits without fragmentation. |
| **Scheme Outcomes & Growth** | ![Recommendation Details](docs/images/ui_recommendation_details.png) | Shows recommended investment, applicable rate, tenure/maturity year, scheme-defined classification, and interest breakdown. |
| **27-Scheme Explorer Modal** | ![Scheme Details Modal](docs/images/ui_scheme_modal.png) | Displays scheme category, statutory authority, target suitability, and payout/bonus rules for all 27 schemes. |

---

## 23. Limitations and Future Scope

### Current Known Limitations (see [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md))

1. **No Actuarial Premium Quote Tables for PLI / RPLI:** Entry ages, sum assured bounds, and declared annual bonus rates (effective `2023-04-01`) are verified, but individualized premium quotes require medical underwriting and Department of Posts age/term tariff schedules (`INFORMATIONAL` status).
2. **Quarterly Ministry of Finance Rate Revisions:** Long-term projections for floating-rate schemes (`PO_PPF` 7.1%, `PO_SSA` 8.2%, `PO_SB` 4.0%) assume current gazetted rates (`OM 08.03.2024`, effective `01.01.2024`) persist over the investment horizon.
3. **Section 80C & Tax Summary Only (Not Full ITR Computation):** Models scheme-level 80C / 80TTA / 80TTB / EEE rules without computing aggregate individual Old vs. New Tax Regime liabilities or non-postal deductions.
4. **Conservative Single-Holder Deposit Ceilings:** Defaults `PO_MIS` to the single-account statutory cap (₹9,00,000) unless joint ownership (up to ₹15,00,000) is explicitly specified.
5. **Algorithmic Proxy Benchmark Scope:** Comparative MCDM evaluations in `docs/research/` use a deterministic Statutory Heuristic Proxy (`reference_protocol.py`); no human expert panel study or live Finacle/post-office core banking KYC integration is currently active.

### Future Scope

- Scheduled / automated Gazette bulletin ingestion pipeline for quarterly Ministry of Finance interest-rate updates.
- Offline SQLite policy synchronization inside the Capacitor Android app for low-connectivity rural branch usage.
- Multi-goal cash-flow laddering combining lump-sum + monthly recurring surplus (`PO_RD` / `SOC_SEC_APY`) with joint-account limit toggles.
- Empirical human usability and financial planner concordance validation study.
