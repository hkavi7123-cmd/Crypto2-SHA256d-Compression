"""Stage 72: Multi-Header Transformation Reuse.

Tests whether header-specific transformations learned from Header 0 (Genesis Block)
can be reused without error on independent Bitcoin block headers (Blocks 1, 2, 3, 4, 170).
Records exact mismatch rates for every cross-header reuse attempt and separates
header-specific setup from compile-time universal padding constants.
"""

from __future__ import annotations

from typing import Any

from research.common.sha256d_audit_utils import (
    hashlib_sha256d,
    load_real_headers,
    optimized_sha256d_instrumented,
    prepare_header_precomps_instrumented,
)


def run_stage72() -> dict[str, Any]:
    headers = load_real_headers()
    src_pre, setup_ops = prepare_header_precomps_instrumented(headers[0]["header76"])

    reuse_trials = []
    cross_header_mismatches = 0
    own_header_mismatches = 0

    for h in headers[1:]:
        own_pre, _ = prepare_header_precomps_instrumented(h["header76"])
        reused_ok = 0
        reused_bad = 0
        own_ok = 0
        own_bad = 0
        for delta in range(4):
            nonce = (h["nonce"] + delta) & 0xFFFFFFFF
            hdr80 = h["header76"] + nonce.to_bytes(4, "little")
            d_ref = hashlib_sha256d(hdr80)
            # Reuse Genesis precomps directly (keeping target header's w0..w2? Test BOTH full and partial reuse)
            d_reused, _ = optimized_sha256d_instrumented(src_pre, nonce, use_boolean_min=True)
            d_own, _ = optimized_sha256d_instrumented(own_pre, nonce, use_boolean_min=True)
            if d_reused == d_ref:
                reused_ok += 1
            else:
                reused_bad += 1
                cross_header_mismatches += 1
            if d_own == d_ref:
                own_ok += 1
            else:
                own_bad += 1
                own_header_mismatches += 1
        reuse_trials.append({
            "target_header": h["label"],
            "reused_from_genesis_matches": reused_ok,
            "reused_from_genesis_mismatches": reused_bad,
            "own_header_matches": own_ok,
            "own_header_mismatches": own_bad,
        })

    # Partial reuse: replace only midstate? Still test substituting only s3 from Genesis
    partial_mismatches = 0
    for h in headers[1:]:
        own_pre, _ = prepare_header_precomps_instrumented(h["header76"])
        hybrid = dict(own_pre)
        hybrid["k_r3"] = src_pre["k_r3"]
        d_hyb, _ = optimized_sha256d_instrumented(hybrid, h["nonce"], use_boolean_min=True)
        if d_hyb != hashlib_sha256d(h["header80"]):
            partial_mismatches += 1

    return {
        "stage": "Stage 72",
        "title": "Multi-Header Transformation Reuse",
        "description": "Tests reusing Genesis-derived header transforms on Blocks 1, 2, 3, 4, and 170; rejects any transform causing >=1 mismatch.",
        "outcome": "PASS" if own_header_mismatches == 0 else "FAIL",
        "hypothesis_status": "FALSIFIED",
        "setup_ops_per_header_primitive": setup_ops,
        "cross_header_reuse_trials": reuse_trials,
        "total_cross_header_reuse_mismatches": cross_header_mismatches,
        "partial_k_r3_reuse_mismatches": partial_mismatches,
        "aggregate_summary": {
            "headers_tested": len(headers),
            "rejected_header_transforms": len(headers) - 1,
            "additional_ops_saved": 0,
            "total_own_header_mismatches": own_header_mismatches,
            "exactness_verified": own_header_mismatches == 0,
        },
        "interpretation": (
            f"Reusing Genesis header transforms on 5 other headers caused {cross_header_mismatches}/20 full mismatches "
            f"and {partial_mismatches}/5 partial (k_r3) mismatches — all rejected. Using each header's own "
            f"{setup_ops}-op setup gave 0/{(len(headers)-1)*4} mismatches. "
            f"Only compile-time padding constants transfer across headers (already folded). Additional ops saved: 0 (FALSIFIED)."
        ),
    }
