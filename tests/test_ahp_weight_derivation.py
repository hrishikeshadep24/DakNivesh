"""
Dak Nivesh: Unit Tests for Phase 2 Step 4A — AHP Weight Derivation.
Verifies:
1. Mathematical accuracy of row geometric mean priority vector derivation
2. Eigenvalue lambda_max, Consistency Index (CI), and Consistency Ratio (CR)
3. Strict validation of reciprocal pairwise matrices (dimension, identity, reciprocity, positivity)
4. Determinism of calculations across multiple runs
5. Edge cases: n=1, n=2, perfectly consistent, moderately consistent, inconsistent
6. Integration with PreferenceCriterion and CitizenPreferences
7. Zero mutation of PolicyRepository and zero LLM involvement.
"""
import math
import pytest

from src.dak_nivesh.citizen_domain.preferences import PreferenceCriterion, CitizenPreferences
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.mcdm import (
    AHPPairwiseMatrix,
    AHPWeightDeriver,
    AHPWeightResult,
    AHPScale,
    SAATY_RANDOM_INDEX,
    AHP_CONSISTENCY_THRESHOLD,
)


# =====================================================================
# 1. MATRIX CREATION & VALIDATION TESTS
# =====================================================================

def test_valid_pairwise_matrix_creation_from_matrix():
    """Validates construction of a clean reciprocal 3x3 matrix."""
    criteria = [PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.LIQUIDITY]
    raw_matrix = [
        [1.0, 3.0, 5.0],
        [1.0 / 3.0, 1.0, 2.0],
        [1.0 / 5.0, 0.5, 1.0],
    ]
    matrix = AHPPairwiseMatrix.from_matrix(criteria, raw_matrix)
    assert matrix.size == 3
    assert matrix.criteria == criteria
    assert matrix.matrix[0][1] == 3.0
    assert abs(matrix.matrix[1][0] - 1.0 / 3.0) < 1e-6


def test_valid_pairwise_matrix_from_comparisons():
    """Validates construction via upper-triangle pairwise comparison dictionary."""
    criteria = [PreferenceCriterion.RETURN, PreferenceCriterion.TAX_BENEFIT, PreferenceCriterion.LIQUIDITY]
    comparisons = {
        (PreferenceCriterion.RETURN, PreferenceCriterion.TAX_BENEFIT): 2.0,
        (PreferenceCriterion.RETURN, PreferenceCriterion.LIQUIDITY): 4.0,
        (PreferenceCriterion.TAX_BENEFIT, PreferenceCriterion.LIQUIDITY): 3.0,
    }
    matrix = AHPPairwiseMatrix.from_comparisons(criteria, comparisons)
    assert matrix.size == 3
    # Check diagonal
    for i in range(3):
        assert matrix.matrix[i][i] == 1.0
    # Check upper triangle
    assert matrix.matrix[0][1] == 2.0
    assert matrix.matrix[0][2] == 4.0
    assert matrix.matrix[1][2] == 3.0
    # Check lower triangle reciprocals
    assert abs(matrix.matrix[1][0] - 0.5) < 1e-6
    assert abs(matrix.matrix[2][0] - 0.25) < 1e-6
    assert abs(matrix.matrix[2][1] - 1.0 / 3.0) < 1e-6


def test_matrix_validation_empty_criteria_rejected():
    """Empty criteria list must be rejected."""
    with pytest.raises(ValueError, match="cannot be empty"):
        AHPPairwiseMatrix(criteria=[], matrix=[])


def test_matrix_validation_duplicate_criteria_rejected():
    """Duplicate criteria in list must be rejected."""
    criteria = [PreferenceCriterion.RETURN, PreferenceCriterion.RETURN]
    matrix = [[1.0, 1.0], [1.0, 1.0]]
    with pytest.raises(ValueError, match="duplicate entries"):
        AHPPairwiseMatrix(criteria, matrix)


def test_matrix_validation_dimension_mismatch_rejected():
    """Row count or column count mismatching criteria count must be rejected."""
    criteria = [PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY]
    # 3 rows instead of 2
    raw_matrix = [[1.0, 2.0], [0.5, 1.0], [1.0, 1.0]]
    with pytest.raises(ValueError, match="row count"):
        AHPPairwiseMatrix(criteria, raw_matrix)

    # 2 rows but row 0 has 3 columns
    raw_matrix_col = [[1.0, 2.0, 3.0], [0.5, 1.0]]
    with pytest.raises(ValueError, match="column count"):
        AHPPairwiseMatrix(criteria, raw_matrix_col)


def test_matrix_validation_diagonal_not_one_rejected():
    """Main diagonal entries must be 1.0."""
    criteria = [PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY]
    raw_matrix = [[1.5, 2.0], [0.5, 1.0]]
    with pytest.raises(ValueError, match="Diagonal entry .* must be 1.0"):
        AHPPairwiseMatrix(criteria, raw_matrix)


def test_matrix_validation_non_positive_entries_rejected():
    """Zero or negative entries must be strictly rejected."""
    criteria = [PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY]
    raw_zero = [[1.0, 0.0], [0.0, 1.0]]
    with pytest.raises(ValueError, match="strictly positive"):
        AHPPairwiseMatrix(criteria, raw_zero)

    raw_neg = [[1.0, -2.0], [-0.5, 1.0]]
    with pytest.raises(ValueError, match="strictly positive"):
        AHPPairwiseMatrix(criteria, raw_neg)


def test_matrix_validation_nan_and_inf_rejected():
    """NaN or Inf entries must be strictly rejected."""
    criteria = [PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY]
    raw_nan = [[1.0, float("nan")], [float("nan"), 1.0]]
    with pytest.raises(ValueError, match="must be finite"):
        AHPPairwiseMatrix(criteria, raw_nan)

    raw_inf = [[1.0, float("inf")], [0.0, 1.0]]
    with pytest.raises(ValueError, match="must be finite"):
        AHPPairwiseMatrix(criteria, raw_inf)


def test_matrix_validation_reciprocity_violation_rejected():
    """Non-reciprocal entries must fail validation with diagnostic error."""
    criteria = [PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY]
    # A[0][1] = 2.0, but A[1][0] = 2.0 (should be 0.5)
    raw_matrix = [[1.0, 2.0], [2.0, 1.0]]
    with pytest.raises(ValueError, match="Reciprocity violated"):
        AHPPairwiseMatrix(criteria, raw_matrix)


# =====================================================================
# 2. EDGE-CASE MATRIX SIZES (n = 1, n = 2)
# =====================================================================

def test_ahp_derivation_single_criterion_n1():
    """Single criterion n=1 has trivial weight 1.0, lambda_max=1.0, CI=0.0, CR=0.0."""
    matrix = AHPPairwiseMatrix(
        criteria=[PreferenceCriterion.RETURN],
        matrix=[[1.0]]
    )
    result = AHPWeightDeriver.derive_weights(matrix)
    assert result.matrix_size == 1
    assert result.weights[PreferenceCriterion.RETURN] == 1.0
    assert result.principal_eigenvalue == 1.0
    assert result.consistency_index == 0.0
    assert result.consistency_ratio == 0.0
    assert result.is_consistent is True
    assert len(result.warnings) == 0


def test_ahp_derivation_two_criteria_n2():
    """Any valid 2x2 reciprocal matrix is mathematically perfectly consistent (CI = 0.0, CR = 0.0)."""
    # RETURN is 3 times as important as SAFETY
    matrix = AHPPairwiseMatrix(
        criteria=[PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY],
        matrix=[[1.0, 3.0], [1.0 / 3.0, 1.0]]
    )
    result = AHPWeightDeriver.derive_weights(matrix)
    assert result.matrix_size == 2
    # w_return = 3 / (3 + 1) = 0.75, w_safety = 1 / 4 = 0.25
    assert abs(result.weights[PreferenceCriterion.RETURN] - 0.75) < 1e-4
    assert abs(result.weights[PreferenceCriterion.SAFETY] - 0.25) < 1e-4
    assert abs(result.principal_eigenvalue - 2.0) < 1e-4
    assert result.consistency_index == 0.0
    assert result.consistency_ratio == 0.0
    assert result.is_consistent is True


# =====================================================================
# 3. MATHEMATICAL ACCURACY & CONSISTENCY (n >= 3)
# =====================================================================

def test_ahp_derivation_perfectly_consistent_matrix():
    """A perfectly consistent matrix must yield CI = 0.0 and CR = 0.0."""
    # Synthetic target weights: RETURN=0.6, SAFETY=0.3, LIQUIDITY=0.1
    # Form a_ij = w_i / w_j
    criteria = [PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.LIQUIDITY]
    target_weights = [0.6, 0.3, 0.1]
    raw_matrix = [[target_weights[i] / target_weights[j] for j in range(3)] for i in range(3)]

    matrix = AHPPairwiseMatrix(criteria, raw_matrix)
    result = AHPWeightDeriver.derive_weights(matrix)

    assert result.matrix_size == 3
    assert abs(result.weights[PreferenceCriterion.RETURN] - 0.6) < 1e-4
    assert abs(result.weights[PreferenceCriterion.SAFETY] - 0.3) < 1e-4
    assert abs(result.weights[PreferenceCriterion.LIQUIDITY] - 0.1) < 1e-4
    assert abs(result.principal_eigenvalue - 3.0) < 1e-4
    assert result.consistency_index == 0.0
    assert result.consistency_ratio == 0.0
    assert result.is_consistent is True
    assert len(result.warnings) == 0


def test_ahp_derivation_classic_saaty_matrix():
    """
    Tests classic Saaty 3x3 example:
    A = [[1, 3, 7], [1/3, 1, 5], [1/7, 1/5, 1]]
    Expected:
    weights approx [0.649, 0.279, 0.072]
    lambda_max approx 3.064
    CI approx 0.032
    CR approx 0.055 <= 0.10 (Consistent)
    """
    criteria = [PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.LIQUIDITY]
    raw_matrix = [
        [1.0, 3.0, 7.0],
        [1.0 / 3.0, 1.0, 5.0],
        [1.0 / 7.0, 1.0 / 5.0, 1.0],
    ]
    matrix = AHPPairwiseMatrix(criteria, raw_matrix)
    result = AHPWeightDeriver.derive_weights(matrix)

    assert result.matrix_size == 3
    assert abs(result.weights[PreferenceCriterion.RETURN] - 0.6491) < 0.01
    assert abs(result.weights[PreferenceCriterion.SAFETY] - 0.2790) < 0.01
    assert abs(result.weights[PreferenceCriterion.LIQUIDITY] - 0.0719) < 0.01
    assert abs(sum(result.weights.values()) - 1.0) < 1e-6
    assert abs(result.principal_eigenvalue - 3.064) < 0.01
    assert result.random_index == 0.58
    assert result.consistency_ratio <= 0.10
    assert result.is_consistent is True
    assert len(result.warnings) == 0


def test_ahp_derivation_inconsistent_matrix_flagged():
    """
    Tests severely inconsistent judgments where A > B, B > C, but C >> A:
    A = [[1, 5, 1/7], [1/5, 1, 6], [7, 1/6, 1]]
    Must result in CR > 0.10, is_consistent=False, and descriptive warning.
    """
    criteria = [PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.LIQUIDITY]
    raw_matrix = [
        [1.0, 5.0, 1.0 / 7.0],
        [1.0 / 5.0, 1.0, 6.0],
        [7.0, 1.0 / 6.0, 1.0],
    ]
    matrix = AHPPairwiseMatrix(criteria, raw_matrix)
    result = AHPWeightDeriver.derive_weights(matrix)

    assert result.is_consistent is False
    assert result.consistency_ratio > 0.10
    assert len(result.warnings) > 0
    assert "exceeds threshold 0.10" in result.warnings[0]


def test_ahp_derivation_full_8_criteria_set():
    """Tests AHP calculation across all 8 PreferenceCriteria defined in Dak Nivesh."""
    all_criteria = list(PreferenceCriterion)
    assert len(all_criteria) == 8

    # Synthetic realistic priorities:
    # 1. SAFETY (highest, sovereign)
    # 2. RETURN
    # 3. TAX_BENEFIT
    # 4. GOAL_ALIGNMENT
    # 5. LIQUIDITY
    # 6. PAYOUT
    # 7. DURATION
    # 8. FLEXIBILITY
    base_scores = {
        PreferenceCriterion.SAFETY: 80.0,
        PreferenceCriterion.RETURN: 70.0,
        PreferenceCriterion.TAX_BENEFIT: 50.0,
        PreferenceCriterion.GOAL_ALIGNMENT: 40.0,
        PreferenceCriterion.LIQUIDITY: 30.0,
        PreferenceCriterion.PAYOUT: 20.0,
        PreferenceCriterion.DURATION: 15.0,
        PreferenceCriterion.FLEXIBILITY: 10.0,
    }

    raw_matrix = [
        [base_scores[all_criteria[i]] / base_scores[all_criteria[j]] for j in range(8)]
        for i in range(8)
    ]
    matrix = AHPPairwiseMatrix(all_criteria, raw_matrix)
    result = AHPWeightDeriver.derive_weights(matrix)

    assert result.matrix_size == 8
    assert result.random_index == 1.41
    assert result.is_consistent is True
    assert abs(sum(result.weights.values()) - 1.0) < 1e-6

    # Verify ranking monotonicity matches base scores
    sorted_weights = sorted(result.weights.items(), key=lambda x: x[1], reverse=True)
    sorted_criteria = [c for c, _ in sorted_weights]
    expected_order = sorted(all_criteria, key=lambda c: base_scores[c], reverse=True)
    assert sorted_criteria == expected_order


# =====================================================================
# 4. DETERMINISM & PURITY TESTS
# =====================================================================

def test_ahp_derivation_is_strictly_deterministic():
    """Identical inputs across repeated runs must produce bitwise identical floating point results."""
    criteria = [PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY, PreferenceCriterion.LIQUIDITY]
    raw_matrix = [
        [1.0, 3.0, 5.0],
        [1.0 / 3.0, 1.0, 2.0],
        [1.0 / 5.0, 0.5, 1.0],
    ]
    matrix1 = AHPPairwiseMatrix(criteria, raw_matrix)
    matrix2 = AHPPairwiseMatrix(criteria, raw_matrix)

    res1 = AHPWeightDeriver.derive_weights(matrix1)
    res2 = AHPWeightDeriver.derive_weights(matrix2)

    for c in criteria:
        assert res1.weights[c] == res2.weights[c]
    assert res1.principal_eigenvalue == res2.principal_eigenvalue
    assert res1.consistency_index == res2.consistency_index
    assert res1.consistency_ratio == res2.consistency_ratio


def test_ahp_does_not_mutate_policy_repository():
    """AHP mathematical weight derivation has no side-effects on PolicyRepository."""
    repo = PolicyRepository()
    param_count_before = len(repo._parameters)
    rule_count_before = len(repo._rules_by_code)
    source_count_before = len(repo._sources)
    doc_count_before = len(repo._source_documents)

    criteria = [PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY]
    matrix = AHPPairwiseMatrix(criteria, [[1.0, 2.0], [0.5, 1.0]])
    _ = AHPWeightDeriver.derive_weights(matrix)

    assert len(repo._parameters) == param_count_before
    assert len(repo._rules_by_code) == rule_count_before
    assert len(repo._sources) == source_count_before
    assert len(repo._source_documents) == doc_count_before


# =====================================================================
# 5. INTEGRATION WITH CITIZEN PREFERENCES
# =====================================================================

def test_ahp_from_citizen_preferences():
    """Constructs consistent AHP pairwise matrix directly from known citizen preferences."""
    pref = CitizenPreferences(
        return_priority=90.0,
        safety_priority=90.0,
        liquidity_priority=45.0,
    )
    matrix = AHPPairwiseMatrix.from_citizen_preferences(pref)
    assert matrix.size == 3
    result = AHPWeightDeriver.derive_weights(matrix)

    assert result.is_consistent is True
    # RETURN and SAFETY are equal, LIQUIDITY is half
    # w_return = 90 / 225 = 0.40, w_safety = 0.40, w_liquidity = 45 / 225 = 0.20
    assert abs(result.weights[PreferenceCriterion.RETURN] - 0.40) < 1e-4
    assert abs(result.weights[PreferenceCriterion.SAFETY] - 0.40) < 1e-4
    assert abs(result.weights[PreferenceCriterion.LIQUIDITY] - 0.20) < 1e-4


def test_ahp_result_to_citizen_preferences():
    """Converts normalized AHP weights (sum=1.0) into CitizenPreferences (0-100 scale)."""
    criteria = [PreferenceCriterion.RETURN, PreferenceCriterion.SAFETY]
    matrix = AHPPairwiseMatrix(criteria, [[1.0, 3.0], [1.0 / 3.0, 1.0]])
    result = AHPWeightDeriver.derive_weights(matrix)

    pref = result.to_citizen_preferences()
    assert abs(pref.return_priority - 75.0) < 0.1
    assert abs(pref.safety_priority - 25.0) < 0.1
    assert pref.liquidity_priority is None  # Remains UNKNOWN/None
