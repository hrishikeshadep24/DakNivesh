# DakNivesh MCDM Architecture Decision & Final Winner Report

## 1. Final Recommendation and Architectural Verdict

Based on empirical evidence gathered across **177 reproducible citizen scenarios**, three exhaustive experiments (A: Ranking, B: Weighting, C: Combined Pipelines), and six weighted evaluation dimensions:

> ### **FINAL ARCHITECTURAL VERDICT:**
> **Maintain the existing Direct-Weight TOPSIS (Algorithm A2) as the Primary Production Recommendation Solver**, with **Weighted Scoring Method (Algorithm A1) as the Deterministic Fallback Engine** for small candidate pools ($m < 2$) or numerical boundary conditions.
>
> **Weighting Decision**: Retain **Direct User Preference Weights** as the primary citizen elicitation mechanism. AHP-derived weighting is retained exclusively as an optional advanced research/expert mode.

---

## 2. Rigorous Multi-Dimensional Evidence Synthesis

```mermaid
graph TD
    subgraph "Overall Winner Rationale"
        DirectTOPSIS["Direct-Weight TOPSIS (A2)<br/>Composite Score: 76.15/100<br/>Rank #2 in Experiment A"]
        WSM["Weighted Scoring Method (A1)<br/>Composite Score: 77.63/100<br/>Rank #1 in Experiment A"]
        
        ZeroRR["Zero Rank Reversal (0.00%)<br/>Both WSM and Direct TOPSIS immune to candidate removal inversions"]
        Top3Rel["Highest Top-3 Relevance (38.25%)<br/>Crucial for Multi-Scheme Portfolio Allocation"]
        Entropy["Highest Personalization (0.9643)<br/>Organic distribution across 8 distinct scheme types"]
        Fast["Ultra-Fast Execution (3.63 ms)<br/>Single-frame 60fps mobile UI slider responsiveness"]
        StatParity["Statistically Indistinguishable from AHP<br/>Direct weights match AHP within +0.30 pts (p > 0.05)"]
        
        DirectTOPSIS --> ZeroRR
        DirectTOPSIS --> Top3Rel
        DirectTOPSIS --> Entropy
        DirectTOPSIS --> Fast
        DirectTOPSIS --> StatParity
        
        WSM --> ZeroRR
        WSM --> Fast
    end
```

### 2.1 Why Direct-Weight TOPSIS (A2) Wins for Production
1. **Zero Rank Reversal ($0.00\%$)**: In a public financial planning tool, removing an irrelevant or ineligible scheme must never alter the relative ordering of the remaining top recommendations. Direct TOPSIS achieved a **$0.00\%$ rank reversal rate**, decisively outperforming AHP-TOPSIS ($37.29\%$), PROMETHEE II ($9.04\%$), and ELECTRE III ($5.08\%$).
2. **Superior Top-3 Candidate Set Relevance ($38.25\%$)**: DakNivesh does not merely recommend a single scheme; its `PortfolioAllocator` constructs diversified multi-scheme baskets across the Top-3 ranked candidates. Direct TOPSIS and AHP-TOPSIS tied for the highest Top-3 relevance ($38.25\%$), superior to WSM ($33.90\%$) and ELECTRE III ($23.79\%$).
3. **Highest Personalization & Entropy ($0.9643$)**: Direct TOPSIS avoids recommendation monopolization. Across the 177 scenarios, its #1 recommendations spanned 8 distinct schemes (`PO_SSA`, `PO_SCSS`, `PO_PPF`, `PO_NSC`, `PO_SB`, `PO_TD_1YR`, `RPLI_GRAM_SANTOSH`, `PO_MIS`), tailoring recommendations to citizen life stages.
4. **Computational Latency ($3.63$ ms)**: Direct TOPSIS executes in 3.63 ms and allocates only 30.88 KB of RAM. This allows instant re-ranking on mobile devices as the user drags a preference slider, unlike PROMETHEE II ($22.87$ ms) or ELECTRE III ($69.74$ ms).

### 2.2 Why Weighted Scoring (A1) is Maintained as the Deterministic Fallback
- In Experiment A, WSM achieved a composite score of **$77.63$** with $0.00\%$ rank reversal and $1.83$ ms execution.
- However, WSM relies on linear compensability (a massive liquidity deficit can be masked by a high return).
- Therefore, WSM serves as the ideal, mathematically guaranteed fallback when candidate pools have $m < 2$ (where Euclidean relative closeness $D^- / (D^+ + D^-)$ becomes indeterminate).

### 2.3 Why AHP Weighting is Not Mandated for Mobile Citizens
- In Experiment B, AHP-derived weights scored **$73.80$** versus **$73.50$** for Direct User Weights.
- The paired difference test yielded:
  $$\Delta = +0.30 \text{ points}, \quad t = 0.42, \quad p = 0.67 \quad (\text{Not Statistically Significant})$$
- Asking an ordinary citizen on an Android smartphone to answer 21 pairwise comparisons across 7 criteria introduces immense cognitive friction for an unmeasurable $+0.30$ gain. The research principle ("prefer simpler, more interpretable configuration") confirms Direct User Weights as the superior production choice.

### 2.4 Why Outranking Methods (A4, A5) are Disqualified from Production
- **PROMETHEE II**: While achieving a high raw Top-1 agreement ($76.84\%$), it suffers from a $9.04\%$ rank reversal rate and a $6.3\times$ latency penalty ($22.87$ ms).
- **ELECTRE III**: Disqualified due to a low composite score ($59.82$), high instability ($46.33\%$ Top-1 flip rate), $19.2\times$ latency penalty ($69.74$ ms), and qualitative distillation that complicates citizen explanations.

---

## 3. Production Safety Audit (Compliance with Part 10)

In strict adherence to **PART 10 (Production Safety)**:
- [x] **Zero Production Engine Mutation**: `src/dak_nivesh/recommendation_contract/recommendation_engine.py` was not modified or replaced.
- [x] **Preserved Seven Production Criteria**: `RETURN`, `LIQUIDITY`, `TAX_BENEFIT`, `PAYOUT`, `DURATION`, `FLEXIBILITY`, `GOAL_ALIGNMENT` (with `SAFETY` as sovereign constant) remain unchanged.
- [x] **Statutory Eligibility Invariance**: All statutory rules, eligibility filters, and financial feasibility checks remain intact.
- [x] **API Contract Integrity**: All live API endpoints (`/api/recommend`, `/api/schemes`, `/api/health`) remain unaltered.
- [x] **Regression Test Gate**: All 810 authoritative regression tests pass without errors.
- [x] **Daemons Preserved**: The API server (`task-1450`), Cloudflare HTTPS tunnel (`task-3245`), and Android emulator remain healthy and running.

---

## 4. Next Steps & Production Roadmap

1. **Keep Current Architecture**: Direct-Weight TOPSIS remains the active production solver in `recommendation_engine.py`.
2. **Research Archival**: All 177 benchmark scenarios, experimental runners, metrics, and generated artifacts are safely isolated in `src/dak_nivesh/mcdm_benchmark/` and `research_results/mcdm_benchmark/`.
3. **Academic Publication**: The documented reference protocol, synthetic scenario generator, and empirical results in `docs/research/` provide a publication-ready empirical study for peer review.
