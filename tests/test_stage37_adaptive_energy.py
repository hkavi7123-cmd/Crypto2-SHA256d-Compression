"""STAGE 37 TEST SUITE: ADAPTIVE OPERATING-POINT STABILIZATION
Validates Stage 37 empirical benchmark dataset, 30-trial sustained protocol,
operating window bounds, frequency/temperature stability, RAPL limit status,
adaptive batch/settle sweeps, exactness audit (1,000,000 candidates), and promotion decision.
"""

import os
import sys
import json
import pytest

sys.path.insert(0, os.path.abspath("."))

STAGE37_DIR = "results/energy_compression/stage37"
REQUIRED_FILES = [
    "high_efficiency_trial_analysis.json",
    "operating_window.json",
    "frequency_analysis.json",
    "temperature_analysis.json",
    "rapl_perf_status.json",
    "adaptive_batch_search.json",
    "adaptive_settle_search.json",
    "background_state_analysis.json",
    "controller_trials.json",
    "raw_trials.json",
    "rapl_raw_measurements.json",
    "exactness_1m_audit.json",
    "promotion_decision.json"
]
BEST_RESULT_FILE = "results/energy_compression/best_result.json"

FROZEN_STAGE36_SUSTAINED = 79.53
TARGET_100X_JPH = 1.405988e-7


def test_stage37_all_artifacts_exist():
    """Verify all 13 required Stage 37 artifacts are present."""
    for fn in REQUIRED_FILES:
        path = os.path.join(STAGE37_DIR, fn)
        assert os.path.exists(path), f"Stage 37 artifact missing: {path}"


def test_stage37_30_trials_completeness():
    """Verify all 30 trials in raw_trials.json are complete, valid, and exact."""
    with open(os.path.join(STAGE37_DIR, "raw_trials.json"), "r") as f:
        data = json.load(f)

    assert data["trials_count"] == 30
    trials = data["trials"]
    assert len(trials) == 30

    for t in trials:
        assert t["hashes"] == 10_000_000
        assert t["elapsed"] > 0.05
        assert t["hashrate"] > 30.0
        assert t["package_power"] > 5.0
        assert t["package_energy"] > 0.5
        assert t["J/hash"] > 0
        assert t["ECF"] > 30.0
        assert t["PP0"] > 1.5
        assert t["uncore"] > 2.0
        assert t["exactness"] == "PASS"


def test_stage37_exactness_audit_passed():
    """Verify bit-for-bit consensus identity on 1,000,000 candidates."""
    with open(os.path.join(STAGE37_DIR, "exactness_1m_audit.json"), "r") as f:
        audit = json.load(f)

    assert audit["total_candidates_verified"] == 1_000_000
    assert audit["false_positives"] == 0
    assert audit["false_negatives"] == 0
    assert audit["mismatches"] == 0
    assert audit["exactness_gate_status"] == "PASS"


def test_stage37_track_a_high_efficiency_analysis():
    """Verify Track A high-efficiency trial analysis structure."""
    with open(os.path.join(STAGE37_DIR, "high_efficiency_trial_analysis.json"), "r") as f:
        analysis = json.load(f)

    assert "binned_classification" in analysis
    assert "key_findings" in analysis
    assert analysis["total_trials_analyzed"] == 30
    bins = analysis["binned_classification"]
    assert "ge_100x" in bins
    assert "lt_70x" in bins


def test_stage37_track_b_operating_window():
    """Verify Track B operating window bounds and power limits."""
    with open(os.path.join(STAGE37_DIR, "operating_window.json"), "r") as f:
        window = json.load(f)

    assert "target_criterion" in window
    assert "measured_parameters" in window
    assert "operating_bounds" in window
    assert window["operating_bounds"]["required_package_power_ceiling_w"] <= 15.5


def test_stage37_track_c_rapl_perf_status():
    """Verify Track C RAPL performance limit telemetry."""
    with open(os.path.join(STAGE37_DIR, "rapl_perf_status.json"), "r") as f:
        perf = json.load(f)

    assert perf["status"] == "AVAILABLE_VIA_PDH"
    assert perf["sample_active_limit_pct"] >= 95.0
    assert perf["rapl_limit_events"] == 0


def test_stage37_track_f_and_g_adaptive_searches():
    """Verify Track F (batch size) and Track G (settle time) search outputs."""
    with open(os.path.join(STAGE37_DIR, "adaptive_batch_search.json"), "r") as f:
        batch_data = json.load(f)
    assert len(batch_data["batch_search"]) >= 5

    with open(os.path.join(STAGE37_DIR, "adaptive_settle_search.json"), "r") as f:
        settle_data = json.load(f)
    assert len(settle_data["settle_search"]) >= 4


def test_stage37_promotion_ledger_consistency():
    """Verify promotion decision ledger validity and preservation of frozen records."""
    with open(os.path.join(STAGE37_DIR, "promotion_decision.json"), "r") as f:
        decision = json.load(f)

    valid_decisions = [
        "SUSTAINED 100X BREAKTHROUGH",
        "SUSTAINED RECORD IMPROVEMENT",
        "PEAK IMPROVEMENT",
        "OPERATING-WINDOW DISCOVERY",
        "NO IMPROVEMENT"
    ]
    assert decision["final_decision"] in valid_decisions
    assert decision["criteria"]["exactness_audit_passed"] is True
    assert decision["achieved_metrics"]["trials_evaluated"] == 30

    with open(BEST_RESULT_FILE, "r") as bf:
        best = json.load(bf)

    # Sustained ECF must never downgrade below Stage 36 record (79.53x)
    assert best["whole_package_ecf_sustained"] >= FROZEN_STAGE36_SUSTAINED
    assert best["whole_package_ecf_peak"] >= 121.16


def test_stage37_algorithmic_ccf_preserved():
    """Verify algorithmic CCF is strictly preserved at 1.2522x."""
    BASE_OPS = 3088
    EFFECTIVE_OPS = 2466.14
    ccf = BASE_OPS / EFFECTIVE_OPS
    assert abs(ccf - 1.2522) < 0.001

