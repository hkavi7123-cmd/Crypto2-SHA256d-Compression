# QUANTUM-WORK PHASE II — GLOBAL OVERLAP AUDIT

**Date:** 2026-09-27  
**Stage:** QUANTUM-WORK — Phase II (Exact Transformation Discovery)  
**Authoritative Baseline:** 3,346 canonical operations/candidate  
**Classification:** `NO_EXACT_TRANSFORMATION_REDUCTION`

---

## 1. Executive Accounting Summary

This audit evaluates all candidate transformations investigated across Tracks A through G against the historical and multi-stage global operation ledger.

In accordance with strict anti-double-counting rules:
$$\text{UniqueReduction} = |S_{\text{new}} \cup S_{\text{previous}}| - |S_{\text{previous}}|$$

Every identified transformation has been cross-referenced against all prior stages:
- **Raw Baseline:** 3,856 ops/candidate
- **Stage 10:** 384 operations integrated into historical baseline ($3,856 \to 3,472$)
- **Stage 13:** 105 operations uniquely credited
- **Stage 14:** 21 operations uniquely credited (75 operations identified as overlapping and excluded)
- **Track B (B1–B6):** 0 operations credited (classification: `NO_ADDITIONAL_REDUCTION`)
- **Track C & Track D:** 0 operations credited (classification: `NO_ADDITIONAL_ALGORITHMIC_REDUCTION`)
- **Experiment A & Experiment C:** 0 operations credited (classification: `NO_ADDITIONAL_ALGORITHMIC_REDUCTION`)
- **Phase I Work-DAG:** 0 operations credited (classification: `LINEAR_NO_MEANINGFUL_REUSE`)

```text
======================================================================
PHASE II GLOBAL OVERLAP LEDGER RECONCILIATION
======================================================================
Historical Canonical Baseline:               3,856 ops/candidate
Stage 10 Baseline (Post-384 ops integration): 3,472 ops/candidate
Stage 13 Unique Additional Reduction:        105 ops/candidate
Stage 14 Unique Additional Reduction:        21 ops/candidate (75 overlap)
----------------------------------------------------------------------
CURRENT AUTHORITATIVE CLASSICAL BASELINE:    3,346 ops/candidate
----------------------------------------------------------------------
Phase II Proposed Transformation Claims:     0 ops/candidate
  - Track A (Algebraic Boolean Identities):   0 new ops (integrated in Stage 6/baseline)
  - Track B (State Transition Operators):     0 new ops (fused form = 40 ops; tables not cost-effective)
  - Track C (Nonce Range Transformations):    0 new ops (re-identifies Stage 10/13 prefix)
  - Track D (Differential Transformations):   0 new ops (differential step costs 35 ops > 20 ops)
  - Track E (Function Representation):        0 new ops (amortized construction >= 3,346 ops)
  - Track F (Cross-Round Transformations):    0 new ops (serial dependency prevents fusion)
  - Track G (Modular Addition / CSA):         0 new ops (software CSA costs 12 ops > 4 ops)
----------------------------------------------------------------------
TOTAL UNIQUE POST-BASELINE REDUCTION:        0 ops/candidate
FINAL AUTHORITATIVE CLASSICAL WORKLOAD:      3,346 ops/candidate
======================================================================
```

---

## 2. Multi-Stage Track-by-Track Overlap Analysis

### Track A: Algebraic Transformations
- **Claimed Rewrites:**
  - $\text{Ch}(x, y, z) = z \oplus (x \land (y \oplus z))$
  - $\text{Maj}(x, y, z) = (x \land y) \oplus (z \land (x \oplus y))$
- **Status:** **OVERLAP WITH BASELINE MANIFEST**.
- **Audit Findings:** These algebraic rewrites are already incorporated into the 3,472-operation baseline manifest generated in Stage 6. Claiming them again would constitute double counting.
- **New Unique Operations:** **0**.

### Track B: State-Transition Transformations
- **Claimed Operators:** Fused 2-round and 4-round state transitions.
- **Status:** **ZERO ALGORITHMIC REDUCTION**.
- **Audit Findings:** Evaluating fused symbolic expressions executes exactly 40 operations for 2 rounds and 80 operations for 4 rounds. Precomputed transition tables require 137.4 GB of storage and 8.59e10 operations, exceeding the total work of evaluating the nonce domain.
- **New Unique Operations:** **0**.

### Track C: Nonce-Set / Range Transformations
- **Claimed Structures:** Prefix trees over intervals $[n, n+K-1]$.
- **Status:** **OVERLAP WITH STAGE 10 AND STAGE 13**.
- **Audit Findings:** The tree shares work only in Block 0 (Stage 10 midstate) and Block 1 rounds 0..2 (Stage 13 message prefix). For rounds 4..63, the branching factor is maximal with 0.00% branch merging.
- **New Unique Operations:** **0**.

### Track D: Differential Transformations
- **Claimed Updates:** Step updates $S(n+\Delta)$ from $S(n)$.
- **Status:** **NOT COST EFFECTIVE ($C_{\text{transform}} > C_{\text{direct}}$)**.
- **Audit Findings:** Avalanche diffusion activates over 100 state bits by round 6. Computing carry recurrence equations requires ~35 ops/round compared to 20 ops/round for direct evaluation.
- **New Unique Operations:** **0**.

### Track E: Function Representation
- **Claimed Model:** Exact decision structures / lookup tables for $P_{H, T}(n)$.
- **Status:** **NOT COST EFFECTIVE ($C_{\text{amortized}} \ge 3,346$)**.
- **Audit Findings:** Constructing the exact representation requires evaluating all $2^{32}$ nonces ($1.437 \times 10^{13}$ operations). Because Bitcoin block headers contain at most $2^{32}$ nonces before header update, the amortized cost per candidate cannot drop below 3,346.
- **New Unique Operations:** **0**.

### Track F: Cross-Round Transformations
- **Claimed Groupings:** Composite operators $F_4, F_8, F_{16}$.
- **Status:** **ZERO ALGORITHMIC REDUCTION**.
- **Audit Findings:** The recurrence $e_{t+1} = d_t + T_1$ feeds non-linearly into $\Sigma_1$ and $\text{Ch}$ in the next round, forcing strict serial evaluation of all operations.
- **New Unique Operations:** **0**.

### Track G: Modular Addition Representation
- **Claimed Adders:** Carry-save compressor trees.
- **Status:** **NEGATIVE SAVINGS (OVERHEAD DOMINATED)**.
- **Audit Findings:** In software canonical operations, a 3:2 CSA requires 5 bitwise operations, making a 5-operand sum cost 12 operations vs 4 direct addition operations. Constant folding in static rounds is already integrated into the baseline manifest.
- **New Unique Operations:** **0**.

---

## 3. Global Overlap Summary Table

| Research Track | Candidate Method | Historical Origin | Previously Credited Ops | Phase II Overlap Ops | Genuinely New Ops | Audit Verdict |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **Track A** | Ch/Maj Boolean Rewrites | Stage 6 Manifest | Integrated | Integrated | **0** | Baseline Overlap |
| **Track B** | Fused Transition Operators | Phase II | 0 | 0 | **0** | Zero Reduction |
| **Track C** | Nonce Range Prefix Trees | Stage 10 & 13 | 489 | 489 | **0** | Historical Overlap |
| **Track D** | Differential Updates | Phase II | 0 | 0 | **0** | Cost Exceeds Baseline |
| **Track E** | Exact Function Circuit | Phase II | 0 | 0 | **0** | Cost Exceeds Baseline |
| **Track F** | Cross-Round Composites | Phase II | 0 | 0 | **0** | Zero Reduction |
| **Track G** | CSA Compressor Trees | Phase II | 0 | 0 | **0** | Software Overhead |
| **TOTAL** | - | - | **510 ops** | **510 ops** | **0** | **NO REDUCTION** |

---

## 4. Final Overlap Statement

- **Previously Credited Work:** 510 canonical operations (Stage 10: 384; Stage 13: 105; Stage 14: 21)
- **Newly Eliminated Work:** 0 operations
- **Rediscovered Work:** 489 canonical operations
- **Overlapping Work:** 489 canonical operations
- **Unverified Work:** 0 operations
- **Total Unique Reduction:** **0 operations**
- **Final Authoritative Classical Workload:** **3,346 operations/candidate**
