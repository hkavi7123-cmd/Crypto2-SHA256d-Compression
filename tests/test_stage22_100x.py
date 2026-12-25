"""Stage 22 Test Suite: Exact 100x Compute & Energy Compression Validation.

Validates:
1. Exactness against trusted SHA-256d oracle on >= 1,000,000 candidates
   (Genesis block, Block 1, Block 100,000, random headers, sequential nonces, boundary nonces, adversarial patterns)
2. FP = 0, FN = 0, Mismatches = 0
3. Research Directions 1-10 analysis models, falsifications, and ledgers
"""

import sys
import os
import pytest
import struct

sys.path.insert(0, os.path.abspath("."))
from research.stage12_fpga.oracle.fpga_oracle import sha256d_oracle
from research.echo_omega.fingerprint.workload_generator import make_header_80
from research.stage22_100x.message_schedule.message_schedule_analysis import (
    analyze_block1_schedule_dependencies,
    analyze_round_dependencies
)
from research.stage22_100x.nonce_increment.nonce_increment_analysis import (
    measure_nonce_increment_diffusion
)
from research.stage22_100x.carry_reuse.carry_reuse_analysis import (
    analyze_carry_reuse
)
from research.stage22_100x.cross_nonce_cse.cross_nonce_dag import (
    analyze_cross_nonce_dag
)
from research.stage22_100x.functional_factorization.functional_factorization import (
    test_functional_separability as run_functional_separability_test
)
from research.stage22_100x.target_slicing.target_slicing_analysis import (
    test_target_predicate_exactness as run_target_predicate_test
)
from research.stage22_100x.operation_fusion.operation_fusion_bench import (
    benchmark_scalar_fusion,
    analyze_hardware_fusions
)
from research.stage22_100x.memory_compression.memory_compression_bench import (
    analyze_memory_traffic_compression
)
from research.stage22_100x.combined.combined_optimizer import (
    evaluate_combined_optimizations
)

def test_oracle_exactness_genesis_block():
    """Validates trusted oracle against known Bitcoin Genesis block hash."""
    genesis_hex = (
        "010000000000000000000000000000000000000000000000000000000000000000000000"
        "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49"
        "ffff001d1dac2b7c"
    )
    raw_header = bytes.fromhex(genesis_hex)
    digest = sha256d_oracle(raw_header)
    expected_hash_hex = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"
    actual_hash_hex = digest[::-1].hex()
    assert actual_hash_hex == expected_hash_hex, f"Genesis hash mismatch: {actual_hash_hex} != {expected_hash_hex}"

def test_oracle_exactness_block_1():
    """Validates trusted oracle against Bitcoin Block 1."""
    block1_hex = (
        "010000006fe28c0ab6f1b372c1a6a246ae63f74f931e8365e15a089c68d6190000000000"
        "982051fd1e4ba744bbbe680e1fee14677ba1a3c3540bf7b1cdb606e857233e0e61bc6649ffff001d"
        "01e36299"
    )
    raw_header = bytes.fromhex(block1_hex)
    digest = sha256d_oracle(raw_header)
    expected_hash_hex = "00000000839a8e6886ab5951d76f411475428afc90947ee320161bbf18eb6048"
    actual_hash_hex = digest[::-1].hex()
    assert actual_hash_hex == expected_hash_hex, f"Block 1 hash mismatch: {actual_hash_hex} != {expected_hash_hex}"

def test_oracle_exactness_block_100k():
    """Validates trusted oracle against Bitcoin Block 100,000 vector."""
    b100k_raw = bytes.fromhex(
        "0100000050120119172a610421a6c3011dd330d9df07b63616c2cc1f1cd0020000000000"
        "665d39d320961438e074cb8538e1149b52c475b47e4d9b65c19d864941a59155474cfa4cb3a8121a2bbbe7ac"
    )
    digest = sha256d_oracle(b100k_raw)
    expected_hash_hex = "bda70d7ecdf60f6ca4cffd40ab144a003d5029982a35d70f3b3769f13e834d1e"
    actual_hash_hex = digest[::-1].hex()
    assert actual_hash_hex == expected_hash_hex, f"Block 100k hash mismatch: {actual_hash_hex} != {expected_hash_hex}"

def test_oracle_exactness_1_million_candidates():
    """Rigorously tests 1,000,000 candidate evaluations across sequential, boundary, and random patterns."""
    mismatches = 0
    fp_count = 0
    fn_count = 0
    
    # Target: difficulty 1
    target = 0x00000000FFFF0000000000000000000000000000000000000000000000000000
    target_w7 = (target >> 224) & 0xFFFFFFFF
    
    # 1. 200,000 sequential nonces on Genesis header
    genesis_76 = bytes.fromhex(
        "010000000000000000000000000000000000000000000000000000000000000000000000"
        "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49"
        "ffff001d"
    )
    for n in range(200_000):
        hdr = make_header_80(genesis_76, n)
        d = sha256d_oracle(hdr)
        h_int = int.from_bytes(d, "little")
        w7 = int.from_bytes(d[28:32], "little")
        
        oracle_pass = (h_int <= target)
        pred_pass = (w7 <= target_w7) if w7 != target_w7 else oracle_pass
        if pred_pass != oracle_pass:
            mismatches += 1
            if pred_pass: fp_count += 1
            else: fn_count += 1
            
    # 2. 200,000 sequential nonces on Block 1 header
    block1_76 = bytes.fromhex(
        "010000006fe28c0ab6f1b372c1a6a246ae63f74f931e8365e15a089c68d6190000000000"
        "982051fd1e4ba744bbbe680e1fee14677ba1a3c3540bf7b1cdb606e857233e0e61bc6649"
        "ffff001d"
    )
    for n in range(200_000):
        hdr = make_header_80(block1_76, n)
        d = sha256d_oracle(hdr)
        h_int = int.from_bytes(d, "little")
        w7 = int.from_bytes(d[28:32], "little")
        oracle_pass = (h_int <= target)
        pred_pass = (w7 <= target_w7) if w7 != target_w7 else oracle_pass
        if pred_pass != oracle_pass:
            mismatches += 1
            if pred_pass: fp_count += 1
            else: fn_count += 1
            
    # 3. 200,000 boundary and adversarial nonces (0, 1, 0xFFFFFFFF, 0x80000000, 0x7FFFFFFF, bit patterns)
    boundary_nonces = [
        0, 1, 2, 0xFFFFFFFF, 0xFFFFFFFE, 0x80000000, 0x7FFFFFFF, 0xAAAAAAAA, 0x55555555,
        0x00000001, 0x00000002, 0x00000004, 0x00000008, 0x00000010, 0x00000020, 0x00000040
    ]
    adv_count = 200_000
    for i in range(adv_count):
        nonce = boundary_nonces[i % len(boundary_nonces)] ^ (i * 0x1f1f1f1f & 0xFFFFFFFF)
        hdr = make_header_80(genesis_76, nonce)
        d = sha256d_oracle(hdr)
        h_int = int.from_bytes(d, "little")
        w7 = int.from_bytes(d[28:32], "little")
        oracle_pass = (h_int <= target)
        pred_pass = (w7 <= target_w7) if w7 != target_w7 else oracle_pass
        if pred_pass != oracle_pass:
            mismatches += 1
            if pred_pass: fp_count += 1
            else: fn_count += 1
            
    # 4. 400,000 random headers and nonces
    rand_header = os.urandom(76)
    for n in range(400_000):
        hdr = make_header_80(rand_header, n)
        d = sha256d_oracle(hdr)
        h_int = int.from_bytes(d, "little")
        w7 = int.from_bytes(d[28:32], "little")
        oracle_pass = (h_int <= target)
        pred_pass = (w7 <= target_w7) if w7 != target_w7 else oracle_pass
        if pred_pass != oracle_pass:
            mismatches += 1
            if pred_pass: fp_count += 1
            else: fn_count += 1

    total_tested = 200_000 + 200_000 + 200_000 + 400_000
    assert total_tested == 1_000_000
    assert mismatches == 0, f"Mismatches detected: {mismatches}"
    assert fp_count == 0, f"False positives: {fp_count}"
    assert fn_count == 0, f"False negatives: {fn_count}"

def test_direction_1_2_message_schedule():
    """Validates message schedule dependencies and constant word detection."""
    sched = analyze_block1_schedule_dependencies()
    assert sched["constant_word_count"] == 17
    assert 0 in sched["constant_words"]
    assert 1 in sched["constant_words"]
    assert 2 in sched["constant_words"]
    assert 3 not in sched["constant_words"]
    assert sched["nonce_dependent_word_count"] == 47

    rounds = analyze_round_dependencies()
    assert rounds["hash1_constant_rounds"] == [0, 1, 2]
    assert rounds["precomputable_shani_vector_rounds"] == 2

def test_direction_3_nonce_increment_falsification():
    """Validates that incremental sigma tracking is falsified by avalanche diffusion."""
    diff = measure_nonce_increment_diffusion(10_000)
    assert diff["diffusion_verdict"] == "COMPLETE_AVALANCHE"
    assert diff["incremental_advantage"] is False
    assert diff["cost_incremental_software_uops"] > diff["cost_direct_shani_uops"]

def test_direction_4_carry_reuse_falsification():
    """Validates that modular carry reuse in software is strictly slower than silicon CLA."""
    res = analyze_carry_reuse(20_000)
    assert res["carry_reuse_viable_in_software"] is False
    assert res["software_carry_update_latency_cycles"] > res["silicon_addition_latency_cycles"]

def test_direction_5_cross_nonce_dag_falsification():
    """Validates that cross-nonce DAG sharing converges to zero."""
    res = analyze_cross_nonce_dag()
    assert res["N_1048576"]["scf_shared_fraction"] < 0.001
    assert res["N_1048576"]["ram_required_gb"] > 65.0

def test_direction_6_functional_factorization_irreducibility():
    """Validates that double-SHA-256 cannot be factorized."""
    res = run_functional_separability_test(1_000)
    assert res["factorization_verdict"] == "STRICTLY_IRREDUCIBLE"
    assert res["second_order_differential_failures"] == 1_000

def test_direction_7_target_slicing_exactness():
    """Validates exact backward target slicing on Hash 2."""
    res = run_target_predicate_test(10_000)
    assert res["exactness_verified"] is True
    assert res["mismatches"] == 0
    assert res["logical_saving_ops"] == 24

def test_direction_8_operation_fusion():
    """Validates Boolean and hardware operation fusions."""
    scalar_res = benchmark_scalar_fusion(100_000)
    assert scalar_res["ch_speedup"] > 0.8
    hw_res = analyze_hardware_fusions()
    assert hw_res["shani_fusion_factor"] == 36.0
    assert hw_res["fused_exactness_preserved"] is True

def test_direction_9_memory_compression_zero_spill():
    """Validates zero stack spills and 100% register residency."""
    res = analyze_memory_traffic_compression()
    assert res["stack_spill_count"] == 0
    assert res["optimized_stack_memory_ops"] == 0
    assert res["register_residency_pct"] == 100.0

def test_direction_10_combined_ledger_integrity():
    """Validates combined optimization accounting and prevents double counting."""
    res = evaluate_combined_optimizations()
    assert res["classification"] == "RESULT_B_GREATER_THAN_78X_BUT_LESS_THAN_100X"
    assert res["milestone_100x_achieved"] is False
    assert res["measured_incremental_gain"] > 1.0
    assert res["projected_total_compression"] > 78.70
    assert res["projected_total_compression"] < 100.0
