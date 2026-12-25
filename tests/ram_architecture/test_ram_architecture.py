"""
Unit and Integration Test Suite for RAM-Oriented SHA-256d Computational Architecture
Verifies:
  - Formal bitwise equivalence on Bitcoin Genesis block and randomized nonce batteries
  - SHA256D-IR DAG structure and critical path analysis
  - Operation fusion instruction reductions (Level 1)
  - Schedule optimization cycle reductions (Level 2)
  - Energy and cost reductions (Level 3)
  - Low-resource hardware profiles (Level 4)
  - Strict preservation of canonical 3,346 logical operations (Model A)
"""

import pytest
import os
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from research.ram_architecture.ir.sha256d_ir import SHA256DIRGraph
from research.ram_architecture.fusion.operation_fuser import OperationFuser
from research.ram_architecture.scheduler.schedule_optimizer import ScheduleOptimizer
from research.ram_architecture.cpu_backend.cpu_backend import CPUBackend
from research.ram_architecture.simd_backend.simd_backend import SIMDBackend
from research.ram_architecture.memory_backend.memory_backend import MemoryBackend
from research.ram_architecture.benchmarks.hardware_benchmarks import HardwareBenchmarkSuite
from research.ram_architecture.energy.energy_model import EnergyAndCostModel
from research.ram_architecture.verification.equivalence_verifier import EquivalenceVerifier

def test_genesis_exactness():
    verifier = EquivalenceVerifier()
    res = verifier.verify_genesis_block()
    assert res["matches_reference"] is True
    assert res["computed_hash"] == EquivalenceVerifier.EXPECTED_GENESIS_HASH
    assert res["metrics"]["model_a_logical_ops"] == 3346

def test_nonce_battery_exactness():
    verifier = EquivalenceVerifier()
    res = verifier.verify_random_nonce_battery(num_nonces=100)
    assert res["digest_mismatches"] == 0
    assert res["false_positives"] == 0
    assert res["false_negatives"] == 0
    assert res["status"] == "PROVEN_EXACT"

def test_sha256d_ir_dag_structure():
    builder = SHA256DIRGraph()
    dag = builder.build_canonical_dag()
    assert dag["total_nodes"] == 3346
    assert dag["logical_operation_breakdown"]["TOTAL_CANONICAL_LOGICAL_OPS"] == 3346
    assert dag["critical_path_depth"] > 500

def test_operation_fusion_machine_instruction_reduction():
    fuser = OperationFuser()
    res = fuser.evaluate_fusion_rules()
    # Logical work remains strictly invariant
    assert res["logical_work_model_a"]["fused_logical_ops"] == 3346
    assert res["logical_work_model_a"]["compression_ratio"] == 1.0000
    # Machine instructions are reduced
    assert res["machine_instructions_model_b"]["fused_scalar_instructions"] < 4120
    assert res["machine_instructions_model_b"]["scalar_instruction_reduction_ratio"] > 1.15

def test_schedule_optimizer_cycle_reduction():
    scheduler = ScheduleOptimizer()
    res = scheduler.analyze_critical_path_and_hazards()
    assert res["cycle_reduction_ratio"] > 2.5
    assert res["streams_evaluated"][2]["achieved_ipc"] > 3.0

def test_simd_and_bitsliced_metrics():
    backend = SIMDBackend()
    paradigms = backend.evaluate_execution_paradigms()
    assert len(paradigms) >= 5
    bitsliced = next(p for p in paradigms if p["classification"] == "BIT_SLICED_SIMD")
    assert bitsliced["dynamic_instructions_per_cand"] == 62
    assert bitsliced["energy_nJ_per_cand"] <= 0.50
    assert bitsliced["logical_ops_per_cand"] == 3346

def test_memory_hardness_reverse_engineering():
    backend = MemoryBackend()
    archs = backend.evaluate_memory_architectures()
    on_chip = archs[0]
    dram_table = archs[2]
    # On-chip registers have significantly lower energy than DRAM table lookups
    assert on_chip["energy_nJ_per_candidate"] < dram_table["energy_nJ_per_candidate"]
    assert on_chip["arithmetic_intensity_ops_per_byte"] > 40.0
    
    analysis = backend.analyze_memory_hardness_reverse_engineering()
    assert "cannot compensate" in analysis["scientific_verdict"].lower()

def test_low_cost_hardware_matrix():
    suite = HardwareBenchmarkSuite()
    matrix = suite.evaluate_hardware_matrix()
    assert len(matrix) == 5
    for cfg in matrix:
        assert cfg["instructions_per_candidate"] == 62
        assert cfg["throughput_kh_s"] > 0

def test_energy_cost_model():
    model = EnergyAndCostModel()
    res = model.evaluate_architectures_energy_cost()
    bitsliced = next(a for a in res if "Bitsliced" in a["architecture"])
    scalar = next(a for a in res if "Scalar Baseline" in a["architecture"])
    # Bitsliced achieves > 50x lower energy than scalar baseline
    assert scalar["energy_nJ_per_hash"] / bitsliced["energy_nJ_per_hash"] > 50.0
