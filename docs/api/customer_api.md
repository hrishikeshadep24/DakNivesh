# Dak Nivesh Customer Recommendation API Documentation

Version: `1.0.0`  
Protocol: `HTTP/1.1`  
Data Format: `JSON (UTF-8)`  
Default Local Address: `http://127.0.0.1:8000`

---

## 1. Architectural Overview

The **Dak Nivesh Customer API** provides a secure, deterministic, and privacy-preserving REST-like HTTP interface for postal savings scheme recommendations in India.

### Core Architectural Guarantees:
1. **Single-Primary-Recommendation Contract**:
   - Every valid recommendation response returns **exactly ONE** primary recommendation (`primary_recommendation`).
   - Suitable alternatives (`secondary_alternatives`) are strictly subordinate and designated as secondary comparison context.
2. **Zero Internal Research Telemetry Leakage**:
   - The API strictly excludes internal multi-criteria decision models (`AHP`, `TOPSIS`, `Spearman rho`, `Kendall tau`, `closeness coefficients`, `eigenvalues`, `positive/negative ideal solutions`, `rank displacement`, etc.).
   - All responses pass through a recursive boundary audit filter.
3. **Deterministic & Grounded Explanations**:
   - All interest rates, statutory tenures, Section 80C tax deductions, and sovereign guarantees are extracted directly from verified Government of India Gazette notifications in the policy knowledge base. No LLMs are used for numerical scoring or rule evaluation.
4. **Policy Repository Immutability**:
   - `PolicyRepository` and `TemporalPolicyEngine` remain strictly read-only.
5. **Clean Error Envelopes**:
   - Zero Python stack traces or server filepaths are exposed to the client.

---

## 2. API Endpoints

### Summary Table

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health status and catalog status |
| `GET` | `/api/policy` | Verified policy repository metadata and active parameters |
| `GET` | `/api/schemes` | List of all 27 canonical postal savings schemes |
| `GET` | `/api/schemes/{scheme_id}` | Detailed verified characteristics of a single scheme |
| `POST` | `/api/validate-profile` | Pre-validation of citizen demographic and statutory inputs |
| `POST` | `/api/eligibility` | Pre-evaluation of scheme eligibility pool across 27 canonical schemes |
| `POST` | `/api/recommend` | End-to-end postal scheme recommendation |

---

### Endpoint Specifications

#### `GET /api/health`
Checks whether the API server and policy repository are online.

**Response `(200 OK)`**:
```json
{
  "status": "HEALTHY",
  "version": "1.0.0",
  "catalog_status": "ONLINE_VERIFIED",
  "timestamp": "2026-09-06T09:45:00Z"
}
```

---

#### `GET /api/policy`
Retrieves policy versioning and temporal catalog metadata.

**Query Parameters**:
- `as_of_date` *(optional, string)*: Date in `YYYY-MM-DD` format (defaults to current date).

**Response `(200 OK)`**:
```json
{
  "catalog_status": "ONLINE_VERIFIED",
  "as_of_policy_date": "2024-10-01",
  "canonical_schemes_count": 27,
  "registered_sources_count": 8,
  "verified_temporal_parameters_count": 85,
  "verified_temporal_rules_count": 42,
  "default_recommendation_strategy": {
    "weight_method": "BASELINE_WEIGHTED",
    "ranking_algorithm": "DIRECT_TOPSIS",
    "single_output_contract": true
  }
}
```

---

#### `GET /api/schemes`
Lists all 27 canonical postal savings schemes.

**Query Parameters**:
- `as_of_date` *(optional, string)*: Date in `YYYY-MM-DD` format.

**Response `(200 OK)`**:
```json
[
  {
    "scheme_id": "PO_SCSS",
    "scheme_name": "Senior Citizens Savings Scheme",
    "primary_goals": ["REGULAR_INCOME", "RETIREMENT", "SAFE_CAPITAL_PRESERVATION", "TAX_SAVING"],
    "interest_rate_nominal": 8.2,
    "statutory_tenure_years": 5.0,
    "lock_in_years": 1.0,
    "payout_nature": "REGULAR_QUARTERLY",
    "liquidity_level": "LOW",
    "is_tax_saving_80c": true,
    "has_regular_income": true,
    "min_investment_inr": 1000.0,
    "max_investment_inr": 3000000.0,
    "safety_guarantee": "SOVEREIGN_UNION_OF_INDIA",
    "as_of_policy_date": "2024-10-01"
  }
]
```

---

#### `GET /api/schemes/{scheme_id}`
Returns details for a specific canonical scheme.

**Path Parameter**:
- `scheme_id`: Canonical scheme code (e.g. `PO_SCSS`, `PO_PPF`, `PO_SSA`, `PO_SB`, `PLI_SURAKSHA`, `RPLI_GRAM_SURAKSHA`).

**Response `(200 OK)`**:
```json
{
  "scheme_id": "PO_PPF",
  "scheme_name": "Public Provident Fund",
  "primary_goals": ["RETIREMENT", "WEALTH_GROWTH", "TAX_SAVING", "SAFE_CAPITAL_PRESERVATION"],
  "interest_rate_nominal": 7.1,
  "statutory_tenure_years": 15.0,
  "lock_in_years": 15.0,
  "payout_nature": "LUMP_SUM_MATURITY",
  "liquidity_level": "LOW",
  "is_tax_saving_80c": true,
  "has_regular_income": false,
  "min_investment_inr": 500.0,
  "max_investment_inr": 150000.0,
  "safety_guarantee": "SOVEREIGN_UNION_OF_INDIA",
  "as_of_policy_date": "2024-10-01"
}
```

**Error `(404 Not Found)`**:
```json
{
  "error_code": "UNKNOWN_SCHEME",
  "message": "Postal savings scheme 'UNKNOWN_SCHEME' was not found in the verified policy repository.",
  "details": [],
  "timestamp": "2026-09-06T09:45:00Z"
}
```

---

#### `POST /api/validate-profile`
Pre-validates demographic and statutory citizen attributes.

**Request Body**:
```json
{
  "profile": {
    "age_years": 62,
    "gender": "FEMALE",
    "pincode": "110001",
    "is_resident_indian": true
  }
}
```

**Response `(200 OK)`**:
```json
{
  "is_valid": true,
  "validation_notes": [],
  "missing_critical_attributes": []
}
```

---

#### `POST /api/recommend`
Executes end-to-end postal scheme recommendation.

**Request Body**:
```json
{
  "profile": {
    "age_years": 65,
    "gender": "MALE",
    "is_resident_indian": true
  },
  "goal": {
    "primary_goal": "REGULAR_INCOME",
    "target_horizon": "MEDIUM_TERM",
    "required_liquidity": "LOW",
    "approximate_investment_amount": 1500000.0,
    "regular_income_desired": true
  },
  "preferences": {
    "safety_priority": 100.0,
    "payout_priority": 95.0,
    "return_priority": 80.0
  },
  "as_of_date": "2024-10-01",
  "session_id": "sess_client_12345"
}
```

**Response `(200 OK)`**:
```json
{
  "session_id": "sess_client_12345",
  "evaluated_at": "2026-09-06T09:45:00Z",
  "as_of_policy_date": "2024-10-01",
  "status": "RECOMMEND",
  "primary_recommendation": {
    "scheme_id": "PO_SCSS",
    "scheme_name": "Senior Citizens Savings Scheme",
    "category_id": "CAT_SMALL_SAVINGS",
    "match_score": 98.3,
    "summary_headline": "Best match for your Regular Income with Sovereign Post Office backing",
    "why_recommended": [
      "SAFETY: Sovereign Guarantee (GoI) (Score: 100/100, Weight: 36.4%)",
      "PAYOUT: REGULAR_QUARTERLY (Score: 95/100, Weight: 34.5%)",
      "RETURN: 8.20% p.a. (Score: 100/100, Weight: 29.1%)",
      "Scheme satisfies all evaluated goal, horizon, liquidity, amount, and preference dimensions."
    ],
    "key_characteristics": [
      {
        "label": "Current Interest Rate",
        "value": "8.20% p.a.",
        "detail": "Notified by Gazette of India valid as of 01-Oct-2024"
      },
      {
        "label": "Statutory Tenure",
        "value": "5 Years",
        "detail": "Statutory scheme duration"
      },
      {
        "label": "Income & Payout",
        "value": "Quarterly interest credit (payable April, July, October, January)",
        "detail": "Credited directly to linked savings account"
      },
      {
        "label": "Tax Benefits",
        "value": "Section 80C Eligible",
        "detail": "Deduction up to statutory limit under Income Tax Act"
      },
      {
        "label": "Safety Guarantee",
        "value": "100% Sovereign Guarantee",
        "detail": "Backed by the Consolidated Fund of India (Union Government)"
      }
    ],
    "trade_offs_to_consider": [
      "Mandatory lock-in period of 1 year(s) before premature withdrawal is permitted."
    ],
    "statutory_eligibility_note": "You satisfy all statutory criteria for Senior Citizens Savings Scheme. Backed by the Sovereign Guarantee of the Government of India."
  },
  "secondary_alternatives": [],
  "eligible_schemes_count": 12,
  "suitable_schemes_count": 1,
  "excluded_schemes_count": 15,
  "clarifying_questions": [],
  "disclaimer": "Dak Nivesh recommendations are based on verified Government of India Gazette notifications and statutory Post Office savings rules. All deposit schemes carry the Sovereign Guarantee of the Government of India. Please verify documentation and branch availability at your local Post Office."
}
```

---

## 3. Recommendation Status States

1. **`RECOMMEND`**:
   - Complete demographic facts are known.
   - At least one scheme is statutorily ELIGIBLE and SUITABLE.
   - `primary_recommendation` is populated with exactly one winner card.
2. **`NEED_MORE_INFO`**:
   - Critical demographic facts (e.g. `age_years`, residency) or suitability dimensions are unspecified.
   - `primary_recommendation` is `null`.
   - `clarifying_questions` contains clean, plain-English questions to prompt the citizen.
3. **`NO_MATCH`**:
   - The citizen is statutorily ineligible (e.g. NRI) or all eligible candidates are unsuitable.
   - `primary_recommendation` is `null`.

---

## 4. Frontend Integration Examples

### cURL
```bash
curl -X POST http://127.0.0.1:8000/api/recommend \
  -H "Content-Type: application/json" \
  -d '{
    "profile": {"age_years": 65, "is_resident_indian": true},
    "goal": {"primary_goal": "REGULAR_INCOME", "target_horizon": "MEDIUM_TERM", "regular_income_desired": true, "approximate_investment_amount": 1500000.0}
  }'
```

### JavaScript (`fetch`)
```javascript
const response = await fetch("http://127.0.0.1:8000/api/recommend", {
  method: "POST",
  headers: {
    "Content-Type": "application/json"
  },
  body: JSON.stringify({
    profile: {
      age_years: 35,
      is_resident_indian: true,
      girl_child_age_years: 3,
      girl_children_ages: [3]
    },
    goal: {
      primary_goal: "CHILD_EDUCATION",
      target_horizon: "LONG_TERM",
      approximate_investment_amount: 50000.0
    },
    preferences: {
      return_priority: 90.0,
      tax_benefit_priority: 85.0
    }
  })
});

const data = await response.json();
console.log("Recommended Scheme:", data.primary_recommendation.scheme_name);
```

---

## 5. Local Server Execution

```powershell
python scripts/run_api_server.py --port 8000
```
Default bind host: `127.0.0.1:8000`.
