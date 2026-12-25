# Viva Voce Questions & Answers — Crypto2 Project

Here are 25 key viva questions and concise, accurate answers for the project defense.

---

### Q1: What is the main objective of the crypto2 project?
**Answer:** The main objective of crypto2 was to empirically investigate whether the double SHA-256 (SHA-256d) Proof-of-Work algorithm used in Bitcoin can be algorithmically compressed, factorized, or accelerated beyond standard direct evaluation, while maintaining 100% output exactness.

---

### Q2: What is the strongest validated result achieved in this project?
**Answer:** The strongest validated result is **Stage 57 (Second-Order Message-Schedule Factorization)**. It eliminates 151 gross 32-bit arithmetic operations per candidate nonce, achieving a Maximum Factorized Engine Computational Compression Factor (CCF) of **1.033275** and an asymptotic scaling factor $\alpha = \mathbf{0.967797}$.

---

### Q3: How many total research stages were conducted in the project?
**Answer:** The project conducted **58 distinct research stages** (Stages 1 through 58), systematically testing symbolic, graph, differential, hardware, energy, and algebraic message expansion approaches.

---

### Q4: Why is SHA-256d candidate evaluation in Bitcoin amenable to message schedule factorization?
**Answer:** Bitcoin block headers are split into two 64-byte chunks in Pass 1. Chunk 1 is 100% header-invariant across nonces. Chunk 2 contains 12 header-invariant bytes, 4 candidate nonce bytes, and 40 bytes of fixed zero-padding (`W[5..14] = 0`). This heavy zero-padding simplifies message expansion recurrences ($W[18..32]$) into factorizable constant equations.

---

### Q5: What is the baseline arithmetic operation count for one SHA-256d candidate evaluation?
**Answer:** Standard double SHA-256 hashing requires **4,688 32-bit operations per candidate nonce** (Pass 1 compression = 2,344 ops, Pass 2 compression = 2,344 ops).

---

### Q6: How many gross operations are saved per candidate in Stage 57?
**Answer:** **151 gross operations** are saved per candidate out of the 672 operations required for canonical Chunk 2 message expansion.

---

### Q7: What is the setup cost for Stage 57, and why must it be charged?
**Answer:** Stage 57 requires **57 setup operations per block header** to precompute first-order schedule words ($W[16], W[17]$) and second-order constants ($K_{18}, K_{19}, K_{31}, K_{32}$). Charging setup costs is mandatory to ensure net arithmetic operation savings are accurately measured.

---

### Q8: What is the formula for Net Operations Eliminated?
**Answer:** 
$$\text{Net Ops Eliminated} = (\text{Gross Ops Saved per Candidate} \times N) - \text{Total Setup Overhead}$$
For Stage 57, $\text{Net Ops Eliminated} = (151 \times N) - 57$.

---

### Q9: What does Computational Compression Factor (CCF) measure?
**Answer:** CCF measures the ratio of baseline candidate arithmetic operations to factorized candidate arithmetic operations:
$$\text{CCF} = \frac{\text{Baseline Candidate Ops}}{\text{Factorized Candidate Ops}} = \frac{4,688}{4,537} = 1.033275$$
A CCF of 1.033275 represents a 3.33% arithmetic work reduction.

---

### Q10: What does Asymptotic Scaling Alpha ($\alpha$) mean?
**Answer:** Scaling Alpha ($\alpha$) is the ratio of factorized candidate work to baseline candidate work ($\alpha = 4537 / 4688 = 0.967797$). Because $\alpha < 1.0$, it proves that as the number of evaluated candidates $N$ increases, total work grows slower than the baseline.

---

### Q11: How many total candidate nonces were evaluated in the scaling validation sweeps?
**Answer:** A total of **32,736 candidate nonces** were evaluated across deterministic batch sweeps ($N \in \{16, 64, 256, 1024, 4096\}$) and multiple real Bitcoin block headers.

---

### Q12: How many net arithmetic operations were eliminated in the scaling sweeps?
**Answer:** A cumulative total of **4,941,426 net operations** were eliminated across all batch evaluation sweeps in Stage 57 Part 2.

---

### Q13: What were the exactness verification results for Stage 57?
**Answer:** Verification against the canonical independent oracle yielded:
* Reconstruction Mismatches = 0
* State Mismatches = 0
* Digest Mismatches = 0
* Predicate Mismatches = 0
* False Positives (FP) = 0
* False Negatives (FN) = 0
* Exactness Status = `True`

---

### Q14: Did the project break SHA-256 security?
**Answer:** **No.** SHA-256 security remains completely intact. The project does not invert SHA-256 or compromise its collision/preimage resistance. It merely factorizes linear message expansion recurrences in padding-heavy block chunks.

---

### Q15: Does crypto2 provide sublinear ($O(\log N)$) candidate evaluation?
**Answer:** **No.** Candidate evaluation remains linear ($O(N)$). The achieved compression is a **constant-factor reduction** ($\text{CCF} = 1.033275$, $\alpha = 0.967797$).

---

### Q16: What is "Domain Separation" in this project?
**Answer:** Domain separation is the explicit scientific requirement to separate arithmetic computational compression (saving SHA operations) from hardware vectorization (SIMD throughput), physical package energy tuning (~80x J/hash), memory reduction (qubits/DAGs), and symbolic representation size.

---

### Q17: Why are package energy floor reductions (~80x J/hash) not counted as algorithmic compression?
**Answer:** Package energy reductions achieved in Stages 22–37 (~80x J/hash) were obtained via CPU power isolation, core parking, and frequency scaling. These are hardware/platform power management techniques, not reductions in SHA-256 arithmetic operations.

---

### Q18: What did the project discover regarding symbolic representations like Binary Decision Diagrams (BDDs) and ANF polynomials (Stages 1–6, 51)?
**Answer:** BDD decision nodes expanded exponentially, and ANF polynomial degree fitting confirmed that Proof-of-Work predicates are dense ($d \le 8$), proving that symbolic representation overhead exceeds direct evaluation.

---

### Q19: What was learned from differential transition signatures and GF(2) linear bases (Stages 44–46, 48)?
**Answer:** Bitwise carry propagation overhead when computing XOR differentials between candidates dominated evaluation costs, resulting in $\text{CCF} < 1.0$ (net negative compression).

---

### Q20: What was the finding from meet-in-the-middle round cut attempts (Stage 15A, 49)?
**Answer:** Unique intermediate compression states across candidate nonces prevented sharing middle round states across nonces, causing round cut overhead to exceed baseline work ($\text{CCF} < 0.25$).

---

### Q21: What was achieved in Stage 16A Reversible Quantum Circuit Optimization?
**Answer:** Stage 16A used a sliding-window scheduler to reduce peak qubit memory requirement by **58.51%** and T-count depth by **8.09%** for quantum circuit representations of SHA-256.

---

### Q22: What was the contribution of Stage 55/56 (First-Order Factorization)?
**Answer:** Stage 55/56 precomputed first-order invariant message expansion words $W[16]$ and $W[17]$ (28 setup ops), saving **28 gross operations per candidate** ($\text{CCF} = 1.006005$). Stage 57 extended this to second-order factorization, improving gross savings to 151 ops (a 5.39x improvement).

---

### Q23: How was the canonical ground truth established?
**Answer:** Every candidate trace, intermediate round state, 256-bit digest, and difficulty predicate was compared directly against an independent Python/C reference implementation (`sha256d_reference`).

---

### Q24: What are the main limitations of this research?
**Answer:** 
1. Compression applies specifically to padding-heavy message blocks (Chunk 2) and does not apply to arbitrary SHA-256 inputs.
2. Compression is a constant-factor reduction ($\text{CCF} = 1.033275$), not sublinear.
3. Exploiting savings in production mining requires custom ASIC schedule unit co-design.

---

### Q25: What is the most promising future scope for this work?
**Answer:** 
1. Investigating partial schedule precomputation in Pass 2 ($W[8..15]$).
2. Synthesizing Stage 57 schedule recurrence hardware into custom silicon ASIC schedule units.
3. Multi-header extranonce co-optimization to amortize setup costs across block templates.
