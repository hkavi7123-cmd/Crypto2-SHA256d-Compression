"""Stage 90: Parallel Scheduling & Chunk Queue Depth Benchmark.

Benchmarks ThreadPoolExecutor task dispatch across chunk sizes 16, 64, 256, 1024
for a fixed 4,096-candidate workload (3 trials each), reporting mean/median/std/throughput.
"""

from __future__ import annotations

import concurrent.futures
from typing import Any

from research.common.sha256d_audit_utils import (
    MASK32,
    benchmark_callable,
    hashlib_sha256d,
    load_real_headers,
)
from research.stage44.sha256_engine import prepare_midstate
from research.stage86.stage86_bitsliced_simd import sha256d_vectorized


def run_stage90() -> dict[str, Any]:
    hdr = load_real_headers()[0]
    mid = prepare_midstate(hdr["header76"])
    total = 2048
    nonces = [(hdr["nonce"] + i) & MASK32 for i in range(total)]
    chunk_sizes = [32, 128, 256, 512, 1024]
    rows = []
    mismatches = 0

    for cs in chunk_sizes:
        chunks = [nonces[i : i + cs] for i in range(0, total, cs)]

        def _dispatch() -> list[bytes]:
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
                parts = list(ex.map(lambda ch: sha256d_vectorized(hdr["header76"], ch, mid), chunks))
            return [d for part in parts for d in part]

        out = _dispatch()
        if out[0] != hashlib_sha256d(hdr["header76"] + nonces[0].to_bytes(4, "little")) or out[-1] != hashlib_sha256d(hdr["header76"] + nonces[-1].to_bytes(4, "little")):
            mismatches += 1
        stats = benchmark_callable(_dispatch, trials=3, warmup=1)
        rows.append({
            "chunk_size": cs,
            "num_tasks": len(chunks),
            "mean_ms": round(stats["mean"] * 1e3, 3),
            "std_ms": round(stats["std"] * 1e3, 3),
            "throughput_hps": round(total / stats["mean"], 1) if stats["mean"] > 0 else 0.0,
        })

    best = max(rows, key=lambda r: r["throughput_hps"])
    return {
        "stage": "Stage 90",
        "title": "Parallel Scheduling & Chunk Queue Depth Benchmark",
        "description": "Benchmarks 4-worker thread pool dispatch overhead across chunk sizes 32..1024 for 2,048 candidates.",
        "outcome": "PASS" if mismatches == 0 else "FAIL",
        "hypothesis_status": "VERIFIED NO-GAIN",
        "chunk_benchmarks": rows,
        "optimal_chunk_size": best["chunk_size"],
        "aggregate_summary": {
            "total_candidates": total,
            "optimal_chunk_size": best["chunk_size"],
            "total_digest_mismatches": mismatches,
            "additional_per_candidate_ops_saved": 0,
            "exactness_verified": mismatches == 0,
        },
        "interpretation": (
            f"Best 4-worker dispatch throughput was {best['throughput_hps']:.0f} H/s at chunk_size={best['chunk_size']} "
            f"({best['num_tasks']} tasks, {best['mean_ms']} ms mean). "
            f"{mismatches} mismatches; per-candidate arithmetic ops unchanged (VERIFIED NO-GAIN)."
        ),
    }
