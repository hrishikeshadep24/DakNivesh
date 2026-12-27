# Phase 2 Step 2 Architecture Specification: Goal, Suitability & Preference Model

## 1. Executive Summary

Phase 2 Step 2 establishes the foundational domain models for **Citizen Goals**, **Time Horizons**, **Liquidity Requirements**, **Preference Weighting**, and **Multi-Dimensional Scheme Suitability Assessment** in Dak Nivesh.

The architecture strictly maintains the triad separation defined in the Master Blueprint:
1. **Eligibility**: Can the citizen legally open/use the scheme under statutory rules? (`ELIGIBLE`, `INELIGIBLE`, `UNKNOWN`)
2. **Suitability**: Does the scheme's design, tenure, payout, and purpose fit the citizen's objective situation? (`SUITABLE`, `UNSUITABLE`, `UNKNOWN`)
3. **Preference**: What relative importance does the citizen place on various decision criteria? (Bounded weights on scale 0–100)

> [!IMPORTANT]
> **Cardinal Rule**: Preference and suitability must **NEVER** override statutory eligibility. A scheme that is statutorily `INELIGIBLE` cannot be recommended, even if it is 100% aligned with the citizen's goals and preferences.

---

## 2. Architecture & Domain Separation

```mermaid
flowchart TD
    subgraph CitizenInputs["Citizen Profile Domain (dak_nivesh_citizen_db)"]
        CP[Demographics & Attributes]
        CG[CitizenGoal: Goal, Horizon, Liquidity, Amount, Payout]
        Pref[CitizenPreferences: Return, Tax, Safety, Liquidity, etc. 0-100]
    end

    subgraph PolicyKB["Policy Knowledge Base (dak_nivesh_policy_db - FROZEN)"]
        PR[(PolicyRepository)]
        TPE[TemporalPolicyEngine]
        PR --> TPE
    end

    subgraph Layer1["Layer 1: Hard Statutory Eligibility"]
        EF[EligibilityFilter]
        CP --> EF
        TPE -->|Active AST Rules| EF
        EF --> ER[Eligibility Result: ELIGIBLE / INELIGIBLE / UNKNOWN]
    end

    subgraph Layer2["Layer 2: Multi-Dimensional Suitability"]
        SE[SuitabilityEngine]
        SSF[SchemeSuitabilityRegistry]
        TPE -->|Verified Rates, Limits, Tenures| SSF
        SSF --> SE
        CG --> SE
        Pref --> SE
        SE --> SA[Suitability Assessment: SUITABLE / UNSUITABLE / UNKNOWN]
    end

    subgraph Layer3["Future Phase: Decision & MCDM Ranking"]
        Controller["[Future] Decision Controller (RECOMMEND / ASK / ABSTAIN)"]
        MCDM["[Future] MCDM Engine (TOPSIS / AHP)"]
        ER --> Controller
        SA --> Controller
        Pref --> MCDM
    end
```

---

## 3. Why Eligibility and Suitability Are Strictly Separate

In financial decision-support systems, conflating eligibility with suitability produces critical failure modes:
- **Eligible but Unsuitable**: A 25-year-old software engineer is legally eligible to open a Public Provident Fund (`PO_PPF`) account. However, if they need an emergency cash buffer accessible within 6 months, PPF's 15-year statutory lock-in makes it completely **UNSUITABLE**.
- **Suitable but Ineligible**: A 45-year-old investor seeking high quarterly cash flow would find the Senior Citizens' Savings Scheme (`PO_SCSS`) well-suited to their payout preference. However, statutory rules disqualify them by age; they are legally **INELIGIBLE**.
- **Eligible with Unknown Suitability**: A citizen is verified as an eligible Indian resident adult, but has specified no goals, horizon, or liquidity requirements. Recommending a specific locked-in product without goal clarity would be arbitrary and ungrounded.

---

## 4. Core Domain Models

### 4.1 Goal Model (`CitizenGoal`)
Implemented in [`src/dak_nivesh/citizen_domain/goals.py`](../../src/dak_nivesh/citizen_domain/goals.py):
- **Categories** (`GoalCategory`): `RETIREMENT`, `CHILD_EDUCATION`, `CHILD_MARRIAGE`, `REGULAR_INCOME`, `WEALTH_GROWTH`, `TAX_SAVING`, `LIFE_INSURANCE`, `PENSION`, `EMERGENCY_SAVINGS`, `SAFE_CAPITAL_PRESERVATION`, `OTHER`.
- **Fields**:
  - `primary_goal`: `Optional[GoalCategory]`
  - `secondary_goals`: `List[GoalCategory]`
  - `target_horizon`: `Optional[TimeHorizon]`
  - `target_horizon_years`: `Optional[int]` (validated $1 \le \text{years} \le 50$)
  - `approximate_investment_amount`: `Optional[float]` ($\ge 0$)
  - `monthly_investment_inr`: `Optional[float]` ($\ge 0$)
  - `lump_sum_investment_inr`: `Optional[float]` ($\ge 0$)
  - `required_liquidity`: `Optional[LiquidityRequirement]`
  - `preferred_duration_years`: `Optional[float]` ($0.5 \le \text{years} \le 50$)
  - `regular_income_desired`: `Optional[bool]`
- **Zero-Inference Mandate**: All unsupplied fields are strictly `None` (`UNKNOWN`). No arbitrary defaults are injected.

### 4.2 Time Horizon Model (`TimeHorizon`)
- **Qualitative Categories**:
  - `SHORT_TERM`: Typically $\le 3$ years.
  - `MEDIUM_TERM`: Typically 3 to 5 years.
  - `LONG_TERM`: Typically $> 5$ years.
  - `UNKNOWN`: Unspecified.
- **Explicit Conversion**: `horizon_years_to_category(years: int) -> TimeHorizon` provides deterministic mapping from numerical input to qualitative category. Qualitative values are never silently converted into specific numerical years.

### 4.3 Liquidity Requirement Model (`LiquidityRequirement`)
- `HIGH`: Citizen strongly needs access to capital before maturity (unsuitable for locked-in products).
- `MEDIUM`: Moderate access desirable (loans or premature closure after waiting period acceptable).
- `LOW`: Citizen can comfortably tolerate full statutory lock-in.
- `UNKNOWN`: Unspecified.

### 4.4 Citizen Preference Model (`CitizenPreferences`)
Implemented in [`src/dak_nivesh/citizen_domain/preferences.py`](../../src/dak_nivesh/citizen_domain/preferences.py):
- **Criteria**: `RETURN`, `LIQUIDITY`, `TAX_BENEFIT`, `PAYOUT`, `DURATION`, `FLEXIBILITY`, `SAFETY`, `GOAL_ALIGNMENT`.
- **Bounded Scale**: Each weight is strictly validated in $[0.0, 100.0]$. Negative weights, weights $> 100$, NaN, and infinite values are rejected with `ValidationError`.
- **Zero-Inference Weighting**: Missing weights remain `None` (`UNKNOWN`). The system **never** auto-assigns equal weights or default numbers.

---

## 5. Scheme Suitability Factors (`SchemeSuitabilityFactors`)

Implemented in [`src/dak_nivesh/citizen_domain/scheme_factors.py`](../../src/dak_nivesh/citizen_domain/scheme_factors.py):
Static statutory design attributes are married with live verified temporal parameters queried from `TemporalPolicyEngine`:
- `primary_goals`: Statutory target purposes (e.g. `PO_SSA` $\rightarrow$ `CHILD_EDUCATION`, `CHILD_MARRIAGE`, `TAX_SAVING`).
- `lock_in_years`: Mandatory waiting period before any withdrawal is allowed.
- `statutory_tenure_years`: Maturity duration.
- `liquidity_level`: `HIGH` (`PO_SB`), `MEDIUM` (`PO_TD`, `PO_RD`, `PO_MIS`), `LOW` (`PO_PPF`, `PO_SSA`, `PO_NSC`, `PO_SCSS`, `PO_KVP`, PLI/RPLI).
- `payout_nature`: `REGULAR_MONTHLY`, `REGULAR_QUARTERLY`, `LUMP_SUM_MATURITY`, `ON_DEMAND`, `PERIODIC_SURVIVAL`.
- **Dynamic Facts Queried from Policy Knowledge Base**:
  - `interest_rate_nominal`
  - `min_investment_inr`
  - `max_investment_inr`
  - `is_tax_saving_80c`

---

## 6. Multi-Dimensional Suitability Assessment (`SuitabilityEngine`)

Implemented in [`src/dak_nivesh/citizen_domain/suitability.py`](../../src/dak_nivesh/citizen_domain/suitability.py):
Suitability is decomposed into 7 explicit dimensions:
1. **Goal Alignment**: Compares citizen primary and secondary goals against scheme statutory objectives.
2. **Horizon Alignment**: Ensures citizen horizon ($\le 3$y, 3–5y, $> 5$y) is not violated by scheme lock-in.
3. **Liquidity Alignment**: Rejects low-liquidity/long-lockin schemes when `required_liquidity == HIGH`.
4. **Duration Alignment**: Rejects schemes where preferred duration is shorter than mandatory lock-in.
5. **Amount Alignment**: Asserts proposed investment amount is within verified statutory `[min_deposit, max_deposit]`.
6. **Payout Alignment**: Matches demand for periodic income against scheme disbursement nature (rejects lump-sum schemes when regular income is demanded).
7. **Preference Alignment**: Evaluates alignment with high-priority criteria ($\ge 70/100$, e.g., Section 80C tax deduction or safety guarantee).

### Aggregation Logic:
- If **ANY** dimension is `UNSUITABLE` $\rightarrow$ Overall status is `UNSUITABLE`.
- Else if **ANY** critical dimension (`GOAL`, `HORIZON`, `LIQUIDITY`, `AMOUNT`, `PAYOUT`) is `UNKNOWN` $\rightarrow$ Overall status is `UNKNOWN`.
- Else $\rightarrow$ Overall status is `SUITABLE`.

---

## 7. Concrete Realistic Citizen Scenarios

| Scenario | Citizen Profile | Scheme Evaluated | Suitability Assessment | Reasons / Failure Dimensions |
| :--- | :--- | :--- | :--- | :--- |
| **1. Young Adult Saving for Retirement** | Age 28, Long Term, Low Liquidity, 80C Priority 85 | `PO_PPF` | **`SUITABLE`** | Satisfies long-term retirement goal, lock-in acceptable, 80C deduction aligned. |
| **1. Young Adult Saving for Retirement** | Age 28, Long Term, Low Liquidity, 80C Priority 85 | `PO_SB` | **`UNSUITABLE`** | Goal mismatch (SB is for emergency buffer) and no Section 80C tax deduction. |
| **2. Parent Saving for Child Education** | Newborn girl child, Long Term, ₹50k/yr | `PO_SSA` | **`SUITABLE`** | Dedicated child education purpose, 21-yr horizon aligned, 80C deduction aligned. |
| **3. Senior Citizen Seeking Regular Income** | Age 65, ₹15L capital, Quarterly Payout Required | `PO_SCSS` | **`SUITABLE`** | Direct regular income match, quarterly payout disbursement, capital safe. |
| **3. Senior Citizen Seeking Regular Income** | Age 65, ₹15L capital, Quarterly Payout Required | `PO_PPF` | **`UNSUITABLE`** | Payout mismatch: citizen requires regular income, but PPF is strictly cumulative lump-sum. |
| **4. High Liquidity Demand** | Emergency buffer, Short Term, High Liquidity | `PO_SB` | **`SUITABLE`** | On-demand instant liquidity, zero lock-in. |
| **4. High Liquidity Demand** | Emergency buffer, Short Term, High Liquidity | `PO_PPF` | **`UNSUITABLE`** | Lock-in conflict: 15-year statutory lock-in violates high liquidity requirement. |
| **5. Incomplete Citizen Preferences** | Wealth growth goal only; horizon & liquidity missing | `PO_NSC` | **`UNKNOWN`** | Missing critical information: `target_horizon`, `required_liquidity`, `investment_amount`. |

---

## 8. What Is Deliberately NOT Implemented Yet

In strict adherence to Phase 2 Step 2 boundaries:
- **Final Recommendation Ranking**: No scheme is ranked "first", "second", or "best".
- **MCDM Algorithms**: TOPSIS, AHP, VIKOR, and PROMETHEE are not yet implemented.
- **Decision State Controller**: Final `RECOMMEND / ASK / ABSTAIN_ESCALATE` arbitration is left to Step 3.
- **LLM / Gemini Integration**: No generative text, prompt engineering, or dynamic advice generation.
- **User Interface**: No frontend forms or conversational chat components.

---

## 9. Future MCDM Integration Interface

When MCDM ranking is introduced in subsequent steps, the data pipeline will consume:
1. Candidate Set: Schemes where `EligibilityStatus == ELIGIBLE` AND `SuitabilityStatus == SUITABLE`.
2. Decision Matrix: Quantitative metrics (`interest_rate_nominal`, `liquidity_score`, `tax_score`, `safety_score`).
3. Weight Vector: Normalized weights derived from `CitizenPreferences.get_weight(criterion)`.
