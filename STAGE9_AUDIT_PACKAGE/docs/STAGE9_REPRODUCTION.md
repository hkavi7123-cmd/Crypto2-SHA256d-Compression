# STAGE 9 — REPRODUCTION GUIDE

This document provides the exact, verified commands required to build, test, and reproduce all Stage 9 experiments, benchmarks, theorems, and regression suites from a clean checkout.

---

## 1. Prerequisites and Environment

- **Operating System**: Microsoft Windows 10/11 (64-bit) or compatible Linux environment
- **Python**: Version 3.10+ (Tested on Python 3.14.3)
- **C Compiler**: Microsoft Visual C++ (MSVC 2022 / 1950) or Clang 19.x with AVX2 and SHA-NI support
- **Python Dependencies**:
  ```powershell
  python -m pip install z3-solver python-sat
  ```

---

## 2. Build the Project

To build the native 64-bit high-performance scanner executable:
```cmd
cmd /c build.bat
```
Output: Generates `scanner.exe` with `/O2 /Oi /Ot /GL /arch:AVX2 /LTCG`.

---

## 3. Run Master Test Suites

### Stage 9 Comprehensive Test Suite (11 Tests)
```powershell
python tests/test_stage9_all.py
```
Expected output:
```
...........
----------------------------------------------------------------------
Ran 11 tests in ~0.09s
OK
```

### Native Scanner Verification Suite (Quick Mode)
```cmd
.\scanner.exe --verify --quick
```
Expected output:
```
=================================================================
  ALL VERIFICATION TESTS PASSED!
=================================================================
```

### Real Historical Bitcoin Block Headers Verification (5 Blocks)
```cmd
.\scanner.exe --verify-headers real_headers.txt
```
Expected output:
```
=================================================================
  ALL 5 REAL HEADERS VERIFIED SUCCESSFULLY!
=================================================================
```

### Full Stages 4–8 Regression Suites
```powershell
python test_stage4_all.py
python tests/test_stage5_all.py
python tests/test_stage6_all.py
python tests/test_stage7_all.py
python tests/test_stage8_all.py
```
Expected output: All 5 suites report `OK` with zero failures.

---

## 4. Run Individual Route Experiments

### Route A: Exact Nonce-Predicate Algebra (OBDD)
```powershell
python stage9/route_a_predicate/nonce_predicate_algebra.py
```
- Artifact generated: `experiments/stage9_nonce_predicate.json`
- Observed behavior: Rounds 1..4 complete with exact bit match; Round 5 halts due to node explosion (> 150,000 nodes).

### Route B: Nonce-Domain Partitioning (Intervals)
```powershell
python stage9/route_b_partitioning/nonce_partitioning.py
```
- Artifact generated: `experiments/stage9_partitioning.json`
- Observed behavior: Evaluates 1,000 regions across $k \in \{1, 2, 4, 8, 16\}$; reports 0.0% certificate success rate and average bound collapse at round 8.00.

### Route C: Progressive Bit Search Tree
```powershell
python stage9/route_c_bit_search/bit_search_tree.py
```
- Artifact generated: `experiments/stage9_bit_search.json`
- Observed behavior: Evaluates depths $m \in \{1, 2, 4, 8, 12\}$; reports branching factor $B = 2.0$ at all depths and 0 branches eliminated.

### Route D: Exact SAT / SMT Representation (Z3 Solver)
```powershell
python stage9/route_d_solver/exact_solver.py
```
- Artifact generated: `experiments/stage9_solver.json`
- Observed behavior: Benchmarks model construction (0.02s); solves rounds 4, 6, 8, 10; confirms solution equivalence against Genesis nonce 2083236893; demonstrates full 64-round timeout.

### Route E: Multi-Nonce Batch Representation
```powershell
python stage9/route_e_batch/multi_nonce_batch.py
```
- Artifact generated: `experiments/stage9_batch_structure.json`
- Observed behavior: Benchmarks batch sizes $B \in [1, 64]$; measures operations per candidate ($3540 \rightarrow 3459.3$) and asymptotic bound $1.0237\times$.

### Route F: Target Bits Backward Algebra
```powershell
python stage9/route_f_target_bits/target_bits_algebra.py
```
- Artifact generated: `experiments/stage9_target_bits.json`
- Observed behavior: Validates Round 61 exact identity (FP=0, FN=0); evaluates Round 60 approximations (proves FN > 40 on 10,000 candidates).

### Route G: Second Hash Structure Search
```powershell
python stage9/route_g_second_hash/second_hash_search.py
```
- Artifact generated: `experiments/stage9_second_hash.json`
- Observed behavior: Evaluates 50,000 candidates; verifies exactly 50,000 distinct $W_0$ words (0 collisions, $1.000000\times$ gain).

### Route H: Hardness and Lower-Bound Analysis
```powershell
python stage9/route_h_hardness/lower_bound_analysis.py
```
- Artifact generated: `experiments/stage9_combined_results.json`
- Observed behavior: Synthesizes Theorems 1–5 and outputs combined Stage 9 results.

---

## 5. Verification Checklist

To verify that the complete environment is reproducible:
1. Run `python tests/test_stage9_all.py` -> 11/11 tests pass.
2. Run `.\scanner.exe --verify --quick` -> All tests pass.
3. Check `experiments/stage9_combined_results.json` -> Confirms `<10x PROGRESS` classification.
