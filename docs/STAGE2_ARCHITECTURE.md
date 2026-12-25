# STAGE 2 — THREE-TIER BENCHMARK SYSTEM ARCHITECTURE

**System:** Three-Tier Computational Compression Benchmark Architecture  
**Stage:** Stage 2  
**Date:** 2026-09-28  
**Infrastructure Integration:** ENTROPY-IR Multi-Resource Accounting Engine  

---

## 1. Architectural Overview

```
                                  +---------------------------------------+
                                  |         Stage 2 Benchmark Suite       |
                                  +---+---------------+---------------+---+
                                      |               |               |
                                      v               v               v
                             [ Tier 1: N-Body ] [ Tier 2: FDTD ] [ Tier 3: SHA ]
                             (Low Entropy H_C)  (Med Entropy)   (High Entropy)
                                      |               |               |
                                      +-------+-------+---------------+
                                              |
                                              v
                              +---------------+---------------+
                              |    ENTROPY-IR Execution Trace |
                              +---------------+---------------+
                                              |
                                              v
                              +---------------+---------------+
                              |       Work Quantum (WQ)       |
                              |      WQ = (I, F, O, Gamma)    |
                              +---------------+---------------+
                                              |
                                              v
                              +---------------+---------------+
                              |          Work-DAG             |
                              |  Factorization: G_shared U R  |
                              +---------------+---------------+
                                              |
                                              v
                              +---------------+---------------+
                              |   Multi-Resource Cost Ledger  |
                              | ALU, Mem, Lookup, Const, Verif|
                              +---------------+---------------+
                                              |
                                              v
                              +---------------+---------------+
                              | Rejection Rule & Verification |
                              | CCR(N), mu(N), Exactness Gate |
                              +-------------------------------+
```

---

## 2. Mathematical Formalization of Benchmark Tiers

### 2.1 Tier 1: N-Body / Multipole Expansion
Let a cluster $\mathcal{C}$ consist of $M$ source particles $\{p_j = (\mathbf{x}_j, m_j)\}_{j=1}^M$ centered at origin $\mathbf{x}_0 = \frac{1}{M_{\text{tot}}} \sum m_j \mathbf{x}_j$ with cluster radius $R = \max_j \|\mathbf{x}_j - \mathbf{x}_0\|$.
For an ensemble of $N$ target query positions $\{q_i\}_{i=1}^N$ located in the far field ($\|q_i - \mathbf{x}_0\| \gg R$):

1. **Direct Pairwise Evaluation (Independent Work):**
   $$\Phi_{\text{direct}}(q_i) = \sum_{j=1}^M \frac{m_j}{\|q_i - \mathbf{x}_j\|}$$
   - Operation cost per pair: 3 subtractions, 3 squarings, 2 additions, 1 reciprocal square root, 1 multiplication $\approx 10\text{ ALU ops}$.
   - Independent baseline for $N$ queries:
     $$C_{\text{independent}}(N) = N \cdot M \cdot 10\text{ ops}$$
     For $M=64$: $C(1) = 640\text{ ops}$.

2. **Multipole Factored Evaluation (Work-DAG Compression):**
   Precompute the cluster multipole moments once:
   $$\begin{aligned}
   M_{\text{tot}} &= \sum_{j=1}^M m_j \\
   \mathbf{D} &= \sum_{j=1}^M m_j (\mathbf{x}_j - \mathbf{x}_0) = \mathbf{0} \quad (\text{by center-of-mass choice}) \\
   \mathbf{Q} &= \sum_{j=1}^M m_j \left( 3 (\mathbf{x}_j - \mathbf{x}_0)(\mathbf{x}_j - \mathbf{x}_0)^T - \|\mathbf{x}_j - \mathbf{x}_0\|^2 \mathbf{I} \right)
   \end{aligned}$$
   - Precomputation cost: $W_{\text{shared}} \approx 15 \times M = 960\text{ ops}$.
   - Query evaluation from shared multipole expansion:
     $$\Phi_{\text{multipole}}(q_i) = \frac{M_{\text{tot}}}{r_i} + \frac{\mathbf{r}_i^T \mathbf{Q} \mathbf{r}_i}{2 r_i^5} + \mathcal{O}\left(\frac{R^3}{r_i^4}\right)$$
     where $\mathbf{r}_i = q_i - \mathbf{x}_0$ and $r_i = \|\mathbf{r}_i\|$.
   - Residual cost per query: $W_{\text{residual}} \approx 20\text{ ALU ops}$.
   - Asymptotic Marginal Cost:
     $$\lim_{N \to \infty} \mu(N) = \frac{W_{\text{residual}}}{C(1)} = \frac{20}{640} = \mathbf{0.03125} \ll 1.0$$
   - Asymptotic CCR:
     $$\lim_{N \to \infty} \text{CCR}(N) = \frac{640}{20} = \mathbf{32.0\times}$$

---

### 2.2 Tier 2: FDTD / Wave Equation Parameter Sweep
Consider a 1D acoustic/electromagnetic wave equation discretized on a uniform grid $x_j = j \Delta x$ ($j = 0, \dots, L-1$, $L=64$) over timesteps $t_n = n \Delta t$ ($n = 0, \dots, T-1$, $T=32$):
$$\frac{u_j^{n+1} - 2u_j^n + u_j^{n-1}}{\Delta t^2} = c^2 \frac{u_{j+1}^n - 2u_j^n + u_{j-1}^n}{\Delta x^2} + s(t_n; \omega_k) \delta_{j, j_s}$$
where $\omega_k$ is the parameter varied across candidates $k \in \{1, \dots, N\}$.

1. **Direct Space-Time Stencil (Independent Work):**
   For each candidate $k$:
   - Grid update at each point: $u_j^{n+1} = 2u_j^n - u_j^{n-1} + C^2 (u_{j+1}^n - 2u_j^n + u_{j-1}^n)$ ($5\text{ ALU ops}$).
   - Independent baseline per candidate:
     $$C(1) = L \cdot T \cdot 5 = 64 \times 32 \times 5 = \mathbf{10,240\text{ operations}}$$
     $$C_{\text{independent}}(N) = N \times 10,240\text{ ops}$$

2. **Modal Superposition / Spectral Factorization (Work-DAG Compression):**
   Because the spatial Laplacian stencil matrix $\mathbf{K}$ is linear and invariant across candidates, its orthonormal spatial eigenmodes $\{\phi_m(x)\}_{m=1}^M$ ($M=8$ dominant modes) are precomputed once:
   $$\mathbf{K} \phi_m = -\lambda_m \phi_m, \quad \omega_m = c \sqrt{\lambda_m}$$
   - Precomputation cost: Matrix diagonalization / basis generation ($W_{\text{shared}} \approx 2,048\text{ ops}$).
   - Parameter sweep execution: Solve $M$ decoupled scalar harmonic oscillator ODEs:
     $$\ddot{a}_m(t) + \omega_m^2 a_m(t) = b_m \cdot s(t; \omega_k)$$
     Cost: $M \times T \times 4\text{ ops} = 8 \times 32 \times 4 = 1,024\text{ ops}$.
   - Reconstruction at sensor location $x_{\text{sensor}}$: $u(x_{\text{sensor}}, t) = \sum_{m=1}^M a_m(t) \phi_m(x_{\text{sensor}})$ ($2 \times M = 16\text{ ops}$).
   - Residual work per candidate: $W_{\text{residual}} \approx 1,040\text{ ops}$.
   - Marginal Cost:
     $$\mu(N) \approx \frac{1040}{10240} \approx \mathbf{0.1015} < 1.0$$
   - Asymptotic CCR:
     $$\text{CCR}(N) \to \frac{10,240}{1,040} \approx \mathbf{9.85\times}$$

---

### 2.3 Tier 3: SHA-256d Cryptographic Control
Cryptographic Proof-of-Work predicate:
$$P_{H, T}(n) = \mathbf{1}[\text{SHA256d}(H \parallel n) \le T]$$
- **Independent Baseline:** Strictly **3,346 canonical operations/candidate**.
- **Transformation Behavior:** Post-round-3 diffusion produces zero state collisions ($|\mathcal{C}| \equiv 1.0$).
- **Marginal Cost:** $\mu(N) \equiv 1.0000$.
- **Asymptotic CCR:** $\text{CCR}(N) \equiv 1.0000$.

---

## 3. ENTROPY-IR Integration & Overhead Verification

Every tier will report through the Stage 1 `MultiResourceCostLedger`, logging:
- `ALU`: Operations in computation
- `MEMORY`: Loads, stores, and bytes
- `LOOKUP`: Table query operations
- `CONSTRUCTION`: Precomputation / basis setup operations
- `VERIFICATION`: Numerical / bitwise comparison cost
- `TRANSFER`: Inter-node data routing

The Stage 1 Rejection Rule will be applied to all three tiers:
$$\text{If } W_{\text{total}}(N) \ge W_{\text{independent}}(N) \implies \text{Classify as } \texttt{NO\_COMPUTATIONAL\_REDUCTION}$$
