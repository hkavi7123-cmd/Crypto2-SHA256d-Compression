# Project Overview — Crypto2

Crypto2 is a reproducible research platform investigating **exact computational compression, algebraic factorization, Boolean minimization, vectorization, memory layout, and verification** for double SHA-256 (`SHA-256d`) Proof-of-Work evaluation on 80-byte Bitcoin block headers.

## Objectives
1. Measure exact primitive 32-bit operation counts with automated dynamic instrumentation (`OpCounter`) rather than error-prone manual comments.
2. Preserve 100% bit-for-bit equality with canonical FIPS 180-4 SHA-256d (`hashlib.sha256` C/OpenSSL oracle).
3. Strictly separate **algorithmic factorization**, **Boolean-gate rewriting**, **SIMD/vectorized throughput**, **memory layout**, and **physical hardware power measurements**.
4. Expose all live artifact-backed telemetry via a FastAPI REST API and a responsive React/Vite dashboard.

## What Was Fixed During the Audit
- Identified and documented **4 manual op-count errors** in historical Stages 63/64/65 (`KW_P1`/`KW_P2` rounds, P1 Round 6, P2 Round 1, and Stage 65 Pass 2 schedule).
- Discovered genuine **Stage 70 Boolean-circuit minimization** (`Ch = g ^ (e & (f ^ g))`, `Maj = (a & b) ^ (c & (a ^ b))`, and header/IV-constant `Ch`), eliminating **246 primitive Boolean ops/candidate** beyond Stage 57/61/64 (`4,233 → 3,987`).
- Replaced all 34 boilerplate wrapper modules in Stages 67–100 with real, fast, deterministic experiments.
- Fixed fake verification bugs in Stage 74 (`len(digest) != 32`) and Stage 98 (`cleanroom_mismatches = 0`).
- Fixed NumPy 2.x `column_stack` endianness normalization bug caught live by Stage 98/99.
- Removed fabricated physical energy number (`9.0435%` J/hash reduction) in Stage 95 and fabricated confidence interval (`99.9999999%`) in Stage 99.
- Hardened FastAPI backend: explicit 100-stage catalog, dynamic artifact loading, real mining thread cancellation (`stop_event`), thread-safe state locking, strict HTTP 400 validation, explicit localhost CORS.
- Updated React frontend to display honest live Stage 1–100 data and PASS/INCONCLUSIVE/FAIL outcomes.
