# STAGE 9 — AUDIT PACKAGE FILE MANIFEST

This manifest provides the exhaustive inventory of all files included in the Stage 9 Audit Package, detailing their path, file type, research role, necessity for reproduction, and origin.

---

## 1. Stage 9 Core Source Files

| File Path | Type | Purpose | Required for Reproduction | Category |
| :--- | :---: | :--- | :---: | :---: |
| `stage9/__init__.py` | Python Source | Stage 9 module initializer | YES | Source |
| `stage9/route_a_predicate/nonce_predicate_algebra.py` | Python Source | Route A: Exact Nonce-Predicate OBDD Manager | YES | Source |
| `stage9/route_b_partitioning/nonce_partitioning.py` | Python Source | Route B: 3-Valued Bitmask Interval Partitioning | YES | Source |
| `stage9/route_c_bit_search/bit_search_tree.py` | Python Source | Route C: Progressive Bit Search Tree & Branching | YES | Source |
| `stage9/route_d_solver/exact_solver.py` | Python Source | Route D: Z3 Bit-Vector SMT Constraint Solver | YES | Source |
| `stage9/route_e_batch/multi_nonce_batch.py` | Python Source | Route E: Multi-Nonce Batch Arithmetic Progression | YES | Source |
| `stage9/route_f_target_bits/target_bits_algebra.py` | Python Source | Route F: Target Bits Backward Algebra & Approximations | YES | Source |
| `stage9/route_g_second_hash/second_hash_search.py` | Python Source | Route G: Second Hash Output State Graph Search | YES | Source |
| `stage9/route_h_hardness/lower_bound_analysis.py` | Python Source | Route H: Hardness Analysis & Theorem Synthesis | YES | Source |

---

## 2. Stage 9 Documentation Files

| File Path | Type | Purpose | Required for Reproduction | Category |
| :--- | :---: | :--- | :---: | :---: |
| `docs/STAGE9_EXECUTIVE_RESEARCH_REPORT.md` | Markdown | Comprehensive Stage 9 Executive Report & Conclusions | YES | Documentation |
| `docs/STAGE9_KILLED_APPROACHES.md` | Markdown | Catalog of all killed approaches across Stages 1–8 | YES | Documentation |
| `docs/STAGE9_ROUTE_A_NONCE_PREDICATE.md` | Markdown | Route A detailed experimental report | YES | Documentation |
| `docs/STAGE9_ROUTE_B_NONCE_PARTITIONING.md` | Markdown | Route B detailed experimental report | YES | Documentation |
| `docs/STAGE9_ROUTE_C_BIT_SEARCH.md` | Markdown | Route C detailed experimental report | YES | Documentation |
| `docs/STAGE9_ROUTE_D_EXACT_SOLVER.md` | Markdown | Route D detailed experimental report | YES | Documentation |
| `docs/STAGE9_ROUTE_E_BATCH_STRUCTURE.md` | Markdown | Route E detailed experimental report | YES | Documentation |
| `docs/STAGE9_ROUTE_F_TARGET_BITS.md` | Markdown | Route F detailed experimental report | YES | Documentation |
| `docs/STAGE9_ROUTE_G_SECOND_HASH_SEARCH.md` | Markdown | Route G detailed experimental report | YES | Documentation |
| `docs/STAGE9_ROUTE_H_LOWER_BOUND_ANALYSIS.md` | Markdown | Route H complexity theorems and proofs | YES | Documentation |
| `docs/STAGE9_EXACTNESS.md` | Markdown | Master exactness verification audit | YES | Documentation |
| `docs/STAGE9_BENCHMARKS.md` | Markdown | Master hardware and algorithmic benchmark ledger | YES | Documentation |
| `docs/STAGE9_PROOF_EVIDENCE_MAP.md` | Markdown | Theorem-by-theorem classification & evidence map | YES | Documentation |
| `docs/STAGE9_AUDIT_EVIDENCE_MATRIX.md` | Markdown | Route-by-route audit evidence matrix | YES | Documentation |
| `docs/STAGE9_REPRODUCTION.md` | Markdown | Step-by-step reproduction instructions | YES | Documentation |

---

## 3. Experiment Result Files (JSON)

| File Path | Type | Purpose | Required for Reproduction | Category |
| :--- | :---: | :--- | :---: | :---: |
| `experiments/stage9_nonce_predicate.json` | JSON Result | Route A OBDD node counts and scaling data | YES | Result |
| `experiments/stage9_partitioning.json` | JSON Result | Route B interval collapse and certificate data | YES | Result |
| `experiments/stage9_bit_search.json` | JSON Result | Route C progressive bit search tree measurements | YES | Result |
| `experiments/stage9_solver.json` | JSON Result | Route D Z3 SMT solver scaling and equivalence data | YES | Result |
| `experiments/stage9_batch_structure.json` | JSON Result | Route E multi-nonce batch benchmarks and operations | YES | Result |
| `experiments/stage9_target_bits.json` | JSON Result | Route F target bits exactness and approximation errors | YES | Result |
| `experiments/stage9_second_hash.json` | JSON Result | Route G second hash state distribution and collisions | YES | Result |
| `experiments/stage9_combined_results.json` | JSON Result | Master combined Stage 9 results and classification | YES | Result |

---

## 4. Test Suites

| File Path | Type | Purpose | Required for Reproduction | Category |
| :--- | :---: | :--- | :---: | :---: |
| `tests/test_stage9_all.py` | Python Test | Master Stage 9 test suite (11 levels) | YES | Test |
| `tests/test_stage8_all.py` | Python Test | Stage 8 regression suite (9 levels) | YES | Test |
| `tests/test_stage7_all.py` | Python Test | Stage 7 regression suite (8 levels) | YES | Test |
| `tests/test_stage6_all.py` | Python Test | Stage 6 regression suite (8 levels) | YES | Test |
| `tests/test_stage5_all.py` | Python Test | Stage 5 regression suite (8 levels) | YES | Test |
| `test_stage4_all.py` | Python Test | Stage 4 regression suite (5 levels) | YES | Test |
| `test_identities_stage3.py` | Python Test | Stage 3 identity regression test suite | YES | Test |
| `test_soundness_completeness.py` | Python Test | Stage 3 soundness and completeness test suite | YES | Test |

---

## 5. Baseline, Build, and Scanner Files

| File Path | Type | Purpose | Required for Reproduction | Category |
| :--- | :---: | :--- | :---: | :---: |
| `sha256_scanner.c` | C Source | Native C scanner with SHA-NI, AVX2, and early exit | YES | Source |
| `scanner.exe` | 64-bit Binary | Compiled native scanner binary | YES | Binary |
| `build.bat` | Batch Script | MSVC build script for native scanner | YES | Build |
| `real_headers.txt` | Data / Vectors | 5 historical Bitcoin block headers with real nonces | YES | Data |
| `verify_theory.py` | Python Source | Trusted scalar reference SHA-256 implementation | YES | Source |
| `STAGE9_ENVIRONMENT.txt` | Environment | Hardware and software environment manifest | YES | Documentation |
| `STAGE9_MASTER_TEST_RECORD.md` | Markdown | Comprehensive test execution record | YES | Documentation |
| `STAGE9_AUDIT_MANIFEST.md` | Markdown | This file manifest | YES | Documentation |

---

## 6. Categorization Summary

- **Files Created Specifically for Stage 9**:
  - `stage9/` (8 source files + `__init__.py`)
  - `docs/STAGE9_*` (15 documentation files)
  - `experiments/stage9_*` (8 JSON result files)
  - `tests/test_stage9_all.py`
  - `STAGE9_ENVIRONMENT.txt`
  - `STAGE9_MASTER_TEST_RECORD.md`
  - `STAGE9_AUDIT_MANIFEST.md`
- **Inherited from Earlier Stages**:
  - `sha256_scanner.c`, `scanner.exe`, `build.bat`, `real_headers.txt`, `verify_theory.py`
  - Regression test suites (`test_stage8_all.py`, `test_stage7_all.py`, `test_stage6_all.py`, `test_stage5_all.py`, `test_stage4_all.py`, etc.)
- **Total Files in Package**: **65 files**
