# Backend API Documentation — Crypto2 Platform

## Overview

The backend service is built using **Python 3.14 + FastAPI + Uvicorn**. It exposes REST endpoints for research metadata, benchmark execution, block header validation, and offline mining control.

## REST API Endpoints

- `GET /api/status`: System, engine, and test suite health status.
- `GET /api/research`: Summary of Stage 1–66 research pipeline.
- `GET /api/stages`: Stage-by-stage progression ledger.
- `GET /api/benchmark`: Side-by-side performance benchmark metrics.
- `POST /api/mining/start`: Triggers a background mining scan job.
- `POST /api/mining/stop`: Cancels the active background mining job.
- `GET /api/mining/status`: Returns telemetry and results for the active mining job.
- `POST /api/block/validate`: Validates an 80-byte header hex or individual fields against target.
- `GET /api/results`: Full project execution results dataset.

## Running the Backend

```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```
