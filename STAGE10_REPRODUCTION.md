# STAGE 10 — INDEPENDENT REPRODUCTION MANUAL

**Author**: Antigravity Autonomous Research Agent  
**Date**: September 27, 2026  
**Repository**: `D:/crypto2`  

---

## 1. System Requirements

- **Python**: Version 3.10 or newer (tested on Python 3.14.3 64-bit).
- **C Compiler**: Microsoft Visual C++ (MSVC 2022+ / BuildTools) or GCC/Clang with AVX2 support.
- **Operating System**: Windows 10/11 64-bit or Linux (x86_64).
- **Hardware**: Any x86_64 CPU (Intel SHA-NI recommended for hardware acceleration benchmarks).

---

## 2. One-Step Master Test Suite Execution

Run the complete 14-level Stage 10 verification suite:

```bash
python tests/test_stage10_all.py
```

Expected Output:
```text
..............
----------------------------------------------------------------------
Ran 14 tests in ~5.8s

OK
```

---

## 3. Independent Audit Test Suite Execution

Run the dedicated 6-level independent technical audit runner:

```bash
python tests/test_stage10_independent_audit.py
```

Expected Output:
```text
......
----------------------------------------------------------------------
Ran 6 tests in ~5.7s

OK
```

---

## 4. Full Repository Regression Suite Execution

Run all 58 regression tests across Stages 5 through 10:

```bash
python -m unittest discover -s tests -p "test_stage*.py"
```

Expected Output:
```text
..........................................................
----------------------------------------------------------------------
Ran 58 tests in ~24.6s

OK
```

---

## 5. Regenerating Experimental JSON Evidence

To re-run all route evaluations and regenerate experimental artifacts:

```bash
python experiments/generate_stage10_results.py
```

Outputs created:
- `experiments/stage10_constructive_results.json`
- `experiments/stage10_operation_results.json`

---

## 6. Measuring Multi-Nonce Batch Recurrence Scaling

To measure operations across increasing batch sizes $B \in [1, 1024]$:

```bash
python stage10/audit_batch_scaling.py
```

---

## 7. Building and Running the Native Scanner

### Build Release Binary
On Windows:
```cmd
build.bat
```
This invokes MSVC `cl.exe` with `/O2 /arch:AVX2 /DNDEBUG` to produce `scanner.exe`.

### Execute Verification Suite
```cmd
scanner.exe --verify --quick
```
Expected Output:
```text
=================================================================
  ALL VERIFICATION TESTS PASSED!
=================================================================
```

### Run Headline Hardware Benchmark
```cmd
scanner.exe --bench --trials 15 --threads 8
```

---

## 8. Running Individual Route Modules

Each route can be independently executed and verified as a Python module:

```bash
# Route J: Automated Identity Search Engine
python -m stage10.identity_search_engine

# Route A: Candidate Equivalence Classes
python -m stage10.route_a_equivalence

# Route B: ARX Functional Differences & Discrete Carry Spectrum
python -m stage10.route_b_functional_diff

# Route C: Message Schedule Recurrence & Block 1 Padding Pruning
python -m stage10.route_c_schedule_recurrence

# Route D: Target-Directed Lexicographic Early Exit
python -m stage10.route_d_target_directed

# Route E: Second-Hash Structural Specialization
python -m stage10.route_e_second_hash

# Route F: Deep Symbolic Partial Evaluation (Primary Method)
python -m stage10.route_f_partial_eval

# Route G: Exact Lookup & Tabulation Analysis
python -m stage10.route_g_tabulation

# Route H: Multi-Nonce Batch Complexity Evaluation
python -m stage10.route_h_multi_nonce

# Route I: Cross-Round Reparameterization Evaluation
python -m stage10.route_i_reparameterization
```
