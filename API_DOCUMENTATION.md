# API Documentation — Crypto2 Platform API v2.0.0

Base URL: `http://127.0.0.1:8000`  
Interactive Swagger UI: `http://127.0.0.1:8000/docs`

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Service health & version info |
| `GET` | `/api/status` | Live platform status, Stage 1–100 summary, exact op counts, mining active flag |
| `GET` | `/api/research` | Research overview, reconciliation table, stage ID gaps, exactness status |
| `GET` | `/api/stages` | Full 100-entry stage catalog (`stage_number`, `name`, `candidate_ops`, `ops_saved`, `outcome`, `status`) + `outcome_counts` |
| `GET` | `/api/benchmark` | Artifact-backed comparisons (Canonical vs S57/61/64 vs S70), Stage 86–89 measured arrays, energy status |
| `POST` | `/api/mining/start` | Starts cancellable background nonce scanner (validates 64-char hex & `uint32` bounds; HTTP 400 on conflict/bad input) |
| `POST` | `/api/mining/stop` | Sets `stop_mining_event` to stop active background scan cleanly |
| `GET` | `/api/mining/status` | Thread-safe snapshot of active/last mining job telemetry |
| `POST` | `/api/block/validate` | Validates 80-byte header via Mode 1 (`header_hex`) or Mode 2 (individual fields); returns HTTP 400 on invalid hex/length/range |
| `GET` | `/api/results` | Consolidated JSON payload (`stage100_final_audit` + `mining_benchmark`) |
