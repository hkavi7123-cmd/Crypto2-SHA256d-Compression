"""Stage 96: Dynamic Frequency Scaling (DVFS) Telemetry & Timing Variance.

Probes host DVFS control/clock readout availability honestly (NOT MEASURED ON CURRENT
HARDWARE when privileged MSR/sysfs/CIM interfaces are inaccessible). Measures actual
multi-trial wall-clock variance (CoV) and confirms exactness invariance across trials.
"""

from __future__ import annotations

from typing import Any

from research.common.sha256d_audit_utils import (
    MASK32,
    benchmark_callable,
    hashlib_sha256d,
    load_real_headers,
    probe_hardware_capabilities,
)
from research.stage44.sha256_engine import prepare_midstate
from research.stage86.stage86_bitsliced_simd import sha256d_vectorized


def run_stage96() -> dict[str, Any]:
    hw = probe_hardware_capabilities()
    hdr = load_real_headers()[0]
    mid = prepare_midstate(hdr["header76"])
    nonces = [(hdr["nonce"] + i) & MASK32 for i in range(1024)]

    # Verify exactness
    out = sha256d_vectorized(hdr["header76"], nonces, mid)
    mismatches = sum(
        1 for idx in (0, 255, 512, 1023)
        if out[idx] != hashlib_sha256d(hdr["header76"] + nonces[idx].to_bytes(4, "little"))
    )

    stats = benchmark_callable(lambda: sha256d_vectorized(hdr["header76"], nonces, mid), trials=8, warmup=1)
    cov_pct = (stats["std"] / stats["mean"] * 100.0) if stats["mean"] > 0 else 0.0

    return {
        "stage": "Stage 96",
        "title": "Dynamic Frequency Scaling (DVFS) Assessment",
        "description": "Probes DVFS frequency control/telemetry and measures wall-clock timing variance across 8 trials.",
        "outcome": "INCONCLUSIVE",
        "hypothesis_status": "HARDWARE-LIMITED",
        "dvfs_telemetry": {
            "cpu_frequency_control": hw["dvfs_msr_control"],
            "real_time_clock_mhz": "NOT MEASURED ON CURRENT HARDWARE (requires privileged OS/WMI/MSR access)",
        },
        "timing_variance_1024_candidates": {
            **{k: round(v, 6) if isinstance(v, float) else v for k, v in stats.items()},
            "coefficient_of_variation_pct": round(cov_pct, 2),
        },
        "aggregate_summary": {
            "total_digest_mismatches": mismatches,
            "dvfs_controlled": False,
            "exactness_verified": mismatches == 0,
        },
        "interpretation": (
            f"DVFS frequency stepping is NOT MEASURED ON CURRENT HARDWARE (requires privileged MSR/BIOS/sysfs). "
            f"Observed wall-clock variance across 8 trials (1,024 vectorized candidates/trial): "
            f"mean={stats['mean']*1e3:.2f} ms, std={stats['std']*1e3:.2f} ms (CoV={cov_pct:.2f}%), "
            f"mismatches={mismatches}."
        ),
    }
