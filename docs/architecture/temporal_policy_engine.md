# Temporal Policy Engine Architecture

**System Component:** Policy Knowledge Domain & Deterministic Temporal Evaluation Engine  
**Project:** Dak Nivesh (Phase 1, Step 2)  
**Status:** IMPLEMENTED & VERIFIED  

---

## 1. Executive Rationale: Why Bi-Temporal Modeling in Public Small Savings?

Indian Postal and Small Savings schemes are governed by statutory instruments:
- Parliamentary enactments (*Government Savings Promotion Act, 1873*, *Post Office Act*),
- Statutory Rules notified in the *Gazette of India* (e.g., *National Savings Time Deposit Scheme Rules, 2019*),
- Periodic Executive Orders issued by the Ministry of Finance (Department of Economic Affairs) announcing quarterly interest revisions,
- Director General of Postal Services operating circulars and Directorate of Postal Life Insurance bonus notifications.

In conventional commercial fintech systems, product catalogs are often modeled with single mutable rows (e.g., updating `interest_rate = 7.1` in place). **In statutory public financial advisory, this approach is fundamentally flawed.**

Dak Nivesh implements a **bi-temporal data architecture** for two reasons:
1. **Asynchronous Historical Validity:** Citizens frequently query accounts opened in past regulatory regimes (e.g., a 15-year Public Provident Fund account opened on 14 July 2015, or a 5-year National Savings Time Deposit opened in Q3 2021). The interest rates, lock-in rules, and premature withdrawal penalties that govern that account depend deterministically on the rules in effect *at the time of opening or during specific quarterly windows*.
2. **Statutory Auditability:** Advisory rendered to rural, vulnerable, or elderly citizens requires that every calculation be provably linked to the exact Gazette notification active on that calendar date.

---

## 2. Valid (Legal) Time vs. Transaction (System) Time

The engine cleanly separates two independent temporal dimensions:

| Dimension | Concept | SQL Representation | Meaning |
| :--- | :--- | :--- | :--- |
| **Valid Time** (Business / Legal Time) | The real-world calendar duration during which a rate or rule legally applies. | `[effective_from, effective_to)` | The statutory period decreed by the Ministry of Finance or Gazette. Half-open interval where `effective_to = NULL` indicates an open-ended/current policy. |
| **Transaction Time** (System Audit Time) | The moment the fact was ingested, verified, and committed into the database. | `recorded_at`, `superseded_at` | Append-only system timestamp. Never backdated or mutated. |

### The Half-Open Interval Standard: `[effective_from, effective_to)`
Dak Nivesh models all valid time intervals as half-open:
$$\text{Active}(D_{\text{as\_of}}) \iff \text{effective\_from} \le D_{\text{as\_of}} < \text{effective\_to}$$
* If a Ministry of Finance circular declares an interest rate change effective from **1 April 2026**, the preceding record has `effective_to = 2026-04-01`.
* On **31 March 2026**, the earlier rate is returned.
* On **1 April 2026 00:00**, the new rate becomes active.
* This eliminates boundary ambiguity and prevents duplicate active intervals on the day of transition.

---

## 3. The Zero-Overwrite Policy Guarantee

Under no circumstances does the engine execute an in-place `UPDATE` of substantive policy values (`value_numeric`, `value_text`, `value_json`, `condition_expression`).

When a new statutory notification is promulgated:
1. The preceding record has its valid-time ceiling updated: `effective_to = new_notification.effective_from`.
2. A new record is inserted with `effective_from = new_notification.effective_from` and `effective_to = NULL`.
3. The old record remains permanently intact in the historical store.
4. Historical queries for past dates continue to retrieve the earlier record identically.

---

## 4. Why Unknown Policy Information Cannot Be Converted to False

In classical two-valued Boolean logic ($B \in \{\text{True}, \text{False}\}$), missing attributes or unverified rules are often treated as `False` by default. **In financial eligibility, this creates dangerous failure modes:**
- If a scheme requires a specific document, and the citizen has not yet stated whether they possess it, converting missing info to `False` would prematurely reject an eligible citizen.
- Conversely, converting an unverified policy rule to `True` could mislead a citizen into opening an ineligible account, forfeiting interest or facing punitive account freezing.

Dak Nivesh adopts **Kleene 3-valued logic** ($\{\text{TRUE}, \text{FALSE}, \text{UNKNOWN}\}$):
- **`TRUE`**: Deterministically satisfied based on verified facts.
- **`FALSE`**: Deterministically violated based on verified facts.
- **`UNKNOWN`**: Insufficient verified data exists.
  - In `AND` expressions: $\text{FALSE} \land \text{UNKNOWN} = \text{FALSE}$, but $\text{TRUE} \land \text{UNKNOWN} = \text{UNKNOWN}$.
  - In `OR` expressions: $\text{TRUE} \lor \text{UNKNOWN} = \text{TRUE}$, but $\text{FALSE} \lor \text{UNKNOWN} = \text{UNKNOWN}$.
  - In `NOT` expressions: $\neg \text{UNKNOWN} = \text{UNKNOWN}$.

Missing citizen attributes surface directly in `missing_attributes`, which downstream engines use to generate targeted `ASK` interactions.

---

## 5. Conflict Resolution: Safe Failure Over Hallucinated Reconciliation

When two or more authoritative sources report divergent values for the same parameter over an overlapping valid-time interval:
$$\text{Interval}(A) \cap \text{Interval}(B) \neq \emptyset \quad \land \quad \text{Value}(A) \neq \text{Value}(B)$$

The engine enforces **Safe Failure**:
1. It **never** averages the numbers.
2. It **never** delegates the conflict to an LLM to guess.
3. It **never** chooses based on web portal traffic or popularity.
4. If sources are of equal tier (e.g., two contradicting official releases), the engine raises a `PolicyConflictError` and transitions the query state to `CONFLICT`.
5. The recommendation pipeline is forced to **`ABSTAIN_ESCALATE`**, presenting the conflict transparently to the citizen and advising consultation with the local Postmaster.

---

## 6. Historical Policy Reconstruction

To evaluate a citizen portfolio historically (e.g., auditing an investment initiated in 2021 against 2021 rules), the engine executes point-in-time filtering:

```python
# Deterministic point-in-time parameter evaluation
result = temporal_engine.get_parameter(
    scheme_id="PO_SCSS",
    parameter_key="max_deposit_limit",
    as_of_date=date(2022, 5, 15)
)
# Returns ₹15,00,000 (pre-Budget 2023 ceiling)

result_post = temporal_engine.get_parameter(
    scheme_id="PO_SCSS",
    parameter_key="max_deposit_limit",
    as_of_date=date(2023, 5, 15)
)
# Returns ₹30,00,000 (post-Budget 2023 ceiling)
```

---

## 7. Connection to the Tri-State Decision Engine (`RECOMMEND` | `ASK` | `ABSTAIN`)

The outputs of the `TemporalPolicyEngine` and `DeterministicRuleEvaluator` feed directly into the decision engine contract:

```
PolicyQueryResult.state == FOUND (VERIFIED)  +  RuleResultStatus == TRUE
    └──► Supports RECOMMEND

RuleResultStatus == UNKNOWN (User-Information Uncertainty)
    └──► Triggers ASK (Targeted questions for missing_attributes)

PolicyQueryResult.state in {CONFLICT, OUTDATED, UNVERIFIED, NEEDS_REVIEW}
    └──► Triggers ABSTAIN_ESCALATE (Policy Uncertainty / Regulatory Ambiguity)
```

---

## 8. Why LLMs Must Never Directly Mutate Verified Policy Data

Large Language Models (LLMs) are generative probabilistic systems susceptible to:
- Temporal conflation (merging provisions from 2019 and 2023),
- Semantic hallucination (inventing interest rates, tenure rules, or tax clauses),
- Prompt injection (manipulating extracted parameters via adversarial source text).

In Dak Nivesh:
* **The Policy Engine is purely deterministic code.**
* LLMs are restricted to candidate extraction into an **air-gapped staging table** (`staged_policy_proposals`).
* A human admin/developer must review and sign off with a cryptographic audit signature before any record enters `scheme_parameters_temporal` with `VERIFIED` status.
* The operational policy engine treats policy data as **cryptographic evidence, not generative content**.
