# DakNivesh MCDM Benchmark: Reproducibility Guide & Execution Protocol
**Document ID:** REPRO-FREEZE-2026-V1  
**Classification:** Research Verification & Software Reproducibility  
**Date:** November 2026  
**Auditor:** Independent Research Auditor & Verification Engineer  

---

## 1. Reproducibility Standard & Environment Baseline

This document specifies the exact instructions, operating environment, fixed parameters, and terminal commands required to reproduce the comparative Multi-Criteria Decision-Making (MCDM) benchmark for DakNivesh from a clean repository clone.

### System & Toolchain Specification
* **Operating System:** Windows 11 / Windows Server (compatible with Linux x86_64 and macOS POSIX shells)
* **Python Version:** `3.13.2` (64-bit)
* **Core Scientific Dependencies:**
  * `numpy >= 2.4.0`
  * `scipy >= 1.16.3`
  * `pandas >= 2.3.3`
  * `pydantic >= 2.10.0`
  * `pytest >= 9.1.1`
* **Fixed Random Seed:** `42` (ensures identical synthetic scenario generation, weight simplex perturbation, and bootstrap sampling across runs)

---

## 2. Step-by-Step Reproduction Commands

From the root directory of the repository (`DakNivesh/`), execute the following commands in order:

### Step 1: Environment Verification
```powershell
# Confirm Python 3.13.2
python --version

# Verify dependencies
python -c "import numpy, scipy, pandas, pydantic, pytest; print('All core scientific dependencies verified.')"
```

### Step 2: Execute the Reconciled Forensic Benchmark Engine
This script regenerates the 177 benchmark scenarios, evaluates all 15 combined MCDM pipelines, computes 10,000 bootstrap resamples with replacement, conducts paired hypothesis tests (Student's t-test, Wilcoxon signed-rank), applies Holm-Bonferroni corrections, and logs all rank-reversal events:
```powershell
python -u scripts/run_final_mcdm_validation.py
```
*Expected Execution Duration:* Approximately 3 to 4 minutes.  
*Primary Outputs Generated in `research_results/mcdm_benchmark/final_validation/`:*
* `evidence_manifest.csv` — File size and SHA-256 hash inventory of all benchmark and solver files.
* `experiment_reconciliation.csv` — Reconciled comparison between Experiment A and Experiment C under a single unified formula.
* `corrected_algorithm_summary.csv` — Full performance rankings across all 15 pipelines.
* `paired_statistical_tests.csv` — Paired difference statistics, t-tests, Wilcoxon tests, and Cohen's $d_z$ vs production baseline (`DIRECT__A2_DIRECT_TOPSIS`).
* `holm_adjusted_results.csv` — Family-Wise Error Rate (FWER) adjusted significance thresholds.
* `rank_reversal_events.csv` — Granular event-by-event log of every rank reversal on alternative removal.
* `scenario_level_recomputed_results.csv` — 177 scenario rows $\times$ 15 pipeline columns of exact composite scores.
* `audit_findings.csv` — Structured registry of all investigated and resolved discrepancies.

### Step 3: Run the Complete Benchmark & Regression Test Suite
Execute the dedicated benchmark audit unit test suite:
```powershell
python -m pytest tests/test_mcdm_benchmark/ -v
```
*Expected Output:*
```text
collected 9 items
tests/test_mcdm_benchmark/test_algorithms.py::test_wsm_solver_execution PASSED
tests/test_mcdm_benchmark/test_algorithms.py::test_topsis_solver_execution PASSED
tests/test_mcdm_benchmark/test_algorithms.py::test_ahp_topsis_solver_execution PASSED
tests/test_mcdm_benchmark/test_algorithms.py::test_promethee_solver_execution PASSED
tests/test_mcdm_benchmark/test_algorithms.py::test_electre_solver_execution PASSED
tests/test_mcdm_benchmark/test_audit_validation.py::test_manifest_checksum_integrity PASSED
tests/test_mcdm_benchmark/test_audit_validation.py::test_hand_calculated_reference_matrix PASSED
tests/test_mcdm_benchmark/test_audit_validation.py::test_bootstrap_confidence_interval_containment PASSED
tests/test_mcdm_benchmark/test_audit_validation.py::test_dataset_integrity_and_scenario_count PASSED
============================== 9 passed ==============================
```

Execute the full regression test suite across the entire application:
```powershell
python -m pytest tests/ -q
```
*Expected Output:*
```text
824 passed in ~29s
```

---

## 3. Invariant Verifications

When reproducing results, the following mathematical invariants must hold strictly:
1. **Bootstrap Invariant:** For every pipeline $k$, $CI_{\text{lower}} \le \bar{S}_k \le CI_{\text{upper}}$.
2. **Reconciliation Invariant:** The score of `Experiment A WSM` must equal `Experiment C DIRECT__A1_WSM` ($77.65$), and `Experiment A TOPSIS` must equal `Experiment C DIRECT__A2_DIRECT_TOPSIS` ($76.16$).
3. **Dataset Invariant:** Exactly 177 scenario records across 11 cohorts with zero duplicate IDs.
4. **Deterministic Tie-Breaking:** All solvers implement secondary sort keys (`(-score, scheme_id)`), ensuring bit-level reproducibility regardless of OS thread scheduling.
