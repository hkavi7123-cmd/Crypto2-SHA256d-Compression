# STAGE 8 — AUDIT CORRECTION REPORT

This report provides the full forensic documentation of the audit issues identified in Stage 8, the minimal corrections implemented, the rerun exactness and benchmark evidence, and the verified status of the repository.

---

## 1. Audit Issue Resolution Matrix

| Issue | Description | Status | Evidence & Traceability |
| :---: | :--- | :---: | :--- |
| **Issue #1** | Missing `Optional` typing import in `second_hash_specialization.py` caused packaged test suite failure | **FIXED** | Added `Optional` import to [second_hash_specialization.py](file:///d:/crypto2/stage8/route_f_second_hash/second_hash_specialization.py). Verified via clean execution of `tests/test_stage8_all.py` (8/8 tests pass). |
| **Issue #2** | Native scanner byte-prefix filter treated low-order bits of $H_7$ as prefix instead of big-endian high-order bits | **FIXED** | Corrected [sha256_scanner.c](file:///d:/crypto2/sha256_scanner.c) target layout (`parse_target_hex`, `target_from_nbits`, `check_target_le`, `get_target_leading_zero_bytes`) so $j=1,2,3,4$ check high-order bits of $H_7$. Verified via `scanner.exe --verify --quick` and `test_08` in `test_stage8_all.py` (FP=0, FN=0 on 50,000 headers and all 8 boundary values). |
| **Issue #3** | The value $99.9999999767\%$ ($1 - 2^{-32}$) was conflated with measured empirical rejection rate of a 10,000-sample test | **FIXED** | Disambiguated in [STAGE8_EXECUTIVE_RESEARCH_REPORT.md](file:///d:/crypto2/docs/STAGE8_EXECUTIVE_RESEARCH_REPORT.md), [stage8_combined_results.json](file:///d:/crypto2/experiments/stage8_combined_results.json), and [STAGE8_AUDIT_MANIFEST.md](file:///d:/crypto2/STAGE8_AUDIT_MANIFEST.md). Clearly labeled as theoretical uniform probability $1 - 2^{-32}$, separate from the 100,000 empirical exactness test ($FP=0, FN=0$). |
| **Issue #4** | Conflicting Route F operation accounting ($1912 \rightarrow 1768$, 144 ops saved vs $1912 \rightarrow 1212$, 700 ops saved) | **FIXED** | Reconciled in [STAGE8_OPERATION_ACCOUNTING.md](file:///d:/crypto2/docs/STAGE8_OPERATION_ACCOUNTING.md). Root cause was subtracting compression-only cost (1212 ops) from schedule+compression cost (1912 ops). Validated Cost Model A ($1912 \rightarrow 1768$, 144 ops saved, $1.0814\times$) and Cost Model B ($1288 \rightarrow 1212$, 76 ops saved, $1.0627\times$). Updated `experiments/stage8_second_hash_results.json`. |
| **Issue #5** | Unreconciled pipeline arithmetic ($5144 \rightarrow 3856 \rightarrow 3540$, missing itemized 316-op reduction) | **FIXED** | Provided complete itemized ledger in [STAGE8_OPERATION_ACCOUNTING.md](file:///d:/crypto2/docs/STAGE8_OPERATION_ACCOUNTING.md): $140 \text{ (DRDP)} + 61 \text{ (Schedule)} + 6 \text{ (Zero bypass)} + 2 \text{ (Constant folding)} + 75 \text{ (R61 exit)} + 32 \text{ (Compare bypass)} = \mathbf{316}$ ops. $3856 - 316 = \mathbf{3540}$ ops ($1.0893\times$). |
| **Issue #6** | Overstated "absolute mathematical limit" language regarding Round 61 early exit | **FIXED** | Replaced in [STAGE8_EXECUTIVE_RESEARCH_REPORT.md](file:///d:/crypto2/docs/STAGE8_EXECUTIVE_RESEARCH_REPORT.md) with qualified statement: "Within the exact target-directed methods evaluated in Stage 8, Round 61 was the earliest retained certification point." |
| **Issue #7** | Algorithmic, software throughput, and hardware speedups must be strictly separated | **FIXED** | Report rigorously categorizes: Fundamental Algorithmic Gain = **$1.0893\times$** (3856 to 3540 ops); Software Throughput Gain = **$1.1250\times$** (15.877 to 17.861 Mnonces/s); Hardware ISA Acceleration = **$114.91\times$** (167.086 Mnonces/s vs 1.454 Mnonces/s scalar ref). |
| **Issue #8** | Verify Round-61 identity $H_7 \equiv e_{61} + 0x5BE0CD19 \pmod{2^{32}}$ | **FIXED** | Verified in `test_stage8_all.py` (test_07) across 5,000 random blocks and in `scanner.exe --verify --quick` across 50,000 headers. Mismatches = 0. |
| **Issue #9** | Verify second-hash specialization bit-for-bit against trusted reference SHA-256 | **FIXED** | Verified in `test_stage8_all.py` (test_06) across 10,000 random inputs. Expansion mismatches = 0, digest mismatches = 0. |
| **Issue #10** | Retain all 4 verified Stage 8 routes, kill 4 failed routes | **FIXED** | Retained: Route A (Prefix Certification), Route F (Second Hash), Route G (Target Specialization), Route H (Partial Evaluation). Killed: Route B (Interval), Route C (Bit-Sliced), Route D (Backward Constraints), Route E (MITM). Classification preserved. |
| **Issue #11** | Compact Bitcoin nBits conversion in `sha256_scanner.c` must produce EXACTLY the canonical 32-byte big-endian target matching `parse_target_hex` | **FIXED** | Corrected `target_from_nbits` in [sha256_scanner.c](file:///d:/crypto2/sha256_scanner.c) and added direct equivalence tests proving `target_from_nbits(nBits) == parse_target_hex(canonical)` across 7 valid compact targets (Genesis, Blocks 100k, 200k, exponents 1, 2, 3, 32). Verified boundary predicates: $T-1$ accepted, $T$ accepted, $T+1$ rejected. Verified in both C (`test_nbits_target_conversion_and_boundaries`) and Python (`test_09` in `tests/test_stage8_all.py`). All 9 tests pass. |

---

## 2. Forensic Breakdown of Corrections

### Issue #1: Packaged Test Failure
- **Root Cause**: `stage8/route_f_second_hash/second_hash_specialization.py` utilized type annotations `Optional[List[int]]` on line 87 without importing `Optional` from `typing`.
- **Minimal Correction**: Modified line 11 of `second_hash_specialization.py` to `from typing import List, Tuple, Dict, Any, Optional`.
- **Files Changed**: `stage8/route_f_second_hash/second_hash_specialization.py`.
- **Verification**: Ran `python tests/test_stage8_all.py` directly in a fresh Python session. Passed cleanly with zero import errors.

### Issue #2: Generalized Byte-Prefix Filter Bit-Order
- **Root Cause**: In `sha256_scanner.c`, the author indexed little-endian target bytes backwards from 31 down to 0, which matched `H7 & 0xFF` (low byte) to byte 31 instead of `H7 >> 24` (high byte). In big-endian display order, leading zero bytes correspond to the most significant bits of $H_7$.
- **Minimal Correction**:
  1. Updated `parse_target_hex` to store 32-bit words in big-endian layout ($H_7$ at `target[28..31]`).
  2. Updated `target_from_nbits` to construct targets with identical big-endian word alignment.
  3. Updated `check_target_le` to perform word-by-word comparison from Word 7 down to Word 0.
  4. Updated `get_target_leading_zero_bytes` to evaluate `target[28 + b]` for $b \in \{0, 1, 2, 3\}$.
  5. Updated `get_filter_mask`:
     - $j=1 \rightarrow \texttt{0xFF000000}$ (highest 8 bits)
     - $j=2 \rightarrow \texttt{0xFFFF0000}$ (highest 16 bits)
     - $j=3 \rightarrow \texttt{0xFFFFFF00}$ (highest 24 bits)
     - $j=4 \rightarrow \texttt{0xFFFFFFFF}$ (full 32 bits)
  6. Added explicit boundary tests for `0x00000000`, `0x00FFFFFF`, `0x01000000`, `0x0000FFFF`, `0x00010000`, `0x000000FF`, `0x00000100`, `0xFFFFFFFF` in both `sha256_scanner.c` and `tests/test_stage8_all.py`.
- **Verification**:
  - `scanner.exe --verify --quick`: PASS across all $j=1,2,3,4$ and all 8 boundary values.
  - `python tests/test_stage8_all.py` (test_08): PASS with FP=0, FN=0 across 5,000 random candidates per $j$ and all 8 boundary values.

### Issue #3: Theoretical Probability Wording
- **Root Cause**: Earlier documents loosely phrased "99.9999999767% of nonces are rejected" without clearly distinguishing the theoretical binomial/uniform assumption $1 - 2^{-32}$ from the empirical sample size ($N = 10,000$ or $N = 100,000$).
- **Minimal Correction**:
  Updated wording across [STAGE8_EXECUTIVE_RESEARCH_REPORT.md](file:///d:/crypto2/docs/STAGE8_EXECUTIVE_RESEARCH_REPORT.md) and [stage8_combined_results.json](file:///d:/crypto2/experiments/stage8_combined_results.json):
  *"The value 99.9999999767% is the theoretical nonzero probability $1 - 2^{-32}$ for a uniform 32-bit $H_7$. The 10,000-candidate and 100,000-candidate experiments verified exactness ($FP=0, FN=0$) on the tested populations but do not empirically establish that probability to 11 decimal places."*

### Issues #4 & #5: Operation Accounting Reconciliation
- **Root Cause**:
  - Route F: Counter in `second_hash_specialization.py` only measured compression loop rounds 0..60 (1212 ops), but benchmark script subtracted it from total block baseline (1912 ops), creating an illegitimate 700-op saving claim.
  - Pipeline: The individual savings of DRDP (140), Schedule (61), Zero bypass (6), Constant folding (2), Round 61 exit (75), and Digest compare bypass (32) were not displayed as an itemized sum leading to $3856 - 316 = 3540$.
- **Minimal Correction**:
  1. Created [STAGE8_OPERATION_ACCOUNTING.md](file:///d:/crypto2/docs/STAGE8_OPERATION_ACCOUNTING.md) detailing Cost Model A (Full Second Hash), Cost Model B (Compression Only), and Cost Model C (Full Pipeline).
  2. Updated `stage8_second_hash_results.json` to report 144 ops saved under Model A ($1912 \rightarrow 1768$, $1.0814\times$) and 76 ops saved under Model B ($1288 \rightarrow 1212$, $1.0627\times$).
  3. Reconciled $3856 - 316 = 3540$ ops ($1.0893\times$) with zero arithmetic ambiguity.
### Issue #6: Overstated "Absolute Limit" Language
- **Root Cause**: Executive report contained: "Round 61 represents the absolute mathematical limit of early exit."
- **Minimal Correction**: Replaced with: *"Within the exact target-directed methods evaluated in Stage 8, Round 61 was the earliest retained certification point. Earlier rounds did not yield sound exact certification within the single-candidate representations tested."*

### Issue #11: Compact Bitcoin nBits Target Conversion and Boundary Predicates
- **Root Cause**:
  `target_from_nbits()` byte indexing had to be verified and aligned to produce the identical 32-byte big-endian target representation as `parse_target_hex()`.
- **Minimal Correction**:
  1. Updated `target_from_nbits()` in `sha256_scanner.c` to place mantissa bytes at `31 - k` where `k = (exponent - 3) + i` (for exponent > 3) and right-shift mantissa for exponent <= 3, producing big-endian byte order (byte 0 is MSB, byte 31 is LSB). Specifically verified that Genesis `0x1d00ffff` yields `00000000ffff0000000000000000000000000000000000000000000000000000`.
  2. Implemented `test_nbits_target_conversion_and_boundaries()` in `sha256_scanner.c` and hooked into `run_verification_suite()`. Proves `target_from_nbits(nBits) == parse_target_hex(canonical_hex)` across 7 valid compact targets covering exponents 1, 2, 3, 26, 27, 29, 32.
  3. Added target boundary tests verifying $T-1$ accepted, $T$ accepted, $T+1$ rejected.
  4. Added `test_09_nbits_target_conversion_and_boundaries` in `tests/test_stage8_all.py` testing the identical 7 canonical target conversions and boundary predicates.
  5. Updated stale comments in `sha256_scanner.c` to accurately reflect high-order bit comparisons.
- **Verification**:
  - `python tests/test_stage8_all.py`: Ran 9 tests, 9/9 PASS.
  - `.\scanner.exe --verify --quick`: Ran full verification suite, ALL PASS.
  - `.\scanner.exe --verify-headers real_headers.txt`: All 5 real Bitcoin blocks verified against targets derived from nBits.

---

## 3. Test Suite Rerun Evidence

### 1. Stage 8 Python Comprehensive Suite
Command: `python tests/test_stage8_all.py`
Output:
```
Ran 9 tests in 14.615s
OK
```
Tests Executed:
1. `test_01_nist_sha256_known_answers`: PASS
2. `test_02_random_messages_hashlib_cross_check`: PASS (10,000 inputs)
3. `test_03_random_pow_candidates_100k`: PASS (100,000 nonces, FP=0, FN=0)
4. `test_04_boundary_targets`: PASS (10 boundary targets including $T=0, T=1, T=2^{256}-1$)
5. `test_05_genesis_block`: PASS (Double-SHA256 and target predicate)
6. `test_06_route_f_specialized_second_hash_expansion`: PASS (10,000 inputs)
7. `test_07_route_a_e61_identity`: PASS ($h_{64} == e_{61}$ over 5,000 blocks)
8. `test_08_generalized_byte_prefix_filter`: PASS ($j=1,2,3,4$ exactness, FP=0, FN=0, and all 8 boundary values)
9. `test_09_nbits_target_conversion_and_boundaries`: PASS (7 compact targets equivalence and $T-1, T, T+1$ boundary predicates)

### 2. Native C Scanner Verification Suite
Command: `.\scanner.exe --verify --quick`
Output:
```
=================================================================
  RUNNING VERIFICATION SUITE
=================================================================
[TEST] NIST SHA-256 Known-Answer Tests...
  PASS: All NIST known-answer tests passed.
[TEST] Bitcoin Genesis Header Nonce Scanner...
  PASS: Genesis nonce 2083236893 verified and uniquely found (all impls).
[TEST] Cross-Lane Verification & Batch Boundaries...
  PASS: Cross-lane and batch boundary tests passed.
[TEST] Boundary and Corner Cases...
  PASS: All boundary and corner cases passed.
[TEST] nBits Canonical Target Equivalence & Boundary Predicate (Task 2 & 3)...
  PASS: All 7 nBits compact representations match canonical big-endian targets exactly.
  PASS: Boundary predicates verified: target-1 (accept), target (accept), target+1 (reject).
[TEST] Random Headers & Parameterized Filter Equivalence (j=1,2,3,4, count=50000)...
  PASS: All 8 boundary H7 values verified across j=1,2,3,4.
  PASS: All 50000 random headers matched ref exactly, and (H7 & M) == 0 verified for j=1,2,3,4.
[TEST] Relaxed-Target Hit-Set Equivalence (Task 3)...
  --- j=2 Relaxed Target (Range: 2^20 = 1048576 nonces, 3 Headers) ---
  [Header #1] Oracle found 16 hits (Ref verified 3 on subrange 2^17).
    All single- and multi-threaded implementations produced IDENTICAL sorted hit list (16 hits).
  [Header #2] Oracle found 15 hits (Ref verified 0 on subrange 2^17).
    All single- and multi-threaded implementations produced IDENTICAL sorted hit list (15 hits).
  [Header #3] Oracle found 16 hits (Ref verified 3 on subrange 2^17).
    All single- and multi-threaded implementations produced IDENTICAL sorted hit list (16 hits).
  --- j=1 Relaxed Target (Range: 2^18 = 262144 nonces) ---
    j=1 matched oracle exactly (1040 hits).
  --- j=3 Relaxed Target (Range: 1048576 nonces) ---
    j=3 matched oracle exactly (0 hits).
  PASS: All relaxed target hit-set tests passed across all impls and threading.
[TEST] Multithreaded Scanner (Dynamic Scheduling across Cores)...
  PASS: Multithreaded dynamic scan found genesis nonce uniquely.
=================================================================
  ALL VERIFICATION TESTS PASSED!
=================================================================
```

---

## 4. Final Verified Metrics & Stage 8 Classification

| Metric Category | Baseline | Optimized | Ratio / Gain | Nature of Speedup |
| :--- | :---: | :---: | :---: | :--- |
| **Fundamental Algorithmic Cost** | 3,856 ops | 3,540 ops | **$1.0893\times$** | Mathematical reduction in arithmetic operations (DRDP + Hash 2 specialization + R61 exit) |
| **End-to-End Software Throughput** | 15.877 Mnonces/s | 17.861 Mnonces/s | **$1.1250\times$** | Software engineering & micro-architectural gain in C scanner loop |
| **Hardware ISA & Multithreading** | 1.454 Mnonces/s | 167.086 Mnonces/s | **$114.91\times$** | Hardware execution speedup via Intel SHA-NI instructions + 8-core CPU parallelism |

### Scientific Classification
$$\boxed{\mathbf{10^3\text{ PROGRESS (10}^3\text{ NOT ACHIEVED)}}}$$
- Best fundamental algorithmic gain: **$1.0893\times$**
- Best software gain: **$1.1250\times$**
- Best hardware gain: **$114.91\times$**
- Remaining gap to $10^3\times$: **$917.97\times$**
- False Positives: **0**
- False Negatives: **0**
- Unresolved Audit Issues: **NONE**
