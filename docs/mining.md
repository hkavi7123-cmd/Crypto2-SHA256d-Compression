# Mining Engine Documentation — Crypto2 Platform

## Architecture

The `research/mining/` module provides a safe, deterministic, offline local mining and target verification engine.

```
MiningJob (Block Template)
  │
  ├── 80-byte Header Builder (version, prev_hash, merkle_root, nTime, nBits, nonce)
  │
  ▼
NonceScanner
  │
  ├── Midstate & Header Precomputations (76-byte prefix)
  ├── Candidate Evaluation via Stage 1–66 Cumulative Engine (4,264 ops)
  ├── Independent Canonical Oracle Verification (100% bit-for-bit match)
  │
  ▼
TargetValidation
  ├── Compact nBits Decoding -> 256-bit Target Integer
  ├── Hash <= Target? -> VALID_BLOCK
  ├── Hash <= ShareTarget? -> MINING_POOL_SHARE
  └── Hash > Target -> INVALID_CANDIDATE
```

## Data Structures & Methods

1. `MiningJob`: Encapsulates block template data and serializes exact 80-byte block headers.
2. `CumulativeMiningEngine`: Executes the Stage 1–66 cumulative engine and side-by-side canonical oracle verification.
3. `NonceScanner`: Scans nonces across specified ranges `[nonce_start, nonce_end]` with support for checkpointing and early exit termination.
4. `TargetValidation`: Evaluates 32-byte hashes against target integers.
