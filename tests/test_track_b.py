"""Automated Test Suite for Track B: Exact Valid-Nonce Search-Space Reduction.

Tests:
1. Exact Bitcoin Genesis Block verification (nonce = 2083236893)
2. Exact Bitcoin Block 1 verification (nonce = 2573394689)
3. Exact Bitcoin Block 2 verification (nonce = 1889418792)
4. Exact Bitcoin Block 3 verification (nonce = 2595206198)
5. Exact Bitcoin Block 4 verification (nonce = 2145410362)
6. Adversarial boundary nonces (nonce 0, 2^32 - 1, carry transitions)
7. Exactness of B1 set representations (SparseSet, Intervals, Bitset, Trie)
8. B2 Avalanche effect verification (diffusion > 120 bits)
9. B3 TMTO accounting model verification (disadvantageous net gain)
10. B4 Multi-degree header switch overhead verification (+1,348 ops)
11. Global anti-double-counting ledger compliance (Track B claims 0 ops, baseline remains 3,346)
"""

import pytest
import os
import json
import hashlib
import struct

from track_b.b1_set_representations import (
    SparseSetRepresentation, IntervalRepresentation,
    ArithmeticProgressionRepresentation, AffineSubspaceRepresentation,
    CompressedBitsetRepresentation, RadixTrieRepresentation,
    benchmark_representations
)
from track_b.b2_domain_decomposition import DomainDecomposer
from track_b.b3_tmto import evaluate_tmto_feasibility
from track_b.b4_header_degrees import analyze_header_switch_cost
from track_b.b6_domain_search import TEST_HEADERS, benchmark_header_search
from combined_audit.combined_pipeline import CombinedReductionPipeline
from combined_audit.global_operation_ledger import GlobalOperationLedger, StageStatus


def sha256d(header_80: bytes) -> bytes:
    return hashlib.sha256(hashlib.sha256(header_80).digest()).digest()


@pytest.mark.parametrize("block_name", ["Genesis_Block", "Block_1", "Block_2", "Block_3", "Block_4"])
def test_real_bitcoin_blocks_exactness(block_name):
    """Verifies that the winning nonces for real Bitcoin blocks produce valid PoW and exact digests."""
    info = TEST_HEADERS[block_name]
    header_bytes = bytes.fromhex(info["hex"])
    header_76 = header_bytes[:76]
    target = info["target"]
    winning_nonce = info["expected_nonce"]

    pipeline = CombinedReductionPipeline(header_76, target)
    survived, is_valid, digest = pipeline.evaluate_candidate(winning_nonce)
    ref_digest = sha256d(header_bytes)

    assert survived is True, f"{block_name} failed to survive early abort!"
    assert is_valid is True, f"{block_name} winning nonce failed PoW validation!"
    assert digest == ref_digest, f"{block_name} digest mismatch against standard SHA-256d!"


def test_adversarial_boundary_nonces():
    """Tests critical boundary and carry-heavy nonces."""
    genesis_hex = TEST_HEADERS["Genesis_Block"]["hex"]
    header_76 = bytes.fromhex(genesis_hex)[:76]
    target = TEST_HEADERS["Genesis_Block"]["target"]

    pipeline = CombinedReductionPipeline(header_76, target)

    adversarial_nonces = [
        0,                      # Nonce min
        1,
        0x0000FFFF,             # 16-bit carry boundary
        0x00010000,
        0x7FFFFFFF,             # Signed 32-bit boundary
        0x80000000,             # High bit set
        0xFFFFFFFF              # Nonce max (2^32 - 1)
    ]

    for nonce in adversarial_nonces:
        survived, is_valid, digest = pipeline.evaluate_candidate(nonce)
        ref_h = header_76 + nonce.to_bytes(4, 'little')
        ref_d = sha256d(ref_h)
        ref_val = int.from_bytes(ref_d, 'little')
        ref_is_valid = (ref_val <= target)

        if survived:
            assert digest == ref_d, f"Digest mismatch at boundary nonce {nonce:#x}!"
            assert is_valid == ref_is_valid, f"Validity mismatch at boundary nonce {nonce:#x}!"
        else:
            # If early aborted, candidate must mathematically NOT be valid
            assert ref_is_valid is False, f"False negative at boundary nonce {nonce:#x}!"


def test_b1_set_representations_integrity():
    """Verifies that all 6 B1 set representations accurately query and enumerate members."""
    elements = [42, 105, 500, 1024, 2048, 65535, 100000]
    reps = [
        SparseSetRepresentation(elements),
        IntervalRepresentation(elements),
        ArithmeticProgressionRepresentation(elements),
        AffineSubspaceRepresentation(elements),
        CompressedBitsetRepresentation(elements),
        RadixTrieRepresentation(elements),
    ]

    for rep in reps:
        # Check all present elements query True
        for x in elements:
            assert rep.query(x) is True, f"{rep.__class__.__name__} failed to query existing element {x}!"
        # Check non-elements query False
        for x in [0, 1, 43, 999, 65536]:
            assert rep.query(x) is False, f"{rep.__class__.__name__} falsely matched non-element {x}!"
        # Check enumeration
        assert sorted(rep.enumerate_elements()) == sorted(elements), f"{rep.__class__.__name__} enumeration mismatch!"


def test_b2_avalanche_diffusion():
    """Verifies that sequential nonces exhibit complete cryptographic diffusion (> 120 bits flip)."""
    genesis_hex = TEST_HEADERS["Genesis_Block"]["hex"]
    header_76 = bytes.fromhex(genesis_hex)[:76]
    target = TEST_HEADERS["Genesis_Block"]["target"]

    decomposer = DomainDecomposer(header_76, target)
    diff_res = decomposer.test_diffusion_barrier(sample_size=200)

    assert diff_res["avalanche_complete"] is True
    assert 120.0 <= diff_res["measured_avg_diff_bits"] <= 136.0


def test_b3_tmto_cost_model():
    """Verifies that TMTO cost modeling demonstrates a strict slowdown for per-block dynamic headers."""
    tmto = evaluate_tmto_feasibility()
    assert tmto["net_gain"] < 1.0, "TMTO should not show a speedup for single-block search!"
    assert tmto["amortized_cost_per_candidate_ops"] > tmto["direct_cost_per_candidate_ops"]


def test_b4_header_switch_overhead():
    """Verifies that multi-degree header switching incurs exact setup penalties."""
    hd = analyze_header_switch_cost()
    assert hd["merkle_extranonce_switch_overhead_ops"] == 1348
    assert hd["timestamp_switch_overhead_ops"] == 60
    assert hd["marginal_cost_per_candidate"] == 3346


def test_global_ledger_compliance():
    """Verifies that Track B claims 0 operations in the global ledger and baseline remains 3,346."""
    results_path = os.path.join(os.path.dirname(__file__), "..", "track_b", "track_b_final_accounting.json")
    with open(results_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert data["canonical_baseline"] == 3472
    assert data["total_unique_post_baseline_eliminated"] == 126
    assert data["authoritative_classical_workload"] == 3346
    assert data["track_b_claimed_ops"] == 0
    assert data["track_b_unique_new_ops"] == 0
    assert data["track_b_effective_workload"] == 3346
    assert data["final_classification"] == "NO_ADDITIONAL_REDUCTION"
