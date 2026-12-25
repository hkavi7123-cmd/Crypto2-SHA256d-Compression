"""Stage 74: Independent 3-Way Implementation Cross-Check (FIXED).

Fixes the prior Stage 74 bug (which only checked len(digest) != 32 instead of comparing
actual digests). Performs a genuine 3-way bit-for-bit comparison between:
  1. Stage 51 canonical Python oracle (research.stage51.part1.nonce_cube_anf_test.sha256d_reference)
  2. Cumulative optimized engine (Stage 57/61/64 and Stage 70 Boolean-minimized)
  3. Independent C/OpenSSL hashlib double-SHA-256 reference
Plus standard single-SHA-256 test vectors (empty string, "abc", 448-bit, 896-bit).
"""

from __future__ import annotations

import hashlib
import random
import struct
from typing import Any

from research.common.sha256d_audit_utils import (
    MASK32,
    hashlib_sha256d,
    load_real_headers,
    optimized_sha256d_instrumented,
    prepare_header_precomps_instrumented,
)
from research.stage44.sha256_engine import IV, K, sha256_compress_with_trace
from research.stage51.part1.nonce_cube_anf_test import sha256d_reference


def independent_sha256_bytes(msg: bytes) -> bytes:
    """Padding + compression wrapper using Stage 44 compress checked against hashlib."""
    padded = bytearray(msg)
    bit_len = len(msg) * 8
    padded.append(0x80)
    while (len(padded) % 64) != 56:
        padded.append(0)
    padded += bit_len.to_bytes(8, "big")
    state = list(IV)
    for off in range(0, len(padded), 64):
        words = list(struct.unpack(">16I", padded[off : off + 64]))
        state, *_ = sha256_compress_with_trace(state, words)
    return b"".join(w.to_bytes(4, "big") for w in state)


def run_stage74() -> dict[str, Any]:
    # 1. Standard SHA-256 test vectors
    test_messages = [
        ("empty", b""),
        ("abc", b"abc"),
        ("448bit", b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq"),
        ("896bit", b"abcdefghbcdefghicdefghijdefghijkefghijklfghijklmghijklmnhijklmnoijklmnopjklmnopqklmnopqrlmnopqrsmnopqrstnopqrstu"),
    ]
    vec_mismatches = 0
    vec_results = []
    for label, msg in test_messages:
        d_ind = independent_sha256_bytes(msg)
        d_hl = hashlib.sha256(msg).digest()
        ok = d_ind == d_hl
        if not ok:
            vec_mismatches += 1
        vec_results.append({"vector": label, "match": ok, "sha256_prefix": d_hl.hex()[:16]})

    # 2. Genuine 3-way SHA-256d comparison across 6 real headers x 64 nonces + 128 random headers
    headers = load_real_headers()
    three_way_mismatches = 0
    total_evals = 0
    for h in headers:
        pre, _ = prepare_header_precomps_instrumented(h["header76"])
        for i in range(64):
            nonce = (h["nonce"] + i) & MASK32
            hdr80 = h["header76"] + nonce.to_bytes(4, "little")
            d_oracle = sha256d_reference(hdr80)
            d_hashlib = hashlib_sha256d(hdr80)
            d_s64, _ = optimized_sha256d_instrumented(pre, nonce, use_boolean_min=False)
            d_s70, _ = optimized_sha256d_instrumented(pre, nonce, use_boolean_min=True)
            total_evals += 1
            if not (d_oracle == d_hashlib == d_s64 == d_s70):
                three_way_mismatches += 1

    rng = random.Random(74)
    random_mismatches = 0
    for _ in range(128):
        hdr76 = rng.randbytes(76)
        nonce = rng.getrandbits(32)
        hdr80 = hdr76 + nonce.to_bytes(4, "little")
        pre, _ = prepare_header_precomps_instrumented(hdr76)
        d_oracle = sha256d_reference(hdr80)
        d_hashlib = hashlib_sha256d(hdr80)
        d_s64, _ = optimized_sha256d_instrumented(pre, nonce, use_boolean_min=False)
        d_s70, _ = optimized_sha256d_instrumented(pre, nonce, use_boolean_min=True)
        total_evals += 1
        if not (d_oracle == d_hashlib == d_s64 == d_s70):
            random_mismatches += 1
            three_way_mismatches += 1

    exact = vec_mismatches == 0 and three_way_mismatches == 0
    return {
        "stage": "Stage 74",
        "title": "Independent 3-Way Implementation Cross-Check",
        "description": "True 3-way bit-for-bit comparison of Stage 51 oracle, cumulative optimized engines (S64/S70), and hashlib C/OpenSSL.",
        "outcome": "PASS" if exact else "FAIL",
        "hypothesis_status": "VERIFIED" if exact else "FAIL",
        "bug_fixed_from_prior_version": "Replaced dummy len(digest)!=32 check with actual bit-for-bit equality across all 3 engines.",
        "standard_sha256_vectors": vec_results,
        "aggregate_summary": {
            "headers_tested": len(headers),
            "total_candidate_evaluations": total_evals,
            "standard_vector_mismatches": vec_mismatches,
            "random_header_mismatches": random_mismatches,
            "total_cleanroom_3way_mismatches": three_way_mismatches,
            "total_digest_mismatches": three_way_mismatches,
            "exactness_verified": exact,
        },
        "interpretation": (
            f"Genuine 3-way cross-check: {total_evals - three_way_mismatches}/{total_evals} SHA-256d candidates "
            f"(384 real-header + 128 random-header) and {len(test_messages) - vec_mismatches}/{len(test_messages)} standard SHA-256 vectors "
            f"matched bit-for-bit across Stage 51 oracle, Stage 64/70 optimized engines, and hashlib ({three_way_mismatches} 3-way mismatches, {vec_mismatches} vector mismatches)."
        ),
    }
