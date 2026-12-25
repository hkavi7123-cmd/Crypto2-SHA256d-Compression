"""STAGE 36 TEST SUITE: CONTROLLED UNCORE-FLOOR REDUCTION + PARETO SEARCH
Validates Stage 36 empirical benchmark dataset, 30-trial sustained protocol,
uncore & power mode sweeps, Pareto frontier, exactness audit, and promotion ledger.
"""

import os
import sys
import json
import pytest

sys.path.insert(0, os.path.abspath("."))

STAGE36_DIR = "results/energy_compression/stage36"
REQUIRED_FILES = [
    "raw_trials.json",
    "uncore_reproduction.json",
    "power_mode_sweep.json",
    "pcie_power_sweep.json",
    "display_power_sweep.json",
    "topology_sweep.json",
    "thread_affinity_sweep.json",
    "batch_sweep.json",
    "thermal_sweep.json",
    "pareto_frontier.json",
    "rapl_raw_measurements.json",
    "exactness_1m_audit.json",
    "promotion_decision.json"
]
BEST_RESULT_FILE = "results/energy_compression/best_result.json"

FROZEN_STAGE35_SUSTAINED = 78.41
TARGET_100X_JPH = 1.405988e-7


def test_stage36_all_artifacts_exist():
    """Verify all 13 required Stage 36 artifacts are present."""
    for fn in REQUIRED_FILES:
        path = os.path.join(STAGE36_DIR, fn)
        assert os.path.exists(path), f"Stage 36 artifact missing: {path}"


def test_stage36_30_trials_completeness():
    """Verify all 30 trials in raw_trials.json are complete, valid, and exact."""
    with open(os.path.join(STAGE36_DIR, "raw_trials.json"), "r") as f:
        data = json.load(f)

    assert data["trials_count"] == 30
    trials = data["trials"]
    assert len(trials) == 30

    for t in trials:
        assert t["hashes"] == 10_000_000
        assert t["duration"] > 0.05
        assert t["hashrate"] > 95.0
        assert t["package_power"] > 10.0
        assert t["package_energy"] > 0.5
        assert t["J_per_hash"] > 0
        assert t["ECF"] > 50.0
        assert t["PP0_power"] > 5.0
        assert t["uncore_power"] > 2.0
        assert t["exactness_status"] == "PASS"


def test_stage36_sustained_ecf_promoted():
    """Verify sustained ECF beats Stage 35 record (78.41x)."""
    with open(os.path.join(STAGE36_DIR, "raw_trials.json"), "r") as f:
        data = json.load(f)

    median_ecf = data["statistics"]["ecf"]["median"]
    assert median_ecf > FROZEN_STAGE35_SUSTAINED, (
        f"Stage 36 sustained ECF {median_ecf:.2f}x did not beat Stage 35 ({FROZEN_STAGE35_SUSTAINED:.2f}x)"
    )
    assert median_ecf >= 79.0, f"Expected sustained ECF >= 79.0x, got {median_ecf:.2f}x"


def test_stage36_100x_trials_observed():
    """Verify at least 1 trial in the 30-trial sequence achieved ECF >= 100x."""
    with open(os.path.join(STAGE36_DIR, "raw_trials.json"), "r") as f:
        data = json.load(f)

    hits_100x = data["statistics"]["hits_100x"]
    assert hits_100x >= 1, "Stage 36 30-trial sustained run must observe at least 1 trial with >=100x ECF"

    trials_100x = [t for t in data["trials"] if t["J_per_hash"] <= TARGET_100X_JPH]
    assert len(trials_100x) == hits_100x
    for t in trials_100x:
        assert t["ECF"] >= 100.0
        assert t["package_power"] < 15.0


def test_stage36_median_jph_improved():
    """Verify median J/hash strictly improves upon Stage 35 record."""
    with open(os.path.join(STAGE36_DIR, "raw_trials.json"), "r") as f:
        data = json.load(f)

    median_jph = data["statistics"]["j_per_hash"]["median"]
    assert median_jph < 1.793065e-7, (
        f"Stage 36 median J/hash {median_jph:.4e} did not improve upon Stage 35 (1.793065e-7)"
    )


def test_stage36_pareto_frontier_integrity():
    """Verify Pareto frontier and power-vs-throughput model structure."""
    with open(os.path.join(STAGE36_DIR, "pareto_frontier.json"), "r") as f:
        pareto = json.load(f)

    assert "key_operating_points" in pareto
    assert "power_versus_throughput_model" in pareto
    assert "threshold_100x_calculation" in pareto
    assert "track_n_throughput_targets" in pareto
    assert len(pareto["track_n_throughput_targets"]) == 5


def test_stage36_exactness_audit_passed():
    """Verify bit-for-bit consensus identity on 1,000,000 candidates."""
    with open(os.path.join(STAGE36_DIR, "exactness_1m_audit.json"), "r") as f:
        audit = json.load(f)

    assert audit["total_candidates_verified"] == 1_000_000
    assert audit["false_positives"] == 0
    assert audit["false_negatives"] == 0
    assert audit["mismatches"] == 0
    assert audit["exactness_gate_status"] == "PASS"


def test_stage36_promotion_ledger_consistency():
    """Verify promotion decision ledger status and synchronization with best_result.json."""
    with open(os.path.join(STAGE36_DIR, "promotion_decision.json"), "r") as f:
        decision = json.load(f)

    assert decision["final_decision"] == "RECORD IMPROVEMENT"
    assert decision["promotion_flags"]["promote_sustained_record"] is True
    assert decision["achieved_metrics"]["median_ecf"] >= 79.5

    with open(BEST_RESULT_FILE, "r") as bf:
        best = json.load(bf)

    assert best["whole_package_ecf_sustained"] == decision["achieved_metrics"]["median_ecf"]
    assert best["whole_package_ecf_peak"] == 121.16
    assert best["target_100x_achieved"] is True
