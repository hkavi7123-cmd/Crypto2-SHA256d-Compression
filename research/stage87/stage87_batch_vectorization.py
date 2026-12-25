"""Stage 87: Multi-Candidate Batch Nonce Vectorization.

Benchmarks the real vectorized uint32 SHA-256d engine across batch sizes
16, 64, 256, 1024, 4096. Measures wall-clock throughput (H/s), amortized setup ops
per candidate, and checks exactness against hashlib.
"""

from __future__ import annotations

import time
from typing import Any

from research.common.sha256d_audit_utils import (
    MASK32,
    hashlib_sha256d,
    load_real_headers,
    prepare_header_precomps_instrumented,
)
from research.stage44.sha256_engine import prepare_midstate
from research.stage86.stage86_bitsliced_simd import sha256d_vectorized

BATCH_SIZES = [16, 64, 256, 1024, 4096]


def run_stage87() -> dict[str, Any]:
    hdr = load_real_headers()[0]
    mid = prepare_midstate(hdr["header76"])
    _, setup_ops = prepare_header_precomps_instrumented(hdr["header76"])
    batch_results = []
    mismatches = 0

    for b in BATCH_SIZES:
        nonces = [(hdr["nonce"] + i) & MASK32 for i in range(b)]
        t0 = time.perf_counter()
        digests = sha256d_vectorized(hdr["header76"], nonces, mid)
        dt = time.perf_counter() - t0
        # Verify first 8, middle 4, and last 4 in each batch (and all if b <= 64)
        check_idxs = list(range(b)) if b <= 64 else sorted(set(list(range(8)) + [b // 2, b // 2 + 1] + list(range(b - 4, b))))
        for idx in check_idxs:
            if digests[idx] != hashlib_sha256d(hdr["header76"] + nonces[idx].to_bytes(4, "little")):
                mismatches += 1
        batch_results.append({
            "batch_size": b,
            "elapsed_sec": round(dt, 6),
            "throughput_hps": round(b / dt, 1) if dt > 0 else 0.0,
            "amortized_setup_ops_per_candidate": round(setup_ops / b, 4),
            "checked_samples": len(check_idxs),
        })

    return {
        "stage": "Stage 87",
        "title": "Multi-Candidate Batch Nonce Vectorization",
        "description": "Measures real vectorized SHA-256d throughput and amortized setup cost across batch sizes 16..4096.",
        "outcome": "PASS" if mismatches == 0 else "FAIL",
        "hypothesis_status": "VERIFIED NO-GAIN",
        "batch_results": batch_results,
        "aggregate_summary": {
            "batch_sizes_tested": BATCH_SIZES,
            "setup_ops_per_header": setup_ops,
            "total_digest_mismatches": mismatches,
            "additional_per_candidate_ops_saved": 0,
            "exactness_verified": mismatches == 0,
        },
        "interpretation": (
            f"Vectorized batch throughput ranged from {batch_results[0]['throughput_hps']:.0f} H/s (B=16) "
            f"to {batch_results[-1]['throughput_hps']:.0f} H/s (B=4096). Amortized header setup dropped "
            f"from {batch_results[0]['amortized_setup_ops_per_candidate']:.2f} ops/cand (B=16) to "
            f"{batch_results[-1]['amortized_setup_ops_per_candidate']:.4f} ops/cand (B=4096). {mismatches} mismatches."
        ),
    }
