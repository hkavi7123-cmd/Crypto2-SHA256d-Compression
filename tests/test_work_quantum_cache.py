"""Automated Test Suite for Online Computation-Cache Experiment.

Tests:
1. Cache lookup, insertion, and hit mechanics.
2. Round 0..2 hit behavior (shared prefix across candidates).
3. Round 3..63 zero-hit behavior (avalanche diffusion barrier).
4. Exactness: cached outputs match direct evaluation bit-for-bit.
5. Overhead accounting: net reduction is negative (OVERHEAD_DOMINATED).
"""

import sys
import os
import struct
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from experiments.work_quantum_cache import (
    WorkQuantumComputationCache,
    evaluate_online_cache_experiment
)
from experiments.work_dag_trace import (
    K256, H_INIT, Sigma0, Sigma1, ch, maj
)
from track_b.b6_domain_search import TEST_HEADERS


def test_cache_exact_state_computation():
    """Verify that cached state matches un-cached direct state calculation."""
    cache = WorkQuantumComputationCache(capacity=100)
    initial_state = tuple(H_INIT)
    w_t = 0x12345678
    k_t = K256[0]

    # Compute via cache (miss -> insertion)
    out_state1, hit1 = cache.lookup_or_compute_round(0, 1, initial_state, w_t, k_t)
    assert not hit1
    assert cache.insertions == 1
    assert cache.lookups == 1

    # Second lookup with same parameters (hit)
    out_state2, hit2 = cache.lookup_or_compute_round(0, 1, initial_state, w_t, k_t)
    assert hit2
    assert out_state1 == out_state2
    assert cache.hits == 1

    # Manual direct computation
    a, b, c, d, e, f, g, h = initial_state
    s1 = Sigma1(e)
    ch_t = ch(e, f, g)
    T1 = (h + s1 + ch_t + k_t + w_t) & 0xFFFFFFFF
    s0 = Sigma0(a)
    maj_t = maj(a, b, c)
    T2 = (s0 + maj_t) & 0xFFFFFFFF
    expected_e = (d + T1) & 0xFFFFFFFF
    expected_a = (T1 + T2) & 0xFFFFFFFF
    expected_state = (expected_a, a, b, c, expected_e, e, f, g)

    assert out_state1 == expected_state


def test_online_cache_round_diffusion_barrier():
    """Verify that rounds 0..2 hit across nonces, but rounds 3..63 have 0 hits."""
    h76 = bytes.fromhex(TEST_HEADERS["Genesis_Block"]["hex"])[:76]
    nonces = list(range(20))

    res = evaluate_online_cache_experiment(h76, nonces)

    # 20 nonces: round 0..2 has 1 miss each (candidate 0), 19 hits each (candidates 1..19)
    # Total hits in rounds 0..2 = 19 * 3 = 57 hits
    assert res["rounds_0_to_2_hits"] == 19 * 3
    # In rounds 3..63, zero hits
    assert res["rounds_3_to_63_hits"] == 0
    assert res["round_3_to_63_hit_ratio"] == 0.0

    # Overhead dominates: lookup and insert costs exceed saved ops
    assert res["net_workload_reduction_ops"] < 0
    assert res["verdict"] == "OVERHEAD_DOMINATED"
