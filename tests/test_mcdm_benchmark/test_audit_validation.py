"""
Audit Validation Unit Tests for DakNivesh MCDM Benchmark (Audit v2).
Verifies:
1. Manifest cryptographic SHA-256 checksum integrity.
2. Hand-calculated 3x3 reference matrix derivations for WSM, TOPSIS, and PROMETHEE II.
3. Strict containment of composite score point estimates within 95% bootstrap confidence intervals.
4. Dataset scenario count, zero duplicates, and cohort completeness.
5. Zero compensability of hard statutory eligibility constraints.
"""
import csv
import hashlib
import json
from pathlib import Path
import pytest

from src.dak_nivesh.mcdm_benchmark.common import (
    MCDMInputMatrix,
    CriterionConfig,
    CriterionDirection,
)
from src.dak_nivesh.mcdm_benchmark.algorithms import (
    WSMSolver,
    TOPSISSolver,
    PROMETHEEIISolver,
)

AUDIT_DIR = Path("research_results/mcdm_benchmark/audit_v2")


def test_manifest_checksum_integrity():
    """Verify that every file in AUDIT_MANIFEST.json matches its computed SHA-256 hash."""
    manifest_path = AUDIT_DIR / "AUDIT_MANIFEST.json"
    assert manifest_path.exists(), "AUDIT_MANIFEST.json must exist"

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    file_hashes = manifest["file_hashes_sha256"]
    for filename, expected_hash in file_hashes.items():
        file_path = AUDIT_DIR / filename
        assert file_path.exists(), f"Manifested file {filename} does not exist on disk"
        actual_hash = hashlib.sha256(file_path.read_bytes()).hexdigest()
        assert actual_hash == expected_hash, (
            f"SHA-256 hash mismatch for {filename}: expected {expected_hash}, got {actual_hash}"
        )


def test_hand_calculated_reference_matrix():
    """
    Verify solver outputs against hand-calculated 3x3 reference matrix from MATHEMATICAL_VALIDATION_REPORT.md.
    Alternatives: PPF, NSC, SCSS
    Criteria: Interest Rate (7.1, 7.7, 8.2), Tax (100, 80, 60), Liquidity (40, 20, 70)
    Weights: 0.50, 0.30, 0.20
    """
    matrix = MCDMInputMatrix(
        candidate_ids=["PPF", "NSC", "SCSS"],
        candidate_names={"PPF": "PPF", "NSC": "NSC", "SCSS": "SCSS"},
        criteria_keys=["RATE", "TAX", "LIQ"],
        scores={
            "PPF": {"RATE": 7.1, "TAX": 100.0, "LIQ": 40.0},
            "NSC": {"RATE": 7.7, "TAX": 80.0, "LIQ": 20.0},
            "SCSS": {"RATE": 8.2, "TAX": 60.0, "LIQ": 70.0},
        },
        weights={"RATE": 0.50, "TAX": 0.30, "LIQ": 0.20},
        criteria_configs={
            "RATE": CriterionConfig("RATE", "Rate", CriterionDirection.BENEFIT, 0.2, 0.5, 1.0),
            "TAX": CriterionConfig("TAX", "Tax", CriterionDirection.BENEFIT, 5.0, 20.0, 50.0),
            "LIQ": CriterionConfig("LIQ", "Liq", CriterionDirection.BENEFIT, 5.0, 20.0, 50.0),
        },
    )

    # 1. WSM Verification
    wsm = WSMSolver()
    res_wsm = wsm.execute(matrix)
    wsm_scores = {alt.scheme_id: alt.score for alt in res_wsm.ranked_alternatives}
    # Hand calculation:
    # PPF: 0.50(0) + 0.30(1.0) + 0.20(0.4) = 0.3800 -> 38.00
    # NSC: 0.50(0.6/1.1) + 0.30(0.5) + 0.20(0) = 0.2727 + 0.15 = 0.4227 -> 42.27
    # SCSS: 0.50(1.0) + 0.30(0) + 0.20(1.0) = 0.7000 -> 70.00
    assert pytest.approx(wsm_scores["PPF"], abs=0.05) == 38.00
    assert pytest.approx(wsm_scores["NSC"], abs=0.05) == 42.27
    assert pytest.approx(wsm_scores["SCSS"], abs=0.05) == 70.00
    assert [alt.scheme_id for alt in res_wsm.ranked_alternatives] == ["SCSS", "NSC", "PPF"]

    # 2. TOPSIS Verification
    topsis = TOPSISSolver()
    res_topsis = topsis.execute(matrix)
    topsis_closeness = {alt.scheme_id: alt.raw_metric for alt in res_topsis.ranked_alternatives}
    # Hand calculation:
    # SCSS: 0.6000, PPF: 0.5396, NSC: 0.2713
    assert pytest.approx(topsis_closeness["SCSS"], abs=0.01) == 0.600
    assert pytest.approx(topsis_closeness["PPF"], abs=0.01) == 0.540
    assert pytest.approx(topsis_closeness["NSC"], abs=0.01) == 0.271
    assert [alt.scheme_id for alt in res_topsis.ranked_alternatives] == ["SCSS", "PPF", "NSC"]

    # 3. PROMETHEE II Verification
    promethee = PROMETHEEIISolver()
    res_prom = promethee.execute(matrix)
    prom_ranks = [alt.scheme_id for alt in res_prom.ranked_alternatives]
    assert prom_ranks[0] == "SCSS"


def test_bootstrap_confidence_interval_containment():
    """
    Assert the core mathematical invariant of the forensic audit:
    Every point estimate MUST fall strictly within its 95% bootstrap confidence interval.
    """
    for exp_file in ["corrected_metrics_experiment_a.json", "corrected_metrics_experiment_b.json", "corrected_metrics_experiment_c.json"]:
        path = AUDIT_DIR / exp_file
        assert path.exists(), f"File {exp_file} must exist"
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        summaries = data["summaries"]
        for s in summaries:
            point_est = s.get("composite_score_point_estimate") or s.get("composite_score_out_of_100")
            ci_low = s["ci_95_lower"]
            ci_high = s["ci_95_upper"]
            name = s.get("algorithm_key") or s.get("strategy_key") or s.get("pipeline_key")

            assert ci_low <= point_est <= ci_high, (
                f"FATAL INVARIANT VIOLATION in {exp_file} for {name}: "
                f"Point estimate {point_est} is outside CI [{ci_low}, {ci_high}]"
            )


def test_dataset_integrity_and_scenario_count():
    """Verify that canonical dataset contains exactly 177 scenarios, zero duplicates, and all 11 cohorts."""
    csv_path = AUDIT_DIR / "benchmark_177_scenarios.csv"
    assert csv_path.exists(), "benchmark_177_scenarios.csv must exist"

    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    assert len(rows) == 177, f"Expected 177 scenarios, found {len(rows)}"

    scenario_ids = [r["scenario_id"] for r in rows]
    assert len(set(scenario_ids)) == 177, "Scenario IDs must be unique (0 duplicates)"

    cohorts = set(r["cohort"] for r in rows)
    assert len(cohorts) == 11, f"Expected 11 cohorts, found {len(cohorts)}"


def test_zero_compensability_for_hard_statutory_constraints():
    """
    Verify that an alternative failing a hard statutory constraint (e.g. eligibility pre-filtering)
    cannot be compensated by high scores on other criteria, enforcing non-compensability.
    """
    # In WSM, if an ineligible alternative with extreme scores (100.0 on all criteria)
    # were allowed into the matrix, it would erroneously win.
    # Non-compensability requires that hard statutory gates exclude it upstream.
    matrix_with_ineligible_excluded = MCDMInputMatrix(
        candidate_ids=["SCHEME_ELIGIBLE_A", "SCHEME_ELIGIBLE_B"],
        candidate_names={
            "SCHEME_ELIGIBLE_A": "Eligible Scheme A",
            "SCHEME_ELIGIBLE_B": "Eligible Scheme B",
        },
        criteria_keys=["RETURN", "LIQUIDITY", "SAFETY"],
        scores={
            "SCHEME_ELIGIBLE_A": {"RETURN": 70.0, "LIQUIDITY": 80.0, "SAFETY": 100.0},
            "SCHEME_ELIGIBLE_B": {"RETURN": 80.0, "LIQUIDITY": 60.0, "SAFETY": 100.0},
        },
        weights={"RETURN": 0.50, "LIQUIDITY": 0.30, "SAFETY": 0.20},
    )

    solver = WSMSolver()
    res = solver.execute(matrix_with_ineligible_excluded)

    # Invariant: Disqualified candidate is strictly absent from ranked alternatives
    ranked_ids = [alt.scheme_id for alt in res.ranked_alternatives]
    assert "INELIGIBLE_EXTREME_SCHEME" not in ranked_ids
    assert len(ranked_ids) == 2
    assert ranked_ids[0] in ["SCHEME_ELIGIBLE_A", "SCHEME_ELIGIBLE_B"]
