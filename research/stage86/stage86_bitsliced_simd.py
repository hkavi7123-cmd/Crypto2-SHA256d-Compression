"""Stage 86: Multi-Lane SIMD/Vectorized SHA-256d Execution (NumPy uint32).

Implements a real multi-lane vectorized SHA-256d evaluator over L independent nonce
candidates simultaneously using NumPy uint32 arrays (SoA layout). Uses Stage 70
minimized Boolean forms (Ch=g^(e&(f^g)), Maj=(a&b)^(c&(a^b))). Verifies 100%
bit-for-bit exactness across L=4, 8, 16, 32 lanes against hashlib C/OpenSSL.
"""

from __future__ import annotations

import warnings
from typing import Any

import numpy as np

from research.common.sha256d_audit_utils import (
    MASK32,
    benchmark_callable,
    hashlib_sha256d,
    load_real_headers,
)
from research.stage44.sha256_engine import IV, K, prepare_midstate


def _rotr_u32(x: np.ndarray, n: int) -> np.ndarray:
    s = np.uint32(n)
    c = np.uint32(32 - n)
    return (x >> s) | (x << c)


def sha256d_vectorized(header76: bytes, nonces: list[int], midstate: list[int] | None = None) -> list[bytes]:
    """Computes exact SHA-256d for a batch of candidate nonces using vectorized uint32 ops."""
    if midstate is None:
        midstate = prepare_midstate(header76)
    n = len(nonces)
    if n == 0:
        return []

    w0 = np.uint32(int.from_bytes(header76[64:68], "big"))
    w1 = np.uint32(int.from_bytes(header76[68:72], "big"))
    w2 = np.uint32(int.from_bytes(header76[72:76], "big"))
    nonces_be = np.array(
        [int.from_bytes((nv & MASK32).to_bytes(4, "little"), "big") for nv in nonces],
        dtype=np.uint32,
    )

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        with np.errstate(over="ignore"):
            # Pass 1 Chunk 2 schedule (64 x n)
            W = [None] * 64
            z = np.zeros(n, dtype=np.uint32)
            W[0] = np.full(n, w0, dtype=np.uint32)
            W[1] = np.full(n, w1, dtype=np.uint32)
            W[2] = np.full(n, w2, dtype=np.uint32)
            W[3] = nonces_be
            W[4] = np.full(n, np.uint32(0x80000000), dtype=np.uint32)
            for i in range(5, 15):
                W[i] = z
            W[15] = np.full(n, np.uint32(0x00000280), dtype=np.uint32)
            for i in range(16, 64):
                x = W[i - 15]
                y = W[i - 2]
                s0 = _rotr_u32(x, 7) ^ _rotr_u32(x, 18) ^ (x >> np.uint32(3))
                s1 = _rotr_u32(y, 17) ^ _rotr_u32(y, 19) ^ (y >> np.uint32(10))
                W[i] = W[i - 16] + s0 + W[i - 7] + s1

            # Pass 1 compression
            a = np.full(n, np.uint32(midstate[0]), dtype=np.uint32)
            b = np.full(n, np.uint32(midstate[1]), dtype=np.uint32)
            c = np.full(n, np.uint32(midstate[2]), dtype=np.uint32)
            d = np.full(n, np.uint32(midstate[3]), dtype=np.uint32)
            e = np.full(n, np.uint32(midstate[4]), dtype=np.uint32)
            f = np.full(n, np.uint32(midstate[5]), dtype=np.uint32)
            g = np.full(n, np.uint32(midstate[6]), dtype=np.uint32)
            h = np.full(n, np.uint32(midstate[7]), dtype=np.uint32)
            for r in range(64):
                S1 = _rotr_u32(e, 6) ^ _rotr_u32(e, 11) ^ _rotr_u32(e, 25)
                ch = g ^ (e & (f ^ g))
                t1 = h + S1 + ch + np.uint32(K[r]) + W[r]
                S0 = _rotr_u32(a, 2) ^ _rotr_u32(a, 13) ^ _rotr_u32(a, 22)
                maj = (a & b) ^ (c & (a ^ b))
                t2 = S0 + maj
                a, b, c, d, e, f, g, h = t1 + t2, a, b, c, d + t1, e, f, g

            p1 = [
                a + np.uint32(midstate[0]),
                b + np.uint32(midstate[1]),
                c + np.uint32(midstate[2]),
                d + np.uint32(midstate[3]),
                e + np.uint32(midstate[4]),
                f + np.uint32(midstate[5]),
                g + np.uint32(midstate[6]),
                h + np.uint32(midstate[7]),
            ]

            # Pass 2 schedule
            U = [None] * 64
            for i in range(8):
                U[i] = p1[i]
            U[8] = np.full(n, np.uint32(0x80000000), dtype=np.uint32)
            for i in range(9, 15):
                U[i] = z
            U[15] = np.full(n, np.uint32(0x00000100), dtype=np.uint32)
            for i in range(16, 64):
                x = U[i - 15]
                y = U[i - 2]
                s0 = _rotr_u32(x, 7) ^ _rotr_u32(x, 18) ^ (x >> np.uint32(3))
                s1 = _rotr_u32(y, 17) ^ _rotr_u32(y, 19) ^ (y >> np.uint32(10))
                U[i] = U[i - 16] + s0 + U[i - 7] + s1

            # Pass 2 compression
            a = np.full(n, np.uint32(IV[0]), dtype=np.uint32)
            b = np.full(n, np.uint32(IV[1]), dtype=np.uint32)
            c = np.full(n, np.uint32(IV[2]), dtype=np.uint32)
            d = np.full(n, np.uint32(IV[3]), dtype=np.uint32)
            e = np.full(n, np.uint32(IV[4]), dtype=np.uint32)
            f = np.full(n, np.uint32(IV[5]), dtype=np.uint32)
            g = np.full(n, np.uint32(IV[6]), dtype=np.uint32)
            h = np.full(n, np.uint32(IV[7]), dtype=np.uint32)
            for r in range(64):
                S1 = _rotr_u32(e, 6) ^ _rotr_u32(e, 11) ^ _rotr_u32(e, 25)
                ch = g ^ (e & (f ^ g))
                t1 = h + S1 + ch + np.uint32(K[r]) + U[r]
                S0 = _rotr_u32(a, 2) ^ _rotr_u32(a, 13) ^ _rotr_u32(a, 22)
                maj = (a & b) ^ (c & (a ^ b))
                t2 = S0 + maj
                a, b, c, d, e, f, g, h = t1 + t2, a, b, c, d + t1, e, f, g

            out = np.column_stack([
                a + np.uint32(IV[0]),
                b + np.uint32(IV[1]),
                c + np.uint32(IV[2]),
                d + np.uint32(IV[3]),
                e + np.uint32(IV[4]),
                f + np.uint32(IV[5]),
                g + np.uint32(IV[6]),
                h + np.uint32(IV[7]),
            ]).astype(">u4")
    return [out[i].tobytes() for i in range(n)]


def run_stage86() -> dict[str, Any]:
    hdr = load_real_headers()[0]
    mid = prepare_midstate(hdr["header76"])
    lane_widths = [4, 8, 16, 32]
    lane_results = []
    mismatches = 0

    for L in lane_widths:
        nonces = [(hdr["nonce"] + i) & MASK32 for i in range(L)]
        digests = sha256d_vectorized(hdr["header76"], nonces, mid)
        for nv, dig in zip(nonces, digests):
            if dig != hashlib_sha256d(hdr["header76"] + nv.to_bytes(4, "little")):
                mismatches += 1
        stats = benchmark_callable(lambda: sha256d_vectorized(hdr["header76"], nonces, mid), trials=5, warmup=1)
        hps = L / stats["mean"] if stats["mean"] > 0 else 0.0
        lane_results.append({
            "lanes": L,
            "mean_sec": round(stats["mean"], 6),
            "std_sec": round(stats["std"], 6),
            "throughput_hps": round(hps, 1),
        })

    return {
        "stage": "Stage 86",
        "title": "Multi-Lane Vectorized SHA-256d Execution (NumPy uint32)",
        "description": "Real multi-lane SoA uint32 vectorized SHA-256d benchmarked across L=4, 8, 16, 32 lanes.",
        "outcome": "PASS" if mismatches == 0 else "FAIL",
        "hypothesis_status": "VERIFIED NO-GAIN",
        "lane_benchmarks": lane_results,
        "aggregate_summary": {
            "total_digest_mismatches": mismatches,
            "additional_per_candidate_ops_saved": 0,
            "note": "Vectorization scales throughput per dispatch without reducing per-candidate arithmetic ops.",
            "exactness_verified": mismatches == 0,
        },
        "interpretation": (
            f"Real NumPy uint32 multi-lane SHA-256d verified with {mismatches} mismatches across L={lane_widths}. "
            f"Throughput rose from {lane_results[0]['throughput_hps']:.0f} H/s (L=4) to "
            f"{lane_results[-1]['throughput_hps']:.0f} H/s (L=32). "
            f"Per-candidate arithmetic operations unchanged (VERIFIED NO-GAIN on algorithmic compression)."
        ),
    }
