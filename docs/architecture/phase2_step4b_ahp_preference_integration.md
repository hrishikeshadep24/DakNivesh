# Phase 2 Step 4B Architecture Specification: AHP Preference Weight Integration

## 1. Executive Summary & Objective

Phase 2 Step 4B integrates the **Analytic Hierarchy Process (AHP)** preference weight derivation engine directly into the **Dak Nivesh Recommendation Pipeline** ([`RecommendationEngine`](../../src/dak_nivesh/recommendation_contract/recommendation_engine.py)).

While Phase 2 Step 4A established the raw mathematical calculations (Row Geometric Mean, principal eigenvalue $\lambda_{\max}$, Consistency Index $CI$, and Consistency Ratio $CR$), Step 4B connects this mathematical foundation to the citizen decision journey. The citizen can express pairwise trade-offs across financial criteria using Saaty's 1–9 fundamental scale. The system evaluates whether the judgments form a mathematically consistent matrix ($CR \le 0.10$), applies dynamic criteria masking for uncomputable parameters, feeds the derived priority vector into the weighted scoring engine, and produces fully explainable recommendations.

> [!IMPORTANT]
> **Cardinal Separation Invariant**:
> $$\text{Eligibility} \neq \text{Suitability} \neq \text{Preference}$$
> 1. **AHP determines ONLY preference weights ($w_i$)**. It **never** determines or overrides statutory eligibility, scheme suitability, or scheme performance scores ($S_i$).
> 2. **Hard Statutory Gate**: A scheme that is `INELIGIBLE` under statutory rules (e.g. `PO_SSA` for an NRI) will **never** enter `ranked_recommendations`, regardless of how heavily the citizen weights Return or Safety.
> 3. **Suitability Segregation**: An `ELIGIBLE` but `UNSUITABLE` scheme (e.g. `PO_PPF` with a 15-year lock-in for an emergency-cash seeker) remains strictly segregated into `unsuitable_alternatives` with trade-off explanations.
> 4. **Zero LLM Numerical Decisions**: All matrix constructions, validations, priority vectors, consistency indices, and rankings are calculated using deterministic Python algorithms. No LLM or generative model generates or adjusts numerical weights.

---

## 2. Recommendation Pipeline & End-to-End Data Flow

```mermaid
flowchart TD
    subgraph CitizenInputs["Citizen Domain Inputs"]
        CP[CitizenProfile]
        CG[CitizenGoal]
        Judgments["CitizenAHPJudgments: Pairwise Comparisons on Saaty 1-9 Scale"]
        Prefs["[Optional] CitizenPreferences (for Baseline Mode)"]
    end

    subgraph PolicyKB["Policy Knowledge Base (FROZEN)"]
        PR[(PolicyRepository)]
        TPE[TemporalPolicyEngine]
        PR --> TPE
    end

    subgraph Stage1["Stage 1: Hard Statutory Eligibility Gate"]
        EF[EligibilityFilter]
        CP --> EF
        TPE -->|Active AST Rules| EF
        EF -->|INELIGIBLE| IneligiblePool["ineligible_schemes (Excluded from Recommendations)"]
        EF -->|UNKNOWN| IndeterminatePool["indeterminate_schemes (Clarification Required)"]
        EF -->|ELIGIBLE| EligiblePool["Eligible Candidate Pool"]
    end

    subgraph Stage2["Stage 2: Multi-Dimensional Suitability"]
        SE[SuitabilityEngine]
        EligiblePool --> SE
        CG --> SE
        SE -->|UNSUITABLE| UnsuitableAlts["unsuitable_alternatives (Flagged with Mismatch Rationale)"]
        SE -->|SUITABLE| SuitablePool["Suitable Candidate Pool"]
    end

    subgraph Stage3["Stage 3: AHP Preference Elicitation Layer"]
        APE[AHPPreferenceEngine]
        Judgments --> APE
        APE --> CheckMissing{"All n(n-1)/2 Pairs Supplied?"}
        CheckMissing -->|No| NeedsInput["Status: AHP_NEEDS_INPUT -> DecisionState.ASK (Clarification Questions)"]
        CheckMissing -->|Yes| CheckConsistency{"Compute CR: CR <= 0.10?"}
        CheckConsistency -->|No| Inconsistent["Status: AHP_INCONSISTENT -> DecisionState.ASK (Contradiction Diagnostic)"]
        CheckConsistency -->|Yes| PriorityVector["Status: AHP_CONSISTENT -> Raw AHP Priority Vector w_i"]
    end

    subgraph Stage4["Stage 4: Dynamic Masking & Normalization"]
        DCM[Dynamic Criteria Masking]
        PriorityVector --> DCM
        DCM -->|Mask Uncomputable Criteria, Re-normalize to sum=1.0| ActiveWeights["Active Normalized AHP Weights"]
    end

    subgraph Stage5["Stage 5: Weighted Scoring & Ranking"]
        CE[CriteriaEvaluator]
        WS[WeightedScorer]
        SuitablePool --> CE
        UnsuitableAlts --> CE
        TPE -->|Verified Rates| CE
        CE --> Scores["Normalized Scheme Scores S_i(s) in [0.0, 100.0]"]
        ActiveWeights --> WS
        Scores --> WS
        WS --> RecSessionResult["RecommendationSessionResult"]
    end
```

---

## 3. Core Domain Models & API Contracts

The MCDM preference layer resides in [`src/dak_nivesh/mcdm/ahp_preference_engine.py`](../../src/dak_nivesh/mcdm/ahp_preference_engine.py):

### 3.1 Pairwise Comparison Representation
```python
class CitizenPairwiseComparison(BaseModel):
    criterion_a: PreferenceCriterion
    criterion_b: PreferenceCriterion
    intensity: float  # Saaty 1-9 scale or reciprocals 1/2 to 1/9
    explanation: Optional[str] = None
```

### 3.2 Collection of Citizen Judgments
```python
class CitizenAHPJudgments(BaseModel):
    criteria: List[PreferenceCriterion]
    comparisons: List[CitizenPairwiseComparison]
```

### 3.3 Assessment Result
```python
class AHPPreferenceElicitationStatus(str, Enum):
    AHP_CONSISTENT = "AHP_CONSISTENT"
    AHP_INCONSISTENT = "AHP_INCONSISTENT"
    AHP_NEEDS_INPUT = "AHP_NEEDS_INPUT"

class AHPPreferenceAssessment(BaseModel):
    status: AHPPreferenceElicitationStatus
    weight_result: Optional[AHPWeightResult] = None
    missing_comparisons: List[Tuple[PreferenceCriterion, PreferenceCriterion]]
    clarification_questions: List[str]
    diagnostic_explanation: str
```

---

## 4. Key Architectural Mechanisms

### 4.1 Strict Saaty Scale Validation
The engine enforces standard Saaty scale values:
$$\text{Allowed Intensities} \in \left\{ 1, 2, 3, 4, 5, 6, 7, 8, 9, \frac{1}{2}, \frac{1}{3}, \frac{1}{4}, \frac{1}{5}, \frac{1}{6}, \frac{1}{7}, \frac{1}{8}, \frac{1}{9} \right\}$$
- Zero, negative numbers, NaN, $\infty$, and arbitrary unanchored floats (e.g. $2.7$) are rejected with descriptive `ValueError` diagnostics.
- Self-comparisons ($C_i$ vs $C_i$) are rejected as redundant since the matrix diagonal is identically $1.0$.

### 4.2 Missing Pair Detection & Zero-Inference
For a chosen set of $n$ criteria, the engine strictly requires all $\frac{n(n-1)}{2}$ unique pairwise comparisons.
- The system **never** interpolates, guesses, or defaults missing comparisons.
- If any pair $(C_i, C_j)$ is unsupplied, the engine returns `AHP_NEEDS_INPUT` and synthesizes targeted clarification questions:
  > *"How important is Return compared with Liquidity? Please use the Saaty 1–9 scale, where 1 means equally important and 9 means extremely more important (or fractions 1/2 to 1/9 if less important)."*
- In the recommendation engine, this immediately transitions the session into `DecisionState.ASK`.

### 4.3 Consistency Enforcement ($CR \le 0.10$)
Pairwise comparisons are solved via the Row Geometric Mean Method (LLSM):
$$r_i = \exp\left( \frac{1}{n} \sum_{j=1}^n \ln(a_{ij}) \right), \quad w_i = \frac{r_i}{\sum_{k=1}^n r_k}$$
$$\lambda_{\max} = \frac{1}{n} \sum_{i=1}^n \frac{(Aw)_i}{w_i}, \quad CI = \frac{\lambda_{\max} - n}{n - 1}, \quad CR = \frac{CI}{RI_n}$$

- If $CR \le 0.10$: Matrix is accepted (`AHP_CONSISTENT`).
- If $CR > 0.10$: Matrix is rejected (`AHP_INCONSISTENT`). The session transitions to `DecisionState.ASK` with an explicit diagnostic explaining the contradiction:
  > *"Your pairwise preferences contain contradictory judgments (Consistency Ratio CR = 0.1650, which exceeds the 0.10 limit). For example, if you prefer Return over Safety, and Safety over Liquidity, Return should also be preferred over Liquidity. Please review and reconcile your comparisons."*
- **No silent heuristic repairs**: The system never averages, alters, or forces mathematical consistency behind the citizen's back.

### 4.4 Dynamic Criteria Masking with AHP Weights
If the citizen compares a criterion that cannot be evaluated because underlying situational context is missing (e.g., `DURATION` compared via AHP, but the citizen specified no time horizon):
1. That criterion's active weight is masked to $0.0$.
2. The uncomputable reason is recorded in `masked_criteria`.
3. The remaining active AHP criteria weights are re-normalized:
   $$w'_i = \frac{w_i}{\sum_{k \in \text{Active}} w_k}, \quad \sum_{i \in \text{Active}} w'_i = 1.0$$
4. The full unmasked AHP vector is preserved in `ahp_weights` for complete auditability.

---

## 5. Result Contract & Explainability

[`RecommendationSessionResult`](../../src/dak_nivesh/recommendation_contract/result_models.py) exposes structured AHP audit metadata:

```python
class RecommendationSessionResult(BaseModel):
    ...
    # Step 4B Extensions:
    weight_method: str = "BASELINE_WEIGHTED"  # "BASELINE_WEIGHTED" | "AHP_WEIGHTED"
    ahp_weights: Optional[Dict[PreferenceCriterion, float]] = None
    ahp_consistency_ratio: Optional[float] = None
    ahp_consistency_index: Optional[float] = None
    ahp_lambda_max: Optional[float] = None
    ahp_consistency_status: Optional[str] = None  # "AHP_CONSISTENT" | "AHP_INCONSISTENT" | "AHP_NEEDS_INPUT"
    ahp_warnings: List[str] = Field(default_factory=list)
    missing_pairwise_comparisons: List[str] = Field(default_factory=list)
```

### Recommendation Breakdown Transparency
In every recommended candidate (`ScoredSchemeRecommendation`), each criterion entry in `criterion_breakdown` contains:
- `criterion`: e.g. `PreferenceCriterion.SAFETY`
- `weight`: The active normalized AHP weight (e.g. $0.4286$)
- `normalized_score`: The scheme performance score ($0.0 \dots 100.0$)
- `weighted_score`: Exact mathematical product $w_i \times S_i(s)$
- `explanation`: Transparent rationale and statutory basis

---

## 6. Verification and Regression Test Suite

The module is verified by 20 unit and integration tests in [`tests/test_ahp_preference_integration.py`](../../tests/test_ahp_preference_integration.py):

| Test ID | Objective | Verified Assertion |
| :--- | :--- | :--- |
| **Test A** | Consistent Matrix | `AHP_CONSISTENT`, $CR \le 0.10$, valid priority vector. |
| **Test B** | Inconsistent Matrix | `AHP_INCONSISTENT`, $CR > 0.10$, diagnostic contradiction explanation. |
| **Test C** | Missing Comparison | `AHP_NEEDS_INPUT`, targeted clarification questions generated. |
| **Test D** | Reciprocal Matrix | Reverse comparison correctly inverted ($A[j][i] = 1 / A[i][j]$). |
| **Test E** | Weight Normalization | Priority vector strictly sums to $1.0$ within numerical precision. |
| **Test F** | Determinism | Repeated execution produces bitwise identical weights. |
| **Test G** | Scorer Integration | `CriterionContribution.weight` matches the active AHP weight. |
| **Test H** | Hard Eligibility Gate | NRI citizen cannot receive `PO_SSA` recommendation even with $9.0$ Return preference. |
| **Test I** | Suitability Segregation | `PO_PPF` segregated to `unsuitable_alternatives` for emergency-cash seeker. |
| **Test J** | Backward Compatibility | `BASELINE_WEIGHTED` behavior matches Phase 2 Step 3 baseline exactly. |
| **Test K** | Policy KB Immutability | `PolicyRepository` container counts remain completely unmutated. |
| **Test L** | Full 8-Criterion Set | All 28 comparisons across all 8 criteria execute with exact uniform weights ($0.125$). |
| **Test M** | Preference Sensitivity | Changing citizen pairwise judgments changes resulting weights and rankings. |
| **Test N** | Zero LLM Involvement | Pure deterministic mathematical calculation without generative AI dependencies. |

### Ground-Truth Realistic Citizen Scenarios

1. **Scenario 1: Safety & 80C Tax Benefit Prioritized**:
   - Judgments: Safety = Tax Benefit (1.0), Safety > Return (3.0), Tax Benefit > Return (3.0).
   - Citizen: 30-year-old resident seeking long-term tax savings.
   - **Ground-Truth Outcome**: Public Provident Fund (`PO_PPF`) achieves **Rank 1** (score: $97.68$), followed by National Savings Certificate (`PO_NSC`, score: $91.43$) and 5-Year Post Office Time Deposit (`PO_TD_5YR`, score: $90.66$).
2. **Scenario 2: Liquidity & Flexibility Prioritized**:
   - Judgments: Liquidity = Flexibility (1.0), Liquidity > Return (5.0), Flexibility > Return (5.0).
   - Citizen: 28-year-old resident parking ₹25k emergency buffer.
   - **Ground-Truth Outcome**: Post Office Savings Bank (`PO_SB`) achieves **Rank 1** (score: $84.09$) due to instant accessibility and zero exit lock-in, while 15-year locked PPF is segregated to `unsuitable_alternatives`.
3. **Scenario 3: Return & Goal Alignment Prioritized**:
   - Judgments: Return = Goal Alignment (1.0), Return > Safety (5.0), Goal Alignment > Safety (5.0).
   - Citizen: Parent with 4-year-old daughter saving for child's future.
   - **Ground-Truth Outcome**: Sukanya Samriddhi Account (`PO_SSA`) achieves **Rank 1** (score: $100.0$) due to peak sovereign yield ($8.2\%$) and statutory purpose alignment.

### Full Test Suite Results
```text
============================= 151 passed in 2.40s =============================
```
All **151 tests** pass with 0 failures and 0 regressions across Phase 1, Phase 2 Step 1, Step 2, Step 3, Step 4A, and Step 4B.
