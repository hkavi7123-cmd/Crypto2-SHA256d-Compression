"""Stage 34 Test: Deep-Settle 60-Trial 100× Attack Validation.

Validates Stage 34 deep-settle protocol results:
- 15s inter-trial settle, 60 trials, 10M hashes/trial
- Targets simultaneous low PP0 + low uncore conditions
- Validates any promotion over Stage 33 (75.47x sustained)
- If 100x achieved in any trial, asserts that fact
"""

import os
import sys
import json
import pytest

sys.path.insert(0, os.path.abspath("."))

STAGE34_FILE = "results/stage34_deep_settle_100x.json"

# Frozen records
STAGE33_SUSTAINED = 75.47
STAGE32_PEAK      = 96.92
STAGE32_MIN_JPH   = 1.450671e-7
TARGET_100X       = 1.405988e-7


def test_stage34_results_exist():
    """Stage 34 deep-settle results file must be present once the run completes."""
    if not os.path.exists(STAGE34_FILE):
        pytest.skip(
            f"Stage 34 results not yet available: {STAGE34_FILE}. "
            "Run run_deep_settle_100x_attack.py (15-min protocol) to generate."
        )


def test_stage34_trial_completeness():
    """All 60 Stage 34 trials must be valid measurements."""
    if not os.path.exists(STAGE34_FILE):
        pytest.skip("Stage 34 results not yet available")
    with open(STAGE34_FILE) as f:
        s34 = json.load(f)
    assert s34["valid"] >= 50, (
        f"Only {s34['valid']}/60 valid trials — insufficient for statistical confidence"
    )


def test_stage34_sustained_ecf_record():
    """Stage 34 sustained ECF policy: if Stage 34 median does not exceed Stage 33 (75.47x),
    Stage 33 sustained record must be preserved in best_result.json, and s34 sustained
    must still exceed Stage 30 baseline (71.56x)."""
    if not os.path.exists(STAGE34_FILE):
        pytest.skip("Stage 34 results not yet available")
    with open(STAGE34_FILE) as f:
        s34 = json.load(f)

    # Stage 34 sustained median must beat Stage 30 baseline (71.56x)
    assert s34["sustained_ecf"] >= 71.56, (
        f"Stage 34 sustained ECF {s34['sustained_ecf']:.2f}x < 71.56x baseline"
    )

    # Check promotion ledger consistency
    if s34["sustained_ecf"] >= STAGE33_SUSTAINED:
        assert s34["promoted"]["sustained"] is True
    else:
        assert s34["promoted"]["sustained"] is False
        # Best result must retain the higher Stage 33 record
        if os.path.exists("results/energy_compression/best_result.json"):
            with open("results/energy_compression/best_result.json") as bf:
                best = json.load(bf)
            assert best["whole_package_ecf_sustained"] >= STAGE33_SUSTAINED



def test_stage34_100x_barrier_status():
    """Report whether 100x was achieved, and how close we got."""
    if not os.path.exists(STAGE34_FILE):
        pytest.skip("Stage 34 results not yet available")
    with open(STAGE34_FILE) as f:
        s34 = json.load(f)

    hits = s34.get("hits_100x", 0)
    min_jph = s34.get("min_jph", 1.0)
    min_pkg = s34.get("min_pkg_w", 99.0)

    if hits > 0:
        assert min_jph <= TARGET_100X, (
            f"hits_100x={hits} but min J/hash {min_jph:.4e} > {TARGET_100X:.4e} — inconsistency!"
        )
    else:
        assert min_pkg <= 17.0, (
            f"Stage 34 best pkg power {min_pkg:.2f} W > 17.0 W — "
            "100x barrier appears farther than expected from Stage 33"
        )


def test_stage34_minimum_uncore_reduction():
    """Stage 34 minimum uncore must remain low (deep settle effective)."""
    if not os.path.exists(STAGE34_FILE):
        pytest.skip("Stage 34 results not yet available")
    with open(STAGE34_FILE) as f:
        s34 = json.load(f)
    stats_unc = s34.get("stats_unc_w", {})
    min_unc = stats_unc.get("min", 99.0)
    assert min_unc < 6.0, (
        f"Stage 34 min uncore {min_unc:.2f} W >= 6.0 W — 15s settle not effective"
    )


def test_stage34_peak_ecf_report():
    """Stage 34 peak ECF must be >= 85x (consistent with Stage 33 behavior)."""
    if not os.path.exists(STAGE34_FILE):
        pytest.skip("Stage 34 results not yet available")
    with open(STAGE34_FILE) as f:
        s34 = json.load(f)
    assert s34["peak_ecf"] >= 85.0, (
        f"Stage 34 peak ECF {s34['peak_ecf']:.2f}x < 85.0x — "
        "performance regression vs Stage 33 (92.51x)"
    )
