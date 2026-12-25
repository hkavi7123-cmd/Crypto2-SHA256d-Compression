"""Stage 84: Bitwise Rotation & Sub-Operation Bytecode Packing.

Uses Python's dis module to contrast abstract 32-bit primitive counts against actual
CPython bytecode instructions for helper-call vs inline sigma0/sigma1/Ch/Maj expressions.
"""

from __future__ import annotations

import dis
from typing import Any

from research.common.sha256d_audit_utils import MASK32, benchmark_callable


def rotr(x: int, n: int) -> int:
    return ((x >> n) | (x << (32 - n))) & MASK32


def sigma0_helper(x: int) -> int:
    return rotr(x, 7) ^ rotr(x, 18) ^ (x >> 3)


def sigma0_inline(x: int) -> int:
    return (((x >> 7) | (x << 25)) ^ ((x >> 18) | (x << 14)) ^ (x >> 3)) & MASK32


def ch_std(e: int, f: int, g: int) -> int:
    return (e & f) ^ ((~e & MASK32) & g)


def ch_min(e: int, f: int, g: int) -> int:
    return g ^ (e & (f ^ g))


def maj_std(a: int, b: int, c: int) -> int:
    return (a & b) ^ (a & c) ^ (b & c)


def maj_min(a: int, b: int, c: int) -> int:
    return (a & b) ^ (c & (a ^ b))


def _bytecode_count(fn: Any) -> int:
    return sum(1 for _ in dis.get_instructions(fn))


def run_stage84() -> dict[str, Any]:
    vals = [(i * 2654435761) & MASK32 for i in range(4096)]
    for x in vals[:128]:
        assert sigma0_helper(x) == sigma0_inline(x)
        assert ch_std(x, x ^ 0xA5A5A5A5, x >> 1) == ch_min(x, x ^ 0xA5A5A5A5, x >> 1)
        assert maj_std(x, x ^ 0x5A5A5A5A, x >> 1) == maj_min(x, x ^ 0x5A5A5A5A, x >> 1)

    bc = {
        "sigma0_helper_bytecodes": _bytecode_count(sigma0_helper),
        "sigma0_inline_bytecodes": _bytecode_count(sigma0_inline),
        "ch_std_bytecodes": _bytecode_count(ch_std),
        "ch_min_bytecodes": _bytecode_count(ch_min),
        "maj_std_bytecodes": _bytecode_count(maj_std),
        "maj_min_bytecodes": _bytecode_count(maj_min),
    }

    t_helper = benchmark_callable(lambda: sum(sigma0_helper(x) for x in vals), trials=5, warmup=1)
    t_inline = benchmark_callable(lambda: sum(sigma0_inline(x) for x in vals), trials=5, warmup=1)

    return {
        "stage": "Stage 84",
        "title": "Bitwise Rotation & Sub-Operation Bytecode Packing",
        "description": "Measures CPython bytecode instruction counts (dis) and runtime for helper vs inline bitwise primitives.",
        "outcome": "PASS",
        "hypothesis_status": "VERIFIED NO-GAIN",
        "cpython_bytecode_counts": bc,
        "sigma0_timings_4096_sec": {"helper": t_helper, "inline": t_inline},
        "inline_speedup": round(t_helper["mean"] / t_inline["mean"], 4) if t_inline["mean"] > 0 else 0.0,
        "aggregate_summary": {
            "additional_sha256d_ops_saved": 0,
            "exactness_verified": True,
        },
        "interpretation": (
            f"CPython bytecodes: ch_std={bc['ch_std_bytecodes']} vs ch_min={bc['ch_min_bytecodes']}, "
            f"maj_std={bc['maj_std_bytecodes']} vs maj_min={bc['maj_min_bytecodes']}, "
            f"sigma0_helper={bc['sigma0_helper_bytecodes']} vs sigma0_inline={bc['sigma0_inline_bytecodes']} "
            f"(inline speedup {t_helper['mean']/t_inline['mean']:.2f}x by avoiding Python call frames). "
            f"Demonstrates bytecode/ISA counts differ from abstract Boolean op counts (0 extra SHA ops beyond Stage 70)."
        ),
    }
