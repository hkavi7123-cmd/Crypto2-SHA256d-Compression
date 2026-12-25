"""Tests for Stage 14 Oracle and Genesis block verification."""

from ..oracle.oracle import Stage14Oracle, GENESIS_HEADER_76
from ..oracle.oracle_vectors import (
    GENESIS_NONCE, GENESIS_TARGET_INT, GENESIS_HASH_HEX, BLOCK1_HEADER_76, BLOCK1_NONCE
)


def test_genesis_block_oracle():
    oracle = Stage14Oracle(GENESIS_HEADER_76)
    
    # Check winning nonce
    is_valid = oracle.evaluate_pow_reference(GENESIS_NONCE, GENESIS_TARGET_INT)
    assert is_valid is True

    # Check hash hex
    h_bytes = oracle.evaluate_hash_reference(GENESIS_NONCE)
    # Bitcoin display hex is reversed bytes
    display_hex = h_bytes[::-1].hex()
    assert display_hex == GENESIS_HASH_HEX

    # Nonce 0 should fail
    assert oracle.evaluate_pow_reference(0, GENESIS_TARGET_INT) is False


def test_block1_oracle():
    oracle = Stage14Oracle(BLOCK1_HEADER_76)
    target = GENESIS_TARGET_INT
    assert oracle.evaluate_pow_reference(BLOCK1_NONCE, target) is True
