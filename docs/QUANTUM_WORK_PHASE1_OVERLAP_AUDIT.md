# QUANTUM-WORK PHASE I — GLOBAL OVERLAP AUDIT

**Date:** 2026-09-27  
**Stage:** QUANTUM-WORK — Phase I (Exact Work-DAG Discovery)  
**Authoritative Baseline:** 3,346 canonical operations/candidate  
**Classification:** `LINEAR_NO_MEANINGFUL_REUSE`

---

## 1. Executive Accounting Summary

This audit evaluates all candidate Work Quanta (WQ) discovered during Phase I Work-DAG graph analysis against the historical and multi-stage global operation ledger.

In accordance with strict anti-double-counting rules:
$$\text{UniqueReduction} = |S_{\text{new}} \cup S_{\text{previous}}| - |S_{\text{previous}}|$$

Every identified Work Quantum has been cross-referenced against all prior stages:
- **Stage 10:** 384 operations integrated into historical baseline ($3,856 \to 3,472$)
- **Stage 13:** 105 operations uniquely credited
- **Stage 14:** 21 operations uniquely credited (75 operations identified as overlapping and excluded)
- **Track B (B1–B6):** 0 operations credited (classification: `NO_ADDITIONAL_REDUCTION`)
- **Track C & Track D:** 0 operations credited (classification: `NO_ADDITIONAL_ALGORITHMIC_REDUCTION`)
- **Experiment A & Experiment C:** 0 operations credited (classification: `NO_ADDITIONAL_ALGORITHMIC_REDUCTION`)

```text
======================================================================
GLOBAL WORK-DAG OVERLAP LEDGER SUMMARY
======================================================================
Historical Canonical Baseline:               3,856 ops/candidate
Stage 10 Baseline (Post-384 ops integration): 3,472 ops/candidate
Stage 13 Unique Additional Reduction:        105 ops/candidate
Stage 14 Unique Additional Reduction:        21 ops/candidate (75 overlap)
----------------------------------------------------------------------
CURRENT AUTHORITATIVE CLASSICAL BASELINE:    3,346 ops/candidate
----------------------------------------------------------------------
Phase I Discovered Reusable WQ Nodes:        247 nodes
  - Block 0 Hash 1 Midstate (Stage 10):      208 nodes (CREDITED PREVIOUSLY)
  - Block 1 Prefix Rounds 0..2 (Stage 13):   23 nodes (CREDITED PREVIOUSLY)
  - Hash 2 Input Constants (Logical Cost 0): 16 nodes (0 ops)
Newly Eliminated Algorithmic Operations:     0 ops/candidate
Rediscovered Historical Operations:          510 ops (Stage 10 + Stage 13)
Overlapping Operations:                      510 ops
Unverified / Ambiguous Operations:           0 ops
----------------------------------------------------------------------
TOTAL UNIQUE POST-BASELINE REDUCTION:        0 ops/candidate
FINAL AUTHORITATIVE CLASSICAL WORKLOAD:      3,346 ops/candidate
======================================================================
```

---

## 2. Multi-Stage Provenance and Trace Cross-Reference

### A. Stage 10 Midstate Precomputation
- **DAG Nodes:** `H1.B0.INIT.*`, `H1.B0.W*`, `H1.B0.R*`, `H1.B0.FINAL.*` (208 nodes total).
- **Semantics:** Full evaluation of SHA-256 Block 0 across the first 64 bytes of the Bitcoin header.
- **Ensemble Behavior:** Invariant for all nonces within a given header. Reused across all $N$ candidates.
- **Historical Accounting:** Credited in Stage 10 (eliminating 384 operations per candidate from the 3,856 raw baseline to establish the 3,472 baseline).
- **Phase I Audit Status:** **OVERLAP (PREVIOUSLY CREDITED)**. New reduction = 0.

### B. Stage 13 Prefix Invariance (Block 1, Rounds 0–2)
- **DAG Nodes:** `H1.B1.W00`, `H1.B1.W01`, `H1.B1.W02`, `H1.B1.W16`, `H1.B1.W17`, and `H1.B1.R00` through `H1.B1.R02` (23 nodes total).
- **Semantics:** Header bytes 64–75 are constant across all nonces. The nonce only occupies word $W_3$ (bytes 76–79). Rounds 0, 1, and 2 depend strictly on $W_0, W_1, W_2$, which are identical for all candidates.
- **Ensemble Behavior:** Identical across all nonces within a header.
- **Historical Accounting:** Credited in Stage 13 (105 canonical operations saved per candidate).
- **Phase I Audit Status:** **OVERLAP (PREVIOUSLY CREDITED)**. New reduction = 0.

### C. Hash 2 Constant Initialization Nodes
- **DAG Nodes:** `H2.INIT.*`, `H2.B0.PAD.*` (16 nodes total).
- **Semantics:** Initial constants $H^{(0)}$ and static padding words for Hash 2 ($W_8 = 0x80000000$, $W_9..W_{14} = 0$, $W_{15} = 0x00000100$).
- **Ensemble Behavior:** Constant across all candidates and headers.
- **Historical Accounting:** In the canonical baseline ledger, loading constants has a `logical_cost = 0`.
- **Phase I Audit Status:** **ZERO LOGICAL COST**. New reduction = 0.

---

## 3. Post-Round-3 Diffusion and Candidate Work Isolation

Between round 3 of Hash 1 Block 1 and the final digest of Hash 2:
- The nonce word $W_3$ is introduced into the compression state at round 3.
- Message expansion immediately propagates $W_3$ to $W_{19}, W_{21}, \dots, W_{63}$.
- The state expansion $(\Sigma_0, \Sigma_1, \text{Ch}, \text{Maj}, +)$ produces full cryptographic diffusion across all 8 working state variables $(a, b, c, d, e, f, g, h)$ within 4 subsequent rounds.
- For all distinct nonces $n_i \neq n_j$:
  $$\Pr[\text{state}_t(n_i) = \text{state}_t(n_j)] \le 2^{-256}$$
- Across all $N \le 1,048,576$ candidates measured, the empirical collision rate was strictly $0.00\%$.
- Every computational node in rounds 4–63 of Hash 1 and rounds 0–63 of Hash 2 has an empirical reuse count of exactly $1$.
- Consequently, no candidate-specific node can be factored or shared across candidates.

---

## 4. Set-Union Audit Table

| Candidate Transformation Category | Proposed WQ Count | Historical Stage | Previously Credited Ops | Phase I Overlap Ops | Genuinely New Ops |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Hash 1 Block 0 (Midstate)** | 208 nodes | Stage 10 | 384 | 384 | **0** |
| **Hash 1 Block 1 (Rounds 0–2)** | 23 nodes | Stage 13 | 105 | 105 | **0** |
| **Hash 1 Block 1 (Schedule W16–W17)** | Included in prefix | Stage 13 | Part of 105 | Part of 105 | **0** |
| **Hash 1 Block 1 (Schedule W18–W63)** | 46 nodes | None | 0 | 0 | **0** (unique per nonce) |
| **Hash 1 Block 1 (Rounds 3–63)** | 122 nodes | None | 0 | 0 | **0** (unique per nonce) |
| **Hash 2 Block 0 Schedule & Rounds** | 192 nodes | None | 0 | 0 | **0** (unique per nonce) |
| **Hash 2 Padding & Static Constants** | 16 nodes | Baseline | 0 (Cost 0) | 0 | **0** (Cost 0) |
| **TOTAL** | **616 nodes** | - | **489+ ops** | **489+ ops** | **0** |

---

## 5. Audit Conclusion

All shared subgraphs in the Work-DAG representation of SHA-256d across nonce ensembles correspond precisely to the message-prefix invariants discovered and credited in Stage 10 and Stage 13.

No new exact identical transformations, reusable parameterized operators, or shared multi-node subgraphs exist in the remainder of the computation due to the cryptographic avalanche effect.

- **Previously credited work:** 510 canonical operations (Stage 10 + 13 + 14)
- **Newly eliminated work:** 0 operations
- **Rediscovered work:** 489 canonical operations
- **Overlapping work:** 489 canonical operations
- **Unverified work:** 0 operations
- **Total unique reduction:** **0 operations**
- **Authoritative Classical Workload:** **3,346 operations/candidate**
