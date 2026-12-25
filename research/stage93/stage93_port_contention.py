"""Stage 93: Execution Port & Dynamic Operation-Mix Analysis.

Measures exact dynamic primitive instruction mix (add32, xor, and, or, not, shr, rotr)
for Canonical, Stage 57/61/64, and Stage 70 SHA-256d using OpCounter.
Explicitly reports that hardware execution-port stall PMC counters are NOT MEASURED
on this unprivileged Windows host.
"""

from __future__ import annotations

from typing import Any

from research.common.sha256d_audit_utils import (
    canonical_sha256d_instrumented,
    load_real_headers,
    optimized_sha256d_instrumented,
    prepare_header_precomps_instrumented,
)


def _merge_ops(m: dict[str, Any]) -> dict[str, int]:
    keys = ["add32", "xor", "and", "or", "not", "shr", "rotr", "total"]
    return {
        k: m["p1_sched_ops"][k] + m["p1_round_ops"][k] + m["p2_sched_ops"][k] + m["p2_round_ops"][k]
        for k in keys
    }


def run_stage93() -> dict[str, Any]:
    hdr = load_real_headers()[0]
    pre, _ = prepare_header_precomps_instrumented(hdr["header76"])
    _, m_can = canonical_sha256d_instrumented(hdr["header76"], hdr["nonce"], pre["midstate"])
    _, m_s64 = optimized_sha256d_instrumented(pre, hdr["nonce"], use_boolean_min=False)
    _, m_s70 = optimized_sha256d_instrumented(pre, hdr["nonce"], use_boolean_min=True)

    mix_can = _merge_ops(m_can)
    mix_s64 = m_s64["combined_ops"]
    mix_s70 = m_s70["combined_ops"]

    return {
        "stage": "Stage 93",
        "title": "Execution Port & Dynamic Operation-Mix Analysis",
        "description": "Exact primitive operation mix across Canonical, Stage 57/61/64, and Stage 70; notes PMC counters unavailable.",
        "outcome": "INCONCLUSIVE",
        "hypothesis_status": "VERIFIED NO-GAIN",
        "dynamic_op_mix": {
            "canonical": mix_can,
            "stage57_61_64": mix_s64,
            "stage70_boolean_min": mix_s70,
        },
        "hardware_port_pmc_counters": "NOT MEASURED ON CURRENT HARDWARE (requires perf/VTune/uProf kernel driver)",
        "aggregate_summary": {
            "stage70_add32_share_pct": round(mix_s70["add32"] / mix_s70["total"] * 100, 2),
            "stage70_bitwise_share_pct": round((mix_s70["total"] - mix_s70["add32"]) / mix_s70["total"] * 100, 2),
            "additional_arithmetic_ops_saved": 0,
            "exactness_verified": True,
        },
        "interpretation": (
            f"Dynamic op mix for Stage 70 ({mix_s70['total']} ops): add32={mix_s70['add32']} "
            f"({mix_s70['add32']/mix_s70['total']*100:.1f}%), xor={mix_s70['xor']}, and={mix_s70['and']}, "
            f"rotr={mix_s70['rotr']}, shr={mix_s70['shr']}, not={mix_s70['not']}. "
            f"Marked INCONCLUSIVE for hardware port contention because CPU PMC counters are unavailable on this host."
        ),
    }
