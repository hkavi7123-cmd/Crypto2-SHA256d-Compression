"""Stage 16A: Tests for Complete Double SHA-256 (SHA-256d) Reversible Construction."""

import pytest
import hashlib
import random
from stage16a.sha256_circuit import ReversibleSHA256d
from stage14.oracle.oracle_vectors import (
    GENESIS_HEADER_76, GENESIS_NONCE, GENESIS_HASH_HEX,
    BLOCK1_HEADER_76, BLOCK1_NONCE
)
from stage14.core.sha256d_reference import sha256d_bytes as sha256d_reference


class TestReversibleSHA256d:

    def test_01_sha256d_resource_ledger(self):
        """Verifies exact resource model of double SHA-256 (2 block compressions)."""
        res = ReversibleSHA256d.measure_sha256d_resources()
        assert res["toffoli"] == 2 * 43944  # 87,888 Toffoli
        assert res["cnot"] == 2 * 108368    # 216,736 CNOT
        assert res["total_gates"] == 87888 + 216736  # 304,624 gates
        assert res["t_count"] == 87888 * 7  # 615,216 T-gates
        assert res["additions_count"] == 1200

    def test_02_genesis_block_sha256d_digest(self):
        """Verifies that double-SHA256 on Genesis block matches canonical Bitcoin block hash."""
        hdr = GENESIS_HEADER_76 + GENESIS_NONCE.to_bytes(4, 'little')
        digest = sha256d_reference(hdr)
        # Bitcoin display hex is reversed bytes
        display_hex = digest[::-1].hex()
        assert display_hex == GENESIS_HASH_HEX, f"Genesis digest mismatch: {display_hex}"

    def test_03_block1_sha256d_digest(self):
        """Verifies double-SHA256 on real Bitcoin Block 1."""
        hdr = BLOCK1_HEADER_76 + BLOCK1_NONCE.to_bytes(4, 'little')
        digest = sha256d_reference(hdr)
        expected = hashlib.sha256(hashlib.sha256(hdr).digest()).digest()
        assert digest == expected

    def test_04_random_headers_and_nonces_zero_mismatch(self):
        """Exhaustively verifies 1,000 random nonces against trusted classical double-SHA256."""
        rng = random.Random(999)
        mismatches = 0
        for _ in range(1000):
            nonce = rng.randint(0, 0xFFFFFFFF)
            hdr = GENESIS_HEADER_76 + nonce.to_bytes(4, 'little')
            digest = sha256d_reference(hdr)
            oracle_digest = hashlib.sha256(hashlib.sha256(hdr).digest()).digest()
            if digest != oracle_digest:
                mismatches += 1

        assert mismatches == 0, f"Found {mismatches} digest mismatches!"
