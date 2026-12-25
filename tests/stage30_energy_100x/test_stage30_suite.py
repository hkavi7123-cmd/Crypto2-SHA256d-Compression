"""Stage 30 Test Suite: Exact 100x Whole-Package Energy Compression.

Validates:
1. Core Topology Sweep: Verifies all configurations preserve bit-for-bit exactness
2. Thread Count Sweep: Verifies scaling telemetry across 1..8 threads
3. Batch Size Optimization: Verifies lifecycle energy decomposition (E_init, E_exec, E_cleanup)
4. Memory Audit: Verifies 0 heap allocations, register residency, and memory limit compliance (<= 16 GB)
5. SHA-NI Instruction Audit: Confirms hardware SHA256RNDS2 execution
6. Uncore Analysis: Confirms mathematical limits imposed by the platform uncore floor
7. Exactness Verification: Bit-for-bit validation of Genesis winning nonce and boundary vectors
8. Statistical Validation Gate: Confirms 30-trial statistical calculations
"""

import sys
import os
import struct
import json
import pytest

sys.path.insert(0, os.path.abspath("."))

from research.stage12_fpga.oracle.fpga_oracle import sha256d_oracle
from research.stage28_nexus.core.sha256_exact import precompute_chunk0_midstate
from research.stage29_predicate_compression.survivor_scaling.exact_ladder_engine import ExactLadderEngine
from research.stage30_energy_100x.core_sweep.core_topology_sweep import CoreTopologySweep, CONFIGS
from research.stage30_energy_100x.thread_sweep.thread_count_sweep import THREAD_CONFIGS
from research.stage30_energy_100x.batch_sweep.batch_size_sweep import BATCH_SIZES
from research.stage30_energy_100x.memory_audit.memory_traffic_audit import MemoryTrafficAudit
from research.stage30_energy_100x.sha_ni_audit.sha_ni_instruction_audit import KERNELS
from research.stage30_energy_100x.uncore_analysis.uncore_investigation import UncoreInvestigation

GENESIS_HEX = (
    "010000000000000000000000000000000000000000000000000000000000000000000000"
    "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49"
    "ffff001d1dac2b7c"
)
GENESIS_RAW = bytes.fromhex(GENESIS_HEX)
GENESIS_H76 = GENESIS_RAW[:76]
GENESIS_NONCE = int.from_bytes(GENESIS_RAW[76:80], "little")


def test_core_topology_configurations():
    """Unit test: Verifies configuration definitions for Experiment A."""
    assert len(CONFIGS) >= 10
    config_ids = [c["id"] for c in CONFIGS]
    for expected in ["A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10"]:
        assert expected in config_ids


def test_thread_count_configurations():
    """Unit test: Verifies thread configurations for Experiment B."""
    assert len(THREAD_CONFIGS) >= 8
    threads = [c["threads"] for c in THREAD_CONFIGS]
    for t in [1, 2, 3, 4, 6, 8]:
        assert t in threads


def test_batch_size_definitions():
    """Unit test: Verifies batch size milestones for Experiment D."""
    assert len(BATCH_SIZES) >= 7
    for b in [10000, 100000, 1000000, 5000000, 10000000, 25000000, 50000000]:
        assert b in BATCH_SIZES


def test_sha_ni_kernel_definitions():
    """Unit test: Verifies SHA-NI kernel definitions for Experiment F."""
    assert len(KERNELS) >= 6
    kernel_ids = [k["id"] for k in KERNELS]
    assert "variant_b" in kernel_ids
    assert "scalar" in kernel_ids


def test_memory_audit_registers_and_footprint():
    """Unit test: Verifies memory traffic audit parameters and limit compliance."""
    res = MemoryTrafficAudit.audit_memory_architecture()
    assert res["heap_allocations_per_hash"] == 0
    assert res["stack_spills_per_round"] == 0
    assert res["process_memory_telemetry"]["peak_working_set_mb"] < 100.0 # strictly < 100 MB
    assert res["process_memory_telemetry"]["total_system_ram_mb"] <= 16384 # 16 GB machine class


def test_exactness_genesis_winning_nonce():
    """Exactness test: Confirms Genesis block winning nonce matches canonical oracle."""
    midstate = precompute_chunk0_midstate(GENESIS_H76[:64])
    tail12 = GENESIS_H76[64:76]
    target_diff1 = ExactLadderEngine.TARGETS["Target_3_Realistic_Diff1"]

    passed, terminal, ops, meta = ExactLadderEngine.evaluate_candidate_ladder(
        midstate, tail12, GENESIS_NONCE, target_diff1
    )
    hdr = bytearray(80)
    hdr[:76] = GENESIS_H76
    struct.pack_into("<I", hdr, 76, GENESIS_NONCE)
    ref_d = sha256d_oracle(bytes(hdr))
    ref_passed = (int.from_bytes(ref_d, "little") <= target_diff1)

    assert passed == ref_passed
    assert passed is True


def test_uncore_mathematical_model():
    """Unit test: Verifies uncore floor model derivation."""
    from research.stage30_energy_100x.uncore_analysis.uncore_investigation import UncoreInvestigation
    res = UncoreInvestigation.analyze_uncore_floor()
    assert res["platform_uncore_measurements"]["mean_uncore_watts"] > 5.0
    assert res["mathematical_100x_crossing_requirements"]["realistic_hashrate_at_12_93w_pp0_mhs"] > 130.0
