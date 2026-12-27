# DakNivesh MCDM Runtime Efficiency & Resource Profiling Benchmark

## 1. Executive Summary

In a client-facing or mobile-deployed financial advisory application (including Android devices running via Capacitor WebView and low-resource mobile edge nodes), computational latency and memory consumption are crucial operational constraints.

This benchmark profiles the runtime execution time (mean, median, 95th percentile) and peak memory allocation across all 177 citizen scenarios on a standard Python 3.13.2 execution runtime.

---

## 2. Empirical Performance Measurements

The table below summarizes the computational metrics captured with microsecond resolution (`time.perf_counter`) and memory tracing (`tracemalloc`):

| Algorithm Key | Algorithm Name | Mean Runtime (ms) | Median Runtime (ms) | P95 Runtime (ms) | Peak Memory (KB) | Efficiency Score / 1.0 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **A1_WSM** | Weighted Scoring Method (WSM/SAW) | **1.83 ms** | **1.71 ms** | **2.51 ms** | **19.11 KB** | **0.9633** |
| **A2_DIRECT_TOPSIS** | Direct-Weight TOPSIS | **3.63 ms** | **3.42 ms** | **5.58 ms** | **30.88 KB** | **0.9273** |
| **A3_AHP_TOPSIS** | AHP–TOPSIS (Integrated MCDM) | **3.83 ms** | **3.56 ms** | **5.48 ms** | **30.73 KB** | **0.9234** |
| **A4_PROMETHEE_II** | PROMETHEE II (Net Outranking Flow) | **22.87 ms** | **21.45 ms** | **31.19 ms** | **562.84 KB** | **0.5426** |
| **A5_ELECTRE_III** | ELECTRE III (Outranking & Distillation) | **69.74 ms** | **67.82 ms** | **88.40 ms** | **610.40 KB** | **0.0000** |

---

## 3. Algorithmic Complexity Comparison

The empirical runtimes correspond directly with theoretical asymptotic complexities:

```mermaid
graph LR
    subgraph "Linear Scale O(m · n)"
        A1["WSM: 1.83 ms<br/>19 KB"]
        A2["Direct TOPSIS: 3.63 ms<br/>31 KB"]
        A3["AHP-TOPSIS: 3.83 ms<br/>31 KB"]
    end
    
    subgraph "Quadratic Scale O(m² · n)"
        A4["PROMETHEE II: 22.87 ms<br/>563 KB"]
        A5["ELECTRE III: 69.74 ms<br/>610 KB"]
    end
```

### 3.1 Linear Algorithms: WSM, Direct TOPSIS, AHP-TOPSIS
- **Asymptotic Complexity**: $\mathcal{O}(m \cdot n)$ where $m$ is candidate count ($\le 27$) and $n$ is criteria count ($7$).
- **Characteristics**: Single pass over decision matrix columns for normalization, followed by row aggregations.
- **Performance**: Extremely fast ($< 4$ ms). Suitable for instantaneous interactive re-ranking upon slider drag in the UI.

### 3.2 Quadratic Outranking Algorithms: PROMETHEE II & ELECTRE III
- **Asymptotic Complexity**:
  - PROMETHEE II: $\mathcal{O}(m^2 \cdot n)$ pairwise comparisons. For $m = 27, n = 7$, requires $27 \times 26 = 702$ pairwise preference function evaluations per scenario.
  - ELECTRE III: $\mathcal{O}(m^2 \cdot n + m^2 \cdot K)$ where $K$ is the number of distillation iterations. At each iteration, $Q(a)$ requires quadratic credential comparisons across all remaining candidates.
- **Performance**: PROMETHEE II requires **22.87 ms** (6.3x slower than TOPSIS), while ELECTRE III requires **69.74 ms** (19.2x slower than TOPSIS) and allocates over 600 KB of peak memory.

---

## 4. Production Feasibility Assessment

1. **Mobile Android / Edge Device Suitability**:
   - Algorithms with $\mathcal{O}(m \cdot n)$ scaling (**WSM and Direct TOPSIS**) execute comfortably within a single frame budget ($< 16$ ms for 60 fps).
   - In contrast, running ELECTRE III on a constrained mobile CPU would incur noticeable stutter (~150-300 ms on low-end hardware).
2. **Batch & Simulation Scalability**:
   - When executing sensitivity sweeps, portfolio simulations, or multi-objective goal trees across 1,000 simulations, WSM completes in 1.8 seconds, Direct TOPSIS completes in 3.6 seconds, whereas ELECTRE III would require over 70 seconds.
