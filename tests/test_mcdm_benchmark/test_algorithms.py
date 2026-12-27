"""
Comprehensive Unit Tests for the 5 Benchmark MCDM Algorithms:
A1 (WSM), A2 (Direct TOPSIS), A3 (AHP-TOPSIS), A4 (PROMETHEE II), A5 (ELECTRE III).
"""
import pytest
from src.dak_nivesh.mcdm_benchmark.common import (
    MCDMInputMatrix,
    CriterionConfig,
    CriterionDirection,
)
from src.dak_nivesh.mcdm_benchmark.algorithms import (
    WSMSolver,
    TOPSISSolver,
    AHPTOPSISSolver,
    PROMETHEEIISolver,
    ELECTREIIISolver,
)


@pytest.fixture
def sample_decision_matrix():
    """Standard 4-alternative, 3-criterion decision matrix."""
    return MCDMInputMatrix(
        candidate_ids=["SCHEME_A", "SCHEME_B", "SCHEME_C", "SCHEME_D"],
        candidate_names={
            "SCHEME_A": "Scheme A (High Return)",
            "SCHEME_B": "Scheme B (High Liquidity)",
            "SCHEME_C": "Scheme C (Balanced)",
            "SCHEME_D": "Scheme D (Tax Saver)",
        },
        criteria_keys=["RETURN", "LIQUIDITY", "TAX_BENEFIT"],
        scores={
            "SCHEME_A": {"RETURN": 95.0, "LIQUIDITY": 40.0, "TAX_BENEFIT": 20.0},
            "SCHEME_B": {"RETURN": 45.0, "LIQUIDITY": 95.0, "TAX_BENEFIT": 10.0},
            "SCHEME_C": {"RETURN": 75.0, "LIQUIDITY": 70.0, "TAX_BENEFIT": 60.0},
            "SCHEME_D": {"RETURN": 60.0, "LIQUIDITY": 30.0, "TAX_BENEFIT": 100.0},
        },
        weights={"RETURN": 0.50, "LIQUIDITY": 0.30, "TAX_BENEFIT": 0.20},
        criteria_configs={
            "RETURN": CriterionConfig("RETURN", "Return", CriterionDirection.BENEFIT, 5.0, 20.0, 50.0),
            "LIQUIDITY": CriterionConfig("LIQUIDITY", "Liquidity", CriterionDirection.BENEFIT, 5.0, 20.0, 50.0),
            "TAX_BENEFIT": CriterionConfig("TAX_BENEFIT", "Tax Benefit", CriterionDirection.BENEFIT, 5.0, 20.0, 50.0),
        },
    )


def test_wsm_solver_execution(sample_decision_matrix):
    solver = WSMSolver()
    res = solver.execute(sample_decision_matrix)
    assert res.algorithm_key == "A1_WSM"
    assert len(res.ranked_alternatives) == 4
    # All ranks 1..4 present
    ranks = [alt.rank for alt in res.ranked_alternatives]
    assert ranks == [1, 2, 3, 4]
    # Check that score is bounded [0, 100]
    for alt in res.ranked_alternatives:
        assert 0.0 <= alt.score <= 100.0
        assert len(alt.criterion_contributions) == 3


def test_topsis_solver_execution(sample_decision_matrix):
    solver = TOPSISSolver()
    res = solver.execute(sample_decision_matrix)
    assert res.algorithm_key == "A2_DIRECT_TOPSIS"
    assert len(res.ranked_alternatives) == 4
    ranks = [alt.rank for alt in res.ranked_alternatives]
    assert ranks == [1, 2, 3, 4]
    for alt in res.ranked_alternatives:
        assert 0.0 <= alt.score <= 100.0
        assert 0.0 <= alt.raw_metric <= 1.0  # Closeness C_i


def test_ahp_topsis_solver_execution(sample_decision_matrix):
    solver = AHPTOPSISSolver()
    res = solver.execute(sample_decision_matrix)
    assert res.algorithm_key == "A3_AHP_TOPSIS"
    assert len(res.ranked_alternatives) == 4
    assert "ahp_consistency_ratio" in res.metadata
    assert res.metadata["ahp_is_consistent"] is True


def test_promethee_ii_solver_execution(sample_decision_matrix):
    solver = PROMETHEEIISolver()
    res = solver.execute(sample_decision_matrix)
    assert res.algorithm_key == "A4_PROMETHEE_II"
    assert len(res.ranked_alternatives) == 4
    ranks = [alt.rank for alt in res.ranked_alternatives]
    assert ranks == [1, 2, 3, 4]
    for alt in res.ranked_alternatives:
        assert -1.0 <= alt.raw_metric <= 1.0  # Net Phi
        assert 0.0 <= alt.score <= 100.0
        assert "phi_plus" in alt.extra_details
        assert "phi_minus" in alt.extra_details


def test_electre_iii_solver_execution(sample_decision_matrix):
    solver = ELECTREIIISolver()
    res = solver.execute(sample_decision_matrix)
    assert res.algorithm_key == "A5_ELECTRE_III"
    assert len(res.ranked_alternatives) == 4
    ranks = [alt.rank for alt in res.ranked_alternatives]
    assert ranks == [1, 2, 3, 4]
    assert "incomparability_count" in res.metadata
    for alt in res.ranked_alternatives:
        assert 0.0 <= alt.score <= 100.0
        assert "descending_rank" in alt.extra_details
        assert "ascending_rank" in alt.extra_details


def test_single_candidate_edge_case():
    single_mat = MCDMInputMatrix(
        candidate_ids=["SCHEME_ONLY"],
        candidate_names={"SCHEME_ONLY": "Only Scheme"},
        criteria_keys=["RETURN"],
        scores={"SCHEME_ONLY": {"RETURN": 80.0}},
        weights={"RETURN": 1.0},
    )
    for solver in [WSMSolver(), TOPSISSolver(), AHPTOPSISSolver(), PROMETHEEIISolver(), ELECTREIIISolver()]:
        res = solver.execute(single_mat)
        assert len(res.ranked_alternatives) == 1
        assert res.ranked_alternatives[0].rank == 1
        assert res.ranked_alternatives[0].scheme_id == "SCHEME_ONLY"
