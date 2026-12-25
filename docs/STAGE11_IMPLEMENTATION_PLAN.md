# STAGE 11 — IMPLEMENTATION PLAN: EXACT PREDICATE-SPACE REDUCTION

**Author**: Lead Mathematical / Cryptographic Research Engineer  
**Date**: September 27, 2026  
**Status**: APPROVED FOR EXECUTION — STEP 1  
**Project**: Exact SHA-256d Proof-of-Work Computational Reduction  

---

## 1. Executive Context & Verified Baseline

### 1.1 Verified Stage 10 Baseline
Stage 10 completed and independently validated the exact constructive reduction of SHA-256d:
- **Baseline Naive**: 5,144 operations
- **Baseline Midstate (Block 0 precomputed)**: 3,856 operations
- **Stage 10 Validated Single Candidate**: 3,472 operations ($1.1106\times$, $+11.06\%$)
- **Stage 10 Validated Batch ($B \ge 64$)**: 3,390 operations ($1.1375\times$, $+13.75\%$)
- **Exactness**: 0 False Positives, 0 False Negatives across all test suites (NIST vectors, Genesis block, 10,000 random headers, adversarial carry cases, boundary targets, reduced-width identities).

### 1.2 Pivot to Predicate-Space Reduction
Prior stages (Stages 3–10) concentrated primarily on compressing the **internal state representation** of SHA-256 (ARX addition carries, OBDD state representation, DAG factorizations). These hit irreducible bounds ($~3,390$ ops) due to rapid ARX diffusion by round 4.

Stage 11 shifts the mathematical object under study:
$$\boxed{P_T(n) = 1 \iff \text{SHA256d}(M \parallel n) \le T}$$
where $M$ is the fixed header prefix, $n \in \{0, 1\}^{32}$ is the nonce, and $T$ is the 256-bit target integer.

The research question:
> Can the exact threshold predicate $P_T(n)$ be represented, partitioned, traversed, or evaluated more efficiently than evaluating SHA-256d independently for each nonce?

---

## 2. Mathematical Formulation of Residual Functions

For a fixed header $M$, target $T$, and round count $r$, define the reduced-round predicate:
$$P_{(T, r)}(n) = [H_r(n) \le T] \in \{0, 1\}$$

For a nonce of width $w$ bits ($w \in \{4, 8, 12, 16, 32\}$) and a prefix $p \in \{0, 1\}^k$ ($0 \le k \le w$), define the **residual Boolean function**:
$$R_p(x) = P_{(T, r)}((p \ll (w - k)) \mid x)$$
where $x \in \{0, 1\}^{w-k}$ is the completion suffix.

### 2.1 Exact Prefix Equivalence
Two prefixes $p, q \in \{0, 1\}^k$ are strictly equivalent ($p \sim q$) if and only if:
$$\forall x \in \{0, 1\}^{w-k}: R_p(x) = R_q(x)$$

### 2.2 Residual Function Metric
Let $N_r(k)$ denote the number of distinct residual functions induced by all $2^k$ prefixes of length $k$:
$$N_r(k) = \left|\{R_p : p \in \{0, 1\}^k\}\right|$$

Trivial bounds:
$$1 \le N_r(k) \le \min\left(2^k, 2^{2^{w-k}}\right)$$
- If $N_r(k) \ll 2^k$, massive exact prefix merging is possible.
- If $N_r(k) = 2^k$, no prefix reduction is possible; each prefix induces an entirely distinct residual predicate.

---

## 3. Step 1: Implementation of Experiment 1 (Reduced-Round Residual Analysis)

### 3.1 Scope of Experiment 1
Implement exclusively Experiment 1 before proceeding to any other Stage 11 routes:
1. **Rounds**: $r \in [1, 2, 4, 6, 8, 12, 16, 24, 32, 40, 48, 56, 64]$.
2. **Widths**: Exhaustive evaluation on $w \in \{4, 8, 12, 16\}$ for ground truth.
3. **Prefix Lengths**: $k \in [0, w]$ for all tested widths.
4. **Target Regimes**:
   - $T_0 = 0$ (Null target, tests all-zeros predicate)
   - $T_{\text{max}} = 2^{256}-1$ (Max target, tests all-ones predicate)
   - $T_{50\%} = 2^{255}$ (50% threshold, highest Shannon entropy)
   - $T_{248} = 2^{248}$ (1 zero byte, high difficulty)
   - $T_{240} = 2^{240}$ (2 zero bytes)
   - $T_{\text{Genesis}} = \texttt{0x00000000ffff0000...}$ (Standard Bitcoin Genesis target)
5. **Exact Approaches**:
   - **Approach A (Ground Truth Truth-Table)**: Explicit bitvector truth tables for all $2^k$ prefixes. Exact equality testing `TT(R_p) == TT(R_q)`.
   - **Approach B (Canonical ROBDD & Fingerprinting)**:
     - Canonical Shannon-expansion ROBDD of the Boolean residual function $R_p(x_0, \dots, x_{m-1})$.
     - Deterministic cryptographic fingerprinting (SHA-256 of canonical encoding).
     - Exact verification: whenever fingerprints match, perform full bitwise comparison. Never merge based on hash alone.

### 3.2 Planned Architecture
1. **Core Package**: `stage11/`
   - `stage11/__init__.py`
   - `stage11/reduced_sha256d.py`: Exact parameterizable $r$-round double-SHA256 engine ($C_r \circ C_r$ matching full SHA-256d at $r=64$).
   - `stage11/residual_analysis.py`: Exact residual function extractor, canonical ROBDD builder, equivalence partitioner, and metric logger ($N_r(k)$).
2. **Experiment Runner**: `experiments/generate_stage11_residual_results.py`
   - Executes systematic experiments across all $r$, $w$, $k$, and target regimes.
   - Outputs `experiments/stage11_residual_results.json`.
3. **Comprehensive Tests**: `tests/test_stage11.py`
   - NIST vector validation for $r=64$
   - Equivalence of $H_{64}(n)$ to `pow_predicate_reference`
   - ROBDD canonical property validation
   - Truth-table vs ROBDD equivalence validation
   - Boundary targets validation ($T=0, T_{\text{max}}$)
   - Zero False Positives / Zero False Negatives audit

---

## 4. Execution Protocol & Verification Gates

1. **Gate 1 (Unit & Equivalence Validation)**:
   - All tests in `tests/test_stage11.py` pass with 100% success.
   - Prior Stage 10 tests (`tests/test_stage10_all.py` and `tests/test_stage10_independent_audit.py`) remain completely intact and passing.
2. **Gate 2 (Experimental Execution)**:
   - Run `experiments/generate_stage11_residual_results.py` with deterministic seed `STAGE11_RESIDUAL = 11011011`.
   - Record exact $N_r(k)$, runtime, memory, and structural classification.
3. **Gate 3 (Scientific Reporting)**:
   - Initialize `docs/STAGE11_PREDICATE_SPACE.md` documenting experimental results.
   - Deliver comprehensive progress report covering all requested metrics.
