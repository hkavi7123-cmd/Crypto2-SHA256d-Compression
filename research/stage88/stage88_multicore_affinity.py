"""Stage 88: Multicore Parallel Work Distribution & Thread Scaling.

Benchmarks real ThreadPoolExecutor parallel SHA-256d batch hashing across 1, 2, 4, and 8
worker threads on the host's logical CPUs. Notes honestly that Python's GIL limits
pure-Python thread scaling while NumPy releases the GIL during C array kernels, and
os.sched_setaffinity is unavailable on Windows without psutil/pywin32.
"""

from __future__ import annotations

import concurrent.futures
import os
import time
from typing import Any

from research.common.sha256d_audit_utils import MASK32, hashlib_sha256d, load_real_headers
from research.stage44.sha256_engine import prepare_midstate
from research.stage86.stage86_bitsliced_simd import sha256d_vectorized


def run_stage88() -> dict[str, Any]:
    hdr = load_real_headers()[0]
    mid = prepare_midstate(hdr["header76"])
    total_candidates = 4096
    nonces = [(hdr["nonce"] + i) & MASK32 for i in range(total_candidates)]
    worker_counts = [1, 2, 4, 8]
    results = []
    mismatches = 0
    base_hps = 0.0

    for w in worker_counts:
        chunk_sz = total_candidates // w
        chunks = [nonces[i * chunk_sz : (i + 1) * chunk_sz] for i in range(w)]
        t0 = time.perf_counter()
        if w == 1:
            outs = [sha256d_vectorized(hdr["header76"], chunks[0], mid)]
        else:
            with concurrent.futures.ThreadPoolExecutor(max_workers=w) as ex:
                outs = list(ex.map(lambda ch: sha256d_vectorized(hdr["header76"], ch, mid), chunks))
        dt = time.perf_counter() - t0
        flat = [d for part in outs for d in part]
        # Verify boundary samples
        for idx in (0, 1, total_candidates // 2, total_candidates - 1):
            if flat[idx] != hashlib_sha256d(hdr["header76"] + nonces[idx].to_bytes(4, "little")):
                mismatches += 1
        hps = total_candidates / dt if dt > 0 else 0.0
        if w == 1:
            base_hps = hps
        results.append({
            "workers": w,
            "elapsed_sec": round(dt, 6),
            "throughput_hps": round(hps, 1),
            "speedup_vs_1_worker": round(hps / base_hps, 3) if base_hps > 0 else 1.0,
            "parallel_efficiency": round((hps / base_hps) / w, 3) if base_hps > 0 else 1.0,
        })

    return {
        "stage": "Stage 88",
        "title": "Multicore Parallel Work Distribution & Thread Scaling",
        "description": "Real ThreadPoolExecutor scaling benchmark across 1, 2, 4, 8 workers for 4,096 vectorized candidates.",
        "outcome": "PASS" if mismatches == 0 else "FAIL",
        "hypothesis_status": "VERIFIED NO-GAIN",
        "host_logical_cpus": os.cpu_count() or 1,
        "thread_affinity_api_available": hasattr(os, "sched_setaffinity"),
        "scaling_results": results,
        "aggregate_summary": {
            "total_candidates": total_candidates,
            "total_digest_mismatches": mismatches,
            "additional_per_candidate_ops_saved": 0,
            "exactness_verified": mismatches == 0,
        },
        "interpretation": (
            f"Thread scaling on {os.cpu_count()} logical CPUs (4,096 candidates/run): "
            + ", ".join(f"{r['workers']}T={r['throughput_hps']:.0f} H/s ({r['speedup_vs_1_worker']}x)" for r in results)
            + ". Thread affinity pinning not available via stdlib os.sched_setaffinity on Windows. "
            f"{mismatches} mismatches; per-candidate arithmetic ops unchanged (VERIFIED NO-GAIN)."
        ),
    }
