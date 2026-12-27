# DakNivesh MCDM Reproducibility Guide & Methodological Limitations

## 1. Reproducibility Mandate & Execution Guide

All experiments in the DakNivesh Comprehensive MCDM Benchmarking Suite are **100% deterministic, mathematically closed-form, and fully reproducible** without external network dependencies, cloud APIs, or non-deterministic large language models.

### 1.1 Hardware and Software Environment
- **Operating System**: Microsoft Windows 11 Home (x64)
- **Python Version**: Python 3.13.2
- **Core Dependencies**: Standard library (`math`, `random`, `json`, `csv`, `dataclasses`, `time`, `tracemalloc`, `statistics`), `pytest 9.1.1`
- **Fixed Random Seed**: `seed = 42` for all synthetic scenario generation, weight perturbations, and bootstrap resamplings.

### 1.2 Reproduction Commands
To independently reproduce the entire 177-scenario benchmark suite from scratch:

```powershell
# 1. Run unit test verification of all 5 MCDM algorithms and experiment engines
python -m pytest tests/test_mcdm_benchmark/ -v

# 2. Execute Master Benchmark Suite across Experiments A, B, and C
python -m src.dak_nivesh.mcdm_benchmark.experiments.runner

# 3. Verify regression safety of core production test suite (810 tests)
python -m pytest tests/ -q
```

All generated tabular outputs, raw matrices, and aggregate metrics are exported automatically to `research_results/mcdm_benchmark/`.

---

## 2. Rigorous Epistemic Categorization

To maintain strict scientific integrity, all findings are categorized into four distinct epistemic tiers:

```mermaid
graph TD
    Tier1["Tier 1: Experimentally Established Results<br/>• Measured Top-1 agreement & NDCG@3<br/>• Empirical rank reversal frequencies (WSM 0%, AHP-TOPSIS 37.3%)<br/>• Microsecond runtimes & memory profiling"]
    Tier2["Tier 2: Expert Domain Standards<br/>• Tripartite panel archetypes (CFP, Actuary, Advocate)<br/>• Sovereign statutory gazette interest rates (SSA 8.2%, SCSS 8.2%)<br/>• Section 80C & 10(10D) tax exemption rules"]
    Tier3["Tier 3: Synthetic-Data Findings<br/>• 177 simulated citizen profiles across 11 cohorts<br/>• Simplex weight perturbations (±10%, ±20%)<br/>• Candidate removal stress tests"]
    Tier4["Tier 4: Unverified Hypotheses & Out-of-Scope Concepts<br/>• Real-time biometric cognitive load adaptation<br/>• Machine-learned dynamic threshold tuning in production<br/>• Citizen behavioral friction in live post office counters"]
```

### 2.1 Tier 1: Experimentally Established Results
- Exact runtimes: WSM (1.83 ms), Direct TOPSIS (3.63 ms), AHP-TOPSIS (3.83 ms), PROMETHEE II (22.87 ms), ELECTRE III (69.74 ms).
- Exact rank reversal rates upon removing lowest alternative: WSM (0.0%), Direct TOPSIS (0.0%), ELECTRE III (5.08%), PROMETHEE II (9.04%), AHP-TOPSIS (37.29%).
- Statistical significance tests: Paired t-tests confirming AHP-derived weights do not provide statistically significant improvements over direct user weights ($p > 0.05$).

### 2.2 Tier 2: Expert Domain Standards
- Statutory eligibility boundaries (e.g. SCSS strictly requires age $\ge 60$; SSA strictly requires girl child age $\le 10$).
- Section 80C annual deduction limits (₹1,50,000 maximum).
- Sovereign safety backing: all 27 schemes carry equal 100.0 sovereign guarantee backed by the Consolidated Fund of India.

### 2.3 Tier 3: Synthetic-Data Findings
- The 177 scenarios represent synthetic citizen profiles generated to span realistic demographic, financial, and constraint boundaries. While statistically rigorous, they represent simulated citizens rather than an empirical survey of live postal branch patrons.

### 2.4 Tier 4: Unverified Hypotheses
- Hypotheses regarding dynamic user threshold adjustments during interactive chatting, or automated machine-learned preference prediction from browsing behavior, are unverified and excluded from the production recommendation contract.

---

## 3. Known Methodological Limitations

1. **Linear Compensability in WSM**: Simple Additive Weighting assumes that an alternative with severe deficiencies in one dimension (e.g. terrible liquidity) can fully compensate by scoring highly in another dimension (e.g. return). In the DakNivesh production engine, this risk is mitigated by upstream statutory eligibility and financial feasibility filters.
2. **Cognitive Burden of AHP**: Although AHP provides mathematical consistency checks ($CR \le 0.10$), asking an ordinary citizen to evaluate 21 pairwise comparisons across 7 criteria introduces unacceptable cognitive fatigue on mobile interfaces.
3. **Threshold Calibration in Outranking Methods**: PROMETHEE II and ELECTRE III require subjective calibration of indifference ($q$), preference ($p$), and veto ($v$) thresholds. While calibrated sensibly to $5\%$, $20\%$, and $50\%$ on $[0, 100]$ scales, shifts in these thresholds can alter the distillation structure.
4. **Context Dependency in TOPSIS**: Vector normalization makes TOPSIS relative to the candidate pool. However, because post office schemes operate within bounded statutory ranges, empirical rank reversal remained 0.00% under lowest alternative removal.
