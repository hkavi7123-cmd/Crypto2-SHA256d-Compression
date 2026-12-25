# STAGE 2 — THREE-TIER COMPUTATIONAL COMPRESSION BENCHMARK SUITE: RESEARCH PLAN

**Project:** QUANTUM-WORK / Computational Compression  
**Stage:** Stage 2  
**Date:** 2026-09-28  
**Authoritative Infrastructure:** Stage 1 ENTROPY-IR & Multi-Resource Cost Ledger  
**Prior Verification State:** 24/24 Stage 1 tests passed; 249/249 full suite passed (Zero regressions).

---

## 1. Research Objective

The objective of Stage 2 is to determine experimentally whether exact Work-DAG factorization and semantic Work-Quantum transformations produce **genuine, measurable computational reduction on real structured workloads**, or whether computational compression is fundamentally limited by a workload's intrinsic computational entropy.

We test the core hypothesis:
$$\text{Does } C_{\text{total}}(N) \ll N \cdot C(1) \text{ hold for low/medium-entropy computation while failing for high-entropy computation?}$$

---

## 2. Three-Tier Benchmark Architecture

To establish a calibrated spectrum of computational entropy ($H_C$), we evaluate three distinct tiers using the exact same Stage 1 ENTROPY-IR accounting engine:

### Tier 1 — Low Computational Entropy: N-Body / Multipole Expansion
- **Mathematical Domain:** Gravitational/electrostatic potential evaluation from a source particle cluster ($M=64$ particles) across an ensemble of target query positions $\{q_1, \dots, q_N\}$.
- **Direct Independent Baseline:** $O(N \cdot M)$ pairwise force/potential evaluations. Each candidate evaluates $M$ distances and potential contributions ($C(1) \approx 640$ operations).
- **Transformed Work-DAG:** The source cluster's center of mass, total mass, dipole moment, and quadrupole moments are factored into a shared multipole expansion operator $\mathcal{M}$ computed once ($C_{\text{precompute}}$). For distant query targets, evaluation uses the shared multipole expansion ($C_{\text{residual}} \approx 20$ ops/query).
- **Exactness Policy:** Deterministic double-precision floating point with declared tolerance ($\epsilon_{\text{rel}} \le 10^{-4}$ against direct summation) and bitwise exact match against the canonical multipole series.

### Tier 2 — Medium Computational Entropy: FDTD / Wave Equation Parameter Sweep
- **Mathematical Domain:** 1D/2D acoustic/electromagnetic wave equation discretized on a spatial grid ($L=64$) over time horizon $T=32$:
  $$\frac{\partial^2 u}{\partial t^2} = c^2 \nabla^2 u + s(t; \omega)$$
  across an ensemble of $N$ source frequencies $\{\omega_1, \dots, \omega_N\}$ or boundary reflection coefficients.
- **Direct Independent Baseline:** Full explicit time-stepping on the spatial grid for each candidate ($C(1) \approx 64 \times 32 \times 5 = 10,240$ operations).
- **Transformed Work-DAG:** The spatial discrete Laplacian operator and invariant grid stencils are precomputed and factored into spatial eigenmodes / modal basis. Parameter sweeps evaluate scalar modal ODEs and project back to query sensors.
- **Exactness Policy:** Explicit numerical tolerance ($\epsilon_{\text{RMS}} \le 10^{-5}$) against direct grid integration.

### Tier 3 — High Computational Entropy Control: SHA-256d
- **Mathematical Domain:** Cryptographic Proof-of-Work hashing on real Bitcoin block headers across nonce ensembles $\{n_1, \dots, n_N\}$.
- **Direct Independent Baseline:** Strictly **3,346 canonical operations/candidate**.
- **Transformed Work-DAG:** Re-applies Stage 10/13 message-prefix factorization. Evaluates whether post-round-3 diffusion allows any computational compression.
- **Exactness Policy:** Bitwise exact ($FP = 0, FN = 0$, digest mismatches = 0).

---

## 3. Ensemble Scaling Protocol

Experiments will execute across powers of two:
$$N \in \{2^1, 2^2, 2^4, 2^8, 2^{12}, 2^{16}, 2^{20}\} = \{2, 4, 16, 256, 4096, 65536, 1048576\}$$

For computationally intensive tiers where $N=2^{16}$ or $2^{20}$ cannot be executed within practical limits, the experiment will report:
$$\text{MAX\_EXECUTED\_N} = X, \quad \text{LIMITATION} = \text{Wall-clock runtime / memory ceiling}$$
No results will be simulated or fabricated.

---

## 4. Metrics & Ledger Integration

For every tier and every $N$:
1. $W_{\text{independent}}(N) = N \cdot C(1)$
2. $W_{\text{shared}}(N)$ (Factored shared operations)
3. $W_{\text{residual}}(N)$ (Candidate-specific residual operations)
4. $W_{\text{overhead}}(N) = W_{\text{construction}} + W_{\text{lookup}} + W_{\text{verification}} + W_{\text{transfer}}$
5. $W_{\text{total}}(N) = W_{\text{shared}} + W_{\text{residual}} + W_{\text{overhead}}$
6. $\text{CCR}(N) = W_{\text{independent}}(N) / W_{\text{total}}(N)$
7. Marginal Cost: $\mu(N) = \frac{C_{\text{total}}(N) - C_{\text{total}}(N/2)}{(N/2) \cdot C(1)}$
8. Representation Compression Ratio: $|V_{\text{original}}| / |V_{\text{compressed}}|$

### Rejection Gate:
If $W_{\text{total}}(N) \ge W_{\text{independent}}(N)$, the transformation is classified as `NO_COMPUTATIONAL_REDUCTION` or `OVERHEAD_DOMINATED`.

---

## 5. Artifact & Directory Structure

```text
experiments/stage2/
    common/
        benchmark_base.py
        metrics_logger.py
    tier1_nbody/
        nbody_direct.py
        nbody_multipole.py
        nbody_experiment.py
    tier2_fdtd/
        fdtd_direct.py
        fdtd_modal.py
        fdtd_experiment.py
    tier3_sha256/
        sha256_experiment.py
    stage2_runner.py

artifacts/stage2/
    tier1/
        tier1_scaling.json
    tier2/
        tier2_scaling.json
    tier3/
        tier3_scaling.json
    stage2_results.json
    stage2_comparison.json
    test_results.json

docs/
    STAGE2_PLAN.md (This document)
    STAGE2_ARCHITECTURE.md
    STAGE2_RESULTS.md

tests/
    test_stage2.py
```

---

## 6. Stop Condition

When Stage 2 reports and test suites are complete: **STOP**.  
Do NOT automatically proceed to Stage 3 (Compression Compiler) or Stage 4 (Transformation Cache).
