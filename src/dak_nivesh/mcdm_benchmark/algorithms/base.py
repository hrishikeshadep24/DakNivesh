"""
Abstract Base Class for MCDM Solvers.
"""
from abc import ABC, abstractmethod
import time
import tracemalloc
from typing import Dict, List, Optional, Any
from src.dak_nivesh.mcdm_benchmark.common import (
    MCDMInputMatrix,
    MCDMRankingResult,
    RankedAlternative,
)


class AbstractMCDMSolver(ABC):
    """
    Abstract solver interface enforcing strict reproducible execution,
    microsecond-accurate timing, and memory profiling.
    """

    def __init__(self, algorithm_key: str, algorithm_name: str, description: str):
        self.algorithm_key = algorithm_key
        self.algorithm_name = algorithm_name
        self.description = description

    def execute(self, matrix: MCDMInputMatrix) -> MCDMRankingResult:
        """
        Executes the algorithm on the supplied input matrix with telemetry.
        """
        matrix.validate()
        tracemalloc.start()
        start_time = time.perf_counter()

        try:
            result = self._solve(matrix)
        finally:
            end_time = time.perf_counter()
            _, peak_mem = tracemalloc.get_traced_memory()
            tracemalloc.stop()

        exec_time_ms = round((end_time - start_time) * 1000.0, 4)
        result.execution_time_ms = exec_time_ms
        result.memory_peak_bytes = peak_mem
        return result

    @abstractmethod
    def _solve(self, matrix: MCDMInputMatrix) -> MCDMRankingResult:
        """Core mathematical algorithm execution."""
        raise NotImplementedError
