# Reproducibility Guide — Crypto2 Project

**Project:** Crypto2: SHA-256d Computational Compression & Acceleration  
**Status:** Complete & Scientifically Validated  
**Date:** 2026-10-04  

---

## 1. System & Software Requirements

- **Operating System:** Windows, Linux, or macOS
- **Python Version:** Python 3.10 or higher
- **Dependencies:** `pytest` (listed in standard environment)
- **C Compiler (Optional):** MSVC, Clang, or GCC (only required for legacy C benchmark harnesses in early stages)

---

## 2. One-Command Final Validation

To execute the full authoritative validation suite and verify all Stage 58 final artifacts, run:

```bash
python run_final_validation.py
```

### Expected Console Output:
```
======================================================================
                  CRYPTO2 FINAL PROJECT VALIDATION
======================================================================
[+] Step 1: Checking Stage 58 Final Artifacts...
    - final_cross_stage_results.json: EXISTS
    - final_operation_comparison.json: EXISTS
    - final_validation_report.md: EXISTS
    - final_results_summary.md: EXISTS
    - FINAL_RESULTS.md: EXISTS
    - FINAL_METHODOLOGY.md: EXISTS
    - FINAL_CONCLUSION.md: EXISTS
    - REPRODUCIBILITY.md: EXISTS
    - README.md: EXISTS

[+] Step 2: Validating Stage 58 Synthesis Metrics...
    - Strongest Validated Stage: Stage 57 (Second-Order Message-Schedule Factorization)
    - Max Engine CCF: 1.033275
    - Asymptotic Alpha: 0.967797
    - Cumulative Net Ops Eliminated: 4,941,426
    - Exactness Status: True (0 mismatches, FP=0, FN=0)

[+] Step 3: Running Automated Test Suites...
    - tests/test_stage57_part1.py
    - tests/test_stage57_part2.py
    - tests/test_stage58_final_synthesis.py
    - tests/test_final_project.py
    All tests PASSED!

======================================================================
FINAL VALIDATION RESULT: PASS
======================================================================
```

---

## 3. Running Pytest Suites Directly

You can also run individual test suites using `pytest`:

### Run Final Packaging Tests:
```bash
python -m pytest tests/test_final_project.py
```

### Run Full Stage 57 & 58 Test Suite:
```bash
python -m pytest tests/test_stage57_part1.py tests/test_stage57_part2.py tests/test_stage58_final_synthesis.py tests/test_final_project.py
```

---

## 4. Key Result Artifact Locations

- **Stage 57 Part 1 Results:** `research/stage57/part1/stage57_part1_results.json`
- **Stage 57 Part 2 Results:** `research/stage57/part2/stage57_part2_results.json`
- **Stage 58 Final Cross-Stage Dataset:** `research/stage58/final_cross_stage_results.json`
- **Stage 58 Operation Comparison:** `research/stage58/final_operation_comparison.json`
- **Stage 58 Validation Report:** `research/stage58/final_validation_report.md`
- **Stage 58 Executive Summary:** `research/stage58/final_results_summary.md`
