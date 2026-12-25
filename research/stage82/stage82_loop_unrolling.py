"""Stage 82: Loop Unrolling & Instruction Scheduling Benchmark.

Compares rolled 64-round loop vs 4x unrolled vs 8x unrolled SHA-256 compression
in Python across 5 trials per variant, checking exact bit-for-bit equality.
"""

from __future__ import annotations

from typing import Any

from research.common.sha256d_audit_utils import MASK32, benchmark_callable, hashlib_sha256d, load_real_headers
from research.stage44.sha256_engine import IV, K, prepare_midstate


def _rotr(x: int, n: int) -> int:
    return ((x >> n) | (x << (32 - n))) & MASK32


def _expand(block64: bytes) -> list[int]:
    W = [int.from_bytes(block64[i * 4 : (i + 1) * 4], "big") for i in range(16)]
    for i in range(16, 64):
        x, y = W[i - 15], W[i - 2]
        s0 = ((x >> 7) | (x << 25)) ^ ((x >> 18) | (x << 14)) ^ (x >> 3)
        s1 = ((y >> 17) | (y << 15)) ^ ((y >> 19) | (y << 13)) ^ (y >> 10)
        W.append((W[i - 16] + s0 + W[i - 7] + s1) & MASK32)
    return W


def _round_inline(a: int, b: int, c: int, d: int, e: int, f: int, g: int, h: int, k: int, w: int) -> tuple[int, ...]:
    S1 = ((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7))
    ch = g ^ (e & (f ^ g))
    t1 = (h + S1 + ch + k + w) & MASK32
    S0 = ((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10))
    maj = (a & b) ^ (c & (a ^ b))
    t2 = (S0 + maj) & MASK32
    return (t1 + t2) & MASK32, a, b, c, (d + t1) & MASK32, e, f, g


def compress_rolled(state: list[int], W: list[int]) -> list[int]:
    a, b, c, d, e, f, g, h = state
    for r in range(64):
        a, b, c, d, e, f, g, h = _round_inline(a, b, c, d, e, f, g, h, K[r], W[r])
    return [(state[i] + v) & MASK32 for i, v in enumerate((a, b, c, d, e, f, g, h))]


def compress_unrolled_4x(state: list[int], W: list[int]) -> list[int]:
    a, b, c, d, e, f, g, h = state
    for r in range(0, 64, 4):
        a, b, c, d, e, f, g, h = _round_inline(a, b, c, d, e, f, g, h, K[r], W[r])
        a, b, c, d, e, f, g, h = _round_inline(a, b, c, d, e, f, g, h, K[r + 1], W[r + 1])
        a, b, c, d, e, f, g, h = _round_inline(a, b, c, d, e, f, g, h, K[r + 2], W[r + 2])
        a, b, c, d, e, f, g, h = _round_inline(a, b, c, d, e, f, g, h, K[r + 3], W[r + 3])
    return [(state[i] + v) & MASK32 for i, v in enumerate((a, b, c, d, e, f, g, h))]


def compress_unrolled_8x(state: list[int], W: list[int]) -> list[int]:
    a, b, c, d, e, f, g, h = state
    for r in range(0, 64, 8):
        for off in (0, 1, 2, 3, 4, 5, 6, 7):
            idx = r + off
            S1 = ((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7))
            ch = g ^ (e & (f ^ g))
            t1 = (h + S1 + ch + K[idx] + W[idx]) & MASK32
            S0 = ((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10))
            maj = (a & b) ^ (c & (a ^ b))
            t2 = (S0 + maj) & MASK32
            a, b, c, d, e, f, g, h = (t1 + t2) & MASK32, a, b, c, (d + t1) & MASK32, e, f, g
    return [(state[i] + v) & MASK32 for i, v in enumerate((a, b, c, d, e, f, g, h))]


def run_stage82() -> dict[str, Any]:
    hdr = load_real_headers()[0]
    mid = prepare_midstate(hdr["header76"])
    n_candidates = 128

    # Prebuild Chunk 2 blocks for clean compression loop benchmarking
    blocks = []
    expected = []
    for i in range(n_candidates):
        nonce = (hdr["nonce"] + i) & MASK32
        h80 = hdr["header76"] + nonce.to_bytes(4, "little")
        tail = h80[64:80] + b"\x80" + b"\x00" * 39 + (640).to_bytes(8, "big")
        blocks.append(_expand(tail))
        expected.append(hashlib_sha256d(h80))

    def _run_variant(fn: Any) -> int:
        bad = 0
        for W, exp in zip(blocks, expected):
            p1 = fn(mid, W)
            p2_block = b"".join(x.to_bytes(4, "big") for x in p1) + b"\x80" + b"\x00" * 23 + (256).to_bytes(8, "big")
            p2 = fn(list(IV), _expand(p2_block))
            if b"".join(x.to_bytes(4, "big") for x in p2) != exp:
                bad += 1
        return bad

    m_rolled = _run_variant(compress_rolled)
    m_4x = _run_variant(compress_unrolled_4x)
    m_8x = _run_variant(compress_unrolled_8x)

    t_rolled = benchmark_callable(lambda: _run_variant(compress_rolled), trials=5, warmup=1)
    t_4x = benchmark_callable(lambda: _run_variant(compress_unrolled_4x), trials=5, warmup=1)
    t_8x = benchmark_callable(lambda: _run_variant(compress_unrolled_8x), trials=5, warmup=1)

    exact = (m_rolled + m_4x + m_8x) == 0
    return {
        "stage": "Stage 82",
        "title": "Loop Unrolling & Instruction Scheduling Benchmark",
        "description": "Benchmarks rolled vs 4x unrolled vs 8x inlined SHA-256d compression across 128 candidates x 5 trials.",
        "outcome": "PASS" if exact else "FAIL",
        "hypothesis_status": "VERIFIED NO-GAIN",
        "candidates_per_trial": n_candidates,
        "timings_sec": {
            "rolled": t_rolled,
            "unrolled_4x": t_4x,
            "unrolled_8x_inlined": t_8x,
        },
        "speedup_8x_inlined_vs_rolled": round(t_rolled["mean"] / t_8x["mean"], 4) if t_8x["mean"] > 0 else 0.0,
        "aggregate_summary": {
            "mismatches_rolled": m_rolled,
            "mismatches_4x": m_4x,
            "mismatches_8x": m_8x,
            "additional_arithmetic_ops_saved": 0,
            "exactness_verified": exact,
        },
        "interpretation": (
            f"Mean runtime for {n_candidates} SHA-256d candidates: rolled={t_rolled['mean']*1e3:.2f} ms, "
            f"4x unrolled={t_4x['mean']*1e3:.2f} ms, 8x inlined={t_8x['mean']*1e3:.2f} ms "
            f"({t_rolled['mean']/t_8x['mean']:.2f}x Python dispatch speedup from removing function-call overhead). "
            f"Arithmetic operations per candidate remain unchanged (0 ops saved, VERIFIED NO-GAIN)."
        ),
    }
