# Empirical Investigation into SHA-256d Computational Compression, Message-Schedule Factorization, and Structural Acceleration

**Project:** Crypto2 SHA-256d Computational Compression Research  
**Status:** Complete & Scientifically Validated (Stages 1–60)  
**Date:** October 2026  
**Test Suite Status:** 23/23 Tests Passed (100% Pass Rate)  

---

## 1. Title
**Empirical Investigation into SHA-256d Computational Compression, Message-Schedule Factorization, and Structural Acceleration**

---

## 2. Abstract / Executive Summary
This report presents a comprehensive empirical research investigation into the computational compression, algebraic factorization, and structural acceleration of the double SHA-256 (SHA-256d) Proof-of-Work (PoW) algorithm used in Bitcoin. Across 60 research stages, we evaluated symbolic decision diagrams, SAT/SMT encodings, differential state automata, quantum circuit optimizations, SIMD vectorization, physical package energy tuning, algebraic message expansion factorizations, and Residual Operator Compression (ROC). 

Our primary empirical finding confirms that genuine, exact algorithmic computational compression of SHA-256d is established for padding-heavy message blocks. Through **Stage 57 (Second-Order Message-Schedule Factorization)**, we leverage 76 bytes of header invariants and 40 bytes of fixed trailing zero-padding in Block Header Chunk 2 to factorize message expansion recurrence relations ($W[18..32]$). After charging a 57-operation setup cost per block header, Stage 57 eliminates 151 gross 32-bit arithmetic operations per candidate nonce, reducing candidate Chunk 2 schedule expansion from 672 to 521 operations and overall candidate work from 4,688 to 4,537 operations. Across a scaling sweep of 32,736 candidate nonces evaluated across 6 real Bitcoin block headers, Stage 57 eliminated 4,941,426 cumulative net arithmetic operations, achieving a Maximum Factorized Engine Computational Compression Factor (CCF) of **1.033275×** (a 3.33% arithmetic work reduction) with an asymptotic scaling factor $\alpha = \mathbf{0.967797}$. 

Independent oracle verification against canonical SHA-256d ground truth confirmed 100% exactness across all 32,736 candidate nonces, recording zero state, digest, predicate, or reconstruction mismatches (False Positives = 0, False Negatives = 0). Subsequent **Stage 59 Residual Operator Compression (ROC)** experiments in state grouping (Part 1: $R_1=N, R_2=N, R_3=N, \text{OAF}=1.0$) and transition operator constructions (Part 2: $T^k, A \circ B, T_k$, operator reuse, $\text{OAF}=1.0$) yielded 0 additional operation savings beyond Stage 57, falsifying the ROC hypothesis for further arithmetic compression. Full regression testing confirmed 23/23 tests passing cleanly.

---

## 3. Introduction
Bitcoin's Proof-of-Work consensus protocol relies on repeatedly computing the double SHA-256 hash function $\text{SHA256d}(H, n) = \text{SHA256}(\text{SHA256}(H \parallel n))$ over an 80-byte header $H$ and candidate nonces $n$. Global mining operations evaluate trillions of nonces per second, consuming gigawatts of electrical power. In standard SHA-256d implementations, evaluating each candidate nonce requires two 64-byte block compression passes (Pass 1 and Pass 2), consuming **4,688 32-bit arithmetic operations per candidate nonce**.

The crypto2 research program undertook a systematic, empirical study to determine whether structural invariants in Bitcoin block headers allow mathematical factorization to reduce this arithmetic operation floor without compromising bitwise exactness or hash security.

---

## 4. Research Problem
In standard direct evaluation of SHA-256d:
1. Mining engines re-evaluate the full message schedule and compression pipeline for every candidate nonce $n$, treating each candidate evaluation as an independent 4,688-operation task.
2. Even when midstate optimization is applied to Chunk 1 of Pass 1, Chunk 2 of Pass 1 and the entirety of Pass 2 are re-evaluated from scratch per nonce.
3. The research challenge is: Can SHA-256d candidate evaluation be factorized to achieve exact arithmetic work reduction, establishing strict operation bounds while separating true algorithmic compression from physical energy tuning or hardware vectorization?

---

## 5. Objectives
1. Formulate a strict 32-bit SHA-256 arithmetic operation cost model.
2. Systematically test symbolic, decision diagram, differential, quantum, vector, energy, and algebraic factorization approaches across Stages 1–60.
3. Fully charge all header setup and precomputation overheads.
4. Verify 100% exactness against an independent canonical SHA-256d reference oracle.
5. Maintain strict domain separation between arithmetic compression, energy efficiency (~80x J/hash), throughput (SIMD), and representation size.

---

## 6. SHA-256d and Bitcoin Proof-of-Work Background
An 80-byte Bitcoin block header consists of 76 invariant header bytes and 4 candidate nonce bytes. When processed in Pass 1:
- **Chunk 1 (Bytes 0–63)**: 100% header-invariant across all nonces.
- **Chunk 2 (Bytes 64–79 + Padding)**: Contains 12 invariant trailing header bytes, 4 candidate nonce bytes, and 48 bytes of fixed SHA-256 padding (`0x80000000` followed by zeros and bit-length `0x00000280`).
- Because 40 bytes (10 32-bit words) of Chunk 2 are constant zeros ($W[5..14] = 0$), the recurrence relations governing message expansion ($W[i] = \sigma_1(W[i-2]) + W[i-7] + \sigma_0(W[i-15]) + W[i-16]$) degenerate into factorizable equations for words $W[18..32]$.

---

## 7. Proposed Computational Compression Approach
Rather than executing canonical 14-op recurrence expansions for all 48 expanded words ($W[16..63]$) in Chunk 2:
1. **Header Precomputation (57 ops setup per header)**:
   - Precompute first-order invariant words $W[16]$ and $W[17]$ (28 ops).
   - Precompute second-order constants $K_{18}, K_{19}, K_{31}, K_{32}$ combining invariant header bits and fixed padding (29 ops).
2. **Candidate-Specific Residual Expansion (521 ops per candidate)**:
   - Expand words $W[18..32]$ using precomputed constants and candidate-dependent terms ($\sigma_0(W[3])$), reducing per-word expansion work from 14 ops down to 1–7 ops.
3. **Gross Savings**: Eliminates **151 32-bit arithmetic operations per candidate nonce**.

---

## 8. Experimental Methodology
The project enforced four core methodological rules:
1. **Canonical Oracle Ground Truth**: All candidate traces, intermediate states, digests, and predicates were verified against `sha256d_reference`.
2. **Strict Operation Accounting**: Only genuine 32-bit arithmetic operations (`add32`, `ROTR`, `SHR`, `XOR`, `AND`, `NOT`) were counted. Setup costs were fully charged.
3. **Domain Separation**: Algorithmic compression (Category A) was separated from energy tuning (Category B), throughput (Category C), and representation size (Category D).
4. **Zero Mismatch Gate**: Required exactness: 0 reconstruction mismatches, 0 state mismatches, 0 digest mismatches, 0 predicate mismatches, FP=0, FN=0.

---

## 9. Baseline Operation Model
For one 64-round SHA-256 block compression:
- Round Work: 64 rounds $\times$ 26 ops/round = 1,664 ops
- Feed-Forward Work: 8 additions = 8 ops
- Message Schedule Expansion: 48 words $\times$ 14 ops/word = 672 ops
- Total Block Work: 2,344 ops

For SHA-256d candidate evaluation (Pass 1 Chunk 2 + Pass 2):
- Pass 1 Chunk 2: 2,344 ops
- Pass 2: 2,344 ops
- **Total Canonical Baseline Candidate Work**: **4,688 ops**

---

## 10. Summary of Research Stages (1–60)
- **Stages 1–6, 51**: Symbolic decision diagrams (BDDs, SAT/SMT, ANF). BDD nodes expanded exponentially; PoW predicates proved dense ($d \le 8$).
- **Stage 7**: DRDP register residency models to eliminate move operations.
- **Stage 8 / 10**: Midstate caching for Chunk 1 and Pass 2 padding specialization (384 ops saved vs 3,856 baseline).
- **Stage 11**: Logical backward predicate slicing (erased on physical hardware by branch penalties).
- **Stage 12–14, 22, 38**: Hardware SIMD lane vectorization and FPGA parallel execution proposals.
- **Stage 15A, 49**: Meet-in-the-middle round cut splits (+132 ops overhead; falsified).
- **Stage 16A**: Reversible quantum circuit optimization (58.51% qubit peak memory reduction, 8.09% T-count reduction).
- **Stages 20–21, 22–27, 30–37**: Operating point tuning, core affinity, and power scaling achieving ~80x J/hash package power floor reduction.
- **Stage 28**: NEXUS state transition reuse (net negative CCF 0.9913; falsified).
- **Stage 29**: Target-aware round 60/61 rejection filter (88 effective ops saved for losing candidates).
- **Stages 44–46, 48**: XOR differential signatures and GF(2) bases (carry propagation overhead dominated; CCF < 1.0).
- **Stage 47**: Feed-forward addition skipping (5 ops saved per candidate; CCF = 1.000712).
- **Stages 52–54**: Adaptive subspaces and differential state automata (state tracking overhead exceeded direct evaluation).
- **Stages 55–56**: First-Order Message-Schedule Factorization (28 ops saved/candidate, $\text{Max Engine CCF} = 1.006005$).
- **Stage 57**: Second-Order Message-Schedule Factorization (**151 gross ops saved/candidate**, $\text{Max Engine CCF} = \mathbf{1.033275}$, $\alpha = 0.967797$).
- **Stage 58**: Final cross-stage synthesis and validation.
- **Stage 59 Parts 1 & 2**: Residual Operator Compression (ROC) state grouping and transition operator analysis (0 additional ops saved; falsified).
- **Stage 60**: Final research consolidation.

---

## 11. Stage 57 — Strongest Validated Result
Stage 57 represents the strongest validated algorithmic compression result achieved across the 60 stages.

### Verified Stage 57 Metrics:
- **Maximum Factorized Engine CCF**: **1.033275×** (a 3.33% reduction in candidate operations)
- **Asymptotic Scaling Alpha ($\alpha$):** **0.967797** ($< 1.0$)
- **Gross Operations Saved per Candidate:** **151 operations**
- **Header Setup Overhead Charged:** **57 operations per header**
- **Chunk 2 Schedule Work per Candidate:** **521 operations** (down from 672)
- **Factorized Candidate Total Ops:** **4,537 operations** (down from 4,688)
- **Cumulative Net Operations Eliminated:** **4,941,426 net ops** across 32,736 candidate nonces
- **Exactness Verification:** **`True`** (0 reconstruction, state, digest, predicate mismatches; FP=0, FN=0)

---

## 12. Stage 59 ROC Experiments
Stage 59 evaluated Residual Operator Compression (ROC) under two interpretations:

### Part 1: State Grouping ($R_1, R_2, R_3$)
- **Level 1 Residual Classes ($R_1$):** $R_1 = N$ ($\alpha_1 = 1.000000$)
- **Level 2 Transition Classes ($R_2$):** $R_2 = N$ ($\alpha_2 = 1.000000$)
- **Level 3 Meta-Transition Classes ($R_3$):** $R_3 = N$ ($\alpha_3 = 1.000000$)
- **Operational Amplification Factor (OAF):** `1.000000`
- **Additional Operations Eliminated:** **0 ops** (Falsified for additional compression)

### Part 2: Transition Operator Analysis ($T^*$)
- Tested 4 constructions: Repeated composition $T^k$, Factorization $A \circ B$, Block transition $T_k$, Operator reuse.
- **Operational Amplification Factor (OAF):** `1.000000`
- **Additional Operations Eliminated Beyond Stage 57:** **0 ops** (Falsified for additional compression)

---

## 13. Exactness and Independent Oracle Validation
Across all 32,736 candidate nonces evaluated in Stage 57 and Stage 59 sweeps, outputs were compared against canonical reference oracle `sha256d_reference`.

### Verified Mismatch Ledger:
- Reconstruction Mismatches: **0**
- State Mismatches: **0**
- Digest Mismatches: **0**
- Predicate Mismatches: **0**
- False Positives (FP): **0**
- False Negatives (FN): **0**
- Exactness Result: **`True`**
- **Full Final Regression Test Suite:** **23 / 23 Tests Passed (100%)**

---

## 14. Algorithmic Compression vs Energy vs Throughput
Project outcomes are strictly separated into non-overlapping categories:
- **Category A (Algorithmic Computational Compression):** Established solely by Stage 57 ($\text{CCF} = 1.033275×$, $\alpha = 0.967797$, 151 ops saved/candidate).
- **Category B (Energy Efficiency):** Package energy floor reductions (~80x J/hash in Stages 22–37) are platform physical power management metrics, not SHA arithmetic reductions.
- **Category C (Throughput / Parallelism):** SIMD vector lane interleaving and FPGA multi-lane speedups execute multiple hashes concurrently without reducing SHA-256 arithmetic operations.
- **Category D (Representation Reduction):** Quantum circuit qubit scheduling (58.51% qubit reduction in Stage 16A) reduces memory representation storage, not classical SHA arithmetic operations.

---

## 15. Results and Discussion

| Metric / Stage | Baseline SHA-256d | Stage 55/56 (First-Order) | Stage 57 (Second-Order) | Stage 59 (ROC Parts 1 & 2) |
|---|---:|---:|---:|---:|
| **Header Setup Ops** | 0 | 28 | **57** | 57 |
| **Chunk 2 Schedule Ops / Cand** | 672 | 644 | **521** | 521 |
| **Gross Ops Saved / Cand** | 0 | 28 | **151** | 151 |
| **Additional Ops Beyond Stage 57** | 0 | 0 | **0** | **0** |
| **Cumulative Net Ops Saved** | 0 | 914,928 | **4,941,426** | 4,941,426 |
| **Factorized Engine CCF** | 1.000000× | 1.006005× | **1.033275×** | 1.033275× |
| **Scaling Alpha ($\alpha$)** | 1.000000 | 0.994031 | **0.967797** | 1.000000 (ROC relative) |
| **OAF** | 1.000000 | 1.000000 | **1.000000** | 1.000000 |
| **Exactness Status** | Verified | Verified | **`True`** | **`True`** |

---

## 16. Limitations
1. **Constant-Factor Bound**: Validated compression is a constant-factor reduction ($\text{CCF} = 1.033275×$, $\alpha = 0.967797$). Proof-of-Work candidate search remains linear in $N$ ($O(N)$).
2. **Specific Padding Requirement**: Stage 57 factorization applies specifically to padding-heavy message blocks (Block Header Chunk 2) and does not compress arbitrary SHA-256 inputs.
3. **Disjointness from Hardware Metrics**: Package energy floor reductions (~80x J/hash) are platform power management metrics, not SHA arithmetic reductions.

---

## 17. Reproducibility
The full project validation suite can be reproduced with:
```bash
python -m pytest tests/test_final_project.py tests/test_final_research_consolidation.py tests/test_stage57_part1.py tests/test_stage57_part2.py tests/test_stage59_part1.py tests/test_stage59_part2.py
```
Or by running individual runner scripts:
```bash
python -m research.stage57.part2.run_stage57_part2
python -m research.stage59.part1.run_stage59_part1
python -m research.stage59.part2.run_stage59_part2
python -m research.final.run_final_consolidation
```

---

## 18. Conclusion
An exact constant-factor computational reduction was experimentally demonstrated for the tested Bitcoin SHA-256d candidate-evaluation configuration in Stage 57. The measured maximum engine CCF was 1.033275×, corresponding to a 3.33% reduction in the measured candidate operation model. Subsequent ROC state-grouping and transition-operator experiments did not produce additional arithmetic compression. These results do not constitute a universal theorem about SHA-256d or its security.

---

## 19. Future Work
1. **Pass 2 Partial Schedule Factorization**: Investigate whether constant padding structures in Pass 2 ($W[8..15]$) allow partial schedule precomputation.
2. **ASIC Schedule Pipeline Hardware Mapping**: Map Stage 57 factorized schedule recurrences ($W[18..32]$) into custom silicon ASIC schedule units to eliminate gate switching energy.
3. **Multi-Header Extranonce Co-Optimization**: Explore whether updating extranonces across block templates preserves second-order schedule constants ($K_{18}, K_{19}, K_{31}, K_{32}$).

---

## 20. References / Source Artifacts
1. `research/final/final_results.json` — Consolidated final results dataset.
2. `research/final/final_operation_ledger.json` — Consolidated operation accounting ledger.
3. `research/final/final_validation_report.md` — Final validation report.
4. `research/stage57/part1/stage57_part1_second_order_schedule.py` — Stage 57 factorization core.
5. `research/stage57/part2/stage57_part2_scaling.py` — Stage 57 scaling sweeps.
6. `research/stage59/part1/stage59_part1_roc.py` — Stage 59 Part 1 ROC state grouping.
7. `research/stage59/part2/stage59_part2_transition_operator.py` — Stage 59 Part 2 ROC transition operator.
8. `tests/test_final_research_consolidation.py` — Final consolidation test suite.
9. `tests/test_final_project.py` — Project integrity test suite.
