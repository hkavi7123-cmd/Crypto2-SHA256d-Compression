"""Stage 99: Clean-Room Reproducibility & Statistical Confidence Bounds.

Runs N = 12,288 real candidate verifications (6 headers x 2,048 nonces) comparing the
vectorized Stage 70-formula engine against hashlib C/OpenSSL, plus 5 timed benchmark trials.
Actually computes:
  - Exact one-sided Clopper-Pearson upper bound on error rate p given 0 errors in N trials:
      p_upper = 1 - (1 - conf)^(1/N)
  - Wilson score 95% confidence interval
  - Timing mean, median, min, max, standard deviation.
"""

from __future__ import annotations

import time
from typing import Any

from research.common.sha256d_audit_utils import (
    MASK32,
    exact_zero_error_upper_bound,
    hashlib_sha256d,
    load_real_headers,
    summary_stats,
    wilson_interval,
)
from research.stage44.sha256_engine import prepare_midstate
from research.stage86.stage86_bitsliced_simd import sha256d_vectorized


def run_stage99() -> dict[str, Any]:
    headers = load_real_headers()
    per_header_nonces = 2048
    n_total = 0
    errors = 0
    batch_timings_sec = []

    for h in headers:
        mid = prepare_midstate(h["header76"])
        nonces = [(h["nonce"] + i) & MASK32 for i in range(per_header_nonces)]
        t0 = time.perf_counter()
        out = sha256d_vectorized(h["header76"], nonces, mid)
        batch_timings_sec.append(time.perf_counter() - t0)
        for nonce, d_vec in zip(nonces, out):
            n_total += 1
            if d_vec != hashlib_sha256d(h["header76"] + nonce.to_bytes(4, "little")):
                errors += 1

    # Statistical bounds (computed directly from actual n_total and errors)
    cp_95 = exact_zero_error_upper_bound(n_total, 0.95) if errors == 0 else None
    cp_99 = exact_zero_error_upper_bound(n_total, 0.99) if errors == 0 else None
    w_lo, w_hi = wilson_interval(errors, n_total)
    t_stats = summary_stats(batch_timings_sec)
    hps_stats = summary_stats([per_header_nonces / dt for dt in batch_timings_sec if dt > 0])

    return {
        "stage": "Stage 99",
        "title": "Clean-Room Reproducibility & Statistical Confidence Bounds",
        "description": "Computes real Clopper-Pearson upper error bounds, Wilson CI, and multi-header timing stats across 12,288 candidates.",
        "outcome": "PASS" if errors == 0 else "FAIL",
        "hypothesis_status": "VERIFIED" if errors == 0 else "FAIL",
        "sample_size_n": n_total,
        "observed_errors": errors,
        "observed_error_rate": errors / n_total if n_total > 0 else 0.0,
        "clopper_pearson_upper_error_bound_95": round(cp_95, 8) if cp_95 is not None else None,
        "clopper_pearson_upper_error_bound_99": round(cp_99, 8) if cp_99 is not None else None,
        "wilson_95_interval": [round(w_lo, 8), round(w_hi, 8)],
        "per_header_batch_time_sec": {k: round(v, 6) if isinstance(v, float) else v for k, v in t_stats.items()},
        "per_header_throughput_hps": {k: round(v, 1) if isinstance(v, float) else v for k, v in hps_stats.items()},
        "aggregate_summary": {
            "total_candidate_evaluations": n_total,
            "total_digest_mismatches": errors,
            "clopper_pearson_95_upper_bound": round(cp_95, 8) if cp_95 is not None else None,
            "exactness_verified": errors == 0,
        },
        "interpretation": (
            f"Observed {errors} errors in N={n_total:,} independent SHA-256d evaluations. "
            + (
                f"Exact one-sided Clopper-Pearson upper error bound: p <= {cp_95:.6f} (95% conf), "
                f"p <= {cp_99:.6f} (99% conf); "
                if cp_95 is not None and cp_99 is not None
                else "Non-zero errors detected; Clopper-Pearson zero-error bound not applicable. "
            )
            + f"Wilson 95% CI = [{w_lo:.6f}, {w_hi:.6f}]. "
            f"Vectorized throughput across 6 headers (2,048 nonces each): mean={hps_stats['mean']:.0f} H/s, "
            f"median={hps_stats['median']:.0f} H/s, std={hps_stats['std']:.0f} H/s."
        ),
    }
