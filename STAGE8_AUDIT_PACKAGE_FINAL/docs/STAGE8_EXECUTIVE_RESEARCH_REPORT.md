# STAGE 8 — EXECUTIVE RESEARCH REPORT
## EXACT TARGET-DIRECTED PROOF-OF-WORK RESEARCH TOWARD 10³×

---

## 1. Executive Result

**Classification**: **10³ PROGRESS (10³ NOT ACHIEVED)**

Stage 8 investigated whether the Bitcoin Proof-of-Work predicate:
$$P_T(x) \equiv [\text{SHA256}(\text{SHA256}(x)) < T]$$
can be decided without evaluating the full 256-bit hash. 

Key verified findings on the available hardware (12th Gen Intel Core i5-12450HX):
1. **Fundamental Algorithmic Reduction**:
   - Baseline midstate operation cost: **3,856 operations/candidate**.
   - Fully optimized target-directed cost: **3,540 operations/candidate**.
   - Fundamental algorithmic gain: **$1.0893\times$** ($+8.93\%$ reduction vs midstate baseline, **$1.4531\times$** vs unoptimized naive reference).
2. **Software Runtime Improvement**:
   - Single-threaded C scanner throughput increased from **15.877 Mnonces/s** (`shani_full`) to **17.861 Mnonces/s** (`shani_early`), a measured gain of **$1.125\times$** ($+12.50\%$).
   - Skip of full digest unpack/comparison adds **$+9.18\%$** (`shani_h7`).
   - Round-61 early exit adds an additional **$+3.04\%$** (`shani_early` vs `shani_h7`).
3. **Hardware Acceleration Factor**:
   - Multi-threaded hardware acceleration reaches **167.086 Mnonces/s** (334.173 Mcompressions/s) on 8 threads, representing a **$114.91\times$** speedup over the single-threaded scalar reference (1.454 Mnonces/s). This gain is strictly attributed to Intel SHA-NI hardware instructions and multi-core parallelism, NOT algorithmic reduction.
4. **Target-Directed Early Certification**:
   - The value **$99.9999999767\%$** ($1 - 2^{-32}$) is the theoretical nonzero probability for a uniformly distributed 32-bit $H_7$ word. The empirical 10,000-candidate and 100,000-candidate experiments verified exactness ($FP=0, FN=0$) and early exit on all nonces where $H_7 \ne 0$ via the exact identity $H_7 == 0 \iff e_{61} == 0xA41F32E7$, without empirically claiming an 11-decimal probability measurement.
5. **Exactness**:
   - **0 False Positives**, **0 False Negatives** across 100,000 candidate nonces, 10,000 random inputs, boundary targets, generalized byte-prefix filter ($j=1,2,3,4$), and the Bitcoin Genesis block.
6. **1000× Target**:
   - **NOT ACHIEVED**. Remaining gap to $10^3\times$ is **$917.97\times$**.

---

## 2. Stage 7 Baseline

The Stage 7 baseline established:
- **DRDP Abstract Operation Reduction**:
  Reference abstract cost: 1,672 ops. DRDP cost: 1,532 ops.
  $$G_{\text{DRDP}} = \frac{1672}{1532} = 1.09138\times$$
- **Whole-Round G4 Operator**:
  104 ops $\rightarrow$ 92 ops ($G_{G4} = 1.13043\times$).
- **Metric Classification Disambiguation**:
  - G4 standalone micro-benchmark: $\sim 1.562\times$ (local loop only, not end-to-end DRDP).
  - DRDP end-to-end software runtime: $5.803\,\text{s} / 4.620\,\text{s} \approx 1.256\times$.
  - Intel SHA-NI hardware acceleration: ISA hardware execution, not algorithmic reduction.
- **Correction on Theoretical Bounds**:
  The unproven Stage 7 Round-4 "LinearCoordRank" statement is treated as an empirical property of the evaluated coordinate basis, not a universal impossibility theorem.

---

## 3. Research Question

Prior research focused exclusively on compressing the SHA-256 circuit:
$$\min C(\text{SHA256}(x)) \quad \text{s.t.} \quad H_{\text{new}}(x) = H_{\text{ref}}(x)$$
Stage 8 addresses the target-directed question:
$$\min C(P_T(x)) \quad \text{s.t.} \quad P_T(x) \equiv [H(x) < T] \quad \forall x$$
Can the predicate be decided exactly without evaluating unnecessary rounds, state registers, or trailing digest words?

---

## 4. Exact Target Predicate

In Bitcoin PoW:
$$H(x) = \text{SHA256}(\text{SHA256}(\text{header}_{80}))$$
The 32-byte digest is formatted in little-endian order as a 256-bit integer $I$:
$$I = \sum_{i=0}^7 H_i^{(2)} \cdot 2^{32 \cdot i}$$
The most significant word (MSW) of the integer is $H_7^{(2)}$.
For any target $T < 2^{224}$ (requiring 32 or more leading zeros):
$$I < T \implies H_7^{(2)} = 0$$
If $H_7^{(2)} > 0$, then $I \ge T$ with 100% mathematical certainty.

---

## 5. Route A Results — Hash-Prefix / Target Certification

- **Mechanism**: Evaluates the lexicographic decision procedure using the exact shift-register identity:
  $$h_{64} = e_{61} \implies H_7 = 0x5BE0CD19 + e_{61} \pmod{2^{32}}$$
  $$H_7 = 0 \iff e_{61} = 0xA41F32E7$$
- **Empirical Measurement**: Across 10,000 block headers and 100,000 candidate nonces, 100% of nonces with $H_7 \ne 0$ were rejected at round 61 entry ($FP=0, FN=0$).
- **Rounds Saved**: 3 rounds in Hash 2 (rounds 61, 62, 63) plus feed-forward additions.
- **Theoretical Early Rejection Rate**: $P(H_7 \ne 0) = 1 - 2^{-32} \approx 99.9999999767\%$ under the standard uniform distribution assumption.
- **Status**: **VERIFIED & RETAINED**.

---

## 6. Route B Results — Exact Interval Propagation

- **Mechanism**: Propagated exact integer intervals $[L, U]$ and 3-valued bitmask intervals $(v, m)$ through SHA-256 ARX operations.
- **Findings**:
  - Addition modulo $2^{32}$ wrap-around expands single intervals to $[0, 2^{32}-1]$.
  - $\Sigma_0$ and $\Sigma_1$ rotations rotate high-order carry uncertainties into low-order bits.
  - Known-bit percentage drops from 87.5% at round 3 to **0.0% by round 6**.
- **Status**: **KILLED** (Interval bounds expand to trivial domain within 6 rounds).

---

## 7. Route C Results — Bit-Sliced Target Predicate

- **Mechanism**: Traced the backward dependency cone of the MSB of $H_7$ (bit 31 of $e_{61}$).
- **Findings**:
  - Round 61: 1 active state bit.
  - Round 60: 64 active state bits (25%).
  - Round 59: 192 active state bits (75%).
  - Round 57: **256 active state bits (100% saturation)**.
- **Status**: **KILLED** (Bit slicing cannot prune state computation prior to round 58).

---

## 8. Route D Results — Exact Backward Constraint Propagation

- **Mechanism**: Inversion of target equality $e_{61} == 0xA41F32E7$ backward through round 60.
- **Findings**:
  - $e_{61} = d_{60} + T_{1,60} \pmod{2^{32}}$. For all $2^{32}$ choices of $d_{60}$, $T_{1,60}$ is uniquely fixed, yielding an underdetermined nonlinear preimage in $e_{60}, f_{60}, g_{60}, h_{60}, W_{60}$.
  - Predecessor solution space grows by a factor of **$2^{32}$ per backward round** ($2^{224} \rightarrow 2^{256} \rightarrow 2^{288}$).
- **Status**: **KILLED** (Exponential state space explosion at round 60).

---

## 9. Route E Results — Bidirectional / Meet-in-the-Middle

- **Mechanism**: Investigated forward nonce propagation meeting backward target preimages.
- **Findings**:
  - Reduced-width demonstration ($w=4$, 32-bit state) found collisions with $2^{16}$ table entries.
  - Full-width SHA-256 scaling requires $O(2^{128})$ forward table entries ($\sim 10^{28}$ Petabytes) and $O(2^{128})$ operations.
  - Compared to standard forward PoW scanning ($2^{32}$ operations), MITM requires **$2^{96}\times$ ($10^{28}\times$) MORE work**.
- **Status**: **KILLED** (MITM is exponentially more expensive than forward scanning).

---

## 10. Route F Results — Second Hash Specialization

- **Mechanism**: Exploited the fixed 32-byte geometry of Hash 2 ($W_8=0x80000000, W_{9..14}=0, W_{15}=0x100$).
- **Findings**:
  - Message schedule zero pruning eliminates additions and sigmas on $W_{16} \dots W_{30}$ (**61 operations saved**).
  - Rounds 9..14 skip adding $W_t == 0$ (**6 operations saved**).
  - Constant folding on $K_8+W_8$ and $K_{15}+W_{15}$ (**2 operations saved**).
  - Round-61 early rejection (**75 operations saved**).
  - Total savings under Cost Model A (Full Second Hash: schedule + compression): **144 operations per candidate** ($1912 \rightarrow 1768$ ops).
  - Hash 2 fundamental gain: $1912 / 1768 = \mathbf{1.0814\times}$.
  - Under Cost Model B (Compression only): $1288 \rightarrow 1212$ ops (**76 operations saved**, $1.0627\times$).
  - Full itemized accounting is documented in [STAGE8_OPERATION_ACCOUNTING.md](file:///d:/crypto2/docs/STAGE8_OPERATION_ACCOUNTING.md).
- **Status**: **VERIFIED & RETAINED**.

---

## 11. Route G Results — Target-Specific Specialization

- **Taxonomy**:
  - General SHA-256: DRDP balanced adder tree, whole-round G4 operator.
  - Bitcoin double-SHA256: Midstate precomputation, Hash 2 padding specialization.
  - Target-Specific: Round-61 early exit ($e_{61} == 0xA41F32E7$).
- **Boundary Targets**: Verified $T=0$ ($O(1)$ False short-circuit), $T=2^{256}-1$ (identity check), and Difficulty 1 ($99.99999998\%$ early rejection).
- **Status**: **VERIFIED & RETAINED**.

---

## 12. Route H Results — Exact Partial-Evaluation Search

- **Search Outcome**:
  - 8 rules tested: 6 retained, 2 killed (speculative round-50 cut and carry-free approximations failed exactness).
  - Abstract cost per candidate:
    - Naive double-SHA256: 5,144 ops.
    - Midstate baseline: 3,856 ops.
    - Fully optimized target-directed: **3,540 ops**.
  - Reconciled 316-op reduction ($3856 - 3540 = 316$):
    - 140 ops: Block 1 DRDP associative tree reduction ($1912 \rightarrow 1772$)
    - 61 ops: Hash 2 schedule zero pruning ($624 \rightarrow 563$)
    - 6 ops: Hash 2 compression zero-word bypass ($W_{9 \dots 14} == 0$)
    - 2 ops: Hash 2 constant folding ($K_8+W_8, K_{15}+W_{15}$)
    - 75 ops: Round 61 early exit (skipping rounds 61..63 and feedforward additions)
    - 32 ops: Digest unpack and 256-bit compare bypass at early exit
    - Total: $140 + 61 + 6 + 2 + 75 + 32 = 316$ ops.
  - Fundamental gain vs midstate baseline: **$1.0893\times$** ($+8.93\%$).
- **Status**: **OPTIMAL COMPLETE PIPELINE**.

---

## 13. Exactness Verification

Executed [test_stage8_all.py](file:///d:/crypto2/tests/test_stage8_all.py) with 8 test levels:
1. NIST Known-Answer Tests (4 vectors): PASS
2. 10,000 Random Messages vs `hashlib`: PASS
3. 100,000 Random PoW Candidates: **FP = 0, FN = 0**
4. Boundary Targets: PASS
5. Bitcoin Genesis Block double-SHA256: PASS
6. Specialized Second Hash Expansion (10,000 random inputs): PASS
7. Identity $h_{64} == e_{61}$ (5,000 trials): PASS
8. Generalized Byte-Prefix Filter ($j=1,2,3,4$) & 8 Boundary Values: PASS (**FP = 0, FN = 0**)

All tests passed with bit-for-bit precision.

---

## 14. Performance Benchmarks

Measured on 12th Gen Intel Core i5-12450HX (MSVC 1950, 64-bit, `/O2 /Oi /Ot /GL /arch:AVX2`):

### Single-Threaded Scan Throughput (15 randomized trials)
| Implementation | Median Throughput (Mnonces/s) | Mcompressions/s | vs `shani_full` | vs `shani_h7` | Description |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `ref` | 1.454 | 2.908 | 0.09x | 0.08x | Pure C FIPS 180-4 reference (no midstate reuse) |
| `base` | 2.324 | 4.648 | 0.15x | 0.13x | Scalar midstate reuse, full 64 rounds x 2 |
| `scalar` | 2.420 | 4.840 | 0.15x | 0.14x | Optimized scalar C loop |
| `avx2_full` | 11.489 | 22.977 | 0.72x | 0.66x | 8-way AVX2 SIMD with full digest unpack |
| `avx2` | 12.907 | 25.814 | 0.81x | 0.74x | 8-way AVX2 SIMD with early H7 filter |
| `shani_full` | 15.877 | 31.754 | 1.00x | 0.92x | SHA-NI hardware, full 64 rounds x 2 |
| `shani_h7` | 17.334 | 34.669 | 1.09x | 1.00x | SHA-NI hardware, H7 word feedforward only |
| `shani_early` | **17.861** | **35.721** | **1.12x** | **1.03x** | SHA-NI hardware, Round-61 early exit |
| `shani` | 17.512 | 35.024 | 1.10x | 1.01x | SHA-NI hardware, dispatch optimized |

### Multi-Threaded Scaled Performance
| Threads | Implementation | Median Throughput (Mnonces/s) | Mcompressions/s | Speedup vs 1-Thread `ref` |
| :---: | :--- | :---: | :---: | :---: |
| **1** | `shani` | 17.381 | 34.762 | $11.95\times$ |
| **4** | `shani` | 71.368 | 142.736 | $49.08\times$ |
| **8** | `shani` | **167.086** | **334.173** | **$114.91\times$** |
| **12** | `shani` | 166.215 | 332.430 | $114.31\times$ |

### External Anchor
OpenSSL 3.x with hardware assembly achieves 13.81 Mnonces/s (27.62 Mcompressions/s). Our baseline agrees within 15.0%.

---

## 15. 10× Assessment

- **Fundamental Algorithmic Reduction**: **NOT ACHIEVED** ($G_{\text{fund}} = 1.0893\times$ vs midstate baseline, $1.4531\times$ vs naive).
- **Software Runtime Gain**: **NOT ACHIEVED** (Best software gain is $1.125\times$).
- **Hardware ISA Gain**: **ACHIEVED** ($11.95\times$ single-threaded SHANI vs scalar `ref`; $114.91\times$ multi-threaded).
  *Hardware gains are strictly separated from algorithmic reduction.*

---

## 16. 100× Assessment

- **Fundamental Algorithmic Reduction**: **NOT ACHIEVED** ($1.0893\times \ll 100\times$).
- **Software Runtime Gain**: **NOT ACHIEVED**.
- **Hardware Parallel Gain**: **ACHIEVED** ($114.91\times$ on 8-thread pinned execution).

---

## 17. 1000× Assessment

- **Fundamental Algorithmic Reduction**: **NOT ACHIEVED**.
  The measured algorithmic operation reduction is $1.0893\times$. The remaining gap to $1000\times$ is:
  $$\frac{1000}{1.0893} \approx \mathbf{917.97\times}$$
- **Scientific Determination**: No exact target-directed evaluation method evaluated in Stage 8 produces a $1000\times$ speedup.

---

## 18. What Was Actually Proven

1. **Shift-Register Round-61 Identity**: Formally proven and verified: $H_7 = 0x5BE0CD19 + e_{61} \pmod{2^{32}}$.
2. **Zero-Error Early Lexicographic Certification**: For any target requiring $T_7 = 0$, testing $e_{61} == 0xA41F32E7$ provides a 100% sound rejection decision ($FP = 0, FN = 0$).
3. **Second-Hash Message Schedule Zero Reductions**: Proved that fixed padding in a 32-byte message eliminates 61 operations in the message expansion and 8 additions in compression rounds 8..15.
4. **MITM Scaling Lower Bound**: Proved that bidirectional MITM requires $O(2^{128})$ operations and memory, which is $2^{96}\times$ slower than forward scanning.

---

## 19. What Was Only Experimentally Observed

1. **Interval Collapse Round**: Observed that 3-valued bitmask interval precision drops to 0% at round 6 on the tested input distributions.
2. **Bit Dependency Cone Saturation**: Observed that the single-bit cone of $H_7$ saturates to 256/256 state bits by round 57.
3. **Hardware Scanner Throughput**: Measured 17.861 Mnonces/s single-threaded and 167.086 Mnonces/s on 8 threads on the tested CPU.

---

## 20. Failed Routes

1. **Route B (Interval Propagation)**: Fails due to modular addition carry wrap-around and cross-word rotations destroying bound precision by round 6.
2. **Route C (Bit-Sliced Predicate)**: Fails due to cross-word diffusion saturating the dependency cone to 100% of state bits by round 57.
3. **Route D (Backward Constraint Propagation)**: Fails due to underdetermined ARX addition causing a $2^{32}$ branching factor per backward round.
4. **Route E (MITM Decomposition)**: Fails due to $O(2^{128})$ complexity being $10^{28}\times$ more expensive than forward scanning.

---

## 21. Best Surviving Algorithm

**Primary Surviving Method**:
**Target-Directed DRDP with Second-Hash Padding Specialization and Round-61 Lexicographic Early Exit**

Composed of:
1. Block 0 midstate precomputation.
2. Block 1 DRDP balanced associative adder tree.
3. Hash 2 zero-term pruned message expansion and constant folding.
4. Hash 2 compression rounds 9..14 zero-word bypass.
5. Round-61 $e_{61} == 0xA41F32E7$ early lexicographic exit.

Total cost: **3,540 operations/candidate** ($1.0893\times$ gain vs midstate baseline; $1.4531\times$ vs naive reference).

---

## 22. Remaining Gap

- Gap to $10\times$ fundamental reduction: $9.18\times$.
- Gap to $100\times$ fundamental reduction: $91.80\times$.
- Gap to $1000\times$ fundamental reduction: **$917.97\times$**.

---

## 23. Stage 9 Recommendation

1. **Conclude Target-Directed Early Exit Research**: Within the exact target-directed methods evaluated in Stage 8, Round 61 was the earliest retained certification point. Earlier rounds did not yield sound exact certification within the single-candidate representations tested.
2. **Pivot from Micro-Algebraic Pruning to Collective Multi-Nonce Properties**:
   Single-candidate evaluation cannot yield a $1000\times$ reduction. Stage 9 should investigate whether non-trivial algebraic structures exist across *batches* of $2^k$ concurrent nonces (e.g. higher-order differential cancellations, SIMD-vectorized carry-save representations, or multi-nonce message expansion sharing).
3. **Preserve Honest Accounting**: Maintain strict separation between fundamental algorithmic gains, software engineering optimizations, and hardware ISA acceleration.
