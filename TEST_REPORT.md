# Test Report — Crypto2

## Environment Disclosure
- **Native `pytest 9.2.0` + `httpx 0.29.0` installed and executed** in Python 3.12.10 (`z3` and `scipy` remain absent; 7 legacy collection errors are documented in `INDEPENDENT_VERIFICATION_REPORT.md`).

## Executed Results
| Suite | Executed | Passed | Failed | Notes |
|---|---:|---:|---:|---|
| `backend/tests/test_backend_api.py` + blockchain + mining (native `pytest`) | 16 | **16** | **0** | 39.31s (1 Starlette deprecation warning) |
| `tests/test_exactness.py` – `tests/test_stage59_part2.py` (native `pytest`) | 35 | **35** | **0** | 460.50s (core + Stage 57–59 sweeps) |
| `tests/test_stage61.py` – `test_stage66.py` (native `pytest`) | 18 | **18** | **0** | 404.26s (full 32,736-nonce sweeps) |
| `tests/test_stage67.py` – `test_stage100.py` (native `pytest`) | 68 | **68** | **0** | 49.20s |
| **Total native `pytest` executed** | **137** | **137** | **0** | 953.27s |
| Fresh Stage 67–100 runner re-execution (`run_stage67`–`run_stage100`) | 34 | **34** | **0** | `29 PASS` (incl. S100), `5 INCONCLUSIVE`, `0 FAIL` |
| Full repo `pytest --collect-only -q` | 1,364 collected | — | 7 errors | Legacy dirs: `z3` (3), `scipy` (1), OS-blocked DLL (1), `stage13` `NameError: Any` (2) |
| `backend/app/routes.py` direct handler checks | 9 | **9** | **0** | Includes Mode 1, Mode 2, HTTP 400 bad hex, mining stop |
| Live Uvicorn HTTP loopback probe | 8 | **8** | **0** | `/`, `/docs`, `/openapi.json`, `/api/status`, `/api/research`, `/api/stages`, `/api/benchmark`, `/api/results` all HTTP 200 |
| `python -m compileall -q backend research` | 1 | **1** | **0** | Exit code 0 |
| `frontend: npm run build` (`vite build`) | 1 | **1** | **0** | 2,138 modules transformed in 21.91s |

## Re-running Native `pytest`
```powershell
python -m pytest backend/tests/test_backend_api.py tests/test_blockchain_integration.py tests/test_full_mining_integration.py -v
python -m pytest tests/test_exactness.py tests/test_determinism.py tests/test_dag.py tests/test_ledger.py tests/test_memory.py tests/test_signatures.py tests/test_transformations.py tests/test_transition_operators.py tests/test_stage57_part1.py tests/test_stage57_part2.py tests/test_stage58_final_synthesis.py tests/test_stage59_part1.py tests/test_stage59_part2.py -v
python -m pytest tests/test_stage61.py tests/test_stage62.py tests/test_stage63.py tests/test_stage64.py tests/test_stage65.py tests/test_stage66.py -v
python -m pytest tests/test_stage67.py ... tests/test_stage100.py -v
```
