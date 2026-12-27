# DakNivesh Generalized Portfolio Optimization & Constrained Allocation Engine

## 1. Executive Overview

The **DakNivesh Portfolio Optimization Engine** solves the constrained multi-scheme portfolio allocation problem across the Government of India Post Office Savings Schemes (POSB) universe. Rather than forcing artificial diversification or truncating candidates via arbitrary Top-N heuristics, the engine evaluates the **complete feasible candidate universe** of singles ($N=1$), complementary pairs ($N=2$), and complementary triples ($N=3$).

Allocation decisions are governed by a normalized portfolio utility objective $V(P)$, balanced against administrative fragmentation penalties and a strict **Marginal Value Decision Gate** ($\Delta V > 0$). This ensures that adding a second or third scheme is mathematically justified by genuine functional complementarity—such as statutory ceiling absorption, dedicated liquidity reserves, regular income generation, or tax optimization under Section 80C.

---

## 2. Mathematical Formulation

### 2.1 Optimization Objective Function

For any candidate portfolio $P = \{(s_1, x_1), (s_2, x_2), \dots, (s_K, x_K)\}$ allocating amounts $x_i$ (INR) across $K \in \{1, 2, 3\}$ schemes from available capital $C_{\text{total}}$, the overall portfolio utility $V(P)$ is defined as:

$$V(P) = \sum_{m \in M} w_m \cdot U_m(P) - P_{\text{frag}}(K) - P_{\text{unmet}}(P)$$

Where:
- $M = \{\text{suit}, \text{ret}, \text{tax}, \text{liq}, \text{inc}, \text{goal}, \text{deploy}, \text{comp}\}$ is the set of evaluation criteria.
- $w_m$ represents normalized priority weights derived dynamically from citizen preferences and requirements ($\sum_{m \in M} w_m = 1.0$).
- $U_m(P) \in [0.0, 1.0]$ represents the normalized portfolio utility component for criterion $m$.
- $P_{\text{frag}}(K)$ is the administrative fragmentation friction penalty for managing multiple accounts.
- $P_{\text{unmet}}(P)$ penalizes unallocated capital, liquidity deficits, or missed statutory tax thresholds.

---

### 2.2 Portfolio Utility Components $U_m(P)$

Let $w_i = \frac{x_i}{C_{\text{total}}}$ be the capital weight allocated to scheme $s_i$.

1. **Suitability Utility ($U_{\text{suit}}$):**
   $$U_{\text{suit}} = \sum_{i=1}^{K} w_i \cdot \text{TOPSIS\_Score}(s_i)$$
   Measures portfolio-weighted alignment with multi-criteria suitability rankings.

2. **Return Yield Utility ($U_{\text{ret}}$):**
   $$U_{\text{ret}} = \sum_{i=1}^{K} w_i \cdot \text{NormRate}(r_i), \quad \text{where } \text{NormRate}(r_i) = \min\left(1.0, \max\left(0.0, \frac{r_i - 4.0\%}{3.7\%}\right)\right)$$
   Normalizes nominal quarterly gazetted interest rates across the small savings universe (ranging from 4.0% for PO_SB up to 8.2% for PO_SCSS/PO_SSA).

3. **Tax Optimization Utility ($U_{\text{tax}}$):**
   - When Section 80C tax relief is prioritized:
     $$U_{\text{tax}} = 0.50 \cdot \min\left(1.0, \frac{\text{Capital}_{80\text{C}}}{\text{Target}_{80\text{C}}}\right) + 0.50 \cdot \min\left(1.0, \frac{\text{Capital}_{\text{EEE}}}{\text{Target}_{80\text{C}}}\right)$$
   - When tax saving is neutral:
     $$U_{\text{tax}} = 0.85 + 0.15 \cdot \min\left(1.0, \frac{\text{Capital}_{80\text{C}}}{C_{\text{total}}}\right)$$

4. **Liquidity Buffer Utility ($U_{\text{liq}}$):**
   Let $\text{Ratio}_{\text{liq}} = \frac{\sum_{s_i \in \text{HighLiq}} x_i}{C_{\text{total}}}$, and $\text{Target}_{\text{liq}} \in [0.05, 0.50]$ resolved via `DakNiveshLiquidityPolicy`:
   $$U_{\text{liq}} = \begin{cases} 
   1.0 & \text{if } \text{Ratio}_{\text{liq}} \ge \text{Target}_{\text{liq}} \text{ or liquidity not required} \\ 
   \frac{\text{Ratio}_{\text{liq}}}{\text{Target}_{\text{liq}}} & \text{if } \text{Ratio}_{\text{liq}} < \text{Target}_{\text{liq}} 
   \end{cases}$$

5. **Regular Income Utility ($U_{\text{inc}}$):**
   When periodic income is prioritized (e.g., retirees or monthly dividend seekers):
   $$U_{\text{inc}} = \min\left(1.0, \frac{\sum_{s_i \in \text{IncomeSchemes}} x_i}{C_{\text{total}}}\right)$$
   Where income schemes include `PO_MIS` (monthly payout) and `PO_SCSS` (quarterly payout).

6. **Goal-Specific Utility ($U_{\text{goal}}$):**
   For specific statutory goals such as the Girl Child Higher Education & Marriage Goal:
   $$U_{\text{goal}} = \min\left(1.0, \frac{x_{\text{PO\_SSA}}}{₹1,50,000}\right)$$

7. **Capital Deployment Efficiency ($U_{\text{deploy}}$):**
   $$U_{\text{deploy}} = \frac{\sum_{i=1}^{K} x_i}{C_{\text{total}}}$$
   Measures the proportion of available deployable capital successfully invested into sovereign vehicles without idle cash drag.

8. **Functional Complementarity Utility ($U_{\text{comp}}$):**
   Evaluates true multi-role synergy:
   $$U_{\text{comp}} = \begin{cases} 
   \min(1.0, 0.40 \cdot |\mathcal{R}_{\text{active}}|) & \text{if } K \ge 2 \text{ and genuine synergy holds} \\ 
   0.0 & \text{otherwise} 
   \end{cases}$$
   Where $\mathcal{R}_{\text{active}}$ represents distinct active functional roles (e.g., combining a growth asset with a liquidity buffer or absorbing statutory overflow).

---

### 2.3 Friction and Deficit Penalties

1. **Fragmentation Penalty ($P_{\text{frag}}$):**
   Reflects the administrative burden, multiple passbook reconciliations, KYC, and operational complexity for Indian postal depositors:
   $$P_{\text{frag}}(K) = \max(0, K - 1) \cdot 0.005$$
   - Single Scheme ($K=1$): $P_{\text{frag}} = 0.000$
   - Two Schemes ($K=2$): $P_{\text{frag}} = 0.005$
   - Three Schemes ($K=3$): $P_{\text{frag}} = 0.010$

2. **Unmet Requirement & Residual Capital Penalty ($P_{\text{unmet}}$):**
   $$P_{\text{unmet}} = 0.35 \cdot \left(\frac{C_{\text{residual}}}{C_{\text{total}}}\right) + P_{\text{liq\_deficit}} + P_{\text{tax\_deficit}}$$
   - Discourages under-allocation unless statutory ceilings strictly mandate residual liquidity.
   - Penalizes falling short of target liquidity buffers or failing to utilize 80C deductions when requested.

---

## 3. Candidate Search Space and Generation

The allocator performs complete exhaustive evaluation across the feasible candidate universe without heuristic truncation:

```mermaid
flowchart TD
    Universe["Complete 27 Canonical Schemes"] --> FeasFilter["Statutory Eligibility & Hard Horizon Feasibility"]
    FeasFilter --> ModeFilter["Lump-Sum Contribution-Mode Compatibility"]
    ModeFilter --> CandSet["Complete Feasible Candidate Set (N Candidates)"]
    
    CandSet --> Gen1["All Valid Singles: N Candidates"]
    CandSet --> Gen2["All Non-Redundant Pairs: N*(N-1)/2 Candidates"]
    CandSet --> Gen3["All Non-Redundant Triples: N*(N-1)*(N-2)/6 Candidates"]
    
    Gen1 --> Eval1["Sizing Engine & Objective V(P1)"]
    Gen2 --> Eval2["Sizing Engine & Objective V(P2)"]
    Gen3 --> Eval3["Sizing Engine & Objective V(P3)"]
    
    Eval1 --> Best1["Best Single Portfolio P1* (V1*)"]
    Eval2 --> Best2["Best Pair Portfolio P2* (V2*)"]
    Eval3 --> Best3["Best Triple Portfolio P3* (V3*)"]
    
    Best1 --> DecisionGate{"Marginal Value Decision Gate"}
    Best2 --> DecisionGate
    Best3 --> DecisionGate
    
    DecisionGate --> Selected["Optimal Sovereign Portfolio P*"]
```

### 3.1 Redundancy Filtering Rules
To protect citizens from frivolous or duplicative account structures, the candidate pair and triple generators enforce strict deduplication:
- **Time Deposit Redundancy:** Multiple Post Office Time Deposits of different tenures (e.g., `PO_TD_1YR` + `PO_TD_5YR`) in the same allocation are excluded in favor of single targeted tenures.
- **Postal Life Insurance Redundancy:** Multiple PLI policies (e.g., `PLI_SURAKSHA` + `PLI_SANTOSH`) are filtered out to prevent redundant policy maintenance.
- **Rural Postal Life Insurance Redundancy:** Multiple RPLI policies are similarly deduplicated.

---

## 4. Statutory Sizing and Capital Conservation

All candidate portfolios strictly enforce hard statutory constraints:

1. **Exact Capital Conservation:**
   $$\sum_{i=1}^{K} x_i \le C_{\text{total}}$$
2. **Statutory Investment Ceilings:**
   $$x_i \le \text{MaxDeposit}_i$$
   - `PO_SSA`: ₹1,50,000 per financial year per girl child.
   - `PO_PPF`: ₹1,50,000 per financial year.
   - `PO_SCSS`: ₹30,00,000 cumulative ceiling (net of existing citizen holdings).
   - `PO_MIS`: ₹9,00,000 for single accounts / ₹15,00,000 for joint accounts.
   - `PO_TD`, `PO_NSC`, `PO_KVP`: No statutory upper limit.
3. **Statutory Investment Minimums:**
   $$x_i \ge \text{MinDeposit}_i \quad (\text{if } x_i > 0)$$
4. **Denomination Multiples:**
   $$x_i \equiv 0 \pmod{\text{Multiple}_i}$$
   - Multiples: ₹50 for `PO_SSA` and `PO_PPF`; ₹100 for `PO_TD` and `PO_NSC`; ₹1,000 for `PO_MIS`, `PO_SCSS`, and `PO_KVP`; ₹500 for `PO_SB`.
5. **Residual Capital Accounting:**
   $$C_{\text{residual}} = C_{\text{total}} - \sum_{i=1}^{K} x_i$$
   Surplus capital that cannot be legally accommodated is explicitly preserved as unallocated residual funds, accompanied by clear regulatory explanations.

---

## 5. Marginal Value Decision Gate ($\Delta V$)

DakNivesh does not force diversification. Multi-scheme portfolios must demonstrate genuine, positive marginal utility over simpler structures:

1. **Pair vs. Single Gate:**
   $$\Delta V_2 = V(P_2^*) - V(P_1^*)$$
   A two-scheme portfolio is adopted if and only if:
   $$\Delta V_2 > 0$$
   Otherwise, the optimal single scheme $P_1^*$ is retained.

2. **Triple vs. Pair Gate:**
   $$\Delta V_3 = V(P_3^*) - V(P_2^*)$$
   A three-scheme portfolio is adopted if and only if:
   $$\Delta V_2 > 0 \quad \text{and} \quad \Delta V_3 > 0 \quad \text{and} \quad V(P_3^*) > V(P_1^*)$$
   Otherwise, the portfolio halts at the best two-scheme structure (or single-scheme structure).

### 5.1 Real-World Decision Examples
- **Case A (Pure Lump-Sum Growth, ₹1,00,000, 5-Year Horizon):**
  - Single `PO_NSC`: $V = 0.8124$ (100% deployed at 7.7% p.a., 80C tax deduction).
  - Pair `PO_NSC` + `PO_TD_5YR`: $V = 0.8042$ ($\Delta V_2 = -0.0082$).
  - **Outcome:** **Single Scheme Winner** (`PO_NSC`). Fragmentation penalty and rate dilution reject artificial diversification.
- **Case B (Statutory Overflow, ₹5,00,000 for Girl Child, 15-Year Horizon):**
  - Single `PO_SSA`: $V = 0.5420$ (Allocates ₹1,50,000 max annual cap; ₹3,50,000 unallocated residual).
  - Pair `PO_SSA` + `PO_PPF`: $V = 0.7280$ (Allocates ₹1,50,000 SSA + ₹1,50,000 PPF; ₹2,00,000 residual).
  - Triple `PO_SSA` + `PO_PPF` + `PO_NSC`: $V = 0.9410$ ($\Delta V_2 = +0.1860, \Delta V_3 = +0.2130$).
  - **Outcome:** **Three-Scheme Winner**. Capital absorption and tax synergy overcome fragmentation frictions.

---

## 6. Dynamic Machine-Readable Role Derivation

Roles are assigned dynamically based on actual portfolio function rather than static labels:

| Role Name | Derivation Logic | Exemplar Schemes |
| :--- | :--- | :--- |
| `PRIMARY_GROWTH` | Highest nominal return yield ($\ge 7.5\%$ p.a.) or dedicated goal growth engine. | `PO_SSA`, `PO_SCSS`, `PO_NSC`, `PO_TD_5YR` |
| `CAPITAL_ABSORPTION` | Accommodates surplus capital redirected from a primary scheme that hit its statutory ceiling. | `PO_PPF`, `PO_NSC`, `PO_TD_5YR` |
| `LIQUIDITY_BUFFER` | Provides on-demand emergency capital access meeting user liquidity preferences. | `PO_SB` |
| `REGULAR_PAYOUT` | Generates periodic cash flows (monthly or quarterly interest payouts) for income-seeking investors. | `PO_MIS`, `PO_SCSS` |
| `TAX_EFFICIENCY` | Maximizes deductions under Section 80C or provides triple Exempt-Exempt-Exempt (EEE) status. | `PO_PPF`, `PO_SSA`, `PO_TD_5YR`, `PO_NSC` |
| `CORE_PORTFOLIO` | Standard sovereign savings vehicle supporting foundational principal preservation. | `PO_TD_1YR`, `PO_TD_2YR`, `PO_TD_3YR`, `PO_KVP` |

---

## 7. Portfolio Optimization Diagnostics Schema

Every recommendation response encapsulates detailed diagnostics inside `policy_assumptions["portfolio_optimization_diagnostics"]`:

```json
{
  "feasible_candidate_universe": ["PO_SCSS", "PO_MIS", "PO_TD_5YR", "PO_SB"],
  "best_single": {
    "schemes": ["PO_SCSS"],
    "utility": 0.8421,
    "allocations": { "PO_SCSS": 1500000.0 }
  },
  "best_pair": {
    "schemes": ["PO_SCSS", "PO_SB"],
    "utility": 0.8876,
    "marginal_value_over_single": 0.0455,
    "allocations": { "PO_SCSS": 1350000.0, "PO_SB": 150000.0 }
  },
  "best_triple": {
    "schemes": ["PO_SCSS", "PO_MIS", "PO_SB"],
    "utility": 0.8710,
    "marginal_value_over_pair": -0.0166,
    "allocations": { "PO_SCSS": 1000000.0, "PO_MIS": 350000.0, "PO_SB": 150000.0 }
  },
  "winner_mode": "TWO_SCHEME",
  "winner_utility": 0.8876,
  "requirement_coverage": {
    "growth": 1.0,
    "liquidity": 1.0,
    "income": 1.0,
    "tax_80c": 0.90
  },
  "unmet_requirements": [],
  "residual_capital_inr": 0.0,
  "fragmentation_penalty": 0.005
}
```

---

## 8. Verification and Compliance Status

The Generalized Portfolio Optimization Engine has been verified through exhaustive regression testing:
1. `tests/test_phase_9_1_regressions.py` (6 tests covering marginal utility gates, capital absorption, liquidity buffering, and statutory ceiling clipping).
2. Complete backend regression suite: 788/788 passed.
3. Edge-case test runner: 21/21 passed.
