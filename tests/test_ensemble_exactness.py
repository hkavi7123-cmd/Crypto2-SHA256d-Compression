"""Automated Test Suite for Ensemble Exactness (0 FP, 0 FN, 0 Digest Mismatches).

Tests:
1. Exact Bitcoin Genesis Block verification in ensemble.
2. Exact Bitcoin Blocks 1, 2, 3, 4 verification in ensemble.
3. Adversarial boundary nonces (0, 1, 2^32 - 1, carry boundaries).
4. Random nonces exact matching against hashlib.
5. Strict PoW predicate exactness: P_bitslice(n) == P_oracle(n).
"""

import sys
import os
import struct
import hashlib
import pytest
import random

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from experiments.bitsliced_sha256d import evaluate_bitsliced_sha256d_ensemble
from track_b.b6_domain_search import TEST_HEADERS


@pytest.mark.parametrize("block_name", ["Genesis_Block", "Block_1", "Block_2", "Block_3", "Block_4"])
def test_real_blocks_ensemble_exactness(block_name):
    """Verify winning nonces of historical Bitcoin blocks in bit-sliced evaluator."""
    info = TEST_HEADERS[block_name]
    h_bytes = bytes.fromhex(info["hex"])
    h_76 = h_bytes[:76]
    nonce = info["expected_nonce"]
    target = info["target"]

    digests, stats = evaluate_bitsliced_sha256d_ensemble(h_76, [nonce])
    expected = hashlib.sha256(hashlib.sha256(h_bytes).digest()).digest()

    assert digests[0] == expected, f"{block_name} digest mismatch!"
    cand_val = int.from_bytes(digests[0][::-1], "big")
    assert cand_val <= target, f"{block_name} PoW target failed!"


def test_adversarial_boundary_nonces_exactness():
    """Verify adversarial carry and boundary nonces."""
    h_76 = bytes.fromhex(TEST_HEADERS["Genesis_Block"]["hex"])[:76]
    boundary_nonces = [
        0, 1, 0xFFFFFFFF, 0x7FFFFFFF, 0x80000000,
        0x000000FF, 0x0000FFFF, 0x00FFFFFF, 0x55555555, 0xAAAAAAAA
    ]

    digests, _ = evaluate_bitsliced_sha256d_ensemble(h_76, boundary_nonces)
    for i, n in enumerate(boundary_nonces):
        h80 = h_76 + struct.pack("<I", n)
        expected = hashlib.sha256(hashlib.sha256(h80).digest()).digest()
        assert digests[i] == expected, f"Mismatch on boundary nonce {hex(n)}"


def test_random_ensemble_zero_fp_fn():
    """Verify 500 random nonces yield 0 false positives, 0 false negatives, 0 mismatches."""
    h_76 = bytes.fromhex(TEST_HEADERS["Genesis_Block"]["hex"])[:76]
    target = 0x00000000FFFF0000000000000000000000000000000000000000000000000000
    random.seed(12345)
    nonces = [random.randint(0, 0xFFFFFFFF) for _ in range(500)]

    digests, _ = evaluate_bitsliced_sha256d_ensemble(h_76, nonces)
    for i, n in enumerate(nonces):
        h80 = h_76 + struct.pack("<I", n)
        expected = hashlib.sha256(hashlib.sha256(h80).digest()).digest()
        assert digests[i] == expected

        cand_valid = (int.from_bytes(digests[i][::-1], "big") <= target)
        exp_valid = (int.from_bytes(expected[::-1], "big") <= target)
        assert cand_valid == exp_valid, f"PoW predicate mismatch at nonce {n}"
