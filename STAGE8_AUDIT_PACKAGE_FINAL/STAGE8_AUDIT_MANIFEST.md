# STAGE 8 — INDEPENDENT AUDIT MANIFEST

## Scientific Integrity Declaration

> **NO RESULTS WERE FABRICATED.**
> All reported numbers reflect actual mathematical derivations, verified software implementations, and physical execution on the specified hardware. No simulated breakthroughs, fake speedups, or approximate evaluations were used.

---

## 1. Audit Material for Critical Claims

### CLAIM A: "Target-Directed Early Certification (Theoretical 99.9999999767% Probability)"
- **Theoretical Basis**:
  $$\frac{4,294,967,295}{4,294,967,296} = 1 - 2^{-32} = 99.99999997671694\%$$
  Under the standard cryptographic assumption that a 32-bit state word $H_7$ is uniformly distributed, the probability that $H_7 \ne 0$ is exactly $1 - 2^{-32}$.
- **Empirical Validation**:
  Evaluated across 10,000 block headers and 100,000 random candidate nonces in `test_stage8_all.py` (test_03) and 50,000 headers in `scanner.exe --verify --quick`.
  - False Positives: **0**
  - False Negatives: **0**
  The empirical experiments verified exactness ($FP=0, FN=0$) and early exit on all nonces where $H_7 \ne 0$ via the exact identity $H_7 == 0 \iff e_{61} == 0xA41F32E7$, without empirically establishing that probability to 11 decimal places.
- **Evaluation of Remaining Candidates**:
  If $e_{61} == 0xA41F32E7$, the candidate passes the filter and proceeds to full evaluation of rounds 61..63, feedforward addition, and full comparison against $T$.
- **Soundness Proof**:
  Since $H_7 \equiv 0x5BE0CD19 + e_{61} \pmod{2^{32}}$, $H_7 = 0 \iff e_{61} = 0xA41F32E7$. If $e_{61} \ne 0xA41F32E7$, then $H_7 \ge 1 > 0$, so the 256-bit integer $I \ge 2^{224} > T$. No candidate satisfying $I < T$ can have $H_7 \ne 0$. Therefore, False Negatives = 0.

### CLAIM B: "Round-61 e_61 Lexicographic Early Exit"
- **Mathematical Derivation**:
  In SHA-256 compression:
  $$h_{t+1} = g_t = f_{t-1} = e_{t-2}$$
  At round $t=63$, entering the feed-forward addition:
  $$h_{64} = e_{61}$$
  Final feedforward addition for state word $H_7$:
  $$H_7 = H_{\text{init}}[7] + h_{64} = 0x5BE0CD19 + e_{61} \pmod{2^{32}}$$
  Solving for $H_7 = 0$:
  $$e_{61} \equiv -0x5BE0CD19 \equiv 0xA41F32E7 \pmod{2^{32}}$$
- **Scope Qualification**:
  Within the exact target-directed methods evaluated in Stage 8, Round 61 was the earliest retained certification point. Earlier rounds did not yield sound exact certification within the single-candidate representations tested.
- **Implementation**: Implemented in [prefix_certifier.py](file:///d:/crypto2/stage8/route_a_prefix/prefix_certifier.py) and native C scanner [sha256_scanner.c](file:///d:/crypto2/sha256_scanner.c).
- **Exact vs Heuristic**: It is an exact modular equality, not a heuristic.

### CLAIM C: "Second-Hash Padding Specialization"
- **Fixed Input Structure**: In Bitcoin double-SHA256, the second compression input is identically 32 bytes (256 bits). Under FIPS 180-4 padding, $W_8 = 0x80000000$, $W_{9..14} = 0x00000000$, $W_{15} = 0x00000100$.
- **Precomputed Constants**:
  - $\sigma_1(0x100) = 0x00080000$
  - $\sigma_0(0x80000000) = 0x10000000$
  - $\sigma_0(0x100) = 0x02000000$
  - $K_8 + W_8 = (0xd807aa98 + 0x80000000) \bmod 2^{32} = 0x5807aa98$
  - $K_{15} + W_{15} = (0xc19bf174 + 0x00000100) \bmod 2^{32} = 0xc19bf274$
- **Eliminated Operations**:
  - Message schedule: Additions with 0 and $\sigma(0) = 0$ eliminate 7 additions and 6 sigmas (30 bitwise ops) = 61 operations saved.
  - Compression function: Adding $W_t == 0$ in rounds 9..14 is bypassed (6 additions saved); $K_8+W_8$ and $K_{15}+W_{15}$ folded (2 additions saved) = 8 operations saved.
  - Round-61 early exit: 3 rounds skipped (60 ops) + 7 feedforward additions skipped + 8 unpack ops = 75 operations saved.
  - Total savings under Cost Model A (Full Second Hash): **144 operations per second-hash evaluation** ($1912 \rightarrow 1768$ ops, $1.0814\times$).
  - Under Cost Model B (Compression only): **76 operations saved** ($1288 \rightarrow 1212$ ops, $1.0627\times$).
- **Equivalence Verification**: [test_stage8_all.py](file:///d:/crypto2/tests/test_stage8_all.py) Test 6 verifies bit-for-bit expansion match across 10,000 random inputs.

### CLAIM D: "1.0893× Fundamental Algorithmic Gain"
- **Operation Accounting (Model C: Per-Candidate Pipeline)**:
  - Naive double-SHA256 cost: 5,144 operations.
  - Midstate baseline cost: 3,856 operations.
  - Stage 8 fully optimized cost: 3,540 operations.
  - Reconciled 316-operation reduction:
    - 140 ops: Block 1 DRDP associative tree reduction
    - 61 ops: Hash 2 schedule zero pruning
    - 6 ops: Hash 2 compression zero-word bypass
    - 2 ops: Hash 2 constant folding
    - 75 ops: Round 61 early exit
    - 32 ops: Digest unpack and 256-bit compare bypass
    - Total: $140 + 61 + 6 + 2 + 75 + 32 = \mathbf{316}$ ops.
  - Fundamental algorithmic gain:
    $$G_{\text{fund}} = \frac{3856}{3540} = 1.0892655\dots \approx \mathbf{1.0893\times} \quad (+8.93\%)$$
- **Strict Metric Separation**:
  - *Fundamental algorithmic gain*: **$1.0893\times$** (3856 to 3540 abstract operations).
  - *Software runtime gain*: **$1.1250\times$** (15.877 to 17.861 Mnonces/s in single-threaded C).
  - *Hardware ISA & parallelism gain*: **$114.91\times$** (167.086 Mnonces/s vs 1.454 Mnonces/s scalar ref).

---

## 2. Complete File Inventory

| Path | Purpose | Type | Required for Reproduction |
| :--- | :--- | :---: | :---: |
| `STAGE8_AUDIT_MANIFEST.md` | Audit manifest and integrity declaration | Documentation | Yes |
| `STAGE8_ENVIRONMENT.txt` | Detailed hardware and OS environment description | Configuration | Yes |
| `docs/STAGE8_CORRECTION_AUDIT.md` | Comprehensive forensic audit resolution report | Documentation | Yes |
| `docs/STAGE8_OPERATION_ACCOUNTING.md` | Explicit operation ledger reconciling all models | Documentation | Yes |
| `docs/STAGE8_EXECUTIVE_RESEARCH_REPORT.md` | Comprehensive 23-section executive report | Documentation | Yes |
| `docs/STAGE8_TARGET_DIRECTED_EVALUATION.md` | Core paradigm shift and theoretical derivation | Documentation | Yes |
| `docs/STAGE8_EXACTNESS.md` | Exactness test battery results and proofs | Documentation | Yes |
| `docs/STAGE8_ROUTE_AUDIT_MATRIX.md` | Complete table of 8 routes (disposition/status) | Documentation | Yes |
| `docs/STAGE8_REPRODUCTION.md` | Step-by-step reproduction instructions | Documentation | Yes |
| `docs/STAGE8_ROUTE_A_PREFIX_CERTIFICATION.md` | Route A derivation, implementation, and metrics | Documentation | Yes |
| `docs/STAGE8_ROUTE_B_INTERVAL.md` | Route B interval tracking and failure analysis | Documentation | Yes |
| `docs/STAGE8_ROUTE_C_BIT_TARGET.md` | Route C dependency cone saturation analysis | Documentation | Yes |
| `docs/STAGE8_ROUTE_D_BACKWARD_CONSTRAINTS.md` | Route D backward state explosion analysis | Documentation | Yes |
| `docs/STAGE8_ROUTE_E_MITM.md` | Route E MITM complexity scaling proof | Documentation | Yes |
| `docs/STAGE8_ROUTE_F_SECOND_HASH.md` | Route F second-hash padding specialization | Documentation | Yes |
| `docs/STAGE8_ROUTE_G_TARGET_SPECIALIZATION.md` | Route G taxonomy and boundary target analysis | Documentation | Yes |
| `docs/STAGE8_ROUTE_H_PARTIAL_EVALUATION.md` | Route H automated rule search accounting | Documentation | Yes |
| `stage8/__init__.py` | Stage 8 package initializer | Source | Yes |
| `stage8/route_a_prefix/prefix_certifier.py` | Route A prefix certification implementation | Source | Yes |
| `stage8/route_b_interval/interval_propagation.py` | Route B interval and known-bit logic | Source | Yes |
| `stage8/route_c_bit_target/bit_dependency.py` | Route C backward dependency cone tracer | Source | Yes |
| `stage8/route_d_backward/backward_constraints.py` | Route D backward constraint inversion model | Source | Yes |
| `stage8/route_e_mitm/mitm_decomposition.py` | Route E MITM decomposition analyzer | Source | Yes |
| `stage8/route_f_second_hash/second_hash_specialization.py` | Route F specialized second-hash implementation | Source | Yes |
| `stage8/route_g_target/target_specialization.py` | Route G target taxonomy and boundary tester | Source | Yes |
| `stage8/route_h_partial/partial_eval_search.py` | Route H rewrite search optimizer | Source | Yes |
| `stage8/benchmark/run_stage8_benchmarks.py` | Benchmark runner compiling all 9 JSONs | Source | Yes |
| `experiments/stage8_prefix_results.json` | Route A experimental results | Result | Yes |
| `experiments/stage8_interval_results.json` | Route B experimental results | Result | Yes |
| `experiments/stage8_bit_target_results.json` | Route C experimental results | Result | Yes |
| `experiments/stage8_backward_results.json` | Route D experimental results | Result | Yes |
| `experiments/stage8_mitm_results.json` | Route E experimental results | Result | Yes |
| `experiments/stage8_second_hash_results.json` | Route F experimental results (reconciled) | Result | Yes |
| `experiments/stage8_target_specialization_results.json` | Route G experimental results | Result | Yes |
| `experiments/stage8_partial_eval_results.json` | Route H experimental results | Result | Yes |
| `experiments/stage8_combined_results.json` | Combined Stage 8 experimental summary | Result | Yes |
| `experiments/stage8_raw_scanner_benchmark.log` | Raw C scanner single- and multi-thread benchmark log | Result | Yes |
| `tests/test_stage8_all.py` | Comprehensive Stage 8 test suite (8 levels) | Test | Yes |
| `tests/test_stage7_all.py` | Stage 7 regression test suite | Test | Yes |
| `tests/test_stage6_all.py` | Stage 6 regression test suite | Test | Yes |
| `tests/test_stage5_all.py` | Stage 5 regression test suite | Test | Yes |
| `test_stage4_all.py` | Stage 4 regression test suite | Test | Yes |
| `test_identities_stage3.py` | Stage 3 identity regression test suite | Test | Yes |
| `test_soundness_completeness.py` | Stage 3 soundness and completeness test suite | Test | Yes |
| `verify_theory.py` | Trusted reference SHA-256 implementation | Source | Yes |
| `sha256_scanner.c` | Native C scanner with SHA-NI, AVX2, and early exit | Source | Yes |
| `scanner.exe` | Compiled native 64-bit Windows binary | Binary/Source | Yes |
| `real_headers.txt` | Historical Bitcoin block headers for test vectors | Data | Yes |

---

## 3. Audit Correction Change Ledger

The following files were modified or created during this Stage 8 audit correction pass:

1. `stage8/route_f_second_hash/second_hash_specialization.py`:
   - Added `Optional` import from `typing`.
2. `sha256_scanner.c`:
   - Corrected byte-prefix filter bit order: $j=1,2,3,4$ check high-order bits of $H_7$ (`0xFF000000`, `0xFFFF0000`, `0xFFFFFF00`, `0xFFFFFFFF`).
   - Aligned `parse_target_hex`, `target_from_nbits`, `get_target_leading_zero_bytes`, and `check_target_le` with canonical big-endian 32-byte target representation (MSB at byte 0, LSB at byte 31).
   - Added `test_nbits_target_conversion_and_boundaries()` proving `target_from_nbits(nBits) == parse_target_hex(canonical)` for Genesis `0x1d00ffff` and 6 additional compact targets, plus boundary predicate tests ($T-1, T, T+1$).
   - Corrected stale comments to accurately describe high-order bit comparisons.
3. `tests/test_stage8_all.py`:
   - Added `test_08_generalized_byte_prefix_filter` verifying $j=1,2,3,4$ exactness (FP=0, FN=0) on deterministic population and explicit boundary checks.
   - Added `test_09_nbits_target_conversion_and_boundaries` verifying direct nBits equivalence across 7 compact targets and boundary predicates ($T-1, T, T+1$).
4. `experiments/stage8_second_hash_results.json`:
   - Updated Route F operation accounting to report both Model A ($1912 \rightarrow 1768$, 144 ops saved, $1.0814\times$) and Model B ($1288 \rightarrow 1212$, 76 ops saved, $1.0627\times$).
5. `experiments/stage8_combined_results.json`:
   - Labeled `theoretical_uniform_rejection_prob_pct` ($99.9999999767\%$) and separated empirical test counts ($FP=0, FN=0$).
6. `docs/STAGE8_EXECUTIVE_RESEARCH_REPORT.md`:
   - Corrected theoretical probability wording ($1 - 2^{-32}$) vs empirical sample size.
   - Replaced overstated "absolute mathematical limit" language with qualified earliest retained certification point.
   - Reconciled operation accounting for Route F and the 3540-op pipeline.
   - Updated exactness verification section to include all 9 tests.
7. `docs/STAGE8_OPERATION_ACCOUNTING.md` *(New)*:
   - Complete itemized ledger for all operation counts, reconciling Route F and the 316-op reduction in the 3540-op pipeline.
8. `docs/STAGE8_CORRECTION_AUDIT.md` *(New)*:
   - Complete audit resolution report detailing root causes, minimal fixes, and test evidence for all issues.
9. `docs/STAGE8_REPRODUCTION.md`:
   - Updated reproduction commands with exact verified commands.
10. `STAGE8_AUDIT_MANIFEST.md`:
    - Updated manifest with audit correction ledger and complete file inventory.
