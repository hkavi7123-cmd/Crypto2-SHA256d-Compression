# Research Methodology — Crypto2 Project

**Project:** Crypto2: SHA-256d Computational Compression & Acceleration  
**Status:** Complete & Scientifically Validated  
**Date:** 2026-10-04  

---

## 1. Overview

The crypto2 project employed a strict, empirical research framework designed to evaluate computational compression claims on the Bitcoin SHA-256d Proof-of-Work algorithm. The methodology guarantees exactness, complete operation accounting, and full separation between computational compression, energy efficiency, and hardware parallelism.

---

## 2. Core Methodological Principles

### 1. Canonical Oracle Ground Truth
Every experimental candidate trace, intermediate state, final digest, and target predicate is verified against an independent canonical SHA-256d reference implementation (`sha256d_reference`). Any candidate transformation that fails to match the canonical oracle for even a single candidate bit/digest is immediately falsified.

### 2. Strict Arithmetic Operation Accounting
Only genuine 32-bit SHA-256 arithmetic operations are counted toward computational compression:
- `add32`: 32-bit modular addition (1 operation)
- `ROTR` / `SHR`: Bitwise rotation / shift (1 operation)
- `XOR` / `AND` / `NOT`: Bitwise logic (1 operation)
- $\sigma_0(x) = \text{ROTR}^7(x) \oplus \text{ROTR}^{18}(x) \oplus \text{SHR}^3(x)$ (5 operations: 2 ROTR + 1 SHR + 2 XOR)
- $\sigma_1(x) = \text{ROTR}^{17}(x) \oplus \text{ROTR}^{19}(x) \oplus \text{SHR}^{10}(x)$ (5 operations)
- $\Sigma_0(a) = \text{ROTR}^2(a) \oplus \text{ROTR}^{13}(a) \oplus \text{ROTR}^{22}(a)$ (5 operations)
- $\Sigma_1(e) = \text{ROTR}^6(e) \oplus \text{ROTR}^{11}(e) \oplus \text{ROTR}^{25}(e)$ (5 operations)
- $Ch(e, f, g) = (e \land f) \oplus (\neg e \land g)$ (4 operations)
- $Maj(a, b, c) = (a \land b) \oplus (a \land c) \oplus (b \land c)$ (5 operations)

Total work for one 64-round SHA-256 block compression:
- **Round Work:** 64 rounds $\times$ 26 ops/round = 1,664 ops
- **Feed-Forward Work:** 8 additions = 8 ops
- **Schedule Work:** 48 expanded words $\times$ 14 ops/word = 672 ops
- **Total Block Compression Work:** **2,344 ops**

For standard SHA-256d double hashing per candidate nonce:
- **Pass 1 Compression:** 2,344 ops
- **Pass 2 Compression:** 2,344 ops
- **Total Candidate Work:** **4,688 ops**

### 3. Full Setup & Precomputation Overhead Charge
All header precomputations, setup calculations, lookups, and state initialization costs are fully charged to the algorithm's operation count. Net operations eliminated is calculated as:
$$\text{Net Operations Eliminated} = \text{Gross Operations Saved} - \text{Total Setup Overhead}$$

### 4. Domain Separation of Metrics
Metrics are classified into five non-overlapping categories to prevent false claims:
- **A. Algorithmic Computational Compression**: Reduction in genuine SHA arithmetic operations.
- **B. Energy Efficiency**: Reduction in energy consumption (Joules/hash).
- **C. Throughput / Parallelism**: Increase in hashes evaluated per second via vectorization/multi-threading.
- **D. Memory Optimization**: Reduction in register/qubit storage.
- **E. Representation / Predicate Reduction**: Symbolic representations (BDDs, ANF, decision trees).

---

## 3. Benchmark Protocol & Test Fixtures

- **Bitcoin Header Fixtures**: Real Bitcoin headers evaluated include:
  1. Genesis Block (Height 0)
  2. Block 1
  3. Block 2
  4. Block 3
  5. Block 4
  6. Block 170 (Early transaction block)
- **Batch Sweeps**: Candidate nonces evaluated across 5 deterministic batch sizes:
  $$N \in \{16, 64, 256, 1024, 4096\}$$
- **Total Candidate Evaluations in Scaling Sweeps**: 32,736 candidate nonces.

---

## 4. Verification Gate Criteria

An experimental stage passes verification if and only if:
1. `reconstruction_mismatches == 0`
2. `state_mismatches == 0`
3. `digest_mismatches == 0`
4. `predicate_mismatches == 0`
5. `FP == 0` (False Positives)
6. `FN == 0` (False Negatives)
7. `exactness_status == True`
