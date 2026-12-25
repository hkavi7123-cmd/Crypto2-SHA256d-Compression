# Stage 14 Research Log

## 1. Project Initialization & Oracle Integration
- **Ground Truth Baseline**: Preserved 3,472 ops/candidate established in Stage 10.
- **Reference Oracle**: Built `stage14/oracle/` wrapping `hashlib` double-SHA256 and bit-level round trackers. Verified against Bitcoin Genesis block (Nonce: 2083236893, Target: 0x1d00ffff) and Block 1 (Nonce: 2573394689).
- **Core Auditor**: Established `CorrectnessAuditor` with strict 0 FP / 0 FN enforcement.

## 2. Track 01 — Non-Sequential Nonce Lattices
- **Hypothesis**: Candidates $n$ partitioned into arithmetic progressions $a + kb$, dyadic cosets $a + k \cdot 2^r$, or modular residue classes $n \equiv r \pmod M$ might exhibit non-uniform solution distributions or invariant bits, permitting collective elimination.
- **Experimental Test**: Tested moduli $M \in \{2, 4, 8, 16, 256\}$ across small domains ($N=4096$) and dyadic cosets fixing 1 to 8 lower bits.
- **Result**: Under SHA-256 diffusion, intermediate states and output MSW achieve full entropy. No residue class or coset has zero solutions across all targets.
- **Verdict**: Collective rejection without individual candidate evaluation produces False Negatives $> 0$. Exact gain: **1.0000×**.

## 3. Track 02 — Multi-Candidate Algebraic Relations / Syzygies
- **Hypothesis**: Algebraic syzygies $\sum c_i S(n_i) = 0$ or reusable differential trails might allow candidate $n_2$ to be computed at near-zero incremental cost given candidate $n_1$.
- **Experimental Test**: Computed round-by-round XOR and modular differences $\Delta_t = S^{(t)}(n_1) \oplus S^{(t)}(n_2)$ for adjacent nonces and arbitrary pairs.
- **Result**: Nonce differences at word $W_3$ propagate to Hamming weight $\ge 12$ by round 7. By round 16, difference diffusion across rotation schedules eliminates all linear trails.
- **Verdict**: Exploiting multi-candidate relations requires work equal to or greater than direct evaluation. Class: `REPRESENTATIONAL_ONLY`. Exact gain: **1.0000×**.

## 4. Track 03 — SAT / SMT Derived Necessary Conditions
- **Hypothesis**: Z3 symbolic encoding of SHA-256 rounds might uncover cheap necessary bit predicates $Q(n)$ such that $\text{PoW}(n) \le T \implies Q(n)$.
- **Experimental Test**: Formulated BitVec constraints over reduced rounds (1 to 4 rounds) and full 64 rounds. Evaluated heuristic predicates (parity, range).
- **Result**: Imposing MSB=0 on the output of even 1 round of SHA-256 does not constrain any single bit of nonce $n$ due to constant additions and bitwise rotations. Heuristic filters prune valid nonces (e.g. Genesis winning nonce), causing False Negatives.
- **Verdict**: No cheap pre-hash necessary condition exists without evaluating the compression rounds. Exact gain: **1.0000×**.

## 5. Track 04 — Exact Target-Specific Filters
- **Hypothesis**: The target threshold comparison $H(n) \le T$ can be evaluated on intermediate states before finishing Hash 2.
- **Mathematical Discovery**: In Hash 2, working variable $e_{60}$ computed at the end of round 60 shifts through registers $f_{61}, g_{62}, h_{63}$. Word 7 of Hash 2 is identically $(IV[7] + e_{60}) \pmod{2^{32}}$. In Bitcoin little-endian format, this word is the Most Significant Word (MSW) of the final 256-bit hash.
- **Experimental Test**: Evaluated candidate nonces using early abort: if $\text{ByteSwap}((IV[7] + e_{60}) \bmod 2^{32}) > \text{MSW}(T)$, abort rounds 61..63.
- **Result**:
  - Validated on 1,024 candidates and winning nonces: 0 False Positives, 0 False Negatives.
  - Operations saved on rejected candidates: 96 operations.
  - Cost per rejected candidate: $3472 - 96 = 3376$ ops.
  - Rejection rate on Bitcoin difficulty ($T < 2^{224}$): $1 - 2^{-32} \approx 99.9999999\%$.
  - Exact reduction factor: $3472 / 3376 = \mathbf{1.0284\times}$.
- **Verdict**: Constructive minor reduction found. Exact gain: **1.0284×**.
