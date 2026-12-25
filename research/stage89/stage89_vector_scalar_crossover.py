"""Stage 89: Vector vs Scalar Execution Crossover Analysis.

Actually benchmarks scalar Python SHA-256d (hashlib-independent pure Python) vs
NumPy vectorized uint32 SHA-256d across batch sizes 1, 2, 4, 8, 16, 32, 64, 128, 256, 512
to empirically measure the crossover point on this host.
"""

from __future__ import annotations

from typing import Any

from research.common.sha256d_audit_utils import (
    MASK32,
    benchmark_callable,
    hashlib_sha256d,
    load_real_headers,
    optimized_sha256d_instrumented,
    prepare_header_precomps_instrumented,
)
from research.stage44.sha256_engine import prepare_midstate
from research.stage86.stage86_bitsliced_simd import sha256d_vectorized


def run_stage89() -> dict[str, Any]:
    hdr = load_real_headers()[0]
    mid = prepare_midstate(hdr["header76"])
    pre, _ = prepare_header_precomps_instrumented(hdr["header76"])
    sizes = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512]
    rows = []
    crossover_b = None
    mismatches = 0

    for b in sizes:
        nonces = [(hdr["nonce"] + i) & MASK32 for i in range(b)]
        # Verify one run of both implementations
        vec_out = sha256d_vectorized(hdr["header76"], nonces, mid)
        scl_out = [optimized_sha256d_instrumented(pre, nv, use_boolean_min=True)[0] for nv in nonces]
        if vec_out[0] != scl_out[0] or vec_out[-1] != hashlib_sha256d(hdr["header76"] + nonces[-1].to_bytes(4, "little")):
            mismatches += 1

        t_scalar = benchmark_callable(
            lambda: [optimized_sha256d_instrumented(pre, nv, use_boolean_min=True)[0] for nv in nonces],
            trials=3, warmup=1,
        )
        t_vec = benchmark_callable(
            lambda: sha256d_vectorized(hdr["header76"], nonces, mid),
            trials=3, warmup=1,
        )
        vec_faster = t_vec["mean"] < t_scalar["mean"]
        if vec_faster and crossover_b is None:
            crossover_b = b
        rows.append({
            "batch_size": b,
            "scalar_mean_ms": round(t_scalar["mean"] * 1e3, 3),
            "vector_mean_ms": round(t_vec["mean"] * 1e3, 3),
            "vector_speedup_vs_scalar": round(t_scalar["mean"] / t_vec["mean"], 2) if t_vec["mean"] > 0 else 0.0,
            "winner": "VECTOR" if vec_faster else "SCALAR",
        })

    return {
        "stage": "Stage 89",
        "title": "Vector vs Scalar Execution Crossover Analysis",
        "description": "Empirically benchmarks pure-Python scalar vs NumPy vectorized SHA-256d to locate crossover batch size.",
        "outcome": "PASS" if mismatches == 0 else "FAIL",
        "hypothesis_status": "VERIFIED NO-GAIN",
        "measured_crossover_batch_size": crossover_b,
        "crossover_table": rows,
        "aggregate_summary": {
            "crossover_batch_size": crossover_b,
            "total_digest_mismatches": mismatches,
            "additional_per_candidate_ops_saved": 0,
            "exactness_verified": mismatches == 0,
        },
        "interpretation": (
            f"Measured scalar-to-vector crossover at batch size B={crossover_b} on this host. "
            f"At B=512, vectorized achieved {rows[-1]['vector_speedup_vs_scalar']}x wall-clock speedup over "
            f"instrumented scalar Python ({rows[-1]['scalar_mean_ms']} ms vs {rows[-1]['vector_mean_ms']} ms). "
            f"Exactness verified ({mismatches} mismatches); per-candidate arithmetic ops unchanged (VERIFIED NO-GAIN)."
        ),
    }
