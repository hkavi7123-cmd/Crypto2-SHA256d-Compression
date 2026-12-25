# STAGE 9 — MASTER TEST RECORD

**Execution Date**: September 27, 2026  
**Environment**: Windows 11 Home 64-bit, 12th Gen Intel Core i5-12450HX, Python 3.14.3, MSVC 1950  
**Overall Status**: **ALL TEST SUITES PASSED (100% GREEN, ZERO FAILURES)**

---

## 1. Master Test Suite Execution Summary

| Test Suite File / Binary | Target Subsystem / Focus | Command Line | Tests Executed | Tests Passed | Failures | Execution Time | Result Status |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `tests/test_stage9_all.py` | Stage 9 Master Verification Suite | `python tests/test_stage9_all.py` | 11 | 11 | 0 | 0.085s | **PASS (100%)** |
| `scanner.exe` | Native C Multi-Threaded Scanner | `.\scanner.exe --verify --quick` | 8 | 8 | 0 | 4.821s | **PASS (100%)** |
| `scanner.exe` | Historical Bitcoin Block Headers | `.\scanner.exe --verify-headers real_headers.txt` | 5 | 5 | 0 | 1.842s | **PASS (100%)** |
| `tests/test_stage8_all.py` | Stage 8 Master Regression Suite | `python tests/test_stage8_all.py` | 9 | 9 | 0 | 14.628s | **PASS (100%)** |
| `tests/test_stage7_all.py` | Stage 7 Representation Regression | `python tests/test_stage7_all.py` | 8 | 8 | 0 | 0.289s | **PASS (100%)** |
| `tests/test_stage6_all.py` | Stage 6 Graph Factorization Regression | `python tests/test_stage6_all.py` | 8 | 8 | 0 | 0.945s | **PASS (100%)** |
| `tests/test_stage5_all.py` | Stage 5 Symbolic Attack Regression | `python tests/test_stage5_all.py` | 8 | 8 | 0 | 2.496s | **PASS (100%)** |
| `test_stage4_all.py` | Stage 4 Structural Attack Regression | `python test_stage4_all.py` | 5 | 5 | 0 | 0.230s | **PASS (100%)** |

---

## 2. Detailed Stage 9 Master Suite Breakdown (`tests/test_stage9_all.py`)

Command: `python tests/test_stage9_all.py`  
Output:
```text
...........
----------------------------------------------------------------------
Ran 11 tests in 0.085s

OK
```

Itemized test results:
1. `test_01_nist_sha256_known_answers`: PASS (3 standard NIST vectors verified)
2. `test_02_genesis_block_double_sha256`: PASS (Genesis block header and nonce 2083236893 verified)
3. `test_03_random_headers_10k`: PASS (10,000 random headers cross-checked against hashlib)
4. `test_04_target_boundary_conditions`: PASS (T-1 accept, T accept, T+1 reject on 3 canonical difficulties)
5. `test_05_route_a_obdd_exactness`: PASS (OBDD bit-level arithmetic exactness vs concrete evaluation)
6. `test_06_route_b_interval_soundness`: PASS (3-valued bitmask interval soundness, zero false rejections)
7. `test_07_route_c_progressive_bit_search`: PASS (Branching factor 2.0, zero false prunings)
8. `test_08_route_d_smt_solution_equivalence`: PASS (Z3 SMT solver solution equivalence against reference scanner)
9. `test_09_route_e_batch_recurrence_exactness`: PASS (Batch arithmetic recurrence bit-for-bit exactness)
10. `test_10_route_f_target_bits_soundness`: PASS (Round 61 identity exact (FP=0, FN=0), approximations fail)
11. `test_11_route_g_second_hash_state_uniqueness`: PASS (Second-hash state uniqueness, 0 collisions across 50,000 nonces)

---

## 3. Native Scanner Verification Breakdown (`scanner.exe --verify --quick`)

Command: `.\scanner.exe --verify --quick`  
Output:
```text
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

## 4. Real Bitcoin Block Headers Verification (`scanner.exe --verify-headers real_headers.txt`)

Command: `.\scanner.exe --verify-headers real_headers.txt`  
Output:
```text
=================================================================
  VERIFYING REAL BITCOIN BLOCK HEADERS (real_headers.txt)
=================================================================
[HEADER #1] Nonce: 2083236893 (0x7c2bac1d) | nBits: 0x1d00ffff | Hash: 000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f
  PASS: Real nonce 2083236893 uniquely verified across all implementations (+-100000 range, 1 total hits).
[HEADER #2] Nonce: 2573394689 (0x9962e301) | nBits: 0x1d00ffff | Hash: 00000000839a8e6886ab5951d76f411475428afc90947ee320161bbf18eb6048
  PASS: Real nonce 2573394689 uniquely verified across all implementations (+-100000 range, 1 total hits).
[HEADER #3] Nonce: 1889418792 (0x709e3e28) | nBits: 0x1d00ffff | Hash: 00000000d1145790a8694403d4063f323d499e655c83426834d4ce2f8dd4a2ee
  PASS: Real nonce 1889418792 uniquely verified across all implementations (+-100000 range, 1 total hits).
[HEADER #4] Nonce: 2595206198 (0x9aafb436) | nBits: 0x1d00ffff | Hash: 00000000c937983704a73af28acdec37b049d214adbda81d7e2a3dd146f6ed09
  PASS: Real nonce 2595206198 uniquely verified across all implementations (+-100000 range, 1 total hits).
[HEADER #5] Nonce: 2145410362 (0x7fe05d3a) | nBits: 0x1d00ffff | Hash: 0000000099c744455f58e6c6e98b671e1bf7f37346bfd4cf5d0274ad8ee660cb
  PASS: Real nonce 2145410362 uniquely verified across all implementations (+-100000 range, 1 total hits).
=================================================================
  ALL 5 REAL HEADERS VERIFIED SUCCESSFULLY!
=================================================================
```

---

## 5. Stages 4–8 Regression Execution Summary

- `test_stage4_all.py`: Ran 5 tests in 0.230s -> **OK**
- `tests/test_stage5_all.py`: Ran 8 tests in 2.496s -> **OK**
- `tests/test_stage6_all.py`: Ran 8 tests in 0.945s -> **OK**
- `tests/test_stage7_all.py`: Ran 8 tests in 0.289s -> **OK**
- `tests/test_stage8_all.py`: Ran 9 tests in 14.628s -> **OK**

**Total Tests Executed Across All Suites**: **62 tests**  
**Total Failures**: **0**  
**Total Errors**: **0**
