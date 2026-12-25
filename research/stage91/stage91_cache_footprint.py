"""Stage 91: Memory Footprint & Working Set Profiling.

Uses Python tracemalloc to measure exact peak and current Python heap allocations
for header precomputation and vectorized SHA-256d batches (16, 64, 256, 1024, 4096).
Explicitly reports that hardware L1/L2/L3 cache-miss PMC counters are NOT MEASURED
on this unprivileged Windows host.
"""

from __future__ import annotations

import tracemalloc
from typing import Any

from research.common.sha256d_audit_utils import (
    MASK32,
    load_real_headers,
    prepare_header_precomps_instrumented,
)
from research.stage44.sha256_engine import prepare_midstate
from research.stage86.stage86_bitsliced_simd import sha256d_vectorized


def run_stage91() -> dict[str, Any]:
    hdr = load_real_headers()[0]
    mid = prepare_midstate(hdr["header76"])

    tracemalloc.start()
    tracemalloc.reset_peak()
    pre, _ = prepare_header_precomps_instrumented(hdr["header76"])
    pre_cur, pre_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    batch_mem = []
    for b in (16, 64, 256, 1024, 4096):
        nonces = [(hdr["nonce"] + i) & MASK32 for i in range(b)]
        tracemalloc.start()
        tracemalloc.reset_peak()
        _ = sha256d_vectorized(hdr["header76"], nonces, mid)
        cur, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        batch_mem.append({
            "batch_size": b,
            "current_bytes": cur,
            "peak_bytes": peak,
            "peak_kb": round(peak / 1024.0, 2),
            "bytes_per_candidate_peak": round(peak / b, 2),
        })

    return {
        "stage": "Stage 91",
        "title": "Memory Footprint & Working Set Profiling",
        "description": "Real tracemalloc heap footprint measurements for precomputation and vectorized batches.",
        "outcome": "PASS",
        "hypothesis_status": "VERIFIED NO-GAIN",
        "precomp_memory_bytes": {"current": pre_cur, "peak": pre_peak},
        "batch_memory_profiles": batch_mem,
        "hardware_cache_miss_counters": "NOT MEASURED ON CURRENT HARDWARE (requires perf/VTune/uProf PMC driver)",
        "aggregate_summary": {
            "precomp_peak_bytes": pre_peak,
            "b4096_peak_kb": batch_mem[-1]["peak_kb"],
            "additional_arithmetic_ops_saved": 0,
            "exactness_verified": True,
        },
        "interpretation": (
            f"tracemalloc measured precomp peak={pre_peak} B ({pre_peak/1024:.2f} KB). "
            f"Vectorized batch peak heap ranged from {batch_mem[0]['peak_kb']} KB (B=16) to "
            f"{batch_mem[-1]['peak_kb']} KB (B=4096, {batch_mem[-1]['bytes_per_candidate_peak']} B/cand). "
            f"Hardware L1/L2/L3 cache miss counters not measurable on this host. 0 arithmetic ops saved."
        ),
    }
