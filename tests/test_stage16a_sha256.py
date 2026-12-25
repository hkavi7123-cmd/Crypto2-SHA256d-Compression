"""Stage 16A: Tests for Reversible SHA-256 Round, Schedule, and Block Compression."""

import pytest
import hashlib
import struct
from stage16a.sha256_circuit import (
    ReversibleSHA256Round, ReversibleSHA256Schedule, ReversibleSHA256Compression
)
from stage14.core.sha256_reference import sha256_block_compression, SHA256_IV


class TestReversibleSHA256:

    def test_01_round_resources(self):
        """Verifies exact resource accounting for 1 reversible SHA-256 round."""
        res = ReversibleSHA256Round.measure_round_resources()
        assert res["round_additions"] == 7
        assert res["round_toffoli"] == 537
        assert res["round_cnot"] == 1298
        assert res["round_t_count"] == 537 * 7
        assert res["round_clean_ancilla"] == 65

    def test_02_schedule_resources(self):
        """Verifies schedule expansion resources for 48 words."""
        res = ReversibleSHA256Schedule.measure_schedule_resources("materialized")
        assert res["words_expanded"] == 48
        assert res["toffoli"] == 48 * 189
        assert res["cnot"] == 48 * 506
        assert res["t_count"] == (48 * 189) * 7
        assert res["qubits"] == 2048

    def test_03_compression_resources(self):
        """Verifies full 64-round block compression resource model."""
        res = ReversibleSHA256Compression.measure_compression_resources()
        # 600 total additions = 48*3 (sched) + 64*7 (rounds) + 8 (feedforward)
        assert res["additions_count"] == 600
        assert res["toffoli"] == 43944
        assert res["cnot"] == 108368
        assert res["total_gates"] == 152312
        assert res["t_count"] == 43944 * 7

    def test_04_classical_reference_equivalence_on_known_vectors(self):
        """Verifies that the reference SHA-256 classical trace matches NIST known answers."""
        test_strings = [b"", b"abc", b"message digest", b"abcdefghijklmnopqrstuvwxyz"]
        for msg in test_strings:
            expected = hashlib.sha256(msg).digest()
            # Merkle-Damgard padded
            bit_len = len(msg) * 8
            padded = msg + b'\x80'
            while (len(padded) % 64) != 56:
                padded += b'\x00'
            padded += struct.pack('>Q', bit_len)
            
            # Process blocks
            state = list(SHA256_IV)
            for i in range(0, len(padded), 64):
                block = padded[i:i+64]
                state, _ = sha256_block_compression(block, state)
            
            actual = struct.pack('>8I', *state)
            assert actual == expected, f"Digest mismatch on '{msg}'"
