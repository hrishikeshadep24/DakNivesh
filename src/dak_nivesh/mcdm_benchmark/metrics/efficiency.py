"""
Computational Efficiency Metrics for MCDM Benchmarking.
Evaluates mean, median, p95 runtime, and memory footprint.
"""
from statistics import median
from typing import Dict, List


def calculate_efficiency_metrics(
    runtimes_ms: List[float],
    memory_peaks_bytes: List[int],
) -> Dict[str, float]:
    """
    Computes statistical execution time distribution and memory metrics.
    """
    if not runtimes_ms:
        return {"mean_ms": 0.0, "median_ms": 0.0, "p95_ms": 0.0, "peak_mem_kb": 0.0, "efficiency_score": 1.0}

    sorted_times = sorted(runtimes_ms)
    n = len(sorted_times)
    mean_val = sum(sorted_times) / n
    median_val = median(sorted_times)
    p95_idx = int(0.95 * n)
    p95_val = sorted_times[min(p95_idx, n - 1)]

    max_mem_kb = max(memory_peaks_bytes) / 1024.0 if memory_peaks_bytes else 0.0

    # Efficiency score: 1.0 if < 1ms, scaling gracefully down if slow
    eff_score = max(0.0, min(1.0, 1.0 - (mean_val / 50.0)))

    return {
        "mean_ms": round(mean_val, 4),
        "median_ms": round(median_val, 4),
        "p95_ms": round(p95_val, 4),
        "peak_mem_kb": round(max_mem_kb, 2),
        "efficiency_score": round(eff_score, 4),
    }
