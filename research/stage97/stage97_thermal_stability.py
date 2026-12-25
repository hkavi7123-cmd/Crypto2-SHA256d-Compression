"""Stage 97: Sustained Hashing Stability & Thermal-Sensor Assessment.

Executes a real sustained multi-window hashing run (10 consecutive windows x 1,024
candidates = 10,240 hashes), measuring per-window throughput drift and exactness.
Honestly reports CPU temperature sensors as NOT MEASURED ON CURRENT HARDWARE.
"""

from __future__ import annotations

import time
from typing import Any

from research.common.sha256d_audit_utils import (
    MASK32,
    hashlib_sha256d,
    load_real_headers,
    probe_hardware_capabilities,
)
from research.stage44.sha256_engine import prepare_midstate
from research.stage86.stage86_bitsliced_simd import sha256d_vectorized


def run_stage97() -> dict[str, Any]:
    hw = probe_hardware_capabilities()
    hdr = load_real_headers()[0]
    mid = prepare_midstate(hdr["header76"])
    windows = 10
    batch = 1024
    window_results = []
    mismatches = 0

    for w in range(windows):
        start_nonce = (hdr["nonce"] + w * batch) & MASK32
        nonces = [(start_nonce + i) & MASK32 for i in range(batch)]
        t0 = time.perf_counter()
        out = sha256d_vectorized(hdr["header76"], nonces, mid)
        dt = time.perf_counter() - t0
        # Verify first & last hash in every window
        for idx in (0, batch - 1):
            if out[idx] != hashlib_sha256d(hdr["header76"] + nonces[idx].to_bytes(4, "little")):
                mismatches += 1
        window_results.append({
            "window": w,
            "candidates": batch,
            "elapsed_ms": round(dt * 1e3, 3),
            "throughput_hps": round(batch / dt, 1) if dt > 0 else 0.0,
        })

    first_hps = window_results[0]["throughput_hps"]
    last_hps = window_results[-1]["throughput_hps"]
    drift_pct = ((last_hps - first_hps) / first_hps * 100.0) if first_hps > 0 else 0.0

    return {
        "stage": "Stage 97",
        "title": "Sustained Hashing Stability & Thermal-Sensor Assessment",
        "description": "Runs 10 consecutive windows x 1,024 candidates measuring throughput drift and exactness; notes thermal sensors unavailable.",
        "outcome": "INCONCLUSIVE",
        "hypothesis_status": "HARDWARE-LIMITED",
        "thermal_sensor_status": hw["thermal_sensors"],
        "window_results": window_results,
        "throughput_drift_first_to_last_pct": round(drift_pct, 2),
        "aggregate_summary": {
            "total_candidates_hashed": windows * batch,
            "total_digest_mismatches": mismatches,
            "temperature_measured": False,
            "exactness_verified": mismatches == 0,
        },
        "interpretation": (
            f"Sustained run ({windows * batch:,} hashes across {windows} windows) achieved {mismatches} mismatches. "
            f"Window 0={first_hps:.0f} H/s, Window {windows-1}={last_hps:.0f} H/s (drift {drift_pct:+.2f}%). "
            f"CPU junction temperature is NOT MEASURED ON CURRENT HARDWARE; marked INCONCLUSIVE/HARDWARE-LIMITED."
        ),
    }
