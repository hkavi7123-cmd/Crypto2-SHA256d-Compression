# System Architecture — Crypto2 Bitcoin SHA-256d Platform

## Overview

The Crypto2 platform is an end-to-end framework integrating SHA-256d computational compression research, Bitcoin 80-byte block header parsing, offline mining nonce scanning, a FastAPI REST backend, and a modern React+Vite frontend dashboard.

```
┌─────────────────────────────────────────────────────────────────┐
│                    React + Vite Dashboard                       │
│  (Dashboard, Stages, Optimization, Mining, Validation, System)   │
└───────────────────────────────┬─────────────────────────────────┘
                                │ HTTP REST / JSON
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FastAPI Backend Service                      │
│      (/api/status, /api/research, /api/stages, /api/mining)    │
└───────────────────────────────┬─────────────────────────────────┘
                                │
        ┌───────────────────────┴───────────────────────┐
        ▼                                               ▼
┌───────────────────────────────┐               ┌───────────────────────────────┐
│   Offline Bitcoin Mining Layer│               │  Bitcoin Blockchain Validation│
│  (MiningJob, NonceScanner)    │               │  (80-byte Header & Target)    │
└───────────────┬───────────────┘               └───────────────┬───────────────┘
                │                                               │
                └───────────────────────┬───────────────────────┘
                                        ▼
┌─────────────────────────────────────────────────────────────────┐
│              Stage 1–66 Cumulative SHA-256d Engine               │
│   (Stage 57, 61, 62, 63, 64, 65 Cumulative + Stage 66 Floor)    │
└───────────────────────────────┬─────────────────────────────────┘
                                │ Side-by-Side Bit-for-Bit Verification
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│              Independent Canonical SHA-256d Oracle              │
│                 (sha256d_reference / 4,688 ops)                 │
└─────────────────────────────────────────────────────────────────┘
```

## System Layers

1. **Cumulative Engine Layer (`research/stage65/`, `research/stage66/`)**:
   - Integrates second-order message schedule factorization (Stage 57), Pass 2 padding pre-folding (Stage 61/65), and early round algebra (Stage 62/63/64).
   - Reduces candidate evaluation work from 4,688 ops down to 4,264 ops (424 gross ops saved per candidate nonce).
   - Establishes maximum CCF of $1.0996915\times$ and asymptotic scaling $\alpha = 0.909346$.

2. **Blockchain & Mining Layer (`research/blockchain/`, `research/mining/`)**:
   - Parses standard Bitcoin block templates into 80-byte headers (`version`, `prev_block_hash`, `merkle_root`, `nTime`, `nBits`, `nonce`).
   - Decodes compact `nBits` into 256-bit target integers.
   - Evaluates nonces deterministically and classifies output into `VALID_BLOCK`, `MINING_POOL_SHARE`, or `INVALID_CANDIDATE`.

3. **Backend API (`backend/app/`)**:
   - Exposes RESTful endpoints over FastAPI.
   - Runs deterministic background mining jobs and validation tasks.

4. **Frontend Dashboard (`frontend/src/`)**:
   - Provides an interactive technical dashboard with 8 dedicated views.
   - Fetches live API responses directly from the backend.
