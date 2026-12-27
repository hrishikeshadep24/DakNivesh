"""
Common Data Models and Invariants for MCDM Benchmarking Suite.
"""
from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, List, Optional, Tuple, Any, Set


class CriterionDirection(str, Enum):
    BENEFIT = "BENEFIT"  # Higher score is better
    COST = "COST"        # Lower score is better


@dataclass(frozen=True)
class CriterionConfig:
    """Metadata and thresholds for a decision criterion."""
    criterion_key: str
    name: str
    direction: CriterionDirection = CriterionDirection.BENEFIT
    indifference_threshold_q: float = 5.0    # For PROMETHEE and ELECTRE
    preference_threshold_p: float = 20.0     # For PROMETHEE and ELECTRE
    veto_threshold_v: float = 50.0           # For ELECTRE III


@dataclass
class MCDMInputMatrix:
    """
    Standardized, immutable input matrix provided identically to all MCDM solvers.
    Ensures scientific control: all algorithms receive the exact same data.
    """
    candidate_ids: List[str]
    candidate_names: Dict[str, str]
    criteria_keys: List[str]
    # matrix[candidate_id][criterion_key] = score in [0.0, 100.0]
    scores: Dict[str, Dict[str, float]]
    # weights[criterion_key] = weight in [0.0, 1.0], sum(weights) == 1.0
    weights: Dict[str, float]
    criteria_configs: Dict[str, CriterionConfig] = field(default_factory=dict)
    scenario_id: Optional[str] = None
    ahp_pairwise_matrix: Optional[List[List[float]]] = None

    def validate(self) -> None:
        """Validates input matrix against numerical and structural axioms."""
        m = len(self.candidate_ids)
        n = len(self.criteria_keys)
        if m == 0:
            raise ValueError("Candidate pool cannot be empty.")
        if n == 0:
            raise ValueError("Criteria set cannot be empty.")

        # Check candidate IDs
        if len(set(self.candidate_ids)) != m:
            raise ValueError(f"Duplicate candidate IDs found: {self.candidate_ids}")

        # Check criteria keys
        if len(set(self.criteria_keys)) != n:
            raise ValueError(f"Duplicate criteria keys found: {self.criteria_keys}")

        # Check weights
        weight_sum = 0.0
        for k in self.criteria_keys:
            w = self.weights.get(k)
            if w is None or math.isnan(w) or math.isinf(w):
                raise ValueError(f"Weight for criterion '{k}' must be finite, got {w}")
            if w < 0.0:
                raise ValueError(f"Weight for criterion '{k}' cannot be negative, got {w}")
            weight_sum += w

        if abs(weight_sum - 1.0) > 1e-4 and weight_sum > 0.0:
            raise ValueError(f"Normalized weights must sum to 1.0, got {weight_sum:.6f}")

        # Check scores
        for c_id in self.candidate_ids:
            if c_id not in self.scores:
                raise ValueError(f"Missing score row for candidate '{c_id}'")
            for k in self.criteria_keys:
                val = self.scores[c_id].get(k)
                if val is None or math.isnan(val) or math.isinf(val):
                    raise ValueError(f"Score for candidate '{c_id}', criterion '{k}' must be finite, got {val}")


@dataclass
class RankedAlternative:
    """Represents an alternative evaluated and ranked by an MCDM algorithm."""
    scheme_id: str
    scheme_name: str
    rank: int
    score: float                      # Normalized score [0.0, 100.0]
    raw_metric: float                 # Underlying mathematical score (e.g. C_i, Phi, etc.)
    criterion_contributions: Dict[str, float] = field(default_factory=dict)
    extra_details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MCDMRankingResult:
    """The complete result of executing an MCDM algorithm on an MCDMInputMatrix."""
    algorithm_key: str
    algorithm_name: str
    ranked_alternatives: List[RankedAlternative]
    execution_time_ms: float
    memory_peak_bytes: int = 0
    incomparable_pairs: List[Tuple[str, str]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def candidate_count(self) -> int:
        return len(self.ranked_alternatives)

    @property
    def ranks_by_scheme(self) -> Dict[str, int]:
        return {alt.scheme_id: alt.rank for alt in self.ranked_alternatives}

    @property
    def top_1(self) -> Optional[str]:
        return self.ranked_alternatives[0].scheme_id if self.ranked_alternatives else None

    @property
    def top_3(self) -> List[str]:
        return [alt.scheme_id for alt in self.ranked_alternatives[:3]]
