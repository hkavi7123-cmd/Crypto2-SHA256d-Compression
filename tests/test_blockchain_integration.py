"""Pytest test suite for Bitcoin Blockchain Integration and Target Validation."""

from __future__ import annotations

import json
from pathlib import Path
import pytest

from research.blockchain.bitcoin_header import BitcoinBlockHeader
from research.blockchain.bitcoin_sha256d_adapter import BitcoinSHA256dAdapter
from research.blockchain.target_validation import (
    DIFF1_TARGET,
    STATUS_INVALID_CANDIDATE,
    STATUS_MINING_POOL_SHARE,
    STATUS_VALID_BLOCK,
    classify_candidate,
    nbits_to_target,
    target_to_difficulty,
    target_to_hex,
)


def test_bitcoin_header_parsing_and_serialization() -> None:
    """Verifies that 80-byte Bitcoin block headers parse and serialize roundtrip exactly."""
    vectors_path = Path("research/blockchain/known_vectors.json")
    with open(vectors_path, "r", encoding="utf-8") as f:
        vector_data = json.load(f)

    for vec in vector_data["block_vectors"]:
        hex_str = vec["header80_hex"]
        hdr = BitcoinBlockHeader.from_hex(hex_str)

        assert hdr.version == vec["version"]
        assert hdr.timestamp == vec["timestamp"]
        assert hdr.nbits == vec["nbits"]
        assert hdr.nonce == vec["nonce"]
        assert len(hdr.to_bytes()) == 80
        assert hdr.to_bytes().hex() == hex_str.lower()
        assert len(hdr.header76) == 76


def test_target_validation_and_classification() -> None:
    """Verifies nBits to 256-bit target conversion, difficulty, and candidate classification."""
    # Test diff-1 nBits 0x1d00ffff
    target_diff1 = nbits_to_target(0x1d00ffff)
    assert target_diff1 == DIFF1_TARGET
    assert target_to_difficulty(target_diff1) == 1.0
    assert target_to_hex(target_diff1) == "00000000ffff0000000000000000000000000000000000000000000000000000"

    # Genesis block hash
    genesis_hash_bytes = bytes.fromhex("000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f")[::-1]

    # Valid block classification
    cls_valid = classify_candidate(genesis_hash_bytes, block_target=target_diff1)
    assert cls_valid["status"] == STATUS_VALID_BLOCK
    assert cls_valid["is_valid_block"] is True

    # Invalid hash classification (hash > target)
    invalid_hash_bytes = bytes.fromhex("9b227a4a5daa0cbae6874144bc5d7797d0513e320aceadeb3b06304971a41b1c")[::-1]
    cls_invalid = classify_candidate(invalid_hash_bytes, block_target=target_diff1, share_target=target_diff1)
    assert cls_invalid["status"] == STATUS_INVALID_CANDIDATE
    assert cls_invalid["is_valid_block"] is False

    # Pool share classification (hash <= share_target but > block_target)
    tight_block_target = 0x000000000000ffff000000000000000000000000000000000000000000000000
    cls_share = classify_candidate(genesis_hash_bytes, block_target=tight_block_target, share_target=target_diff1)
    assert cls_share["status"] == STATUS_MINING_POOL_SHARE
    assert cls_share["is_pool_share"] is True


def test_bitcoin_sha256d_adapter_side_by_side() -> None:
    """Verifies that Stage 63 optimized engine and canonical oracle produce 100% identical SHA-256d digests."""
    vectors_path = Path("research/blockchain/known_vectors.json")
    with open(vectors_path, "r", encoding="utf-8") as f:
        vector_data = json.load(f)

    for vec in vector_data["block_vectors"]:
        hdr = BitcoinBlockHeader.from_hex(vec["header80_hex"])
        adapter = BitcoinSHA256dAdapter(hdr.header76)

        # Test nonces around winning nonce
        for offset in range(8):
            test_nonce = (hdr.nonce + offset) & 0xFFFFFFFF
            eq = adapter.verify_nonce_equality(test_nonce)

            assert eq["is_identical"] is True, f"Mismatch for block {vec['name']} nonce {test_nonce}"
            assert eq["canonical_hash_hex"] == eq["optimized_hash_hex"]
            assert eq["canonical_ops"] == 4688
            assert eq["optimized_ops"] == 4286
            assert eq["gross_ops_saved"] == 402
            assert eq["header_setup_ops"] == 162


def test_known_vectors_verification() -> None:
    """Verifies expected hashes for Genesis Block, Block 1, Block 2, Block 3, Block 4, and Block 170."""
    vectors_path = Path("research/blockchain/known_vectors.json")
    with open(vectors_path, "r", encoding="utf-8") as f:
        vector_data = json.load(f)

    for vec in vector_data["block_vectors"]:
        hdr = BitcoinBlockHeader.from_hex(vec["header80_hex"])
        adapter = BitcoinSHA256dAdapter(hdr.header76)

        opt_hash, ops = adapter.evaluate_nonce_optimized(hdr.nonce)
        opt_hash_display = opt_hash[::-1].hex()

        assert opt_hash_display == vec["expected_hash_hex"].lower()
        assert ops == 4286

        # Target validation
        target = nbits_to_target(hdr.nbits)
        cls = classify_candidate(opt_hash, block_target=target)
        assert cls["status"] in (STATUS_VALID_BLOCK, STATUS_MINING_POOL_SHARE, STATUS_INVALID_CANDIDATE)


def test_stage63_engine_op_count_and_ccf() -> None:
    """Verifies Stage 63 engine parameters: 4,286 ops candidate work, 402 gross ops saved, 1.0937902x CCF."""
    vectors_path = Path("research/blockchain/known_vectors.json")
    with open(vectors_path, "r", encoding="utf-8") as f:
        vector_data = json.load(f)

    vec = vector_data["block_vectors"][0]
    hdr = BitcoinBlockHeader.from_hex(vec["header80_hex"])
    adapter = BitcoinSHA256dAdapter(hdr.header76)

    canon_hash, canon_ops = adapter.evaluate_nonce_canonical(hdr.nonce)
    opt_hash, opt_ops = adapter.evaluate_nonce_optimized(hdr.nonce)

    assert canon_ops == 4688
    assert opt_ops == 4286
    assert canon_ops - opt_ops == 402
    assert adapter.header_setup_ops == 162

    engine_ccf = canon_ops / opt_ops
    scaling_alpha = opt_ops / canon_ops

    assert abs(engine_ccf - 1.0937902) < 1e-5
    assert abs(scaling_alpha - 0.914252) < 1e-5
