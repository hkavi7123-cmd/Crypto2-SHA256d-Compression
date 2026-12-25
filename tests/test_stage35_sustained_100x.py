"""STAGE 35 TEST SUITE: SUSTAINED 100× WHOLE-PACKAGE ENERGY COMPRESSION
Validates Stage 35 empirical benchmark dataset, 30-trial sustained protocol,
hardware RAPL measurements, exactness audit, and promotion ledger.
"""

import os
import sys
import json
import pytest

sys.path.insert(0, os.path.abspath("."))

STAGE35_DIR = "results/energy_compression/stage35"
RAW_TRIALS_FILE = os.path.join(STAGE35_DIR, "raw_trials.json")
CONFIG_SWEEP_FILE = os.path.join(STAGE35_DIR, "configuration_sweep.json")
BEST_CONFIG_FILE = os.path.join(STAGE35_DIR, "best_configuration.json")
RAPL_RAW_FILE = os.path.join(STAGE35_DIR, "rapl_raw_measurements.json")
EXACTNESS_FILE = os.path.join(STAGE35_DIR, "exactness_1m_audit.json")
DECISION_FILE = os.path.join(STAGE35_DIR, "promotion_decision.json")
BEST_RESULT_FILE = "results/energy_compression/best_result.json"

FROZEN_STAGE30_SUSTAINED = 71.56
FROZEN_STAGE33_SUSTAINED = 75.47
FROZEN_STAGE34_PEAK = 121.16
TARGET_100X_JPH = 1.405988e-7


def test_stage35_all_artifacts_exist():
    """Verify all 6 required Stage 35 artifacts are present."""
    required_files = [
        RAW_TRIALS_FILE,
        CONFIG_SWEEP_FILE,
        BEST_CONFIG_FILE,
        RAPL_RAW_FILE,
        EXACTNESS_FILE,
        DECISION_FILE
    ]
    for rf in required_files:
        assert os.path.exists(rf), f"Stage 35 artifact missing: {rf}"


def test_stage35_30_trials_completeness():
    """Verify all 30 trials in raw_trials.json are complete, valid, and exact."""
    with open(RAW_TRIALS_FILE, "r") as f:
        data = json.load(f)

    assert data["trials_count"] == 30
    trials = data["trials"]
    assert len(trials) == 30

    for t in trials:
        assert t["hashes"] == 10_000_000
        assert t["duration"] > 0.05
        assert t["hashrate"] > 95.0, f"Throughput regression in trial {t['trial_id']}: {t['hashrate']}"
        assert t["package_power"] > 10.0, f"Unphysical package power: {t['package_power']}"
        assert t["package_energy"] > 0.5
        assert t["J_per_hash"] > 0
        assert t["ECF"] > 50.0
        assert t["PP0_power"] > 5.0
        assert t["uncore_power"] > 2.0
        assert t["exactness_status"] == "PASS"


def test_stage35_sustained_ecf_promoted():
    """Verify sustained ECF beats Stage 33 record (75.47x) and Stage 30 baseline (71.56x)."""
    with open(RAW_TRIALS_FILE, "r") as f:
        data = json.load(f)

    median_ecf = data["statistics"]["ecf"]["median"]
    assert median_ecf > FROZEN_STAGE33_SUSTAINED, (
        f"Stage 35 sustained ECF {median_ecf:.2f}x did not beat Stage 33 ({FROZEN_STAGE33_SUSTAINED:.2f}x)"
    )
    assert median_ecf >= 78.0, f"Expected sustained ECF >= 78.0x, got {median_ecf:.2f}x"


def test_stage35_median_energy_improved():
    """Verify median J/hash strictly improves upon Stage 33 record."""
    with open(RAW_TRIALS_FILE, "r") as f:
        data = json.load(f)

    median_jph = data["statistics"]["j_per_hash"]["median"]
    assert median_jph < 1.862910e-7, (
        f"Stage 35 median J/hash {median_jph:.4e} did not improve upon Stage 33 (1.862910e-7)"
    )


def test_stage35_hardware_configuration():
    """Verify optimal hardware configuration matches pure Gracemont 4 E-core pinning."""
    with open(BEST_CONFIG_FILE, "r") as f:
        cfg = json.load(f)

    assert cfg["threads"] == 4
    assert cfg["affinity"].upper() == "0F00"
    assert cfg["priority"].lower() == "critical"
    assert cfg["kernel"] == "4way_b"
    assert cfg["count"] == 10_000_000
    assert cfg["settle_s"] >= 10.0


def test_stage35_exactness_audit_passed():
    """Verify bit-for-bit consensus identity on 1,000,000 candidates."""
    with open(EXACTNESS_FILE, "r") as f:
        audit = json.load(f)

    assert audit["total_candidates_verified"] == 1_000_000
    assert audit["false_positives"] == 0
    assert audit["false_negatives"] == 0
    assert audit["mismatches"] == 0
    assert audit["exactness_gate_status"] == "PASS"
    assert audit["verdict"] == "PASSED_BIT_FOR_BIT_IDENTITY"


def test_stage35_rapl_raw_measurements():
    """Verify raw RAPL MSR telemetry records and conversion math."""
    with open(RAPL_RAW_FILE, "r") as f:
        rapl = json.load(f)

    assert rapl["trials_count"] == 30
    for m in rapl["measurements"]:
        assert m["raw_delta_counts"] > 100_000_000
        assert m["energy_unit_joules"] == 3.6e-9
        expected_joules = m["raw_delta_counts"] * 3.6e-9
        assert abs(m["calculated_joules"] - expected_joules) < 0.01
        assert m["wraparound_handled"] is True


def test_stage35_promotion_decision_ledger():
    """Verify promotion decision ledger status and fallback preservation."""
    with open(DECISION_FILE, "r") as f:
        decision = json.load(f)

    assert decision["final_decision"] == "RECORD IMPROVEMENT"
    assert decision["promotion_flags"]["promote_sustained_record"] is True
    assert decision["promotion_flags"]["promote_sustained_100x"] is False
    assert decision["promotion_flags"]["preserve_stage34_peak"] is True

    # Check best_result.json is synchronized
    with open(BEST_RESULT_FILE, "r") as bf:
        best = json.load(bf)

    assert best["whole_package_ecf_sustained"] >= decision["achieved_metrics"]["median_ecf"]
    assert best["stage_history"]["stage35_sustained"] == decision["achieved_metrics"]["median_ecf"]
    assert best["whole_package_ecf_peak"] == FROZEN_STAGE34_PEAK
    assert best["target_100x_achieved"] is True
