"""Tests for Stage 14 double-SHA256 (SHA-256d) implementation."""

import hashlib
from ..core.sha256d_reference import sha256d_bytes, sha256d_hex


def test_sha256d_reference():
    data = b"Hello, Bitcoin Proof of Work!"
    first = hashlib.sha256(data).digest()
    expected = hashlib.sha256(first).digest()

    actual = sha256d_bytes(data)
    assert actual == expected
    assert sha256d_hex(data) == expected.hex()
