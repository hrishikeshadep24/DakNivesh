"""
Dak Nivesh MCDM: Analytic Hierarchy Process (AHP) Weight Derivation.
Provides rigorous mathematical implementation of:
- Reciprocal pairwise comparison matrix representation and validation
- Normalized priority vector derivation using the Row Geometric Mean Method (LLSM)
- Maximum eigenvalue (lambda_max) calculation
- Consistency Index (CI) and Consistency Ratio (CR) evaluation against Saaty standard RI
- Strict zero-inference validation and deterministic outputs without LLM dependencies.
"""
import math
from typing import Dict, List, Optional, Tuple

from src.dak_nivesh.citizen_domain.preferences import PreferenceCriterion, CitizenPreferences
from src.dak_nivesh.mcdm.ahp_models import (
    AHPWeightResult,
    SAATY_RANDOM_INDEX,
    AHP_CONSISTENCY_THRESHOLD,
)


class AHPPairwiseMatrix:
    """
    Represents an n x n reciprocal pairwise comparison matrix across PreferenceCriteria.
    Enforces strict mathematical reciprocity: A[i][j] * A[j][i] = 1.0 and A[i][i] = 1.0.
    """

    def __init__(
        self,
        criteria: List[PreferenceCriterion],
        matrix: List[List[float]],
        validate: bool = True,
        tolerance: float = 1e-4,
    ):
        self.criteria = list(criteria)
        self.matrix = [[float(val) for val in row] for row in matrix]
        self._criteria_idx = {c: idx for idx, c in enumerate(self.criteria)}

        if validate:
            self.validate(tolerance=tolerance)

    @property
    def size(self) -> int:
        """Matrix dimension n (number of criteria)."""
        return len(self.criteria)

    def validate(self, tolerance: float = 1e-4) -> None:
        """
        Validates the pairwise comparison matrix against fundamental AHP mathematical axioms:
        1. Dimension: Non-empty, square n x n matching criteria count.
        2. Uniqueness: Criteria list contains no duplicate entries.
        3. Positivity: All entries A[i][j] > 0 and finite (no NaN, inf, zero, or negative).
        4. Identity: Diagonal entries A[i][i] == 1.0.
        5. Reciprocity: A[i][j] * A[j][i] == 1.0 within numerical tolerance.
        """
        n = len(self.criteria)
        if n == 0:
            raise ValueError("AHP matrix cannot be empty; at least 1 criterion is required.")

        if len(set(self.criteria)) != n:
            raise ValueError(f"Criteria list contains duplicate entries: {self.criteria}")

        if len(self.matrix) != n:
            raise ValueError(
                f"Matrix row count ({len(self.matrix)}) does not match criteria count ({n})."
            )

        for i in range(n):
            row = self.matrix[i]
            if len(row) != n:
                raise ValueError(
                    f"Row {i} ({self.criteria[i]}) column count ({len(row)}) does not match criteria count ({n})."
                )

            for j in range(n):
                val = row[j]
                if val is None or math.isnan(val) or math.isinf(val):
                    raise ValueError(
                        f"Entry at ({self.criteria[i].value}, {self.criteria[j].value}) must be finite, got {val}."
                    )
                if val <= 0.0:
                    raise ValueError(
                        f"Entry at ({self.criteria[i].value}, {self.criteria[j].value}) must be strictly positive (> 0), got {val}."
                    )

                if i == j:
                    if abs(val - 1.0) > tolerance:
                        raise ValueError(
                            f"Diagonal entry at ({self.criteria[i].value}, {self.criteria[i].value}) must be 1.0, got {val}."
                        )
                else:
                    recip = self.matrix[j][i]
                    prod = val * recip
                    if abs(prod - 1.0) > tolerance:
                        raise ValueError(
                            f"Reciprocity violated for pair ({self.criteria[i].value}, {self.criteria[j].value}): "
                            f"A[{i}][{j}] = {val}, A[{j}][{i}] = {recip}, product = {prod:.6f} != 1.0."
                        )

    @classmethod
    def from_matrix(
        cls,
        criteria: List[PreferenceCriterion],
        matrix: List[List[float]],
        tolerance: float = 1e-4,
    ) -> "AHPPairwiseMatrix":
        """Factory constructor validating full square matrix."""
        return cls(criteria=criteria, matrix=matrix, validate=True, tolerance=tolerance)

    @classmethod
    def from_comparisons(
        cls,
        criteria: List[PreferenceCriterion],
        comparisons: Dict[Tuple[PreferenceCriterion, PreferenceCriterion], float],
        tolerance: float = 1e-4,
    ) -> "AHPPairwiseMatrix":
        """
        Constructs an n x n reciprocal matrix from pairwise ratio judgements.
        Automatically sets A[i][i] = 1.0 and generates reciprocals A[j][i] = 1.0 / A[i][j].
        """
        n = len(criteria)
        if n == 0:
            raise ValueError("Criteria list cannot be empty.")
        if len(set(criteria)) != n:
            raise ValueError(f"Criteria list contains duplicate entries: {criteria}")

        idx_map = {c: i for i, c in enumerate(criteria)}
        matrix = [[1.0] * n for _ in range(n)]

        for i in range(n):
            for j in range(i + 1, n):
                c_i = criteria[i]
                c_j = criteria[j]

                if (c_i, c_j) in comparisons:
                    val = float(comparisons[(c_i, c_j)])
                elif (c_j, c_i) in comparisons:
                    inv_val = float(comparisons[(c_j, c_i)])
                    if inv_val <= 0.0:
                        raise ValueError(f"Comparison ({c_j.value}, {c_i.value}) must be > 0, got {inv_val}")
                    val = 1.0 / inv_val
                else:
                    raise ValueError(
                        f"Missing pairwise comparison for criteria pair ({c_i.value}, {c_j.value})."
                    )

                if val <= 0.0:
                    raise ValueError(f"Comparison ({c_i.value}, {c_j.value}) must be > 0, got {val}")

                matrix[i][j] = val
                matrix[j][i] = 1.0 / val

        return cls(criteria=criteria, matrix=matrix, validate=True, tolerance=tolerance)

    @classmethod
    def from_citizen_preferences(
        cls,
        preferences: CitizenPreferences,
        criteria: Optional[List[PreferenceCriterion]] = None,
    ) -> "AHPPairwiseMatrix":
        """
        Constructs a consistent pairwise comparison matrix directly from known citizen preference weights.
        For criteria C_i and C_j with weights w_i and w_j > 0, a_ij = w_i / w_j.
        """
        if criteria is None:
            active = [c for c in preferences.known_criteria if (preferences.get_weight(c) or 0.0) > 0.0]
        else:
            active = list(criteria)

        if not active:
            raise ValueError("Cannot build AHP matrix from CitizenPreferences without at least 1 positive weight.")

        n = len(active)
        matrix = [[1.0] * n for _ in range(n)]

        weights = [float(preferences.get_weight(c) or 0.0) for c in active]
        for i in range(n):
            if weights[i] <= 0.0:
                raise ValueError(f"Weight for criterion {active[i].value} must be > 0, got {weights[i]}")

        for i in range(n):
            for j in range(n):
                matrix[i][j] = weights[i] / weights[j]

        return cls(criteria=active, matrix=matrix, validate=True)


class AHPWeightDeriver:
    """
    Deterministic AHP weight derivation engine.
    Calculates normalized priority vector using the Row Geometric Mean Method (LLSM),
    and computes the principal eigenvalue (lambda_max), Consistency Index (CI), and
    Consistency Ratio (CR) against standard Saaty random indices.
    """

    @classmethod
    def derive_weights(
        cls,
        matrix: AHPPairwiseMatrix,
        method: str = "ROW_GEOMETRIC_MEAN",
    ) -> AHPWeightResult:
        """
        Derives normalized criteria weights and consistency diagnostics.

        Formulae:
        1. Geometric Mean: r_i = (prod_{j=1}^n A[i][j])^(1/n) = exp(1/n * sum(ln(A[i][j])))
        2. Normalized Priority Vector: w_i = r_i / sum(r_k)
        3. Matrix Product: v = A * w, where v_i = sum_{j=1}^n A[i][j] * w_j
        4. Lambda Estimate: lambda_i = v_i / w_i
        5. Principal Eigenvalue: lambda_max = 1/n * sum(lambda_i)
        6. Consistency Index: CI = (lambda_max - n) / (n - 1)  [CI = 0.0 for n <= 2]
        7. Consistency Ratio: CR = CI / RI_n  [CR = 0.0 for n <= 2]
        """
        matrix.validate()
        n = matrix.size
        criteria = matrix.criteria
        mat = matrix.matrix

        # 1. Dimension 1 edge-case
        if n == 1:
            crit = criteria[0]
            return AHPWeightResult(
                criteria=criteria,
                weights={crit: 1.0},
                principal_eigenvalue=1.0,
                consistency_index=0.0,
                random_index=0.0,
                consistency_ratio=0.0,
                is_consistent=True,
                matrix_size=1,
                derivation_method=method,
                warnings=[],
            )

        # 2. Compute Row Geometric Means (using log-sum for numerical precision)
        row_geom_means = []
        for i in range(n):
            log_sum = sum(math.log(mat[i][j]) for j in range(n))
            geom_mean = math.exp(log_sum / float(n))
            row_geom_means.append(geom_mean)

        total_geom_sum = sum(row_geom_means)
        if total_geom_sum <= 0.0:
            raise ValueError("Row geometric mean sum must be strictly positive.")

        # 3. Derive Normalized Priority Vector (sum = 1.0)
        weights_list = [gm / total_geom_sum for gm in row_geom_means]

        # Map to criteria dictionary
        weights_dict = {criteria[i]: weights_list[i] for i in range(n)}

        # 4. Compute Matrix-Vector Product: v = A * w
        v = [0.0] * n
        for i in range(n):
            v[i] = sum(mat[i][j] * weights_list[j] for j in range(n))

        # 5. Compute Principal Eigenvalue (lambda_max)
        lambda_ratios = [v[i] / weights_list[i] for i in range(n)]
        lambda_max = sum(lambda_ratios) / float(n)

        # Numerical guard: mathematically lambda_max >= n for reciprocal positive matrices
        if lambda_max < float(n):
            lambda_max = float(n)

        # 6. Compute Consistency Index (CI)
        if n <= 2:
            ci = 0.0
        else:
            ci = (lambda_max - float(n)) / float(n - 1)
            ci = max(0.0, ci)

        # 7. Lookup Saaty Random Index (RI) and compute Consistency Ratio (CR)
        ri = SAATY_RANDOM_INDEX.get(n, 1.49)
        if n <= 2 or ri == 0.0:
            cr = 0.0
        else:
            cr = ci / ri

        # 8. Assess Consistency Threshold (CR <= 0.10)
        is_consistent = (cr <= AHP_CONSISTENCY_THRESHOLD)
        warnings = []
        if not is_consistent:
            warnings.append(
                f"AHP Consistency Ratio CR={cr:.4f} exceeds threshold {AHP_CONSISTENCY_THRESHOLD:.2f}. "
                "The pairwise judgements contain contradictory comparisons and require revision."
            )

        return AHPWeightResult(
            criteria=criteria,
            weights=weights_dict,
            principal_eigenvalue=round(lambda_max, 6),
            consistency_index=round(ci, 6),
            random_index=ri,
            consistency_ratio=round(cr, 6),
            is_consistent=is_consistent,
            matrix_size=n,
            derivation_method=method,
            warnings=warnings,
        )
