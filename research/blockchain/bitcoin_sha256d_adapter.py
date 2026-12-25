"""Bitcoin SHA-256d Engine Adapter (Using Verified Stage 63 Engine Only).

Provides a side-by-side evaluation adapter comparing the independent canonical SHA-256d oracle
against the Stage 63 verified factorized engine.

NOTE: This adapter strictly uses verified research results through Stage 63 ONLY.
It does NOT include or assume Stage 64, 65, or 66 optimizations.
"""

from __future__ import annotations

import struct
from typing import Any

from research.stage44.sha256_engine import prepare_midstate
from research.stage51.part1.nonce_cube_anf_test import COMPRESSION_WORK, sha256d_reference
from research.stage57.part1.stage57_part1_second_order_schedule import (
    _engine_nonce_from_wire_nonce,
    expand_schedule_second_order,
    second_order_factorize_reusable,
)
from research.stage61.stage61_pass2_schedule import expand_pass2_schedule_factorized
from research.stage63.stage63_algebraic_rounds import (
    precompute_chunk2_stage63,
    sha256_compress_chunk2_stage63,
    sha256_compress_pass2_stage63,
)


class BitcoinSHA256dAdapter:
    """Adapter running canonical oracle and Stage 63 factorized engine side-by-side."""

    def __init__(self, header76: bytes) -> None:
        if len(header76) != 76:
            raise ValueError(f"header76 must be 76 bytes, got {len(header76)}")

        self.header76 = header76
        self.midstate = prepare_midstate(header76)

        # Stage 57 & Stage 63 Header Setup
        self.stage57_setup, _, _, self.setup_ops_s57 = second_order_factorize_reusable(header76)
        self.stage63_precomps, self.setup_ops_s63 = precompute_chunk2_stage63(header76)

        self.header_setup_ops = self.setup_ops_s57 + self.setup_ops_s63  # 57 + 105 = 162 ops

    def evaluate_nonce_canonical(self, nonce: int) -> tuple[bytes, int]:
        """Evaluates SHA-256d using the canonical oracle.

        Returns:
          canonical_hash: 32-byte digest
          canonical_ops: 4,688 ops candidate work
        """
        block80 = self.header76 + struct.pack("<I", nonce)
        canonical_hash = sha256d_reference(block80)
        return canonical_hash, 2 * COMPRESSION_WORK  # 4,688 ops

    def evaluate_nonce_optimized(self, nonce: int, is_first_nonce: bool = False) -> tuple[bytes, int]:
        """Evaluates SHA-256d using the Stage 63 factorized engine.

        Returns:
          optimized_hash: 32-byte digest
          candidate_ops: 4,286 ops candidate work
        """
        engine_nonce = _engine_nonce_from_wire_nonce(nonce)

        # Pass 1 Schedule Expansion (Stage 57: 521 ops)
        w_p1, p1_sched_ops = expand_schedule_second_order(
            self.header76, nonce, self.stage57_setup, is_ref=is_first_nonce, setup_ops=self.setup_ops_s57
        )

        # Pass 1 Compression Rounds (Stage 63: 1,544 ops)
        p1_state, _, p1_round_ops = sha256_compress_chunk2_stage63(
            self.midstate, w_p1, self.stage63_precomps
        )
        pass1_bytes = b"".join(struct.pack(">I", val) for val in p1_state)

        # Pass 2 Schedule Expansion (Stage 61: 588 ops)
        w_p2, p2_sched_ops = expand_pass2_schedule_factorized(pass1_bytes)

        # Pass 2 Compression Rounds (Stage 63: 1,633 ops)
        p2_state, _, p2_round_ops = sha256_compress_pass2_stage63(w_p2)
        optimized_hash = b"".join(int.to_bytes(w, 4, "big") for w in p2_state)

        candidate_ops = p1_sched_ops + p1_round_ops + p2_sched_ops + p2_round_ops  # 4,286 ops
        return optimized_hash, candidate_ops

    def verify_nonce_equality(self, nonce: int) -> dict[str, Any]:
        """Evaluates both canonical oracle and Stage 63 optimized engine and verifies exact bit-for-bit match.

        Returns:
          dict containing side-by-side verification details.
        """
        canonical_hash, canonical_ops = self.evaluate_nonce_canonical(nonce)
        optimized_hash, optimized_ops = self.evaluate_nonce_optimized(nonce)

        is_identical = canonical_hash == optimized_hash

        return {
            "nonce": nonce,
            "is_identical": is_identical,
            "canonical_hash_hex": canonical_hash[::-1].hex(),
            "optimized_hash_hex": optimized_hash[::-1].hex(),
            "canonical_ops": canonical_ops,
            "optimized_ops": optimized_ops,
            "gross_ops_saved": canonical_ops - optimized_ops,
            "header_setup_ops": self.header_setup_ops,
        }
