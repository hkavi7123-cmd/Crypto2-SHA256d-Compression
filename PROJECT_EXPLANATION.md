# Crypto2 Project Explanation

## 1. What is crypto2?

**Crypto2** is an academic research project that investigates whether the computational workload of the double SHA-256 (SHA-256d) Proof-of-Work (PoW) algorithm used in Bitcoin can be compressed or accelerated algorithmically. 

Rather than relying on hardware brute-force (faster clocks or more parallel cores), the crypto2 project explores whether algebraic structure, message schedule factorization, and invariant precomputation can eliminate redundant 32-bit arithmetic operations when evaluating nonces across Bitcoin block headers.

Across a total of 58 distinct research stages, the project evaluated symbolic representations, decision diagrams, state-machine shortcuts, energy-tuning protocols, SIMD vectorization, and algebraic message expansion factorizations.

---

## 2. What Problem Does It Address?

Bitcoin mining and SHA-256d evaluation consume significant computational resources globally. In standard SHA-256d implementations, every single nonce candidate requires evaluating two full passes of 64 SHA-256 compression rounds, performing 4,688 individual 32-bit arithmetic operations per candidate.

The core problem addressed by crypto2 is:
* Can we reduce the number of 32-bit arithmetic operations required per candidate nonce without changing the hash output or skipping required verification steps?

---

## 3. Why is Bitcoin SHA-256d Studied?

Bitcoin SHA-256d offers a unique structural property that makes algebraic factorization possible:

1. **80-Byte Block Header Structure**: An 80-byte header contains 76 header-invariant bytes (version, previous block hash, merkle root, timestamp, bits) and 4 candidate nonce bytes.
2. **Two 64-Byte Block Chunks in Pass 1**:
   - **Chunk 1 (Bytes 0–63)**: 100% invariant across all nonce evaluations for a given block header.
   - **Chunk 2 (Bytes 64–79 + Padding)**: Contains 12 invariant trailing header bytes, 4 candidate nonce bytes, and fixed SHA-256 padding (`0x80000000` followed by length `0x00000280`).
3. **Padding-Heavy Expansion**: Because 40 of the 64 bytes in Chunk 2 are zero-padding words (`W[5..14] = 0`), the recurrence relations governing message expansion ($W[i] = \sigma_1(W[i-2]) + W[i-7] + \sigma_0(W[i-15]) + W[i-16]$) degenerate into factorizable constant relationships for words $W[18..32]$.

---

## 4. What is the Research Objective?

The primary research objective of crypto2 was to empirically test whether mathematical, structural, or algebraic optimization can reduce SHA-256d candidate evaluation work, establishing strict operation bounds and separating true algorithmic compression from hardware vectorization or energy tuning.

---

## 5. What Exactly Was Tested?

Over 58 experimental stages, the project tested a wide spectrum of computational approaches:

* **Symbolic & Decision Diagram Approaches (Stages 1–6, 51)**: Binary Decision Diagrams (BDDs), SAT/SMT encodings, and Algebraic Normal Form (ANF) polynomial fitting.
* **Instruction Stream Optimization (Stage 7)**: DRDP register residency models to eliminate move operations.
* **Header Specialization & Midstate Precomputation (Stage 8/10)**: Midstate caching for Chunk 1 and Pass 2 constant padding.
* **Predicate Slicing & Round Cuts (Stages 11, 15A, 29, 49)**: Backward predicate slicing, meet-in-the-middle round cuts, and early-exit filter thresholds.
* **Hardware & Quantum Representations (Stages 12, 13–14, 16A)**: FPGA parallel proposals, bitslicing, SIMD lane vectorization, and reversible quantum circuit qubit reduction.
* **Energy & Physical Tuning (Stages 20–27, 30–37)**: Package power management, frequency scaling, and core affinity.
* **Differential, State & Automata Approaches (Stages 44–46, 48, 52–54)**: XOR state transition signatures, GF(2) linear bases, adaptive subspaces, and state automata.
* **First-Order & Second-Order Message-Schedule Factorization (Stages 55–57)**: Precomputing invariant first-order ($W[16], W[17]$) and second-order schedule constants ($K_{18}, K_{19}, K_{31}, K_{32}$) to factorize schedule words $W[18..32]$.
* **Cross-Stage Synthesis & Empirical Audit (Stage 58)**: Strict operation accounting and oracle verification across all stages.

---

## 6. How Does the Optimization/Factorization Approach Work at a High Level?

In canonical SHA-256, expanding the 64 message words ($W[0..63]$) for Chunk 2 requires 672 32-bit operations (48 expanded words $\times$ 14 ops/word).

In the Stage 57 **Second-Order Message-Schedule Factorization**:
1. **Header Precomputation (57 ops setup per header)**:
   - Calculate first-order invariant words $W[16]$ and $W[17]$ (28 ops).
   - Calculate second-order constants $K_{18}, K_{19}, K_{31}, K_{32}$ combining invariant header bits and fixed padding (29 ops).
2. **Candidate Evaluation (521 ops per candidate)**:
   - Candidate nonce bytes affect $W[3]$ (which is $W[i-15]$ for $W[18]$).
   - Message expansion words $W[18..32]$ are simplified using the precomputed constants, reducing expansion per word from 14 ops down to 1–7 ops.
3. **Gross Savings**: Saves **151 32-bit operations per candidate** (out of 672 schedule ops).

---

## 7. How Were Results Verified?

Every candidate trace, intermediate hash state, final 256-bit digest, and difficulty predicate was independently validated against a canonical Python/C SHA-256d reference oracle (`sha256d_reference`).

Verification criteria strictly mandated:
* 0 Reconstruction Mismatches
* 0 State Mismatches
* 0 Digest Mismatches
* 0 Predicate Mismatches
* False Positives (FP) = 0
* False Negatives (FN) = 0

---

## 8. What is the Final Result?

* **Strongest Validated Stage**: Stage 57 (Second-Order Message-Schedule Factorization).
* **Gross Operations Saved per Candidate**: **151 operations** (3.22% of candidate total work, 22.47% of Chunk 2 schedule work).
* **Header Setup Overhead**: 57 operations per header.
* **Net Operations Saved (Scaling Sweeps, 32,736 candidates)**: **4,941,426 net ops eliminated**.
* **Maximum Factorized Engine CCF**: **1.033275** (a 3.33% reduction in baseline operations).
* **Asymptotic Scaling Alpha ($\alpha$)**: **0.967797** ($< 1.0$).
* **Exactness Status**: **`True`** (100% exact match to canonical oracle).

---

## 9. What Does CCF Mean?

**CCF** stands for **Computational Compression Factor**. It measures the ratio of canonical baseline operations to factorized operations:

$$\text{CCF} = \frac{\text{Baseline Candidate Operations}}{\text{Factorized Candidate Operations}} = \frac{4,688}{4,537} = 1.033275$$

A CCF of **1.033275** means that the factorized engine requires 3.33% fewer total arithmetic operations per candidate than the baseline engine.

---

## 10. What Does Scaling Alpha Mean?

**Scaling Alpha ($\alpha$)** represents the normalized slope of total computational work as the number of candidates $N$ grows:

$$\text{Total Work}(N) = \text{Setup Ops} + N \times \text{Factorized Candidate Ops}$$
$$\alpha = \frac{\text{Factorized Candidate Ops}}{\text{Baseline Candidate Ops}}$$

For Stage 57, $\alpha = \mathbf{0.967797}$. Because $\alpha < 1.0$, the overall setup overhead is quickly amortized across batch evaluations, guaranteeing net arithmetic work reduction for $N \ge 1$.

---

## 11. What Does Exactness Mean?

**Exactness** means that the factorized engine produces output bit-for-bit identical to standard double SHA-256. It does not approximate, drop bits, or compromise cryptographic accuracy. 

Across all 32,736 candidate nonces tested in Stage 57, exactness was verified with zero mismatches across states, digests, and target predicates.

---

## 12. What Are the Limitations?

1. **Constant-Factor Compression**: The validated compression is a constant-factor reduction ($\text{CCF} = 1.033275$, $\alpha = 0.967797$). It is not sublinear ($O(\log N)$) or exponential ($100\times$).
2. **Input Scope**: The factorization applies specifically to padding-heavy message blocks such as Bitcoin Block Header Chunk 2. It does not break general SHA-256 preimage resistance or compress arbitrary message inputs.
3. **Disjointness from Hardware Metrics**: Physical energy reductions (~80x J/hash) and SIMD vector throughput are hardware-level optimizations and are not counted as SHA arithmetic compression.
