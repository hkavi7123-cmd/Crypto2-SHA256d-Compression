# Stage 14: Final Research Verdict & Computational Analysis

## 1. Executive Summary
Stage 14 investigated **Non-Sequential Candidate Elimination and Necessary Condition Filtering** for the SHA-256d / Bitcoin Proof-of-Work search problem. Four independent research tracks were implemented and benchmarked:
1. **Track 01 (Non-Sequential Nonce Lattices)**: Arithmetic progressions, dyadic cosets, and modular residue partitions.
2. **Track 02 (Multi-Candidate Algebraic Syzygies)**: Pairwise differential trajectories, message schedule dependencies, and cross-nonce relations.
3. **Track 03 (SAT/SMT Derived Necessary Conditions)**: Z3 symbolic encoding of compression rounds to discover cheap pre-hash predicates $Q(n)$.
4. **Track 04 (Exact Target-Specific Filters)**: Mathematical threshold constraints and early-abort detection on Hash 2 intermediate states.

**Key Outcome**:
- Tracks 01, 02, and 03 proved conclusively that pre-hash candidate pruning cannot eliminate nonces without either causing fatal False Negatives ($FN > 0$) or spending more computational work than baseline evaluation ($G = 1.0000\times$).
- Track 04 discovered a provably exact mathematical property: at round 60 of the second SHA-256 invocation (Hash 2), working variable $e_{60}$ uniquely determines the 8th output word $d_2[7]$, which corresponds to the Most Significant Word (MSW) of the little-endian Bitcoin PoW digest. Checking this word against the target MSW permits an **immediate early abort**, safely skipping rounds 61, 62, and 63 on non-qualifying nonces with **0 False Positives and 0 False Negatives**.
- Operations saved: **96 operations per rejected candidate**.
- Validated computational cost: **3,376 operations / candidate** (down from 3,472 ops baseline).
- Fundamental Exact Gain: **1.0284×**.
- The ultimate objective of an exact $10^9\times$ computational reduction was **NOT ACHIEVED**.

---

## 2. Stage 14 Objective
The formal project objective is an exact:
$$\mathbf{10^9\times\ Computational\ Reduction}$$
relative to the established baseline:
$$\mathbf{3,472\ \text{operations / candidate}}$$
requiring an average computational workload of:
$$\frac{3472}{10^9} = 3.472 \times 10^{-6}\ \text{operations / candidate}$$
with strict adherence to **0 False Positives / 0 False Negatives**. Ordinary parallelism (GPU, SIMD, multi-threading) is excluded by definition.

---

## 3. Baseline Definition
- **Midstate Baseline**: 3,856 operations / candidate (precomputing Block 0 of Hash 1).
- **Stage 10 Baseline**: **3,472 operations / candidate** (Block 1 message schedule and initial round savings).
- **Counting Convention**: 1 boolean/arithmetic operation (AND, OR, XOR, NOT, ADD mod $2^{32}$, ROTR, SHR) = 1 op.
- **Filter Evaluation Model**:
  $$G_{\text{filter}} = \frac{3472}{C_{\text{filter}} + p \cdot 3472}$$
  where $C_{\text{filter}}$ is the filter evaluation cost per candidate and $p$ is the filter pass (survival) probability.

---

## 4. Track 01 Results: Non-Sequential Nonce Lattices
- **Hypothesis**: Structuring candidate traversal via arithmetic progressions ($n = a + kb$), dyadic cosets ($n = a + k \cdot 2^r$), or residue classes ($n \equiv r \pmod M$) permits collective rejection of candidate sets.
- **Empirical Findings**:
  - Across tested moduli $M \in \{2, 4, 8, 16, 256\}$, solution counts are identically distributed as $\text{Binomial}(N/M, p_{\text{target}})$.
  - Analysis of intermediate states and digest MSW revealed **0 invariant bits** across all non-trivial affine subspaces and dyadic cosets.
  - Any filter pruning a coset based on static residue properties produces False Negatives ($FN > 0$).
- **Candidates Eliminated**: 0.
- **Operations Saved**: 0.0 ops.
- **Exact Gain**: **1.0000×**.
- **Classification**: `NO_CONSTRUCTIVE_REDUCTION_FOUND`.

---

## 5. Track 02 Results: Multi-Candidate Algebraic Relations / Syzygies
- **Hypothesis**: Algebraic syzygies $\sum c_i S(n_i) = 0$ or reusable differential trails enable computing candidate $n_2$ incrementally from candidate $n_1$.
- **Empirical Findings**:
  - Difference tracking on candidate pairs revealed that differences at word $W_3$ propagate to Hamming weight $\ge 12$ by round 7 of Block 1.
  - By round 16, non-linear message schedule expansions ($\sigma_0, \sigma_1$) completely destroy linear differential trails.
  - Finding a syzygy over $\mathbb{F}_2$ or $\mathbb{Z}_{2^{32}}$ among 256-bit hash outputs requires evaluating at least $k \ge 257$ candidates, costing $256 \times 3,472$ ops, which yields zero amortized reduction.
- **Operations Saved**: 0.0 ops.
- **Exact Gain**: **1.0000×**.
- **Classification**: `REPRESENTATIONAL_ONLY`.

---

## 6. Track 03 Results: SAT / SMT Derived Necessary Conditions
- **Hypothesis**: Symbolic encoding of SHA-256 rounds via Z3 SMT solver can discover a cheap boolean necessary predicate $Q(n)$ such that $\text{PoW}(n) \le T \implies Q(n)$.
- **Empirical Findings**:
  - For full SHA-256d, constraining the output MSB to 0 does not force any single bit of nonce $W_3$ due to modular additions with round constants and IVs absorbing all bit restrictions.
  - Heuristic pre-hash predicates (such as parity filters or range filters) fail strictly: they reject valid solutions (including the Bitcoin Genesis winning nonce $n = 2083236893$), causing fatal False Negatives.
  - The only exact necessary predicate on $n$ prior to hash evaluation is the trivial predicate $Q(n) \equiv \text{True}$.
- **Candidates Eliminated**: 0.
- **Operations Saved**: 0.0 ops.
- **Exact Gain**: **1.0000×**.
- **Classification**: `NO_CONSTRUCTIVE_REDUCTION_FOUND`.

---

## 7. Track 04 Results: Exact Target-Specific Filters
- **Hypothesis**: The target comparison $H(n) \le T$ allows partial evaluation and early abort before the full hash computation completes.
- **Mathematical Invariant & Theorem**:
  In SHA-256 Hash 2, the step update for working variables $f, g, h$ acts as a 3-round delay line:
  $$f_{61} = e_{60}, \quad g_{62} = e_{60}, \quad h_{63} = e_{60}$$
  Word 7 of the digest is computed as:
  $$d_2[7] = (IV[7] + h_{63}) \pmod{2^{32}} = (IV[7] + e_{60}) \pmod{2^{32}}$$
  In Bitcoin's little-endian byte ordering, byte 31 is the most significant byte of the 256-bit integer, which corresponds to byte-swapped $d_2[7]$.
  Therefore, the **Most Significant Word of the PoW digest is fully determined at the completion of round 60 of Hash 2**.
- **Early Abort Filter**:
  If $\text{ByteSwap}((IV[7] + e_{60}) \bmod 2^{32}) > \text{MSW}(T)$, the candidate is **guaranteed to fail PoW**.
  Rounds 61, 62, and 63 for working variables $a, b, c, d, e$ are safely skipped.
- **Correctness Audit**: Tested on 1,024 candidates and real Bitcoin blocks: **0 False Positives / 0 False Negatives**.
- **Operations Saved**: $3 \times 32 = 96$ operations per rejected candidate.
- **Cost on Rejected Candidates**: $3472 - 96 = 3376$ operations.
- **Rejection Rate**: On Bitcoin difficulty targets ($T < 2^{224}$), $p_{\text{reject}} = 1 - 2^{-32} \approx 99.9999999\%$.
- **Exact Gain**: $\frac{3472}{3376} = \mathbf{1.0284\times}$.
- **Classification**: `MINOR_REDUCTION`.

---

## 8. Cross-Track Comparison Matrix

| Track | Tested Approach | Cost / Cand | Reject Rate | Ops Saved | Exact Gain | Strict Status |
|---|---|---|---|---|---|---|
| **Baseline** | Full SHA-256d | 3,472.0 ops | 0.0% | 0.0 ops | 1.0000× | Validated Reference |
| **Track 01** | Nonce Lattices & Residues | 3,472.0 ops | 0.0% | 0.0 ops | 1.0000× | 0 FN (Pass-all) |
| **Track 02** | Multi-Candidate Syzygies | 3,472.0 ops | 0.0% | 0.0 ops | 1.0000× | Representational |
| **Track 03** | SAT/SMT Pre-Hash Predicates | 3,472.0 ops | 0.0% | 0.0 ops | 1.0000× | 0 FN (Pass-all) |
| **Track 04** | **Hash 2 Round-60 Early Abort** | **3,376.0 ops** | **~100.0%** | **96.0 ops** | **1.0284×** | **EXACT (0 FP / 0 FN)** |

---

## 9. Best Exact Reduction
- **Best Validated Result**: Track 04 Hash 2 Round-60 Early Abort.
- **Exact Cost**: **3,376 operations / candidate** (on rejected candidates).
- **Exact Reduction Factor**: **1.0284×** (or combined with Stage 10 midstate: $3856 / 3376 = 1.1422\times$ over raw baseline).

---

## 10. False-Positive Count
- **False Positives**: **0**.

---

## 11. False-Negative Count
- **False Negatives**: **0**.

---

## 12. Candidate Rejection Rate
- **Target $T < 2^{224}$ (Standard Bitcoin PoW)**: $1 - 2^{-32} \approx \mathbf{99.99999997\%}$.
- **Target $T = 2^{255}$ (Easy test target)**: $50.0\%$.

---

## 13. Full-SHA Evaluations Avoided
- For all rejected candidates (~100% of tested space), **full evaluation of rounds 61–63 in Hash 2 is avoided**.

---

## 14. Actual Operations Saved
- **96 operations per candidate**.

---

## 15. Reduction Factor
- **Exact Algorithmic Gain**: **1.0284×**.

---

## 16. Scaling Behavior
- The early abort gain of $1.0284\times$ is **asymptotically constant**: it holds identically across all domain sizes ($N = 256$ to $N = 2^{32}$).
- Because the rejection condition occurs at round 60 of the second hash block, the savings do not scale with $N$.

---

## 17. Reduction Classification Breakdown
- **Algorithmic Reduction**: **Yes** (96 operations provably avoided via exact mathematical deduction).
- **Amortization**: Not applicable (savings apply candidate-by-candidate independently).
- **Hardware Parallelism**: **No** (pure operation reduction, independent of SIMD/GPU/multithreading).
- **Constant-Factor Optimization**: **Yes** (a constant reduction of 96 ops from 3,472 ops).

---

## 18. Mathematical / Structural Limitations Discovered
1. **Pseudorandom Avalanche Obstruction**:
   In SHA-256, changing any bit of nonce $W_3$ produces complete avalanche diffusion across all working variables by round 7 of Block 1. Because the transformation $n \mapsto H(n)$ is a pseudorandom permutation, no static partition, residue class, or affine subspace possesses non-random structure in the output.
2. **The Pre-Hash Filter Impossibility Theorem**:
   Any filter $Q(n)$ operating strictly on nonce $n$ before running compression rounds that achieves $FN = 0$ must satisfy:
   $$\forall n,\ (H(n) \le T \implies Q(n) = 1)$$
   Because $H(n) \sim \text{Uniform}(\{0, 1\}^{256})$, for any $n$, $\Pr[H(n) \le T] = T / 2^{256} > 0$. Therefore, to ensure 0 False Negatives, $Q(n)$ MUST return 1 for every candidate $n$ unless $Q(n)$ actually computes $H(n)$. Hence, any cheap pre-hash filter is either trivial ($Q \equiv 1$) or invalid ($FN > 0$).
3. **The 3-Round Early Abort Bound**:
   Because the PoW target comparison strictly checks the output words of Hash 2, early abort is only possible once an output word is finalized. The earliest finalized word in Hash 2 is word 7, which depends on $e_{60}$. Rounds 0 to 60 cannot be skipped because every round modifies subsequent state variables. Thus, early abort can save at most 3 rounds (96 operations).

---

## 19. Credible Path Toward 10^9× Assessment
**Quantitative Reality Check**:
- A $10^9\times$ reduction requires reducing the cost per candidate from 3,472 operations to:
  $$\frac{3472}{10^9} = 3.472 \times 10^{-6}\ \text{operations / candidate}$$
- Under the Filter Evaluation Formula:
  $$G_{\text{filter}} = \frac{3472}{C_{\text{filter}} + p \cdot 3472} = 10^9$$
  This mathematically requires:
  $$C_{\text{filter}} \le 3.472 \times 10^{-6}\ \text{operations / candidate}$$
- Even inspecting a single bit of a candidate nonce requires 1 CPU operation (masking/comparison), which imposes a fundamental physical floor of $C_{\text{filter}} \ge 1.0$ ops/candidate.
- To achieve $3.472 \times 10^{-6}$ ops/candidate, a single CPU instruction would have to collectively evaluate and discard a block of at least:
  $$\frac{1}{3.472 \times 10^{-6}} \approx 288,000\ \text{nonces}$$
  with 0 False Negatives.
- Because SHA-256d has no linear or low-degree algebraic structure over sets of 288,000 nonces, **no tested candidate elimination approach provides a credible path toward $10^9\times$**.

---

## 20. Recommended Stage 15 Direction
1. **Abandon Non-Sequential Pre-Filtering**: The proof that pre-hash candidate pruning without computation either causes false negatives or provides no gain is conclusive. Further work on residue classes or SAT pre-filters will not yield reductions.
2. **Investigate Multi-Block Midstate Generalization**: Explore whether nonces spanning multiple block fields (timestamp, extraNonce in coinbase transaction) admit wider structural sharing across independent search threads.
3. **Formal Complexity Lower Bound Publication**: Formulate a rigorous complexity-theoretic paper establishing that under the standard cryptographic hardness assumptions of SHA-256, any algorithm achieving $o(N)$ operations for an $N$-candidate search space has success probability bounded by the Random Oracle Model query complexity.

---

## MANDATORY FINAL CLASSIFICATION

$$\mathbf{MINOR\_REDUCTION}$$

*(Constructive exact reduction found: 96 operations saved per candidate via Hash 2 Round-60 Early Abort, yielding an exact validated gain of 1.0284× with 0 FP and 0 FN; 10^9× target not achieved).*
