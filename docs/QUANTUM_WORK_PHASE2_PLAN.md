# QUANTUM-WORK — PHASE II RESEARCH PLAN: EXACT TRANSFORMATION DISCOVERY

**Date:** 2026-09-27  
**Starting Baseline:** 3,346 canonical operations/candidate  
**Objective:** Investigate whether exact mathematical transformations across 7 research tracks can evaluate or process the nonce-dependent SHA-256d predicate with genuinely fewer operations than the 3,346-op baseline when all transformation, construction, lookup, reconstruction, memory, and verification costs are accounted for.

---

## 1. Research Tracks & Architecture

We investigate seven rigorous tracks:

### Track A — Exact Algebraic Transformation
- **Hypothesis:** Specific algebraic identities in $\mathbb{Z}_{2^{32}}$ and $\mathbb{F}_2^{32}$ (e.g., bitwise rotations commuting with XOR, carry structure cancellation, or constant-specific absorption) reduce the operation count of the compression function.
- **Methodology:** Test exact algebraic rewrites of $\Sigma_0, \Sigma_1, \text{Ch}, \text{Maj}$ and modular addition chains. Verify algebraic correctness across all $2^{32}$ bit patterns or exhaustive subsets.
- **Measurement:** Canonical operation cost vs. canonical baseline; check for overlap with Stage 10/13/14.

### Track B — Exact State-Transition Transformation
- **Hypothesis:** Multi-round transitions $S_{t+k} = \mathcal{T}(S_t, W_{t..t+k-1})$ can be precomputed or factored into affine/Boolean components plus non-linear carry corrections.
- **Methodology:** Construct exact transition operators across 2-round, 4-round, and 8-round blocks. Measure table construction, storage, lookup, and reconstruction costs.
- **Measurement:** Net operations saved minus table lookup and composition overhead.

### Track C — Exact Nonce-Set / Range Transformation
- **Hypothesis:** Evaluating an interval or structured set of nonces $[n, n+K-1]$ admits shared intermediate computation beyond the message prefix (e.g., binary decomposition, shared carry chains).
- **Methodology:** Decompose nonce sets into prefix/suffix trees and measure shared vs. candidate-specific work.
- **Measurement:** Amortized operations per candidate as a function of range size $K$.

### Track D — Exact Differential Transformations
- **Hypothesis:** The digest or state $\text{SHA256d}(H \parallel n + \Delta)$ can be updated from $\text{SHA256d}(H \parallel n)$ via an exact differential update operator $\Delta_{\text{state}}$.
- **Methodology:** Test step deltas $\Delta \in \{1, 2, 4, 8, 16, \dots\}$ across rounds 3–63. Track exact active bit count and required update operations.
- **Measurement:** Cost of computing the differential update vs. fresh evaluation ($3,346$ ops).

### Track E — Exact Function Representation
- **Hypothesis:** The boolean predicate $P_{H, T}(n) = \mathbf{1}[\text{SHA256d}(H \parallel n) \le T]$ or byte-truncated prefixes admit a compact exact circuit, decision diagram, or polynomial representation.
- **Methodology:** Construct exact representation $R$, measure evaluation cost and representation size.
- **Measurement:** Query complexity vs. 3,346 ops.

### Track F — Cross-Round Transformation
- **Hypothesis:** Joint multi-round grouping (e.g., $F_{0-7}, F_{8-15}, F_{16-31}, F_{32-47}, F_{48-63}$) eliminates intermediate state registers and allows algebraic cancellations.
- **Methodology:** Formulate collapsed equations for $a_{t+4}, e_{t+4}$ directly from $a_t, \dots, h_t$ and evaluate total operation counts.
- **Measurement:** Operation count of composite formulas vs. unrolled single rounds.

### Track G — Exact Representation of Modular Addition
- **Hypothesis:** Combining multiple 32-bit modular additions into multi-operand carry-save or constant-absorbed adders reduces logical operations under fixed Bitcoin headers.
- **Methodology:** Test 5-input adder tree optimization ($T_1 = h + \Sigma_1(e) + \text{Ch}(e,f,g) + K_t + W_t$), carry-save representation with deferred carry propagation.
- **Measurement:** Gate/operation count with exact modulo $2^{32}$ equivalence.

---

## 2. Experimental Execution Framework

1. **Scripts Location:** `experiments/phase2/`
2. **Deterministic Test Set:**
   - Real Bitcoin headers: Genesis Block, Block 1, Block 2, Block 3, Block 4.
   - Nonce ensembles: $N \in [32, 64, \dots, 1,048,576]$.
   - Boundary nonces: $0, 1, 2^{32}-2, 2^{32}-1, 0\text{x}7FFFFFFF, 0\text{x}80000000$.
   - Randomized nonces: 10,000 trials with deterministic seeds.
3. **Exactness Requirements:**
   - 0 False Positives (FP = 0)
   - 0 False Negatives (FN = 0)
   - 0 Digest Mismatches
   - 0 Reconstruction Mismatches
4. **Accounting Engine:**
   - Integrated with `combined_audit/global_operation_ledger.py`
   - Strict set-union formula: $|S_{\text{new}} \cup S_{\text{previous}}| - |S_{\text{previous}}|$
   - Fail closed on unknown IDs or unverified equivalences.

---

## 3. Milestones & Stop Conditions

- **Stop immediately** if an optimization compromises bit-for-bit exactness.
- **Stop immediately** if hardware parallelism (SIMD/multithreading) is substituted for algorithmic work.
- **Final Classification:** Reconcile into one of `EXACT_TRANSFORMATION_REDUCTION`, `EXACT_TRANSFORMATION_FOUND_BUT_NOT_COST_EFFECTIVE`, `NO_EXACT_TRANSFORMATION_REDUCTION`, or `INCONCLUSIVE`.
- Do NOT begin Phase III.
