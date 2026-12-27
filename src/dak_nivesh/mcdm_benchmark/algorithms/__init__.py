"""
MCDM Benchmark Algorithms Registry.
Exports the 5 testable MCDM configurations:
  A1: Weighted Scoring Method (WSM / SAW)
  A2: Direct-Weight TOPSIS (Baseline Engine)
  A3: AHP–TOPSIS (Integrated MCDM)
  A4: PROMETHEE II (Net Outranking Flow)
  A5: ELECTRE III (Outranking & Distillation)
"""
from src.dak_nivesh.mcdm_benchmark.algorithms.base import AbstractMCDMSolver
from src.dak_nivesh.mcdm_benchmark.algorithms.wsm import WSMSolver
from src.dak_nivesh.mcdm_benchmark.algorithms.topsis import TOPSISSolver
from src.dak_nivesh.mcdm_benchmark.algorithms.ahp_topsis import AHPTOPSISSolver
from src.dak_nivesh.mcdm_benchmark.algorithms.promethee import PROMETHEEIISolver
from src.dak_nivesh.mcdm_benchmark.algorithms.electre import ELECTREIIISolver

BENCHMARK_SOLVERS = {
    "A1_WSM": WSMSolver,
    "A2_DIRECT_TOPSIS": TOPSISSolver,
    "A3_AHP_TOPSIS": AHPTOPSISSolver,
    "A4_PROMETHEE_II": PROMETHEEIISolver,
    "A5_ELECTRE_III": ELECTREIIISolver,
}

__all__ = [
    "AbstractMCDMSolver",
    "WSMSolver",
    "TOPSISSolver",
    "AHPTOPSISSolver",
    "PROMETHEEIISolver",
    "ELECTREIIISolver",
    "BENCHMARK_SOLVERS",
]
