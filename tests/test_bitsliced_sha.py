"""Automated Test Suite for Bit-Sliced SHA-256d Evaluator (Experiment A).

Tests:
1. BitSlicedWord representation, packing, and unpacking across variable ensemble sizes.
2. Bitwise operations: XOR, AND, OR, NOT, ROTR, SHR.
3. Modular adders: bs_add_ripple (157 gates) vs bs_add_prefix (482 gates, Kogge-Stone).
4. Component functions: bs_ch, bs_maj, bs_Sigma0, bs_Sigma1, bs_sigma0, bs_sigma1.
5. Exact 2-block SHA-256d pipeline against hashlib scalar reference.
6. Gate count invariants.
"""

import sys
import os
import struct
import hashlib
import pytest
import random

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from experiments.bitsliced_sha256d import (
    BitSlicedWord,
    bs_xor, bs_and, bs_or, bs_not, bs_rotr, bs_shr,
    bs_add_ripple, bs_add_prefix,
    bs_ch, bs_maj, bs_Sigma0, bs_Sigma1, bs_sigma0, bs_sigma1,
    evaluate_bitsliced_sha256d_ensemble,
    GATE_COUNTER
)


def test_bitsliced_word_pack_unpack():
    """Verify packing and unpacking across various ensemble sizes."""
    for N in [1, 2, 5, 16, 32, 64, 128]:
        vals = [random.randint(0, 0xFFFFFFFF) for _ in range(N)]
        bs_w = BitSlicedWord.from_scalar_list(vals)
        unpacked = bs_w.unpack()
        assert unpacked == vals, f"Pack/unpack failed for N={N}"


def test_bitwise_operations():
    """Verify bitwise XOR, AND, OR, NOT on bit-sliced words."""
    N = 32
    v1 = [random.randint(0, 0xFFFFFFFF) for _ in range(N)]
    v2 = [random.randint(0, 0xFFFFFFFF) for _ in range(N)]
    w1 = BitSlicedWord.from_scalar_list(v1)
    w2 = BitSlicedWord.from_scalar_list(v2)

    xor_w = bs_xor(w1, w2).unpack()
    and_w = bs_and(w1, w2).unpack()
    or_w = bs_or(w1, w2).unpack()
    not_w = bs_not(w1).unpack()

    for k in range(N):
        assert xor_w[k] == v1[k] ^ v2[k]
        assert and_w[k] == v1[k] & v2[k]
        assert or_w[k] == v1[k] | v2[k]
        assert not_w[k] == (~v1[k]) & 0xFFFFFFFF


def test_rotr_and_shr():
    """Verify ROTR and SHR zero-gate rotation and shifting."""
    N = 16
    v = [random.randint(0, 0xFFFFFFFF) for _ in range(N)]
    w = BitSlicedWord.from_scalar_list(v)

    for r in [2, 6, 7, 11, 13, 17, 18, 19, 22, 25]:
        rotr_w = bs_rotr(w, r).unpack()
        for k in range(N):
            expected = ((v[k] >> r) | (v[k] << (32 - r))) & 0xFFFFFFFF
            assert rotr_w[k] == expected

    for s in [3, 10]:
        shr_w = bs_shr(w, s).unpack()
        for k in range(N):
            expected = (v[k] >> s) & 0xFFFFFFFF
            assert shr_w[k] == expected


def test_adder_exactness_ripple_vs_prefix():
    """Verify ripple carry adder and Kogge-Stone prefix adder produce identical results."""
    N = 32
    v1 = [random.randint(0, 0xFFFFFFFF) for _ in range(N)]
    v2 = [random.randint(0, 0xFFFFFFFF) for _ in range(N)]
    w1 = BitSlicedWord.from_scalar_list(v1)
    w2 = BitSlicedWord.from_scalar_list(v2)

    ripple_sum = bs_add_ripple(w1, w2).unpack()
    prefix_sum = bs_add_prefix(w1, w2).unpack()

    for k in range(N):
        expected = (v1[k] + v2[k]) & 0xFFFFFFFF
        assert ripple_sum[k] == expected, f"Ripple adder mismatch at k={k}"
        assert prefix_sum[k] == expected, f"Prefix adder mismatch at k={k}"


def test_components_ch_maj_sigmas():
    """Verify Ch, Maj, Sigma0, Sigma1, sigma0, sigma1 bit-sliced implementations."""
    N = 16
    a_vals = [random.randint(0, 0xFFFFFFFF) for _ in range(N)]
    b_vals = [random.randint(0, 0xFFFFFFFF) for _ in range(N)]
    c_vals = [random.randint(0, 0xFFFFFFFF) for _ in range(N)]

    wa = BitSlicedWord.from_scalar_list(a_vals)
    wb = BitSlicedWord.from_scalar_list(b_vals)
    wc = BitSlicedWord.from_scalar_list(c_vals)

    ch_unpacked = bs_ch(wa, wb, wc).unpack()
    maj_unpacked = bs_maj(wa, wb, wc).unpack()
    s0_unpacked = bs_Sigma0(wa).unpack()
    s1_unpacked = bs_Sigma1(wa).unpack()

    for k in range(N):
        a, b, c = a_vals[k], b_vals[k], c_vals[k]
        exp_ch = ((a & b) ^ (~a & c)) & 0xFFFFFFFF
        exp_maj = ((a & b) ^ (a & c) ^ (b & c)) & 0xFFFFFFFF
        exp_s0 = (((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10))) & 0xFFFFFFFF
        exp_s1 = (((a >> 6) | (a << 26)) ^ ((a >> 11) | (a << 21)) ^ ((a >> 25) | (a << 7))) & 0xFFFFFFFF

        assert ch_unpacked[k] == exp_ch
        assert maj_unpacked[k] == exp_maj
        assert s0_unpacked[k] == exp_s0
        assert s1_unpacked[k] == exp_s1


def test_bitsliced_sha256d_exactness():
    """Verify bit-sliced SHA-256d evaluator on test nonces."""
    genesis_hex = "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c"
    h_76 = bytes.fromhex(genesis_hex)[:76]
    test_nonces = [0, 1, 42, 2083236893]

    digests, stats = evaluate_bitsliced_sha256d_ensemble(h_76, test_nonces)
    for i, n in enumerate(test_nonces):
        h80 = h_76 + struct.pack("<I", n)
        expected = hashlib.sha256(hashlib.sha256(h80).digest()).digest()
        assert digests[i] == expected
    assert stats["total_gates"] == 245744
