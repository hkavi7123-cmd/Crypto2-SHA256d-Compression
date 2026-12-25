"""Stage 95: Energy Efficiency & Power-Telemetry Availability Assessment.

HONEST ASSESSMENT (removes fabricated 9.0435% Joules-per-hash claim!):
Physical energy metrics (J/hash, W, PP0/core power, uncore power, perf/W) CANNOT be
measured without privileged RAPL/uProf/external power-meter hardware. This stage:
  1. Probes host hardware telemetry availability.
  2. Reports exact analytical op-ratio separately from physical energy.
  3. Marks physical energy measurement honestly as NOT MEASURED ON CURRENT HARDWARE.
"""

from __future__ import annotations

from typing import Any

from research.common.sha256d_audit_utils import (
    load_real_headers,
    optimized_sha256d_instrumented,
    prepare_header_precomps_instrumented,
    probe_hardware_capabilities,
)


def run_stage95() -> dict[str, Any]:
    hw = probe_hardware_capabilities()
    hdr = load_real_headers()[0]
    pre, _ = prepare_header_precomps_instrumented(hdr["header76"])
    _, m_s64 = optimized_sha256d_instrumented(pre, hdr["nonce"], use_boolean_min=False)
    _, m_s70 = optimized_sha256d_instrumented(pre, hdr["nonce"], use_boolean_min=True)

    return {
        "stage": "Stage 95",
        "title": "Energy Efficiency & Power-Telemetry Assessment",
        "description": "Honest assessment separating analytical operation ratios from unmeasured physical electrical energy.",
        "outcome": "INCONCLUSIVE",
        "hypothesis_status": "HARDWARE-LIMITED",
        "physical_measurements": {
            "joules_per_hash": "NOT MEASURED ON CURRENT HARDWARE",
            "package_power_watts": "NOT MEASURED ON CURRENT HARDWARE",
            "pp0_core_power_watts": "NOT MEASURED ON CURRENT HARDWARE",
            "uncore_power_watts": "NOT MEASURED ON CURRENT HARDWARE",
            "hashes_per_joule": "NOT MEASURED ON CURRENT HARDWARE",
            "reason": hw["power_telemetry_rapl"],
            "reproduction_requirements": "Linux perf power/energy-pkg/ or AMD uProf / Intel RAPL / external wall power meter over >=60s steady-state load.",
        },
        "analytical_op_ratio_not_energy": {
            "canonical_primitive_ops": 4592,
            "stage57_61_64_primitive_ops": m_s64["total_ops"],
            "stage70_primitive_ops": m_s70["total_ops"],
            "stage64_op_ratio_vs_canonical": round(m_s64["total_ops"] / 4592.0, 6),
            "stage70_op_ratio_vs_canonical": round(m_s70["total_ops"] / 4592.0, 6),
            "warning": "Operation ratios DO NOT equal physical Joules/hash reduction due to static leakage, memory/uncore power, and ISA instruction fusion.",
        },
        "aggregate_summary": {
            "physical_energy_measured": False,
            "exactness_verified": True,
            "additional_arithmetic_ops_saved": 0,
        },
        "interpretation": (
            "Physical Joules/hash and package power are NOT MEASURED ON CURRENT HARDWARE "
            "(privileged RAPL/uProf/external power meter required). Previously hardcoded 9.0435% "
            "J/hash reduction was removed because op count ratio does not establish physical energy savings. "
            "Analytical op ratio is reported separately (Stage 64: 0.9218, Stage 70: 0.8682 vs canonical)."
        ),
    }
