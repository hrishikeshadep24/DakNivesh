"""
Unit Tests for Benchmark Matrix Builder and Experiment Runners.
"""
import pytest
from src.dak_nivesh.mcdm_benchmark.dataset.generator import generate_benchmark_scenarios
from src.dak_nivesh.mcdm_benchmark.experiments.matrix_builder import BenchmarkMatrixBuilder
from src.dak_nivesh.mcdm_benchmark.experiments.experiment_a import ExperimentARunner
from src.dak_nivesh.mcdm_benchmark.experiments.experiment_b import ExperimentBRunner


@pytest.fixture(scope="module")
def sample_scenarios():
    scenarios = generate_benchmark_scenarios(seed=42)
    return scenarios[:5]  # Test on first 5 scenarios for fast regression check


def test_matrix_builder_generates_valid_matrix(sample_scenarios):
    builder = BenchmarkMatrixBuilder()
    sc = sample_scenarios[0]
    mat = builder.build_matrix(sc)
    mat.validate()
    assert len(mat.candidate_ids) > 0
    assert len(mat.criteria_keys) == 7
    assert abs(sum(mat.weights.values()) - 1.0) < 1e-4
    for cid in mat.candidate_ids:
        for k in mat.criteria_keys:
            assert cid in mat.scores
            assert k in mat.scores[cid]
            assert 0.0 <= mat.scores[cid][k] <= 100.0


def test_experiment_a_runs_on_sample(sample_scenarios):
    builder = BenchmarkMatrixBuilder()
    runner = ExperimentARunner(builder)
    res = runner.run(sample_scenarios)
    assert len(res["summaries"]) == 5
    for s in res["summaries"]:
        assert 0.0 <= s.composite_score_out_of_100 <= 100.0
        assert s.sample_size == 5


def test_experiment_b_runs_on_sample(sample_scenarios):
    builder = BenchmarkMatrixBuilder()
    runner = ExperimentBRunner(builder)
    res = runner.run(sample_scenarios)
    assert len(res["summaries"]) == 4
    for s in res["summaries"]:
        assert 0.0 <= s.composite_score_out_of_100 <= 100.0
