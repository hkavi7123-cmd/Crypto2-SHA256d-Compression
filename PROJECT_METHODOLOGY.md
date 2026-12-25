# Project Methodology

## 1. Scientific Research Framework

The crypto2 project executed a rigorous, 58-stage empirical research methodology designed to evaluate computational compression claims on the Bitcoin SHA-256d Proof-of-Work algorithm. The methodology strictly enforces exactness verification, complete operation accounting, and clear domain separation between arithmetic computational compression, energy efficiency, and hardware parallelism.

---

## 2. Canonical SHA-256d Baseline & Operation Accounting Rules

To measure genuine computational compression without ambiguity, all candidate transformations were benchmarked against a strict **32-bit SHA-256 Arithmetic Operation Cost Model**:

### Primitive Operation Costs:
* `add32` (32-bit modular addition): 1 operation
* `ROTR` / `SHR` (bitwise rotation / shift): 1 operation
* `XOR` / `AND` / `NOT` (bitwise logic): 1 operation
* $\sigma_0(x) = \text{ROTR}^7(x) \oplus \text{ROTR}^{18}(x) \oplus \text{SHR}^3(x)$: 5 operations (2 ROTR + 1 SHR + 2 XOR)
* $\sigma_1(x) = \text{ROTR}^{17}(x) \oplus \text{ROTR}^{19}(x) \oplus \text{SHR}^{10}(x)$: 5 operations
* $\Sigma_0(a) = \text{ROTR}^2(a) \oplus \text{ROTR}^{13}(a) \oplus \text{ROTR}^{22}(a)$: 5 operations
* $\Sigma_1(e) = \text{ROTR}^6(e) \oplus \text{ROTR}^{11}(e) \oplus \text{ROTR}^{25}(e)$: 5 operations
* $Ch(e, f, g) = (e \land f) \oplus (\neg e \land g)$: 4 operations
* $Maj(a, b, c) = (a \land b) \oplus (a \land c) \oplus (b \land c)$: 5 operations

### Single Block Compression Breakdown (64 rounds):
* **Round Operations**: 64 rounds $\times$ 26 ops/round = 1,664 ops
* **Feed-Forward Addition**: 8 additions = 8 ops
* **Message Schedule Expansion**: 48 words $\times$ 14 ops/word = 672 ops
* **Total Work per Block**: **2,344 ops**

### Canonical SHA-256d Double Hash Baseline per Candidate:
* **Pass 1 Compression (Chunk 1 + Chunk 2)**: 2,344 ops
* **Pass 2 Compression (Single 64-byte Chunk)**: 2,344 ops
* **Total Baseline Work per Candidate Nonce**: **4,688 ops**

---

## 3. Reusable Computation Analysis

An 80-byte Bitcoin block header is processed in Pass 1 as two 64-byte message block chunks:
* **Chunk 1 (Bytes 0–63)**: Fully invariant across all candidates for a given header block template.
* **Chunk 2 (Bytes 64–79 + Padding)**:
  - Bytes 64–75: 12 invariant header bytes (Merkle root suffix, timestamp, bits).
  - Bytes 76–79: 4 candidate nonce bytes.
  - Bytes 80–127: 48 bytes of fixed SHA-256 padding (`0x80000000` followed by zeros and bit-length `0x00000280`).

### Invariant Identification:
Because 40 bytes (10 32-bit words) of Chunk 2 are constant zeros (`W[5..14] = 0`), the standard expansion recurrence:

$$W[i] = \sigma_1(W[i-2]) + W[i-7] + \sigma_0(W[i-15]) + W[i-16]$$

contains terms that evaluate to zero for early message expansion words ($W[16..32]$). This structural zero-padding allows terms dependent solely on header invariant words ($W[0..2], W[4], W[15]$) to be precalculated once per block header.

---

## 4. Exploration of Approaches Across Stages (1–58)

The project systematically tested five major methodological paradigms:

### A. Symbolic & Decision Diagram Approaches (Stages 1–6, 51)
Attempted to represent candidate search using Binary Decision Diagrams (BDDs), SAT/SMT solvers, and Algebraic Normal Form (ANF) polynomials. 
* *Finding*: BDD decision nodes expanded exponentially, and ANF degree constraints ($d \le 8$) proved that PoW predicate functions are dense, preventing sublinear representation.

### B. Differential & State Automata Approaches (Stages 44–46, 48, 52–54)
Tested XOR differential signatures between candidate nonces, GF(2) linear basis encodings, and reduced state equivalence classes.
* *Finding*: Bitwise carry propagation overhead and unique intermediate state creation exceeded direct evaluation costs ($\text{CCF} < 1.0$).

### C. Round Cuts & Predicate Filters (Stages 11, 15A, 29, 49)
Tested backward predicate slicing and meet-in-the-middle round cut splits.
* *Finding*: Intermediate states across nonces are unique, preventing cross-candidate state sharing; logical savings were negated by hardware branch penalties.

### D. Physical, Energy & Vector Optimizations (Stages 12–14, 20–27, 30–37)
Evaluated hardware vectorization (SIMD lane interleaving) and CPU package energy control (voltage, frequency, core affinity).
* *Finding*: Established key domain separation. Package energy reduction (~80x J/hash) and SIMD throughput gains are physical runtime optimizations, not SHA arithmetic reductions.

### E. First-Order & Second-Order Message-Schedule Factorization (Stages 55–57)
* **Stage 55/56 (First-Order)**: Precomputed header-invariant expansion words $W[16]$ and $W[17]$ (28 setup ops/header), saving 28 gross ops per candidate ($\text{CCF} = 1.006005$).
* **Stage 57 (Second-Order)**: Developed second-order schedule factorization. Precomputed first-order words $W[16], W[17]$ plus second-order constant terms $K_{18}, K_{19}, K_{31}, K_{32}$ (57 setup ops/header), factorizing recurrence relations for $W[18..32]$ down to 1–7 ops per word.

---

## 5. Stage 57 Second-Order Message-Schedule Factorization

Stage 57 represents the strongest validated algorithmic compression method in the crypto2 project.

### Algebraic Mechanics:
For words $W[18..32]$ in Chunk 2:
* $W[18] = \sigma_1(W[16]) + W[11] + \sigma_0(W[3]) + W[2]$
* Since $W[11] = 0$, this simplifies to $W[18] = \text{Const}_{18} + \sigma_0(W[3])$, where $\text{Const}_{18} = \sigma_1(W[16]) + W[2]$ is precomputed during header setup.
* Similar algebraic collapsing is extended through second-order terms $K_{19}, K_{31}, K_{32}$, reducing candidate expansion work for $W[18..32]$ from 14 ops/word down to 1–7 ops/word.

### Quantitative Breakdown:
* **Header Setup Overhead**: 57 operations per header
* **Chunk 2 Schedule Work per Candidate**: Reduced from 672 ops to **521 ops**
* **Gross Operations Saved per Candidate**: **151 ops**
* **Net Operations Saved per Candidate**: $151 - \frac{57}{N}$ ops

---

## 6. Independent Oracle Validation & Exactness Gates

Every candidate evaluated in Stage 57 was passed through an independent canonical reference oracle (`sha256d_reference`). 

An experimental stage passed verification if and only if:
1. `reconstruction_mismatches == 0` (Factorized schedule matches canonical $W[0..63]$)
2. `state_mismatches == 0` (Intermediate round states match canonical $A..H$)
3. `digest_mismatches == 0` (Final 256-bit hash digest matches canonical output)
4. `predicate_mismatches == 0` (Difficulty threshold check matches canonical boolean)
5. `FP == 0` (Zero false positive candidate acceptances)
6. `FN == 0` (Zero false negative candidate rejections)
7. `exactness_status == True`
