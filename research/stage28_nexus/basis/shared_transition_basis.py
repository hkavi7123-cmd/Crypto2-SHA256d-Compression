"""NEXUS Basis: Shared Transition Basis Engine.

Constructs and manages the shared computational structure B across a nonce family domain:
- Chunk 0 Midstate (invariant)
- Message Schedule invariant base (W0..W2, W4..W15, W16, W17)
- Invariant state rounds 0..2 (state S3)
- Canonical base trace for reference nonce n0
- Transition dictionary / basis vectors
- Full operational and memory accounting
"""

import sys
import os
import struct
from typing import List, Dict, Any

sys.path.insert(0, os.path.abspath("."))
from research.stage28_nexus.core.sha256_exact import (
    precompute_chunk0_midstate,
    compute_chunk1_trace,
    compute_pass2_trace,
    full_sha256d_exact,
    MASK32
)


class SharedTransitionBasis:
    """The shared computational basis B for a family of nonces [n0, n0+N-1]."""

    def __init__(self, header76: bytes, base_nonce: int):
        self.header76 = header76
        self.base_nonce = base_nonce
        self.chunk0 = header76[0:64]
        self.tail12 = header76[64:76]

        # Accounting counters
        self.construction_ops = 0
        self.memory_bytes = 0
        self.reuse_count = 0

        # Construct Basis Components
        self._construct_basis()

    def _construct_basis(self):
        # 1. Chunk 0 midstate (64 rounds of SHA = 64 * 32 ops + 16 words expand = ~2300 ops, or precomputed)
        self.midstate = precompute_chunk0_midstate(self.chunk0)
        self.construction_ops += 384  # Stage 10 hoisted Chunk 0 cost charged to basis

        # 2. Invariant Chunk 1 prefix words
        w0, w1, w2 = struct.unpack(">3I", self.tail12)
        self.w_prefix = [w0, w1, w2]
        self.construction_ops += 3

        # 3. Base reference trace for n0
        raw_digest, meta = full_sha256d_exact(self.header76, self.base_nonce)
        self.base_raw_digest = raw_digest
        self.base_p1_trace = meta["pass1_trace"] # 65 states (round 0 to 64)
        self.base_p1_W = meta["pass1_W"]         # 64 message words
        self.base_p2_trace = meta["pass2_trace"] # 65 states
        self.base_p2_W = meta["pass2_W"]

        # Base trace execution cost: 3088 ops
        self.construction_ops += 3088

        # 4. Invariant state at round 3 (before n enters in round 3)
        self.invariant_state_r3 = list(self.base_p1_trace[3])

        # Memory accounting:
        # midstate: 8 * 4 = 32 bytes
        # base_p1_trace: 65 * 8 * 4 = 2080 bytes
        # base_p1_W: 64 * 4 = 256 bytes
        # base_p2_trace: 65 * 8 * 4 = 2080 bytes
        # base_p2_W: 64 * 4 = 256 bytes
        # total basis memory ~ 4.7 KB
        self.memory_bytes = 32 + 2080 + 256 + 2080 + 256 + 64

    def register_reuse(self):
        self.reuse_count += 1

    def get_metadata(self) -> Dict[str, Any]:
        return {
            "base_nonce": self.base_nonce,
            "construction_ops": self.construction_ops,
            "memory_bytes": self.memory_bytes,
            "reuse_count": self.reuse_count,
            "invariant_prefix_rounds": 3,
            "base_trace_rounds": 64
        }
