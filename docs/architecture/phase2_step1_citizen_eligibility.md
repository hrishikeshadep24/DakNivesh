# Phase 2 Step 1 Architecture Specification: Citizen Information Model + Hard Eligibility Filter

## 1. Executive Summary

Phase 2 Step 1 implements the deterministic citizen profile and hard statutory eligibility filtering layer for the Dak Nivesh system. The module evaluates known citizen attributes against the authoritative declarative AST rules established in Phase 1 across all 27 canonical postal and social security schemes.

The engine strictly adheres to:
1. **Zero-Inference / Zero-Hallucination**: Missing citizen attributes remain explicitly `UNKNOWN`. The system never guesses or defaults values (e.g., rural residence or tax status are never defaulted to `False`).
2. **Epistemic Tri-State Logic**: Citizen attributes are partitioned into `KNOWN` (validated), `UNKNOWN` (unprovided), and `INVALID` (validation failed).
3. **Strict Domain Segregation & Immutability**: The citizen domain operates strictly as a read-only consumer of the policy knowledge base. Citizen data cannot write to, mutate, or influence statutory policy records.
4. **Kleene 3-Valued Rule Evaluation**: Outputs strictly structured `SchemeEligibilityResult` states (`ELIGIBLE`, `INELIGIBLE`, `UNKNOWN`) without ranking, scoring, or generative AI.

---

## 2. Architecture & Domain Separation

```mermaid
flowchart TD
    subgraph CitizenDomain["Citizen Profile Domain (dak_nivesh_citizen_db)"]
        CP[CitizenProfile / Raw Dict]
        BS[CitizenBeliefState]
        CP -->|Validate & Partition| BS
        BS -->|KNOWN only| Ctx[Evaluation Context]
    end

    subgraph PolicyDomain["Statutory Policy Knowledge Base (dak_nivesh_policy_db - FROZEN)"]
        PR[(PolicyRepository)]
        TPE[TemporalPolicyEngine]
        DRE[DeterministicRuleEvaluator]
        PR --> TPE
        TPE --> DRE
    end

    subgraph EligibilityFiltering["Hard Eligibility Filter"]
        EF[EligibilityFilter]
        Ctx --> EF
        TPE -->|Active Verified AST Rules| EF
        DRE -->|Atomic & Composite Evaluation| EF
        EF --> SER[SchemeEligibilityResult: ELIGIBLE / INELIGIBLE / UNKNOWN]
    end
```

---

## 3. Citizen Information Model & Belief State

### 3.1 Citizen Profile (`CitizenProfile`)
Implemented as a strongly-typed Pydantic model (`src/dak_nivesh/citizen_domain/citizen_profile.py`):
- **Demographics**: `age_years` (0–120), `gender` (`MALE`, `FEMALE`, `TRANSGENDER`, `OTHER`, `PREFER_NOT_TO_SAY`), `pincode` (6-digit regex validation).
- **Residency & Domicile**: `is_rural_resident` (bool, critical for RPLI), `is_resident_indian` (bool, required for POSB/SSA).
- **Tax & Retirement Context**: `is_income_tax_payer` (bool, APY requirement), `is_retired_vrs_superannuation_55_plus` (bool, SCSS exception), `is_retired_defense_50_plus` (bool, SCSS exception).
- **Family Context**: `girl_child_age_years` (0–120), `girl_children_ages` (`List[int]`).
- **Occupational Context**: `occupation_category`, `annual_income_inr`.

### 3.2 Epistemic Belief State (`CitizenBeliefState`)
Attributes are classified into three epistemic states:
- `KNOWN`: Field is validated and holds confirmed factual data.
- `UNKNOWN`: Field is missing (`None`). The system explicitly preserves uncertainty.
- `INVALID`: Field was provided but failed data validation (e.g., negative age, non-boolean values, malformed PIN).
- **Isolation Guarantee**: Only `KNOWN` fields enter `get_evaluation_context()`. `INVALID` and `UNKNOWN` attributes are never passed to the evaluator as factual inputs.

---

## 4. Hard Eligibility Filter (`EligibilityFilter`)

### 4.1 Evaluation Algorithm
For each scheme in the canonical 27-scheme registry:
1. **Rule Discovery**: Locate all registered rule codes for `scheme_id` in `PolicyRepository`.
2. **Point-in-Time Active Rule Retrieval**: Retrieve active, verified AST rule records from `TemporalPolicyEngine` on the target evaluation date (`as_of_date`), honoring `[effective_from, effective_to)`.
3. **Deterministic Evaluation**: Evaluate declarative AST rules using `DeterministicRuleEvaluator`:
   - If **ANY** rule evaluates to `FALSE`: Overall status is `INELIGIBLE`. Disqualification reason and statutory citation are captured.
   - Else if **ANY** rule evaluates to `UNKNOWN`: Overall status is `UNKNOWN`. Missing attributes are aggregated for downstream user clarification (`ASK`).
   - Else (all active rules evaluate to `TRUE`): Overall status is `ELIGIBLE`.
4. **General POSB Schemes**: For schemes without restrictive AST conditions (e.g., `PO_RD`, `PO_MIS`, `PO_PPF`, `PO_NSC`, `PO_KVP`):
   - Verifies baseline residency under Government Savings Promotion General Rules, 2018 (G.S.R. 1213(E)).
   - NRIs are marked `INELIGIBLE`.
   - Resident citizens are marked `ELIGIBLE` under general opening rules.

---

## 5. Scheme-Specific Evaluation Logic

| Scheme / Family | Statutory Eligibility Rule | Implemented Deterministic Logic |
| :--- | :--- | :--- |
| **PO_SCSS** (Senior Citizen Savings) | Age $\ge 60$, OR retired on VRS/superannuation aged 55–60, OR retired defense aged 50–60. | Evaluates OR conjunction. Age $\ge 60$ immediately satisfies; age 55–59 checks VRS; age 50–54 checks defense; age $< 50$ is `INELIGIBLE`; missing age is `UNKNOWN`. |
| **PO_SSA** (Sukanya Samriddhi) | Girl child age $\le 10$ AND resident Indian citizen. | Evaluates AND conjunction. Girl child $\le 10$ and resident Indian is `ELIGIBLE`; age $> 10$ or NRI is `INELIGIBLE`; missing age is `UNKNOWN`. |
| **RPLI** (All 6 Rural Postal Schemes) | Permanent resident in rural postal area AND entry age within prescribed bounds (e.g. 19–55). | Evaluates AND conjunction. `is_rural_resident == True` and age in bounds is `ELIGIBLE`; urban domicile is `INELIGIBLE`; unspecified domicile is `UNKNOWN`. |
| **SOC_SEC_APY** (Atal Pension Yojana) | Age between 18 and 40 AND non-income tax payer. | Evaluates AND conjunction. Age 18–40 and `is_income_tax_payer == False` is `ELIGIBLE`; tax payer or age outside 18–40 is `INELIGIBLE`; unspecified tax status is `UNKNOWN`. |
| **PLI** (All 6 Postal Life Schemes) | Entry age within statutory limits (e.g. 19–55 for Suraksha/Santosh, 19–50 for Suvidha). | Evaluates age bounds. Age within bounds is `ELIGIBLE`; age outside bounds is `INELIGIBLE`. |
| **PO_SB / Time Deposits** | Age $\ge 10$ (minor self-operated or adult). | Evaluates age $\ge 10$. |
| **POSB General Accounts** (`PO_RD`, `PO_MIS`, `PO_PPF`, `PO_NSC`, `PO_KVP`) | Government Savings Promotion General Rules 2018. | Open to resident citizens. NRIs are `INELIGIBLE`. |

---

## 6. Verification and Immutability Safeguards

1. **Policy Repository Read-Only Access**: `EligibilityFilter` performs strictly read-only lookups via `TemporalPolicyEngine.get_rule()`. A dedicated unit test verifies that parameters count, rules count, sources count, and document counts in `PolicyRepository` remain identical before and after executing hundreds of scheme evaluations.
2. **Provenance Preservation**: All `SchemeEligibilityResult` records retain the authoritative `ProvenanceCitation` of every evaluated rule (source ID, document ID, citation reference, and SHA-256 integrity checksum).
3. **Deterministic Execution**: Zero network I/O, zero random seed dependency, and zero code execution (`eval()` or `exec()`).

---

## 7. Test Suite Status

The test suite in `tests/test_citizen_eligibility.py` validates all 22 required scenarios:
- Valid citizen profile creation & normalization
- Missing fields preservation (zero inference)
- Belief state tri-state handling & invalid field isolation
- SCSS branches (age $\ge 60$, VRS 55–59, defense 50–54, age $< 50$, missing age, unspecified defense)
- SSA branches (age $\le 10$, age $> 10$, NRI status, missing age)
- RPLI rural residency rules (rural vs. urban vs. missing)
- APY income tax payer rules (non-taxpayer vs. taxpayer vs. age $> 40$ vs. missing)
- Complete 27-scheme coverage without crashing
- Strict policy repository immutability verification

**Full Repository Test Status**: 70 passed in 1.15s (48 Phase 1 tests + 22 Phase 2 Step 1 tests).
