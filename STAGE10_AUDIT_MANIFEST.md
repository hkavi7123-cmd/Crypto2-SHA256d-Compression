# STAGE 10 — AUDIT PACKAGE FILE MANIFEST

This manifest provides the exhaustive inventory of all files included in the Stage 10 Audit Package, detailing their path, file type, research role, necessity for reproduction, and origin.

---

## 1. Stage 10 Core Source Files (`stage10/`)

| File Path | Type | Purpose | Required for Reproduction | Category |
| :--- | :---: | :--- | :---: | :---: |
| `stage10/__init__.py` | Python Source | Stage 10 module initializer | YES | Source |
| `stage10/cost_model.py` | Python Source | Canonical operation accounting and ledger definitions | YES | Source |
| `stage10/identity_search_engine.py` | Python Source | Route J: Automated identity discovery and testing engine | YES | Source |
| `stage10/route_a_equivalence.py` | Python Source | Route A: Candidate equivalence classes evaluation | YES | Source |
| `stage10/route_b_functional_diff.py` | Python Source | Route B: Functional differences and discrete carry spectrum | YES | Source |
| `stage10/route_c_schedule_recurrence.py` | Python Source | Route C: Block 1 schedule recurrence & padding pruning | YES | Source |
| `stage10/route_d_target_directed.py` | Python Source | Route D: Target-directed lexicographic early exit | YES | Source |
| `stage10/route_e_second_hash.py` | Python Source | Route E: Second-hash structural specialization | YES | Source |
| `stage10/route_f_partial_eval.py` | Python Source | Route F: Deep symbolic partial evaluation (Primary Method) | YES | Source |
| `stage10/route_g_tabulation.py` | Python Source | Route G: Exact lookup & tabulation transformation | YES | Source |
| `stage10/route_h_multi_nonce.py` | Python Source | Route H: Multi-nonce batch complexity analysis | YES | Source |
| `stage10/route_i_reparameterization.py` | Python Source | Route I: Cross-round reparameterization evaluation | YES | Source |
| `stage10/pipeline_constructive.py` | Python Source | Master Stage 10 constructive scanner pipeline | YES | Source |
| `stage10/audit_batch_scaling.py` | Python Source | Independent batch scaling measurement script | YES | Source |

---

## 2. Stage 10 Documentation Files (`docs/`)

| File Path | Type | Purpose | Required for Reproduction | Category |
| :--- | :---: | :--- | :---: | :---: |
| `docs/STAGE10_CONSTRUCTIVE_REDUCTION_REPORT.md` | Markdown | Comprehensive Stage 10 Executive Report & Results | YES | Documentation |
| `docs/STAGE10_METHOD_DISCOVERY.md` | Markdown | Method discovery, mathematical identities, and transformations | YES | Documentation |
| `docs/STAGE10_EXACTNESS.md` | Markdown | Exactness verification ledger (FP=0, FN=0) | YES | Documentation |
| `docs/STAGE10_OPERATION_ACCOUNTING.md` | Markdown | Canonical operation accounting across baselines | YES | Documentation |
| `docs/STAGE10_BENCHMARKS.md` | Markdown | Single-core and multi-threaded hardware benchmark ledger | YES | Documentation |
| `docs/STAGE10_FAILED_ROUTES.md` | Markdown | Comprehensive log of failed and rejected routes | YES | Documentation |
| `docs/STAGE10_PROOF_OBLIGATIONS.md` | Markdown | Formal proof obligations and theorem ledger | YES | Documentation |
| `docs/STAGE10_REPRODUCTION.md` | Markdown | Step-by-step reproduction manual | YES | Documentation |
| `docs/STAGE10_INDEPENDENT_AUDIT.md` | Markdown | Independent technical audit report | YES | Audit Document |
| `docs/STAGE10_OPERATION_LEDGER.md` | Markdown | Independent operation ledger and reconciliation audit | YES | Audit Document |
| `docs/STAGE10_IDENTITY_AUDIT.md` | Markdown | Mathematical identity audit report | YES | Audit Document |
| `docs/STAGE10_TEST_INDEPENDENCE_AUDIT.md` | Markdown | Test independence audit across all 14 tests | YES | Audit Document |
| `docs/STAGE10_NOVELTY_AUDIT.md` | Markdown | Prior-art and novelty comparison against Stages 7–9 | YES | Audit Document |
| `docs/STAGE10_BENCHMARK_AUDIT.md` | Markdown | Benchmark integrity audit and verification | YES | Audit Document |
| `docs/STAGE10_AUDIT_VERDICT.md` | Markdown | Formal final audit verdict | YES | Audit Document |

---

## 3. Experiment Result Files (`experiments/`)

| File Path | Type | Purpose | Required for Reproduction | Category |
| :--- | :---: | :--- | :---: | :---: |
| `experiments/stage10_constructive_results.json` | JSON Result | Route evaluations summary and milestone status | YES | Result |
| `experiments/stage10_operation_results.json` | JSON Result | Canonical operation ledgers and savings breakdown | YES | Result |
| `experiments/generate_stage10_results.py` | Python Source | Standalone script to re-generate both JSON files | YES | Script |

---

## 4. Test Suites (`tests/`)

| File Path | Type | Purpose | Required for Reproduction | Category |
| :--- | :---: | :--- | :---: | :---: |
| `tests/test_stage10_all.py` | Python Test | Master 14-level Stage 10 verification test suite | YES | Test |
| `tests/test_stage10_independent_audit.py` | Python Test | Independent technical audit test runner | YES | Test |
| `tests/test_stage9_all.py` | Python Test | Stage 9 regression suite | YES | Test |
| `tests/test_stage8_all.py` | Python Test | Stage 8 regression suite | YES | Test |
| `tests/test_stage7_all.py` | Python Test | Stage 7 regression suite | YES | Test |
| `tests/test_stage6_all.py` | Python Test | Stage 6 regression suite | YES | Test |
| `tests/test_stage5_all.py` | Python Test | Stage 5 regression suite | YES | Test |

---

## 5. Native C Scanner & Environment Files

| File Path | Type | Purpose | Required for Reproduction | Category |
| :--- | :---: | :--- | :---: | :---: |
| `sha256_scanner.c` | C Source | FIPS 180-4 reference and native hardware scanner | YES | Native Source |
| `build.bat` | Batch Script | MSVC build script for scanner.exe | YES | Build Script |
| `scanner.exe` | Executable | Compiled native release scanner binary | YES | Executable |
| `real_headers.txt` | Text Data | Historical Bitcoin block headers for test verification | YES | Test Data |
| `STAGE10_AUDIT_MANIFEST.md` | Markdown | Complete audit package manifest | YES | Audit |
| `STAGE10_MASTER_TEST_RECORD.md` | Markdown | Comprehensive execution logs and test records | YES | Audit |
| `STAGE10_REPRODUCTION.md` | Markdown | Root-level reproduction manual | YES | Audit |
| `STAGE10_SHA256.txt` | Checksum | SHA-256 checksum of STAGE10_AUDIT_PACKAGE.zip | YES | Audit |
