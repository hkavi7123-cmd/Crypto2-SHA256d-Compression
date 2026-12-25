# STAGE 8 — REPRODUCTION INSTRUCTIONS

This document provides exact, verified step-by-step instructions to reproduce all Stage 8 tests, retained routes, benchmarks, and experimental JSON artifacts.

---

## 1. Environment Requirements

- **Operating System**: Windows 11 (64-bit) or Linux/macOS with Python 3.10+
- **Python**: Python 3.10 or later (standard library only; no external pip packages required)
- **C Compiler (Optional for C Scanner)**: MSVC 2022 / Clang 14+ with AVX2 and SHA-NI support

No virtual environment or third-party dependencies are required. All tests run using Python's built-in `unittest`, `hashlib`, and `struct`.

---

## 2. Run Comprehensive Stage 8 Test Suite

To run all 8 test levels (NIST vectors, 10,000 random inputs, 100,000 PoW candidate headers, boundary targets, Genesis block, specialized second hash, e_61 identity, and generalized byte-prefix filter $j=1,2,3,4$ with 8 boundary values):

```powershell
python tests/test_stage8_all.py
```

Expected output:
```text
........
----------------------------------------------------------------------
Ran 8 tests in ~16.9s

OK
```

---

## 3. Run Individual Retained Routes

### A. Route A — Prefix Certification & Round-61 Early Rejection
```powershell
python -c "from stage8.route_a_prefix.prefix_certifier import PrefixCertifier; c = PrefixCertifier(0x00000000FFFF0000000000000000000000000000000000000000000000000000); print(c.run_benchmark(num_samples=10000))"
```

### B. Route F — Second-Hash Specialization
```powershell
python -c "import random; from stage8.route_f_second_hash.second_hash_specialization import SpecializedSecondHash; h = [random.getrandbits(32) for _ in range(8)]; print('Specialized compress:', SpecializedSecondHash.compress_specialized(h, target_msw=0))"
```

### C. Route G — Target Specialization & Boundaries
```powershell
python -c "from stage8.route_g_target.target_specialization import TargetSpecializationAnalyzer; print(TargetSpecializationAnalyzer.evaluate_boundary_targets([]))"
```

### D. Route H — Automated Partial-Evaluation Rule Search
```powershell
python -c "from stage8.route_h_partial.partial_eval_search import PartialEvaluationOptimizer; opt = PartialEvaluationOptimizer(); print(opt.evaluate_rules())"
```

---

## 4. Operation Accounting & Reconciliation

To inspect the reconciled operation ledgers for Route F (144 ops saved, $1912 \rightarrow 1768$ ops, $1.0814\times$) and the 3540-op pipeline ($3856 - 316 = 3540$ ops, $1.0893\times$):

```powershell
# View the detailed operation accounting ledger:
type docs\STAGE8_OPERATION_ACCOUNTING.md
```

---

## 5. Build and Verify Hardware C Scanner (Native SHA-NI)

To compile and verify the native C scanner:

```powershell
# 1. Compile Release executable
.\build.bat

# 2. Run verification suite (NIST, Genesis, Cross-lane, Boundary, j=1,2,3,4 Relaxed targets, Multithreaded)
.\scanner.exe --verify --quick

# 3. (Optional) Run full single- and multi-threaded benchmark (15 trials per implementation)
.\scanner.exe --bench
```

Expected throughputs on Core i5-12450HX:
- `ref`: ~1.45 Mnonces/s
- `base`: ~2.32 Mnonces/s
- `shani_full`: ~15.88 Mnonces/s
- `shani_h7`: ~17.33 Mnonces/s (+9.18% over full)
- `shani_early`: ~17.86 Mnonces/s (+3.04% over h7; +12.50% over shani_full)
- Multi-thread (8 threads): ~167.08 Mnonces/s ($114.91\times$ over scalar ref)

---

## 6. Reproduce Prior Stage Test Suites (Complete Regression Chain)

```powershell
# Stage 8 comprehensive suite (8 tests)
python tests/test_stage8_all.py

# Stage 7 comprehensive suite (8 tests)
python tests/test_stage7_all.py

# Stage 6 comprehensive suite (8 tests)
python tests/test_stage6_all.py

# Stage 5 comprehensive suite (8 tests)
python tests/test_stage5_all.py

# Stage 4 comprehensive suite (5 tests)
python test_stage4_all.py

# Stage 3 identity suite (5 tests)
python test_identities_stage3.py

# Stage 3 soundness & completeness suite
python test_soundness_completeness.py
```

All 7 test suites must pass cleanly with `OK`.
