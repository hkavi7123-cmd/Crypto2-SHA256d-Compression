# Architecture — Crypto2

## Directory Structure
- `research/common/sha256d_audit_utils.py`: Shared `OpCounter`, canonical/Stage 64/Stage 70 instrumented engines, `hashlib` oracle, statistical bounds (`exact_zero_error_upper_bound`, `wilson_interval`), and host hardware probe.
- `research/stage44/`, `stage51/`, `stage57/`, `stage61/`–`stage66/`: Historical validated SHA-256d factorization modules (preserved intact).
- `research/stage67/`–`stage100/`: Audited post-Stage-66 experiments, each with:
  - `stageXX_<topic>.py` (real experiment implementation)
  - `run_stageXX.py` (reproducible runner)
  - `stageXX_results.json`, `stageXX_operation_ledger.json`, `stageXX_report.md`
- `research/mining/` & `research/blockchain/`: Cumulative mining engine, cancellable `NonceScanner`, target validation, Bitcoin header utilities, and known test vectors.
- `research/final/`: Consolidated Stage 60 and Stage 100 synthesis reports (`stage100_final_report.json`, `STAGE_100_FINAL_REPORT.md`).
- `backend/app/`:
  - `main.py`: FastAPI entrypoint with explicit localhost CORS.
  - `routes.py`: Artifact-backed REST API endpoints anchored to `PROJECT_ROOT`.
- `frontend/src/`: React 18 + Vite 5 + Recharts dashboard consuming the live REST API via `VITE_API_BASE_URL`.
- `tests/`: Stage tests (`test_stage61.py`–`test_stage100.py`), blockchain integration, mining integration, and legacy stage suites.
- `backend/tests/test_backend_api.py`: Backend REST API tests.

## Data Flow
```
research/stageXX/run_stageXX.py
        │
        ▼
stageXX_results.json + stageXX_operation_ledger.json + stageXX_report.md
        │
        ▼
research/stage100/stage100_results.json   (dynamic aggregation)
        │
        ▼
backend/app/routes.py (FastAPI REST API)
        │
        ▼
frontend/src/ (React + Vite + Recharts Dashboard)
```
