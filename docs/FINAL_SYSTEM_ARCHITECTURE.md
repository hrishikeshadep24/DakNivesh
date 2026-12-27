# DAKNIVESH — FINAL SYSTEM ARCHITECTURE SPECIFICATION

**Document Version:** 1.0.0 (Final Deployment Certified)  
**Date:** 2026-11-01  
**Status:** Complete & Fully Validated (788/788 Backend Tests, 21/21 Edge Cases, 0 Frontend Defects)  

---

## 1. Architectural Philosophy & High-Level Design

DakNivesh is an independent, sovereign-grounded, personalized decision-support platform for Indian Postal Savings Schemes. The platform is engineered around absolute statutory fidelity, zero fabricated financial advice, and clean separation between statutory constraints, mathematical suitability, and capital optimization.

```mermaid
flowchart TD
    subgraph Frontend ["React 19 / TypeScript / Vite Client"]
        QW[Questionnaire Wizard]
        ES[Progressive Eligibility View]
        RV[Recommendation & Plan View]
        SC[Scheme Catalog & Modal]
        PV[Policy Gazette View]
    end

    subgraph API ["DakNivesh API Gateway (Python stdlib HTTPServer)"]
        RT[API Router / Dispatcher]
        SEC[Security & Telemetry Audit Barrier]
    end

    subgraph Ingestion ["Ingestion & Knowledge Engine"]
        RAW[Gazette Notifications & Source PDFs]
        PR[Policy Repository]
        TPE[Temporal Policy Engine]
    end

    subgraph DecisionCore ["Deterministic Decision Core"]
        EF[Statutory Eligibility Filter]
        FFG[Financial Feasibility Gate & Headroom Evaluator]
        HF[Hard Horizon Feasibility Rule]
        MCDM[AHP Weights + Direct TOPSIS Engine]
        PAE[Generalized Automatic Portfolio Optimizer]
        FOE[Financial Outcome & Projection Engine]
        GAE[Grounded AI Explanation Layer]
    end

    QW -->|Citizen Inputs| RT
    RT --> SEC
    SEC --> DecisionCore
    RAW --> PR --> TPE
    TPE --> EF & FFG & MCDM & FOE
    EF --> FFG --> HF --> MCDM --> PAE --> FOE --> GAE
    GAE --> SEC --> RV
```

---

## 2. The 27-Scheme Canonical Universe

The platform operates across exactly **27 canonical statutory schemes** enacted by the Government of India. Non-canonical instruments (including legacy `PO_MSSC`, commercial bank deposits, and private mutual funds) are strictly forbidden.

| Category | Count | Canonical Scheme IDs |
|---|:---:|---|
| **POSB Small Savings** | 12 | `PO_SB`, `PO_TD_1YR`, `PO_TD_2YR`, `PO_TD_3YR`, `PO_TD_5YR`, `PO_RD`, `PO_MIS`, `PO_SCSS`, `PO_PPF`, `PO_SSA`, `PO_NSC`, `PO_KVP` |
| **Postal Life Insurance (PLI)** | 6 | `PLI_SURAKSHA`, `PLI_SUVIDHA`, `PLI_SANTOSH`, `PLI_SUMANGAL`, `PLI_YUGAL_SURAKSHA`, `PLI_BAL_JEEVAN_BIMA` |
| **Rural Postal Life Insurance (RPLI)** | 6 | `RPLI_GRAM_SURAKSHA`, `RPLI_GRAM_SUVIDHA`, `RPLI_GRAM_SANTOSH`, `RPLI_GRAM_SUMANGAL`, `RPLI_GRAM_PRIYA`, `RPLI_BAL_JEEVAN_BIMA` |
| **Social Security & Pension** | 3 | `SOC_SEC_APY`, `SOC_SEC_PMJJBY`, `SOC_SEC_PMSBY` |

---

## 3. Core Architectural Invariants

1. **Statutory Eligibility is Distinct from Suitability:**  
   Citizens cannot be recommended a scheme they do not legally qualify for, regardless of preference score.
2. **UNKNOWN Status is Never Treated as INELIGIBLE:**  
   Missing optional data triggers transparent, non-blocking clarifying questions rather than outright disqualification.
3. **Hard Horizon Feasibility:**  
   Schemes whose statutory lock-in exceeds the citizen's mandatory horizon are filtered before portfolio construction.
4. **Authoritative Financial Calculations Only:**  
   Zero client-side synthetic formulas. All yields, maturity values, and periodic incomes originate exclusively from `src/dak_nivesh/financial_engine/`.
5. **Separation of Periodic Income from Maturity Capital:**  
   Periodic payout schemes (MIS, SCSS, TD) treat maturity proceeds strictly as the return of principal; interest cashflows are accounted for separately to prevent double-counting.
6. **No Silent Reinvestment:**  
   Matured scheme proceeds are tracked as liquid cash available without assumed cross-reinvestment.
7. **Strict Capital Conservation:**  
   Allocated capital plus unallocated residual capital equals 100% of the citizen's deployable capital.
8. **Grounded AI Explanations:**  
   AI generates explanations exclusively from computed outputs, with deterministic verification rejecting ungrounded terms or mismatched figures.
9. **Zero Research Telemetry Leakage:**  
   Internal MCDM terms (TOPSIS, AHP, eigenvalues, Spearman rho) are strictly sanitized from customer responses.

---

## 4. Subsystem Components

### A. Citizen Domain (`src/dak_nivesh/citizen_domain/`)
- `CitizenProfile`: Core demographics (age, gender, residency, occupation, retirement status, girl child attributes).
- `CitizenGoal`: Target horizon, primary financial goal, liquidity requirement.
- `CitizenPreferences`: 5 plain-language priorities (`higher_returns`, `safety`, `liquidity`, `tax_benefits`, `regular_income`).
- `CitizenFinancialProfile`: Deployable lump-sum capital, recurring monthly capacity, existing postal holdings.
- `PortfolioRequirements`: Normalized portfolio-level targets derived from preferences and goals.

### B. Ingestion & Temporal Knowledge Engine (`src/dak_nivesh/knowledge/`)
- `PolicyRepository`: Ground-truth registry storing statutory rules, deposit bounds, penalty terms, and gazette citations.
- `TemporalPolicyEngine`: Resolves active interest rates and deposit parameters as of any historical or current `as_of_date`.

### C. Financial Feasibility Engine (`src/dak_nivesh/financial_feasibility/`)
- Evaluates statutory minimum and maximum deposit ceilings.
- Calculates remaining statutory headroom under aggregate ceilings (e.g., SCSS ₹30L, MIS ₹9L individual / ₹15L joint) accounting for existing holdings.

### D. Multi-Criteria Suitability & TOPSIS Engine (`src/dak_nivesh/mcdm/`)
- Direct TOPSIS implementation calculating relative closeness coefficients ($C_i^*$) based on citizen AHP-derived criterion weights across 8 statutory and economic dimensions.

### E. Portfolio Allocation Engine (`src/dak_nivesh/recommendation_contract/portfolio_allocator.py`)
- Evaluates the complete feasible candidate universe without arbitrary top-N truncation.
- Explores singles ($N=1$), pairs ($N=2$), and triples ($N=3$).
- Uses genuine marginal portfolio utility $V(P)$ balancing yield, liquidity buffer, income targets, tax efficiency, and fragmentation penalties.
- Enforces statutory caps, leaving unallocated residual capital as a first-class concept.

### F. Financial Outcome & Projection Engine (`src/dak_nivesh/financial_engine/`)
- Closed-form deterministic calculation across all 27 schemes.
- Generates event-aware chronological lifecycle timelines, milestone valuations at scheme maturities, and separate periodic cashflow accounts.

### G. Grounded AI Explanation Layer (`src/dak_nivesh/recommendation_contract/grounded_ai_explanation.py`)
- Constructs strict computed-metrics context.
- Implements a verification gate rejecting hallucinations.
- Seamlessly falls back to deterministic structured explanations.
