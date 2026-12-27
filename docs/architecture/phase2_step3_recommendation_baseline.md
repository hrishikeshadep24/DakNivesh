# Phase 2 Step 3 Architecture Specification: Recommendation Baseline (Transparent Normalized Weighted Scoring)

## 1. Executive Summary

Phase 2 Step 3 establishes the **Transparent Normalized Weighted Scoring Recommendation Baseline** for Dak Nivesh. Building directly on the frozen Phase 1 Policy Knowledge Base and the Phase 2 Step 1/2 Citizen Domain models, this engine computes deterministic, fully auditable recommendation rankings without black-box machine learning or arbitrary heuristic jumps.

The scoring model is governed by the classic linear multi-attribute formulation:
$$\text{FinalScore}(s) = \sum_{i \in C} w_i \times S_i(s)$$
where:
- $C$ is the active set of decision criteria: $\{\text{RETURN}, \text{LIQUIDITY}, \text{TAX\_BENEFIT}, \text{PAYOUT}, \text{DURATION}, \text{FLEXIBILITY}, \text{SAFETY}, \text{GOAL\_ALIGNMENT}\}$.
- $w_i \in [0.0, 1.0]$ are normalized criteria weights such that $\sum_{i \in C} w_i = 1.0$.
- $S_i(s) \in [0.0, 1.0]$ are normalized criterion performance scores evaluated for scheme $s$.

> [!IMPORTANT]
> **Cardinal Separation Invariant**:
> $$\text{Eligibility} \neq \text{Suitability} \neq \text{Preference}$$
> 1. Schemes that are statutorily `INELIGIBLE` are **strictly excluded** from ranked recommendations, regardless of their score.
> 2. Schemes that are `ELIGIBLE` but `UNSUITABLE` (e.g. strict lock-in when emergency liquidity is required) are **segregated** into `unsuitable_alternatives` with clear warnings and mismatch explanations.
> 3. Only schemes that are **both `ELIGIBLE` and `SUITABLE`** enter `ranked_recommendations`.

---

## 2. Recommendation Pipeline Flow

```mermaid
flowchart TD
    subgraph InputData["Input Data"]
        CP[CitizenProfile]
        CG[CitizenGoal]
        Pref[CitizenPreferences]
        AsOf[Evaluation Date: as_of_date]
    end

    subgraph PolicyKB["Policy Knowledge Base (dak_nivesh_policy_db - FROZEN)"]
        PR[(PolicyRepository)]
        TPE[TemporalPolicyEngine]
        PR --> TPE
    end

    subgraph Step1["Step 1: Hard Statutory Eligibility Filter"]
        EF[EligibilityFilter]
        InputData --> EF
        TPE -->|Active AST Rules| EF
        EF -->|INELIGIBLE| IneligPartition["ineligible_schemes (Excluded from Ranking)"]
        EF -->|UNKNOWN| IndetPartition["indeterminate_schemes (Requires Info)"]
        EF -->|ELIGIBLE| EligiblePool["Eligible Candidate Pool"]
    end

    subgraph Step2["Step 2: Multi-Dimensional Suitability Evaluation"]
        SE[SuitabilityEngine]
        EligiblePool --> SE
        CG --> SE
        Pref --> SE
        SE -->|UNSUITABLE| UnsuitablePartition["unsuitable_alternatives (Flagged with Mismatch Rationale)"]
        SE -->|SUITABLE| SuitablePool["Suitable Candidate Pool"]
    end

    subgraph Step3["Step 3: Weight Normalization & Dynamic Masking"]
        WN[WeightNormalizer]
        Pref --> WN
        CG --> WN
        WN -->|Mask Irrelevant Criteria, Normalize to sum=1.0| ActiveWeights[Normalized Weights w_i]
    end

    subgraph Step4["Step 4: Criteria Evaluators & Static Registry"]
        CE[CriteriaEvaluator]
        SCR[(STATIC_CRITERIA_REGISTRY)]
        TPE -->|Verified Interest Rates & Tenures| CE
        SCR -->|Static Attributes: Tax, Liquidity, Payout, Safety| CE
        CE --> NormalizedScores["Normalized Scores S_i(s) in [0.0, 1.0]"]
    end

    subgraph Step5["Step 5: Weighted Scorer & Partitioning"]
        WS[WeightedScorer]
        SuitablePool --> WS
        UnsuitablePartition --> WS
        ActiveWeights --> WS
        NormalizedScores --> WS
        WS --> RecEngine[RecommendationEngine]
    end

    subgraph ResultContract["RecommendationSessionResult"]
        RecEngine --> DecState{"Decision State Evaluation"}
        DecState -->|Missing Critical Inputs| ASK["ASK State (missing_critical_questions)"]
        DecState -->|No Eligible Schemes| ABSTAIN["ABSTAIN_ESCALATE State"]
        DecState -->|Ranked Schemes Available| RECOMMEND["RECOMMEND State"]
        RECOMMEND --> RankedRecs["ranked_recommendations (Sorted Descending by FinalScore)"]
    end
```

---

## 3. The 8 Evaluation Criteria & Static Analytical Registry

To preserve zero-inference and full provenance, all non-temporal analytical ratings are cataloged in `STATIC_CRITERIA_REGISTRY` with verifiable statutory and design justifications (`source_reference` and `config_version = 1.0`).

### Criteria Definitions & Scoring Logic

1. **`RETURN`** (Temporal Dynamic):
   - Verified interest rate fetched dynamically via `TemporalPolicyEngine.retrieve_verified_parameter(scheme_id, "INTEREST_RATE", as_of_date)`.
   - Normalization: Linear min-max scaling across all canonical schemes for the given date:
     $$S_{\text{RETURN}}(s) = \frac{\text{rate}(s) - \min(\text{rates})}{\max(\text{rates}) - \min(\text{rates})}$$
   - Schemes lacking interest rates (e.g. pure life insurance or pension annuities) receive baseline calibration with verified provenance references.

2. **`LIQUIDITY`** (Static Analytical):
   - High (1.0): Immediate liquidity (e.g. `PO_SB` Savings Bank account).
   - Moderate (0.60–0.70): Partial withdrawal permitted after waiting period or loan against deposit (e.g. `PO_PPF`, `PO_SSA`).
   - Strict (0.20–0.40): Substantial premature closure penalty or lock-in (e.g. `PO_TD_5YR`, `PO_NSC`).
   - Very Locked (0.10): Absolute multi-year lock-in (e.g. `PO_KVP`).

3. **`TAX_BENEFIT`** (Static Statutory):
   - EEE Status (1.0): Exempt at investment (80C), exempt at accrual, exempt at withdrawal (e.g. `PO_PPF`, `PO_SSA`).
   - EET / Section 80C Deduction (0.75): Tax deduction on deposit, interest taxable (e.g. `PO_SCSS`, `PO_TD_5YR`, `PO_NSC`).
   - Tax-Free Income (0.50): Partial tax exemptions (e.g. Section 10(15)(i) for Post Office Savings Bank).
   - Fully Taxable (0.10): No special tax exemptions (e.g. `PO_TD_1YR`, `PO_KVP`).

4. **`PAYOUT`** (Context-Aware Dynamic):
   - If citizen goal specifies `regular_income_desired = True`:
     - Periodic payout schemes (`PO_MIS` monthly, `PO_SCSS` quarterly) receive score $1.0$.
     - Cumulative growth schemes receive score $0.10$.
   - If citizen goal specifies `regular_income_desired = False` (or wealth accumulation):
     - Cumulative compounding schemes receive score $1.0$.
     - Periodic income schemes receive score $0.40$.
   - If unstated: Neutral score $0.50$.

5. **`DURATION`** (Distance-Based):
   - Computes normalized Euclidean proximity between citizen's target horizon ($H$) and scheme standard tenure ($T$):
     $$S_{\text{DURATION}} = \max\left(0.0, 1.0 - \frac{|T - H|}{10.0}\right)$$

6. **`FLEXIBILITY`** (Static Analytical):
   - Evaluates contribution variability (e.g. open flexible recurring deposits vs. rigid single lump-sum certificates).

7. **`SAFETY`** (Sovereign Guarantee):
   - Sovereign Government of India backed schemes score $1.0$ (statutory sovereign guarantee under Government Savings Promotion Act, 1873 / Insurance Act, 1938).
   - Semi-autonomous / regulated schemes score $0.85$–$0.90$.

8. **`GOAL_ALIGNMENT`** (Category-Specific Synergy):
   - Measures direct structural alignment between scheme designated purpose and citizen goal:
     - `CHILD_EDUCATION` / `CHILD_MARRIAGE` $\rightarrow$ `PO_SSA`: $1.0$.
     - `RETIREMENT` / `PENSION` $\rightarrow$ `PO_SCSS`, `PO_PPF`, `PM_APY`: $1.0$.
     - `EMERGENCY_SAVINGS` $\rightarrow$ `PO_SB`: $1.0$.
     - Unrelated schemes score $0.20$–$0.40$.

---

## 4. Weight Normalization & Dynamic Masking

### 4.1 Missing Preference Handling (`UNIFORM_BASELINE_UNSPECIFIED`)
When a citizen provides no preference weights or leaves specific criteria undefined, the system does **not** invent psychological preferences or guess priorities. Instead:
- If all preference weights are `None`, the engine activates `UNIFORM_BASELINE_UNSPECIFIED`.
- Each active criterion receives an identical baseline weight:
  $$w_i = \frac{1}{|C_{\text{active}}|}$$
- If specific preferences are explicitly defined (e.g. `importance_of_returns = 90`, `importance_of_safety = 100`), undefined criteria receive $0.0$ and active weights are normalized to sum to $1.0$:
  $$w_i = \frac{\text{raw\_weight}_i}{\sum_{j \in C_{\text{active}}} \text{raw\_weight}_j}$$

### 4.2 Dynamic Criteria Masking
Certain criteria are conditional on citizen inputs:
- If `regular_income_desired` is `None` in `CitizenGoal`, the `PAYOUT` criterion is dynamically masked ($w_{\text{PAYOUT}} = 0$).
- If `target_horizon_years` is `None`, the `DURATION` criterion is dynamically masked ($w_{\text{DURATION}} = 0$).
- If `primary_goal` is `None`, the `GOAL_ALIGNMENT` criterion is dynamically masked ($w_{\text{GOAL\_ALIGNMENT}} = 0$).

The remaining non-masked criteria are re-normalized so that their sum remains strictly $1.0$.

### 4.3 Zero-Weight Edge Case
If a citizen explicitly sets all weights to zero (e.g. `importance_of_returns = 0`, `importance_of_safety = 0`, etc.):
- `WeightNormalizer.normalize()` raises `ValueError("Sum of explicit weights is zero")`.
- `RecommendationEngine` catches this condition and transitions the session to `DecisionState.ASK`, populating `missing_critical_questions` with:
  > *"All preference weights are set to zero. Please assign relative importance to at least one criterion."*

---

## 5. Result Contract & Partitioning

The output schema is formalized in `RecommendationSessionResult` ([`src/dak_nivesh/recommendation_contract/result_models.py`](../../src/dak_nivesh/recommendation_contract/result_models.py)):

```python
class RecommendationSessionResult(BaseModel):
    session_id: str
    as_of_date: date
    decision_state: DecisionState  # RECOMMEND | ASK | ABSTAIN_ESCALATE
    summary: str
    ranked_recommendations: List[ScoredSchemeRecommendation]
    unsuitable_alternatives: List[ScoredSchemeRecommendation]
    ineligible_schemes: List[SchemeEligibilityResult]
    indeterminate_schemes: List[SchemeEligibilityResult]
    active_weights: Dict[ScoringCriteria, float]
    weight_distribution_mode: str
    missing_critical_questions: List[str]
    decision_trace: List[str]
```

### Partitioning Guarantees
1. **`ranked_recommendations`**:
   - Contains only schemes with `EligibilityStatus.ELIGIBLE` and `SuitabilityStatus.SUITABLE`.
   - Sorted in strict descending order of `final_score`.
   - Detailed breakdown includes `criterion_contributions` ($w_i \times S_i$), `positive_drivers`, and `trade_offs`.
2. **`unsuitable_alternatives`**:
   - Contains schemes with `EligibilityStatus.ELIGIBLE` but `SuitabilityStatus.UNSUITABLE`.
   - Scored with the identical weighting model, but carries explicit `suitability_warnings` and `suitability_mismatches`.
   - **Never** merged into recommendations.
3. **`ineligible_schemes`**:
   - Contains schemes disqualified by statutory rules (e.g. NRI restrictions, age caps, gender requirements).
   - Carries statutory failure reasons and rule codes (e.g. `RULE_SSA_RESIDENT_CITIZEN`).
4. **`indeterminate_schemes`**:
   - Contains schemes where missing demographic attributes prevented conclusive evaluation.

---

## 6. Verification and Regression Test Suite

The implementation is verified by 17 unit and integration tests in [`tests/test_recommendation_baseline.py`](../../tests/test_recommendation_baseline.py), bringing the total repository test count to **112 passing tests**:

- `test_static_criteria_registry_integrity`: Validates registry completeness across all 27 schemes.
- `test_weight_normalizer_explicit_preferences`: Verifies sum-to-1.0 normalization for custom weights.
- `test_weight_normalizer_uniform_baseline_unspecified`: Verifies uniform split when preferences are absent.
- `test_weight_normalizer_all_zero_weights_rejected`: Ensures zero-weight triggers error.
- `test_dynamic_criteria_masking`: Verifies automatic masking of irrelevant criteria.
- `test_criteria_evaluator_return_min_max`: Validates interest rate min-max scaling.
- `test_criteria_evaluator_payout_logic`: Validates regular-income-seeking vs. growth payout scoring.
- `test_ineligible_scheme_never_enters_recommendations`: Confirms NRI cannot receive `PO_SSA` recommendation.
- `test_eligible_but_unsuitable_scheme_separated_into_alternatives`: Confirms lock-in schemes are separated for high-liquidity citizens.
- `test_decision_state_ask_on_zero_weights`: Confirms transition to `ASK` when preferences are all zero.
- `test_decision_state_ask_when_critical_demographics_missing`: Confirms transition to `ASK` when citizen attributes are missing.
- `test_decision_state_abstain_when_all_ineligible`: Confirms transition to `ABSTAIN_ESCALATE` when no eligible scheme exists.
- Realistic Citizen Scenarios 1–4:
  - Scenario 1: Young Adult Saving for Retirement (`PO_PPF`, `PM_APY` top ranked).
  - Scenario 2: Parent Saving for Girl Child Education (`PO_SSA` top ranked with maximum goal synergy).
  - Scenario 3: Senior Citizen Seeking Quarterly Income (`PO_SCSS` top ranked).
  - Scenario 4: Citizen Requiring High Emergency Liquidity (`PO_SB` top ranked, locked-in schemes marked unsuitable).
- `test_policy_repository_immutability_during_recommendations`: Verifies Policy DB hash remains unchanged before and after recommendation pipeline execution.
