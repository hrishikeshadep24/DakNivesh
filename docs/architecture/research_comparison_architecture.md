# Research Comparison & Customer-Safe Recommendation Architecture

## 1. Context & Motivation

In multi-criteria decision-making (MCDM) research for public financial advisory, two fundamentally distinct objectives exist:

1. **Customer-Facing Recommendation**:
   A citizen seeking investment advice requires a **single unambiguous recommendation**, a single ranked list, clear trade-off explanations, and an authoritative statutory decision. Exposing multiple conflicting algorithmic outputs (e.g., "Algorithm A recommends PPF, but Algorithm B recommends NSC") introduces confusion, erodes trust, and creates decision paralysis.

2. **Academic & Research Comparison**:
   Researchers, evaluators, and system architects require empirical evidence to evaluate how different MCDM formulations behave across citizen scenarios. Comparative analysis investigates:
   - Rank stability across linear (Simple Additive Weighting) vs. non-linear Euclidean compromise (TOPSIS) models.
   - Preference weighting sensitivity (Direct normalized weights vs. Analytic Hierarchy Process pairwise comparisons).
   - Winner agreement across diverse demographic cohorts.
   - Sensitivity to candidate-set boundaries (rank reversal characteristics).

**Dak Nivesh strictly decouples these two concerns into separate software layers.**

---

## 2. Structural Separation of Concerns

```
                     CITIZEN DOMAIN & POLICY SNAPSHOT
                                    │
                                    ▼
                         HARD STATUTORY ELIGIBILITY
                                    │
                    ┌───────────────┴───────────────┐
                    ▼                               ▼
               INELIGIBLE                       ELIGIBLE
           (Statutory exclusion)                    │
                                                    ▼
                                           CONTEXT SUITABILITY
                                                    │
                                    ┌───────────────┴───────────────┐
                                    ▼                               ▼
                               UNSUITABLE                        SUITABLE
                        (Remediation trade-offs)            (Candidate Pool)
                                                            │
                                                            ▼
                                                    CRITERIA SCORING
                                              (8 dimensions in [0, 100])
                                                            │
                        ────────────────────────────────────┴────────────────────────────────────
                        │                                                                       │
                        ▼                                                                       ▼
             CUSTOMER-FACING FLOW                                                     RESEARCH FLOW
             (Production Engine)                                                (ResearchComparisonEngine)
                        │                                                                       │
           Selected Production Strategy                                            Executes All 4 Configurations
        (BASELINE_WEIGHTED + WEIGHTED_SCORING)                                     on Identical Upstream Snapshot
                        │                                                                       │
                        ▼                                                                       ▼
          RecommendationSessionResult                                                ResearchComparisonResult
         - 1 Ranked recommendation list                                             - Winner by algorithm
         - 1 Top recommended scheme                                                 - Rank matrix
         - 1 Set of decision explanations                                           - Score matrix (distinct types)
         - Zero multi-algorithm metadata                                            - Winner agreement ratio
                                                                                    - Spearman rank correlations
                                                                                    - Rank displacements
```

---

## 3. Four Canonical MCDM Configurations

The research layer systematically compares four canonical configurations:

| Key | Weight Method | Ranking Algorithm | Mathematical Nature | Research Question Addressed |
|---|---|---|---|---|
| `WEIGHTED_SCORING` | `BASELINE_WEIGHTED` | `WEIGHTED_SCORING` | Simple Additive Weighting (SAW): $S_i = \sum w_j x_{ij}$ | Linear baseline utility model |
| `AHP_WEIGHTED` | `AHP_WEIGHTED` | `WEIGHTED_SCORING` | AHP priority vector + SAW: $S_i = \sum w_j^{\text{AHP}} x_{ij}$ | Evaluates impact of structured pairwise preference derivation |
| `DIRECT_TOPSIS` | `BASELINE_WEIGHTED` | `TOPSIS` | TOPSIS compromise programming using direct weights | Evaluates Euclidean ideal/anti-ideal compromise with direct weights |
| `AHP_TOPSIS` | `AHP_WEIGHTED` | `TOPSIS` | Integrated MCDM: AHP weights + TOPSIS compromise ranking | Full Master Blueprint MCDM pipeline (Section 13.2 / RQ 4.4) |

---

## 4. Fair Comparison Guarantee

A fundamental requirement for scientific reproducibility is that algorithmic differences must reflect **ranking methodology**, not spurious discrepancies in upstream data filtering.

The `ResearchComparisonEngine` guarantees that all four configurations receive:
- The exact same policy parameter snapshot and effective date.
- The exact same citizen belief state.
- The exact same statutory eligibility determinations.
- The exact same suitability partition (`suitable_candidates` vs. `unsuitable_alternatives`).
- The exact same raw criteria scores $x_{ij} \in [0.0, 100.0]$ across all 8 dimensions.

This property is verified programmatically via the `fair_comparison_verified` audit flag in `ResearchComparisonResult`.

---

## 5. Comparative Evaluation Metrics

1. **Winner by Algorithm**:
   Identifies the rank #1 scheme for each applicable configuration.
2. **Winner Agreement Ratio**:
   $$\text{Agreement Ratio} = \frac{\max_{s} \text{count}(s)}{\text{Total Applicable Algorithms}}$$
   Measures consensus on the optimal alternative.
3. **Rank Matrix**:
   Mapping each suitable scheme to its ordinal rank under each algorithm configuration.
4. **Score Matrix & Score Type Distinction**:
   Preserves underlying mathematical scales without conflation:
   - `WEIGHTED_SUM_PERCENT`: Linear additive score in $[0.0, 100.0]$.
   - `TOPSIS_CLOSENESS_COEFFICIENT`: Relative closeness $C_i = D_i^- / (D_i^+ + D_i^-) \in [0.0, 1.0]$.
5. **Pairwise Rank Displacements**:
   $$\Delta_{ij}(s) = \text{Rank}_{\text{algo}_i}(s) - \text{Rank}_{\text{algo}_j}(s)$$
6. **Spearman Rank Correlation Coefficient ($\rho$)**:
   $$\rho = 1 - \frac{6 \sum_{k=1}^m d_k^2}{m(m^2 - 1)}$$
   Quantifies monotonicity and ranking agreement between algorithm pairs.

---

## 6. Non-Inference & Safety Invariants

1. **No LLM in Decision Logic**:
   All rankings, distances, eigenvalues, consistency ratios, and correlation coefficients are calculated via closed-form deterministic Python mathematics.
2. **No Heuristic AHP Fabrication**:
   If AHP judgments are missing or mathematically inconsistent ($\text{CR} > 0.10$), the research comparison marks `AHP_WEIGHTED` and `AHP_TOPSIS` as `is_applicable = False` with the exact diagnostic reason, while allowing valid baseline configurations to complete.
3. **Policy Repository Immutability**:
   Running research comparisons never modifies or caches mutated state in `PolicyRepository` or `TemporalPolicyEngine`.
4. **Customer Contract Isolation**:
   The customer contract [`RecommendationSessionResult`](../../src/dak_nivesh/recommendation_contract/result_models.py) contains zero comparison matrices or multi-winner structures.

---

## 7. Status of Production Algorithm Selection

The production default remains strictly:
```python
weight_method = "BASELINE_WEIGHTED"
ranking_algorithm = "WEIGHTED_SCORING"
```
No permanent production algorithm decision is made at this stage. The selection of the final production recommendation algorithm will occur only after empirical evaluation using the research comparison framework across diverse demographic scenarios.
