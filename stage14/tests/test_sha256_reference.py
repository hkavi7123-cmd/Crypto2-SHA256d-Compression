"""Tests for Stage 14 bit-exact SHA-256 reference implementation."""

import hashlib
from ..core.sha256_reference import (
    sha256_block_compression, pad_sha256_message, SHA256_IV
)


def test_sha256_single_block():
    msg = b"abc"
    padded = pad_sha256_message(msg)
    assert len(padded) == 64
    out_words, trace = sha256_block_compression(padded, SHA256_IV, record_trace=True)
    assert len(trace) == 64

    computed_digest = b"".join(w.to_bytes(4, 'big') for w in out_words)
    expected_digest = hashlib.sha256(msg).digest()
    assert computed_digest == expected_digest


def test_sha256_empty():
    msg = b""
    padded = pad_sha256_message(msg)
    assert len(padded) == 64
    out_words, _ = sha256_block_compression(padded, SHA256_IV)
    computed_digest = b"".join(w.to_bytes(4, 'big') for w in out_words)
    expected_digest = hashlib.sha256(msg).digest()
    assert computed_digest == expected_digest
