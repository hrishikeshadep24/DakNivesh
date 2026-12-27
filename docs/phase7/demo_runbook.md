# Dak Nivesh — Live Demonstration Runbook & Viva Defense

## 1. Quick Launch Instructions

### Backend API Server
Open a terminal in the project root:
`ash
python scripts/run_api_server.py --host 127.0.0.1 --port 8000
`
- API Health: http://127.0.0.1:8000/api/health
- Scheme Catalog: http://127.0.0.1:8000/api/schemes

### Frontend Web UI
Open a second terminal:
`ash
cd frontend
npm run dev
`
Navigate to: http://localhost:5173

---

## 2. Key Demonstration User Journeys

### Demo 1: The Senior Citizen Pensioner
1. On the web app, click **'Get Recommendation'**.
2. **Profile**: Age = 65, Gender = Male, Resident Indian = Yes.
3. **Goal**: Primary Goal = Regular Periodic Income, Target Horizon = Medium Term, Amount = 15,00,000.
4. **Priorities**: High Returns priority, High Safety priority.
5. **Outcome**:
   - Primary Recommendation: **Senior Citizen Savings Scheme (SCSS)**.
   - Statutory Interest: 8.20% p.a. payable quarterly.
   - Grounded Rationale: Highest government-backed rate for seniors, quarterly payout aligns with pension goals.
   - Subordinate Alternatives: Mahila Samman Savings Certificate (ineligible: male), MIS (secondary).

### Demo 2: The Girl Child Guardian
1. Click **'Get Recommendation'**.
2. **Profile**: Age = 32, Gender = Female, Girl Child Age = 3.
3. **Goal**: Primary Goal = Child Education, Horizon = Long Term, Amount = 1,50,000.
4. **Priorities**: High Tax-Saving, High Return.
5. **Outcome**:
   - Primary Recommendation: **Sukanya Samriddhi Account (SSA)**.
   - Rate: 8.20% p.a. compounded annually, EEE tax status under Section 80C.
   - Lock-in: Until marriage or 21 years of age.

### Demo 3: The Tax-Saving Young Professional
1. **Profile**: Age = 28, Income Tax Payer = Yes.
2. **Goal**: Primary Goal = Tax Deduction under 80C, Amount = 1,50,000.
3. **Outcome**:
   - Primary Recommendation: **Public Provident Fund (PPF)**.
   - Secondary Alternatives: 5-Year National Savings Certificate (NSC).

### Demo 4: Incomplete Profile / Edge Case
1. Clear the age field and attempt to get a recommendation.
2. **Outcome**:
   - Status: NEED_MORE_INFO.
   - The UI requests age information before proceeding, preventing invalid financial advice.

---

## 3. Academic Defense & Viva Q&A Guide

### Q1: Why use MCDM (Multi-Criteria Decision Making) instead of an LLM or ML model?
**Answer**: Postal schemes are statutory financial instruments governed by sovereign Gazette rules. Recommendations require 100% deterministic reproducibility, zero hallucination of interest rates or lock-in rules, and explainable mathematical rankings. MCDM provides strict mathematical ranking while our Policy Engine enforces statutory constraints.

### Q2: Why did you choose BASELINE_WEIGHTED + WEIGHTED_SCORING as the production strategy over AHP or TOPSIS?
**Answer**: Our Phase 3 empirical evaluation across 18 benchmark scenarios showed that while AHP and TOPSIS are effective research configurations, BASELINE_WEIGHTED + WEIGHTED_SCORING exhibited the highest rank stability under criteria weight perturbations, zero rank reversal on candidate exclusion, and straightforward citizen interpretability. AHP and TOPSIS remain available in our research evaluation layer for academic benchmarking.

### Q3: How do you guarantee that internal research metrics (AHP/TOPSIS) do not leak to customers?
**Answer**: We enforce architectural separation. The customer API boundary runs a recursive sanitization filter (_audit_and_sanitize) that halts and logs any response containing forbidden research terms (e.g. TOPSIS, Spearman, closeness_coefficient).

### Q4: How are policy changes (e.g., quarterly interest rate revisions) handled?
**Answer**: Through the TemporalPolicyEngine. Every scheme factor (rate, limit, eligibility) has an effective_from and optional effective_to date with cryptographic source provenance citations. Historical or future scenarios can be evaluated accurately using the s_of_date query parameter.
