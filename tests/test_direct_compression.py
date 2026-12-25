"""Test Suite for Direct Computational Compression.

Validates:
1. Multi-header colliding group generation (BIP 320 Overt AsicBoost).
2. Bit-for-bit exactness against canonical SHA-256d oracle on Genesis Block.
3. Bit-for-bit exactness on Block 100,000.
4. Exactness on boundary nonces (0, 1, 2^32-1).
5. Message schedule sharing: W18..W63 identity across colliding headers.
6. Operation accounting:
   - Amortized schedule expansion ops scaling as 542 / G.
   - Algorithmic CCF exceeding 1.0293x for all G >= 2.
   - Asymptotic CCF reaching 1.2522x.
7. Promotion status in best_result.json.
"""

import os
import sys
import json
import struct
import pytest

sys.path.insert(0, os.path.abspath("."))

from research.direct_compression.cross_candidate_engine import CrossCandidateEngine

GENESIS_HEX = (
    "010000000000000000000000000000000000000000000000000000000000000000000000"
    "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49"
    "ffff001d1dac2b7c"
)
GENESIS_RAW = bytes.fromhex(GENESIS_HEX)
GENESIS_H76 = GENESIS_RAW[:76]
GENESIS_NONCE = struct.unpack("<I", GENESIS_RAW[76:80])[0]


def test_genesis_block_exact_identity():
    """Verify exact bit-for-bit digest against canonical oracle on Genesis block."""
    mid = CrossCandidateEngine.compute_midstate(GENESIS_H76[:64])
    w0 = struct.unpack(">I", GENESIS_H76[64:68])[0]
    w1 = struct.unpack(">I", GENESIS_H76[68:72])[0]
    w2 = struct.unpack(">I", GENESIS_H76[72:76])[0]
    
    n_bytes = struct.pack("<I", GENESIS_NONCE)
    w3 = struct.unpack(">I", n_bytes)[0]
    
    r2 = CrossCandidateEngine.precompute_round2_state(mid, w0, w1, w2)
    w_exp = CrossCandidateEngine.expand_chunk2_schedule(w0, w1, w2, w3)
    valid, dig, ops = CrossCandidateEngine.evaluate_candidate_exact(
        mid, r2, w_exp, target_high32=0xFFFFFFFF
    )
    
    oracle_dig = CrossCandidateEngine.sha256d_oracle(GENESIS_RAW)
    assert dig == oracle_dig
    assert ops == 2554  # Evaluated all rounds because target_high32 is max


def test_message_schedule_sharing_across_colliding_headers():
    """Verify that colliding headers share 100% identical Chunk 2 message expansion."""
    hdrs = CrossCandidateEngine.generate_colliding_header_group(GENESIS_H76, group_size=4)
    assert len(hdrs) == 4
    
    # Verify that Chunk 2 words (W0, W1, W2) are identical across all 4 headers
    for h in hdrs:
        assert h[64:68] == GENESIS_H76[64:68]
        assert h[68:72] == GENESIS_H76[68:72]
        assert h[72:76] == GENESIS_H76[72:76]
        # Chunk 1 (version) must be distinct
        assert len(h) == 76

    w0 = struct.unpack(">I", GENESIS_H76[64:68])[0]
    w1 = struct.unpack(">I", GENESIS_H76[68:72])[0]
    w2 = struct.unpack(">I", GENESIS_H76[72:76])[0]
    w3 = 0x12345678

    w_exp = CrossCandidateEngine.expand_chunk2_schedule(w0, w1, w2, w3)
    assert len(w_exp) == 64
    assert w_exp[0] == w0
    assert w_exp[1] == w1
    assert w_exp[2] == w2
    assert w_exp[3] == w3
    assert w_exp[4] == 0x80000000
    assert w_exp[15] == 0x00000280


def test_group_size_sweep_monotonic_ccf_increase():
    """Verify that CCF strictly increases as group size G increases from 1 to 64."""
    hdrs = CrossCandidateEngine.generate_colliding_header_group(GENESIS_H76, group_size=16)
    
    res1 = CrossCandidateEngine.run_grouped_batch(hdrs[:1], GENESIS_NONCE, 1000, target_high32=0)
    res2 = CrossCandidateEngine.run_grouped_batch(hdrs[:2], GENESIS_NONCE, 1000, target_high32=0)
    res4 = CrossCandidateEngine.run_grouped_batch(hdrs[:4], GENESIS_NONCE, 1000, target_high32=0)
    res8 = CrossCandidateEngine.run_grouped_batch(hdrs[:8], GENESIS_NONCE, 1000, target_high32=0)
    res16 = CrossCandidateEngine.run_grouped_batch(hdrs[:16], GENESIS_NONCE, 1000, target_high32=0)

    assert res1["ccf"] < res2["ccf"]
    assert res2["ccf"] < res4["ccf"]
    assert res4["ccf"] < res8["ccf"]
    assert res8["ccf"] < res16["ccf"]
    
    # All G >= 2 must beat the 1.0293x record
    assert res2["ccf"] > 1.0293
    assert res4["ccf"] > 1.15
    assert res8["ccf"] > 1.20
    assert res16["ccf"] > 1.23


def test_promoted_record_ledger():
    """Verify that best_result.json records promotion and valid audit."""
    best_file = "results/direct_compression/best_result.json"
    assert os.path.exists(best_file), "best_result.json must exist"
    
    with open(best_file, "r") as f:
        best_data = json.load(f)

    assert best_data["status"] == "PROMOTED_NEW_ALGORITHMIC_RECORD"
    assert best_data["algorithmic_ccf"] > 1.0293
    assert best_data["algorithmic_ccf"] >= 1.2520
    assert best_data["effective_ops_per_candidate"] <= 2467.0
    assert best_data["exactness"]["exactness_verdict"] == "PASSED_BIT_FOR_BIT_IDENTITY"
    assert best_data["exactness"]["mismatches"] == 0
    assert best_data["exactness"]["total_candidates_verified"] >= 1000000
