# STAGE 4 — QHFT EXPERIMENTAL & RESEARCH PLAN

**Project:** QUANTUM-WORK / Computational Compression  
**Architecture:** QHFT (Quantum-Inspired High-Frequency Transform)  
**Stage:** Stage 4 Only  
**Authoritative Baseline:** Strictly 3,346 canonical operations/candidate  

---

## 1. Primary Research Question

> **Can a large family of logically distinct deterministic computations (specifically Bitcoin-style SHA-256d across nonces) be represented by a compact computational state and evolved through a low-cost transition operator such that the total physical work grows substantially slower than evaluating every computation independently?**

---

## 2. Three-Layer QHFT Architecture

```
+-------------------------------------------------------------------------+
|                       LAYER A: COMPUTATIONAL COMPRESSION                |
|  - Multi-resource cost accounting: C_total = C_basis + ... + C_verify   |
|  - CCF(N) = (N * 3346) / C_total; mu(N) = [C(N) - C(N/2)] / ((N/2)*3346) |
|  - Sublinear growth test: C(N) ~ a N^alpha + b (measure alpha)          |
+-------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------+
|            LAYER B: QUANTUM-INSPIRED CLASSICAL REPRESENTATION           |
|  - Spectral / Walsh-Hadamard Transform of bit-slice states             |
|  - SVD / Low-rank factorization of round state transition matrices      |
|  - Quantum-walk transition search field: A_{t+1}(n) = sum_m K(n,m) A_t(m)|
|  - Classical Koopman operator linearization of nonlinear round dynamics |
+-------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------+
|                       LAYER C: HFT-STYLE EXECUTION                      |
|  - Nonce stream pipelining & state precomputation                       |
|  - Speculative ranking / scheduling (q(n)) without candidate loss       |
|  - Sound certificate filtering (C(n)=0 => P(n)=0 with FP=0, FN=0)       |
|  - Low-latency batch transitions & overlapped SHA-1/SHA-2 stages        |
+-------------------------------------------------------------------------+
```

---

## 3. Systematic Execution Roadmap by Priority

### Priority 1: Reduced-Round SHA Laboratory
- Round counts: $r \in [1, 2, 4, 8, 16, 32, 64]$.
- For each $r$, measure:
  - Transition compression ratio $K_r = C_{\text{indep}}(r) / C_{\text{trans}}(r)$
  - Effective state representation dimension $k_r$ (via SVD / principal components)
  - Round transition complexity $C_{\text{transition}}(r)$
  - Reconstruction / decode cost $C_{\text{reconstruct}}(r)$
  - Exactness ($FP=0, FN=0$, state & digest mismatches)
  - Marginal scaling $\mu(N)$

### Priority 2: Learned, Spectral, and Tensor Transition Bases
- Test representations $z = \Phi(S)$:
  - Discrete Walsh-Hadamard Transform (WHT) of bit vectors
  - Singular Value Decomposition (SVD) of state snapshot matrices
  - Bit-plane decomposition
  - Low-rank operator factorization
- Determine if an exact basis exists where $k \ll 256$ permits exact transition calculation.

### Priority 3: Exact Certificate Discovery
- Target predicate: $P(n) = [\text{SHA256d}(header \parallel n) \le T]$.
- Test candidate necessary conditions:
  - Upper-bit interval bounds
  - Carry-pattern constraints in rounds 60–63
  - Modular congruence constraints on hash round states
  - Zero-false-negative certificates ($C(n)=0 \implies P(n)=0$)
- Measure coverage percentage and computational certificate evaluation cost.

### Priority 4: Hierarchical Transition Composition
- Test consecutive transitions: $n \to n+1$
- Test multi-stride transitions: $n \to n+d$ for $d \in [1, 2, 4, 8, 16, 32, 64, 128]$
- Compare direct composition $U_d$ versus repeated step $U_1 \circ \dots \circ U_1$.

### Priority 5: QHFT Predictive Allocation & Quantum-Walk Search
- Implement classical quantum-walk interference search field $A_t(n)$.
- Evaluate whether interference-based candidate ranking improves search efficiency.
- Strictly audit: prediction $\ne$ proof! Every candidate must be verified or soundly certified.

### Priority 6: HFT-Style Pipelined Execution
- Build pipeline: Nonce stream $\to$ Precomputation $\to$ Transition $\to$ Certificate $\to$ Verify.
- Measure logical work vs wall-clock speedup vs throughput.
- Enforce strict separation between engineering speedup and true computational compression.

---

## 4. Submodule Directory Structure

```
experiments/stage4_qhft/
    __init__.py
    reduced_round/              # Priority 1: Reduced-round SHA exploration
    state_basis/                # Priority 2: Spectral, WHT, SVD, and tensor bases
    transition_operator/        # Priority 4: Nonce transition operators & composition
    quantum_walk/               # Priority 5: Classical quantum-walk search field
    certificate/                # Priority 3: Exact certificate filtering
    predictive_pipeline/        # Priority 5: Speculative candidate ranking
    hft_pipeline/               # Priority 6: HFT-style pipelined execution harness
    full_sha/                   # Full 64-round SHA-256d scaling & validation
```

---

## 5. Deliverables & Required Artifacts

1. `STAGE4_QHFT_PLAN.md` (this document)
2. `STAGE4_QHFT_ARCHITECTURE.md` (system & component specifications)
3. `STAGE4_QHFT_THEORY.md` (mathematical formulations & proofs)
4. `STAGE4_QHFT_RESULTS.md` (final comprehensive empirical report)
5. `STAGE4_QHFT_PRIOR_WORK_MAP.md` (audit of prior work)
6. Master JSON datasets in `artifacts/stage4_qhft/` and workspace root:
   - `stage4_qhft_results.json`
   - `stage4_qhft_scaling.json`
   - `stage4_qhft_operations.json`
   - `stage4_qhft_exactness.json`
   - `stage4_qhft_certificates.json`
   - `stage4_qhft_transition_operators.json`
   - `stage4_qhft_global_ledger.json`
7. Comprehensive unit test suite: `tests/test_stage4_qhft.py`
8. Full regression verification: 291/291 passing tests.
