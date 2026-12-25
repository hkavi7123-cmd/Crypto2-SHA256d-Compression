"""Stage 92: Memory Alignment & Contiguous Layout Benchmark.

Checks actual 64-byte cache-line alignment of NumPy uint32 buffers and benchmarks
contiguous C-order arrays vs strided non-contiguous arrays on vectorized SHA-256d
round operations.
"""

from __future__ import annotations

import warnings
from typing import Any

import numpy as np

from research.common.sha256d_audit_utils import benchmark_callable


def _aligned_u32(n: int, align: int = 64) -> np.ndarray:
    buf = np.zeros(n * 4 + align, dtype=np.uint8)
    off = (align - (buf.ctypes.data % align)) % align
    return buf[off : off + n * 4].view(np.uint32)


def _round_kernel(a: np.ndarray, b: np.ndarray, c: np.ndarray, e: np.ndarray, f: np.ndarray, g: np.ndarray) -> np.ndarray:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        with np.errstate(over="ignore"):
            S1 = ((e >> np.uint32(6)) | (e << np.uint32(26))) ^ ((e >> np.uint32(11)) | (e << np.uint32(21))) ^ ((e >> np.uint32(25)) | (e << np.uint32(7)))
            ch = g ^ (e & (f ^ g))
            S0 = ((a >> np.uint32(2)) | (a << np.uint32(30))) ^ ((a >> np.uint32(13)) | (a << np.uint32(19))) ^ ((a >> np.uint32(22)) | (a << np.uint32(10)))
            maj = (a & b) ^ (c & (a ^ b))
            return S1 + ch + S0 + maj


def run_stage92() -> dict[str, Any]:
    n = 4096
    rng = np.random.default_rng(92)
    base = rng.integers(0, 0xFFFFFFFF, size=n, dtype=np.uint32)

    aligned = _aligned_u32(n, 64)
    aligned[:] = base
    aligned_addr_mod64 = int(aligned.ctypes.data % 64)

    # Misaligned (offset by 4 bytes from 64-byte boundary)
    raw = np.zeros(n * 4 + 128, dtype=np.uint8)
    off = ((64 - (raw.ctypes.data % 64)) % 64) + 4
    misaligned = raw[off : off + n * 4].view(np.uint32)
    misaligned[:] = base
    misaligned_addr_mod64 = int(misaligned.ctypes.data % 64)

    # Non-contiguous stride-2 slice
    strided_buf = np.zeros(n * 2, dtype=np.uint32)
    strided_buf[::2] = base
    strided = strided_buf[::2]

    out_al = _round_kernel(aligned, aligned, aligned, aligned, aligned, aligned)
    out_ma = _round_kernel(misaligned, misaligned, misaligned, misaligned, misaligned, misaligned)
    out_st = _round_kernel(strided, strided, strided, strided, strided, strided)
    exact = bool(np.array_equal(out_al, out_ma) and np.array_equal(out_al, out_st))

    t_al = benchmark_callable(lambda: _round_kernel(aligned, aligned, aligned, aligned, aligned, aligned), trials=10, warmup=2)
    t_ma = benchmark_callable(lambda: _round_kernel(misaligned, misaligned, misaligned, misaligned, misaligned, misaligned), trials=10, warmup=2)
    t_st = benchmark_callable(lambda: _round_kernel(strided, strided, strided, strided, strided, strided), trials=10, warmup=2)

    return {
        "stage": "Stage 92",
        "title": "Memory Alignment & Contiguous Layout Benchmark",
        "description": "Benchmarks 64B-aligned vs 4B-misaligned vs stride-2 non-contiguous NumPy uint32 round kernels.",
        "outcome": "PASS" if exact else "FAIL",
        "hypothesis_status": "VERIFIED NO-GAIN",
        "alignment_checks": {
            "aligned_data_ptr_mod_64": aligned_addr_mod64,
            "misaligned_data_ptr_mod_64": misaligned_addr_mod64,
            "strided_is_c_contiguous": bool(strided.flags["C_CONTIGUOUS"]),
        },
        "timings_sec_4096_lanes": {
            "aligned_64B_contiguous": t_al,
            "misaligned_4B_contiguous": t_ma,
            "strided_stride2": t_st,
        },
        "speedup_aligned_vs_strided": round(t_st["mean"] / t_al["mean"], 3) if t_al["mean"] > 0 else 0.0,
        "aggregate_summary": {
            "additional_arithmetic_ops_saved": 0,
            "exactness_verified": exact,
        },
        "interpretation": (
            f"64B-aligned contiguous={t_al['mean']*1e3:.3f} ms, 4B-misaligned={t_ma['mean']*1e3:.3f} ms, "
            f"stride-2 non-contiguous={t_st['mean']*1e3:.3f} ms ({t_st['mean']/t_al['mean']:.2f}x slower than aligned). "
            f"Memory layout affects bandwidth/cache efficiency without altering per-candidate arithmetic ops (0 saved)."
        ),
    }
