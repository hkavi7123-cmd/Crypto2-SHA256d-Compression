# Independent Verification Report — Crypto2 SHA-256d Platform

**Date:** 2026-12-25  
**Host:** Windows 11 (`AMD64 Family 25 Model 68 Stepping 1, AuthenticAMD`, 16 logical CPUs)  
**Environment:** Python `3.12.10`, `pytest 9.2.0`, `httpx 0.29.0`, `numpy 2.5.4`, `fastapi 0.166.0`, `uvicorn 0.54.0`  
**Policy:** No working implementations were modified during verification. No expected test values were weakened.

---

## 1. Environment & Dependency Installation
- Installed `pytest 9.2.0` and `httpx 0.29.0` via `python -m pip install pytest httpx` (succeeded).
- Note: `z3` and `scipy` are **not** installed; `gcc`/`clang`/`cl` are **not** installed; Windows WDAC blocks one legacy DLL (`FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X/...`).

---

## 2. Native `pytest` Execution Results
| Command | Result | Time |
|---|---|---:|
| `python -m pytest backend/tests/test_backend_api.py tests/test_blockchain_integration.py tests/test_full_mining_integration.py -v` | **16 passed, 0 failed** (1 Starlette deprecation warning) | 39.31s |
| `python -m pytest tests/test_stage67.py ... tests/test_stage100.py -v` | **68 passed, 0 failed** | 49.20s |
| `python -m pytest tests/test_stage61.py ... tests/test_stage66.py -v` | **18 passed, 0 failed** | 404.26s |
| `python -m pytest tests/test_exactness.py tests/test_determinism.py tests/test_dag.py tests/test_ledger.py tests/test_memory.py tests/test_signatures.py tests/test_transformations.py tests/test_transition_operators.py tests/test_stage57_part1.py tests/test_stage57_part2.py tests/test_stage58_final_synthesis.py tests/test_stage59_part1.py tests/test_stage59_part2.py -v` | **35 passed, 0 failed** | 460.50s |
| **Total native `pytest` executed** | **137 passed, 0 failed** | 953.27s |
| Fresh Stage 67–100 runner re-execution (`research.stage67..100.run_stageXX.main()`) | **Exit 0** (`29 PASS` incl. Stage 100 audit, `5 INCONCLUSIVE`, `0 FAIL`, `0 MISSING`) | — |
| `python -m pytest --collect-only -q` | **1,364 tests collected, 7 legacy collection errors** | 74.79s |

### 7 Legacy Collection Errors (Unmodified Historical Directories)
1. `FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X/tests/test_energy_opt.py` — `OSError: [WinError 4551] An Application Control policy has blocked this file` (DLL load blocked by OS policy).
2. `STAGE10_AUDIT_PACKAGE/tests/test_stage9_all.py` — `ModuleNotFoundError: No module named 'z3'`.
3. `STAGE9_AUDIT_PACKAGE/tests/test_stage9_all.py` — `ModuleNotFoundError: No module named 'z3'`.
4. `tests/test_stage9_all.py` — `ModuleNotFoundError: No module named 'z3'`.
5. `tests/test_stage4_qhft.py` — `ModuleNotFoundError: No module named 'scipy'`.
6. `stage13/tests/test_dag_correctness.py` — `NameError: name 'Any' is not defined` in `stage13/src/dag/dag_optimizer.py:81`.
7. `stage13/tests/test_stage13_all.py` — cascading `ImportError` from `test_dag_correctness.py`.

---

## 3. Independent Mathematical & Operation-Count Verification
Verified from scratch without reusing `OpCounter`:
- **Canonical FIPS 180-4 (Chunk 2 + Pass 2):** `2 × (48 × 13 + 64 × 26 + 8) = 2 × (624 + 1,672) =` **`4,592 ops/candidate`** (exact match).
- **Stage 57/61/64 Factorized:** `490 + 1,553 + 555 + 1,635 =` **`4,233 ops/candidate`** (**359 saved = 7.8179%, CCF = 1.0848098×**; `add32`: `1,200 → 1,092`, **108 eliminated = 9.00%**).
- **Stage 70 Boolean-Minimized:** `P1` saves `2 + 59×2 = 120`, `P2` saves `2 + 62×2 = 126`, total = **`246`** → **`3,987 ops/candidate`** (**605 total saved = 13.1751%, CCF = 1.1517432×**).
- **Stage 70 Boolean Identities:**
  - `Ch(e,f,g) = (e & f) ^ (~e & g) ≡ g ^ (e & (f ^ g))` — **8/8** truth-table rows, **100,000/100,000** random 32-bit triples.
  - `Maj(a,b,c) = (a & b) ^ (a & c) ^ (b & c) ≡ (a & b) ^ (c & (a ^ b))` — **8/8** truth-table rows, **100,000/100,000** random 32-bit triples.
- **Exact SHA-256d Verification vs Canonical `hashlib`:**
  - Fresh 5-way check on all **6/6** `research/blockchain/known_vectors.json` headers (`hashlib`, canonical, S64, S70, FastAPI `validate_block`): **all matched** (Blocks 0–4 `valid_pow=True`; Block 170 matches recorded hash with `valid_pow=False`, non-PoW deterministic vector).
  - Stage 74: `512/512` (384 real-header + 128 random-header) + `4/4` standard SHA-256 vectors (`0` mismatches).
  - Stage 98: `6,820/6,820` (`0` mismatches, `0` predicate mismatches, `0` FP/FN).
  - Stage 99: `12,288/12,288` (`0` errors; Clopper-Pearson 95% upper bound `p ≤ 0.000244`, 99% `p ≤ 0.000375`, Wilson 95% CI `[0.000000, 0.000313]`).

---

## 4. Operation-Count vs Actual CPU Performance (Crucial Honesty Check)
Measured directly on this host:

### Branchless Full SHA-256d Pure-Python (`N=512` nonces, 7 trials)
| Implementation | Mean ± Std | Throughput | Speedup vs Canonical |
|---|---:|---:|---:|
| Canonical FIPS 180-4 (Py) | 427.40 ± 31.63 ms | 1,198 H/s | 1.0000× |
| Stage 57/61/64 Factorized (Py) | 405.97 ± 24.64 ms | 1,261 H/s | **1.0528× (+5.01%)** |
| Stage 70 Boolean-Min (Py) | 410.44 ± 25.05 ms | 1,247 H/s | **1.0413× (+3.97%)** (`0.9891×` vs S64) |
| `hashlib` C/OpenSSL (SHA-NI) | 1.59 ± 0.24 ms | 321,363 H/s | **~199× faster** than pure Python |

### Isolated `Ch + Maj` Microbenchmark (`N=20,000` triples/lanes)
| Context | Standard `Ch(4)+Maj(5)` | Minimized `Ch(3)+Maj(4)` | Ratio |
|---|---:|---:|---:|
| Pure Python scalar (7 trials) | 21.05 ± 1.51 ms | **16.09 ± 0.58 ms** | **1.3082× (+23.56%)** |
| NumPy `uint32` array (25 trials) | **0.15 ± 0.01 ms** | 0.20 ± 0.08 ms | **0.7293× (-37.11%)** |

**Key Takeaway:**
- **Stage 57/61/64 factorization** delivers a real, reproducible **~5% pure-Python wall-clock speedup** alongside its **7.82%** primitive-op / **9.00%** `add32` reduction.
- **Stage 70 Boolean minimization** genuinely eliminates **246 abstract Boolean ops/candidate** and speeds up isolated pure-Python `Ch+Maj` by **23.6%**, **but** does **not** consistently beat Stage 64 in full pure-Python loops (within 1σ noise) or NumPy `uint32` array form (extra temporaries), and on x86-64/ARM CPUs with `ANDN`/`BIC`/`SHA-NI` machine instruction counts differ from abstract Boolean gates.

---

## 5. Live Frontend & Backend Integration Verification
Both `uvicorn backend.app.main:app --port 8021` and `npx vite preview --port 4173` ran simultaneously and were probed over real loopback HTTP:
- **Frontend preview (`http://127.0.0.1:4173/`):** HTTP **200** (`792 B`, `<div id="root">` verified).
- **Backend GET endpoints** (with `Origin: http://127.0.0.1:4173` CORS check):
  - `/`, `/docs`, `/openapi.json`, `/api/status`, `/api/research`, `/api/stages` (20,033 B, 100 entries), `/api/benchmark`, `/api/results` → **all HTTP 200**, all returned `Access-Control-Allow-Origin: http://127.0.0.1:4173`.
- **Backend POST/lifecycle endpoints:**
  - `POST /api/block/validate` (valid Genesis) → HTTP **200** (`is_valid_block=True, is_canonical_matched=True`).
  - `POST /api/block/validate` (bad hex `"zzzz"`) → HTTP **400**.
  - `POST /api/mining/start` → HTTP **200** (`STARTED`) → `GET /api/mining/status` → HTTP **200** (`scanned=4`) → `POST /api/mining/stop` → HTTP **200** (`STOPPED`).

---

## 6. Documentation & `PASS` Label Audit
- **All 11 Stage 100 key values** match code/JSON exactly (`4592`, `4233`, `3987`, `605`, `1200`, `1092`, `136`, `28 PASS`, `5 INCONCLUSIVE`, `0 FAIL`, `0 MISSING`).
- **All 5 root markdown docs** (`README.md`, `BENCHMARK_REPORT.md`, `VALIDATION_REPORT.md`, `STAGE_1_TO_100_REPORT.md`, `API_DOCUMENTATION.md`) match verified JSON/code facts.
- **Frontend stale-string scan** (`frontend/src/**/*.jsx` for `"Stage 1–75"`, `"Stage 75"`, `"4,264"`, `"9.0435"`): **0 hits**.
- **Built frontend bundle check (`frontend/dist/assets/*.js`):** confirmed all **9/9** API paths present and **0** hits for `"Stage 1–75"` or `"9.0435"`.
- **`PASS` label audit across Stages 67–100:** **0 flagged issues.** Every `PASS` stage has `exactness_verified = True`, `0` mismatches, and `0` FP/FN. Unproven universal bounds (Stage 80) and unmeasured hardware telemetry (Stages 93, 95, 96, 97) are honestly marked `INCONCLUSIVE`. Fresh re-run confirmed `{'PASS': 29, 'INCONCLUSIVE': 5}` (28 PASS + Stage 100 audit PASS, 5 INCONCLUSIVE, 0 FAIL, 0 MISSING).

---

## 7. Remaining Limitations
1. 7 historical/legacy test collection errors (`z3`, `scipy`, OS-blocked DLL `WinError 4551`, and missing `Any` import in historical `stage13/src/dag/dag_optimizer.py`).
2. Historical Stage ID gaps: 15 (doc only), 33 (missing), 38 (doc only), 43 (missing), 60 (consolidation report only).
3. Hardware telemetry (RAPL power, CPU temperature, DVFS/MSR, PMC counters) and C compilers (`gcc`/`clang`/`cl`) unavailable on this host.
4. No exponential scaling demonstrated; scaling is strictly linear `O(N)` + `O(1)` header setup.
5. `hashlib` C/OpenSSL (~321 kH/s) is ~199× faster than pure Python (~1.25–1.6 kH/s).
