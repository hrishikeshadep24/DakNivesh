# DakNivesh Dataset Integrity & Scenario Verification Audit

## 1. Forensic Summary & Dataset Verification

During the forensic audit of the benchmark scenario catalog, a file naming discrepancy was investigated:
- The dataset file in `research_results/mcdm_benchmark/` was named **`benchmark_175_scenarios.csv`** and **`benchmark_175_scenarios.json`**.
- The published research report claimed an evaluation across **177 citizen scenarios**.

### 1.1 Forensic Findings on Record Count
An automated record-by-record inspection of both `benchmark_175_scenarios.csv` and `benchmark_175_scenarios.json` was conducted:
- **Actual JSON Record Count**: **177 objects**
- **Actual CSV Row Count (excluding header)**: **177 rows**
- **Scenario ID Range**: `BM_SCEN_001` through `BM_SCEN_177`
- **Duplicate Records**: **0** (All 177 Scenario IDs are strictly unique)
- **Missing Records**: **0** (Continuous integer sequence from 1 to 177)
- **Null / Corrupt Fields**: **0** (All fields validated against the `BenchmarkScenario` schema)

### 1.2 Root Cause of the Discrepancy
In `src/dak_nivesh/mcdm_benchmark/dataset/generator.py`, the scenario generation cohort table was defined as:
```python
COHORTS = [
    ("YOUNG_ACCUMULATOR", 16),
    ("MIDDLE_AGED_BALANCED", 16),
    ("PRE_RETIREE", 16),
    ("SENIOR_REGULAR_INCOME", 16),
    ("PARENT_GIRL_CHILD", 16),
    ("PARENT_GENERAL_CHILD", 16),
    ("RURAL_CITIZEN", 16),
    ("LIQUIDITY_EMERGENCY", 16),
    ("TAX_SAVER_80C", 16),
    ("CONFLICTING_PRIORITIES", 17),  # 17 scenarios
    ("BOUNDARY_EDGE_CASES", 16),
]
```
The sum of counts is:
$$16 \times 10 + 17 = 177 \text{ scenarios}$$
The developer intended to generate approximately 175 scenarios (comfortably exceeding the research mandate of $\ge 170$). However, when setting the cohort counts, `CONFLICTING_PRIORITIES` was allocated 17 scenarios, resulting in a total of 177. The developer hardcoded the export filenames as `benchmark_175_scenarios.csv` and `benchmark_175_scenarios.json` while executing the experiments on the full 177 generated instances.

---

## 2. Verified Cohort Distribution

The 177 verified scenarios are distributed across the 11 cohorts as follows:

| Cohort Key | Demographic / Financial Target | Age Range | Scenario Count | Percentage |
| :--- | :--- | :---: | :---: | :---: |
| `YOUNG_ACCUMULATOR` | Long-term capital growth; early career earners | 21 – 29 | 16 | 9.04% |
| `MIDDLE_AGED_BALANCED` | Balanced tax-saving and family protection | 32 – 48 | 16 | 9.04% |
| `PRE_RETIREE` | Capital preservation ahead of superannuation | 50 – 59 | 16 | 9.04% |
| `SENIOR_REGULAR_INCOME`| Guaranteed regular quarterly/monthly cash flow | 60 – 78 | 16 | 9.04% |
| `PARENT_GIRL_CHILD` | Higher education accumulation for girl child $\le 10$ | 28 – 42 | 16 | 9.04% |
| `PARENT_GENERAL_CHILD` | Higher education accumulation for male / older child | 30 – 45 | 16 | 9.04% |
| `RURAL_CITIZEN` | Low-premium, high-bonus life cover (RPLI eligible) | 22 – 52 | 16 | 9.04% |
| `LIQUIDITY_EMERGENCY` | Immediate access emergency buffers ($< 1$ year) | 24 – 55 | 16 | 9.04% |
| `TAX_SAVER_80C` | Maximizing Section 80C deduction (₹1.5L cap) | 26 – 50 | 16 | 9.04% |
| `CONFLICTING_PRIORITIES`| Simultaneous high return, high liquidity, and tax saving | 28 – 55 | 17 | 9.60% |
| `BOUNDARY_EDGE_CASES` | Statutory threshold boundaries (Ages 18, 59, 60, GC 10/11) | 18 – 60 | 16 | 9.04% |
| **TOTAL** | **Comprehensive Population Coverage** | **18 – 78** | **177** | **100.00%** |

---

## 3. Dataset Snapshot Harmonization & Audit Action

To resolve the naming ambiguity while maintaining strict backward compatibility and evidence immutability:
1. The original files (`benchmark_175_scenarios.csv` and `benchmark_175_scenarios.json`) are preserved byte-for-byte in `research_results/mcdm_benchmark/audit_v2/original_snapshot/`.
2. In `research_results/mcdm_benchmark/audit_v2/`, canonical copies named **`benchmark_177_scenarios.csv`** and **`benchmark_177_scenarios.json`** have been generated.
3. Both files share identical SHA-256 data payloads with the 177 validated scenario instances.
4. An immutable manifest `AUDIT_MANIFEST.json` records the checksums and verifies dataset invariance across all experiments.
