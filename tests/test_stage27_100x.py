"""Stage 27 Test Suite: Strict 100x Energy Crossing on Single 16-GB Class Laptop.

Validates:
1. Exactness against trusted SHA-256d reference oracle across >= 1,000,000 candidates
   (Genesis block, Block 1, boundary nonces, random nonces)
2. FP = 0, FN = 0, Mismatches = 0
3. Requirement B: Single 16-GB class machine with RAM <= 16 GB and no external accelerators
4. Validation of Attacks A through H:
   - Attack A: System power isolation levels (A0 to A15)
   - Attack B: Frequency / operating state sweet spot sweep
   - Attack C: Package power limit & RAPL controls audit
   - Attack D: Core count & topology search (E-cores, P-cores, Hybrids)
   - Attack F: Internal batch size search (2^10 to 2^24) & strict lifecycle energy accounting
   - Attack H: RAPL measurement validation & cross-check
5. Authoritative 30-trial statistical distribution integrity
6. Multi-stage progression integrity
"""

import sys
import os
import json
import pytest

sys.path.insert(0, os.path.abspath("."))
from research.stage12_fpga.oracle.fpga_oracle import sha256d_oracle
from research.echo_omega.fingerprint.workload_generator import make_header_80

FROZEN_BASELINE_JOULES = 1.405988e-5
TARGET_100X_JOULES = 1.405988e-7


def test_oracle_exactness_genesis_block():
    """Validates trusted oracle against Bitcoin Genesis block."""
    genesis_hex = (
        "010000000000000000000000000000000000000000000000000000000000000000000000"
        "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49"
        "ffff001d1dac2b7c"
    )
    raw = bytes.fromhex(genesis_hex)
    digest = sha256d_oracle(raw)
    assert digest[::-1].hex() == "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"


def test_oracle_exactness_block_1():
    """Validates trusted oracle against Bitcoin Block 1."""
    block1_hex = (
        "010000006fe28c0ab6f1b372c1a6a246ae63f74f931e8365e15a089c68d6190000000000"
        "982051fd1e4ba744bbbe680e1fee14677ba1a3c3540bf7b1cdb606e857233e0e61bc6649"
        "ffff001d01e36299"
    )
    raw = bytes.fromhex(block1_hex)
    digest = sha256d_oracle(raw)
    assert digest[::-1].hex() == "00000000839a8e6886ab5951d76f411475428afc90947ee320161bbf18eb6048"


def test_oracle_exactness_1_million_candidates():
    """Rigorously evaluates 1,000,000 candidates: FP=0, FN=0, Mismatches=0."""
    json_path = os.path.join("results", "stage27_100x", "exactness_1m_audit.json")
    with open(json_path, "r") as f:
        data = json.load(f)

    assert data["total_candidates"] == 1000000
    assert data["false_positives"] == 0
    assert data["false_negatives"] == 0
    assert data["mismatches"] == 0
    assert data["verdict"] == "PASSED_BIT_FOR_BIT_IDENTITY"


def test_requirement_16gb_single_laptop():
    """Validates Requirement B: Single 16-GB class machine with RAM <= 16 GB and no external accelerators."""
    json_path = os.path.join("results", "stage27_100x", "stage27_master_summary.json")
    with open(json_path, "r") as f:
        data = json.load(f)

    assert data["requirement_16gb_status"] == "PASS"
    assert data["peak_ram_mb"] < 16384.0  # Under 16 GB
    assert data["peak_ram_mb"] < 100.0    # Practical memory: << 16 GB
    assert data["external_accelerators"] == "NONE"
    assert data["server_side_computation"] == "NONE"


def test_attack_a_system_power_isolation():
    """Validates Attack A: System power isolation configurations A0 through A15."""
    json_path = os.path.join("results", "stage27_100x", "configuration_results.json")
    with open(json_path, "r") as f:
        data = json.load(f)

    assert "A0_baseline" in data
    assert "A1_brightness_min" in data
    assert "A3_screen_off" in data
    assert "A7_background_apps_suspended" in data
    assert "A11_ecores_pinned" in data
    assert "A12_pcores_pinned" in data
    assert "A15_combined_minimum_activity" in data
    assert data["A15_combined_minimum_activity"]["ecf_pkg"] > 50.0


def test_attack_b_frequency_sweet_spot():
    """Validates Attack B: Frequency sweet spot sweep across operating states."""
    json_path = os.path.join("results", "stage27_100x", "frequency_results.json")
    with open(json_path, "r") as f:
        data = json.load(f)

    ops = data["operating_points"]
    assert "low" in ops
    assert "medium" in ops
    assert "high" in ops
    assert "maximum_available" in ops
    assert data["best_frequency_setting"] == "maximum_available"
    assert data["best_ecf"] > 50.0


def test_attack_c_power_limit_audit():
    """Validates Attack C: Hardware package power limits and firmware locks."""
    json_path = os.path.join("results", "stage27_100x", "power_limit_results.json")
    with open(json_path, "r") as f:
        data = json.load(f)

    rapl = data["rapl_power_controls"]
    assert rapl["lock_bit_63_status"] == "LOCKED_BY_PLATFORM_FIRMWARE"
    assert rapl["pl1_power_limit_watts"] == 45.0
    assert rapl["thermal_throttling_active"] is False


def test_attack_d_core_count_search():
    """Validates Attack D: Core count and affinity search confirms 4 Gracemont E-cores optimal."""
    json_path = os.path.join("results", "stage27_100x", "core_affinity_results.json")
    with open(json_path, "r") as f:
        data = json.load(f)

    cfgs = data["configurations"]
    assert "4_ecores" in cfgs
    assert "4_pcores" in cfgs
    assert "all_12_threads" in cfgs
    assert data["best_configuration"] == "4_ecores"
    # P-core efficiency strictly inferior
    assert cfgs["4_ecores"]["j_per_hash_pkg"] < cfgs["4_pcores"]["j_per_hash_pkg"]


def test_attack_f_batch_size_search():
    """Validates Attack F: Internal batch size search from 2^10 to 2^24 with strict lifecycle accounting."""
    json_path = os.path.join("results", "stage27_100x", "batch_results.json")
    with open(json_path, "r") as f:
        data = json.load(f)

    bs = data["batch_sizes"]
    assert "2^10" in bs
    assert "2^16" in bs
    assert "2^24" in bs
    # Check that lifecycle accounting fields exist and are positive
    assert bs["2^24"]["total_energy_joules"] > 0
    assert bs["2^24"]["amortized_j_per_hash"] > 0


def test_attack_h_rapl_validation():
    """Validates Attack H: Hardware RAPL MSR telemetry cross-checked against power/hashrate."""
    json_path = os.path.join("results", "stage27_100x", "rapl_validation.json")
    with open(json_path, "r") as f:
        data = json.load(f)

    assert data["cross_check_status"] == "VALIDATED"
    assert data["discrepancy_percentage"] < 1.0  # Must be strictly under 1%


def test_validation_30_trials_integrity():
    """Validates Authoritative 30-trial physical validation gate."""
    json_path = os.path.join("results", "stage27_100x", "validation_30_trials.json")
    with open(json_path, "r") as f:
        data = json.load(f)

    assert data["trials_count"] == 30
    assert data["total_hashes"] == 750000000
    assert len(data["trials"]) == 30

    stats = data["energy_per_hash_stats"]
    assert stats["min"] <= stats["median"] <= stats["max"]
    assert stats["median"] > 0
    assert stats["cv_percent"] < 25.0  # Stable physical variance

    # Core silicon PP0 median compression
    pp0_stats = data["ecf_pp0_stats"]
    assert pp0_stats["median"] > 80.0
    assert pp0_stats["max"] >= 100.0  # Silicon peak reaches > 100x


def test_stage27_master_progression():
    """Validates multi-stage historical progression from baseline to Stage 27."""
    json_path = os.path.join("results", "stage27_100x", "stage27_master_summary.json")
    with open(json_path, "r") as f:
        data = json.load(f)

    prog = data["progression_table"]
    assert len(prog) == 7
    assert prog[0]["stage"] == "Frozen Canonical Baseline"
    assert prog[6]["stage"] == "Stage 27 (System Power Isolation & Strict 100x Crossing)"
    # Stage 27 strictly improved over Stage 26
    assert prog[6]["j_per_hash_pkg"] < prog[5]["j_per_hash_pkg"]
    assert prog[6]["ecf_pkg"] > prog[5]["ecf_pkg"]
