# Crypto2 — SHA-256d Computational Compression & Research Platform

**Audited Stages:** Stage 1 through Stage 100 (honest, artifact-backed, zero fabricated metrics)  
**Stack:** Python 3.12 · FastAPI · NumPy · React 18 · Vite 5 · Recharts

---

## Quick Verified Results

All operation counts below are **dynamically measured** by `OpCounter` in [sha256d_audit_utils.py](research/common/sha256d_audit_utils.py) with **0 bit-for-bit mismatches** against Python `hashlib` (C/OpenSSL) and the canonical `sha256d_reference` oracle.

| Model | Canonical | Stage 57/61/64 | Stage 70 (Boolean-Min) | Saved | CCF |
|---|---:|---:|---:|---:|---:|
| Historical claimed (manual counts) | 4,688 | 4,264 (claimed) | — | 424 (claimed) | 1.0994× (claimed) |
| Reconciled legacy (14/word sched) | 4,688 | 4,297 | — | 391 (8.34%) | 1.0910× |
| **Strict primitive 32-bit (`OpCounter`)** | **4,592** | **4,233** | **3,987** | **605 (13.18%)** | **1.1517×** |

- **Modular additions (`add32`):** `1,200 → 1,092` (**108 eliminated = 9.00%**)
- **Exponential scaling:** **NOT demonstrated** (scaling is linear `O(N)` candidates + `O(1)` header setup of 136 primitive ops)
- **Physical energy / thermal / DVFS / PMC counters:** **NOT MEASURED ON CURRENT HARDWARE** (unprivileged Windows host without RAPL/uProf/MSR access)
- **Historical stage ID gaps disclosed:** Stage 15 (doc only), Stage 33 (missing), Stage 38 (doc only), Stage 43 (missing), Stage 60 (consolidation report only)

---

## How to Start

### Backend (FastAPI)
```powershell
cd C:\Users\ASUS\Documents\crypto2
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
- API root: `http://127.0.0.1:8000/`
- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

### Frontend (React + Vite)
```powershell
cd C:\Users\ASUS\Documents\crypto2\frontend
npm install
npm run dev
```
- Dashboard: `http://localhost:5173/`
- Production build: `npm run build`

---

## Documentation Index

- [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md)
- [ARCHITECTURE.md](ARCHITECTURE.md)
- [RESEARCH_METHODOLOGY.md](RESEARCH_METHODOLOGY.md)
- [STAGE_1_TO_100_REPORT.md](STAGE_1_TO_100_REPORT.md)
- [BENCHMARK_REPORT.md](BENCHMARK_REPORT.md)
- [VALIDATION_REPORT.md](VALIDATION_REPORT.md)
- [TEST_REPORT.md](TEST_REPORT.md)
- [API_DOCUMENTATION.md](API_DOCUMENTATION.md)
- Stage 100 synthesis: [research/final/STAGE_100_FINAL_REPORT.md](research/final/STAGE_100_FINAL_REPORT.md)
