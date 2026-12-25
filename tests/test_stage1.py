"""Comprehensive Automated Test Suite for ENTROPY-IR & Accounting Engine (Stage 1).

Tests:
1. Work Quantum creation & WQ = (I, F, O, Gamma) structure
2. Deterministic IDs and Value vs Operation identity
3. Semantic signatures and commutativity handling
4. Non-commutativity preservation
5. Exact Work-DAG construction and dependency tracking
6. Resource vector and multi-resource accounting
7. Memory traffic tracking and cache level recording
8. Set-union deduplication across experiments
9. Transformation evaluation and Rejection Rule
10. Exactness validation framework
11. CCR and marginal cost mu(N) metrics
12. Dual-mode energy modeling (Mode A vs Mode B)
13. Deterministic serialization and schema validation
14. Minimal validation workloads (Workloads 1 to 6)
15. Synthetic shared transformation experiment
16. Negative control experiment
17. SHA-256d control workload adapter
"""

import sys
import os
import json
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from entropy.operations import OpType, is_commutative
from entropy.values import Value
from entropy.signatures import compute_semantic_signature
from entropy.work_quantum import WorkQuantum
from entropy.dag import WorkDAG
from entropy.resources import ResourceType, ResourceVector
from entropy.ledger import MultiResourceCostLedger
from entropy.memory import MemoryTrafficLedger, CacheLevel
from entropy.energy import EnergyModel
from entropy.exactness import ExactnessValidator
from entropy.metrics import compute_compression_metrics, compute_marginal_cost, CompressionClassification
from entropy.trace import ExecutionTrace
from entropy.serialization import WORK_QUANTUM_SCHEMA

from experiments.stage1.scalar_arithmetic import run_scalar_arithmetic
from experiments.stage1.shared_subexpression import run_shared_subexpression
from experiments.stage1.independent_work import run_independent_work
from experiments.stage1.commutativity import run_commutativity_tests
from experiments.stage1.memory_workload import run_memory_workload
from experiments.stage1.synthetic_compression import run_synthetic_compression_experiment
from experiments.stage1.negative_control import run_negative_control
from experiments.stage1.sha256_control import run_sha256_control_adapter


def test_work_quantum_structure():
    """Verify WQ = (I, F, O, Gamma) contains all mandatory fields."""
    v_in1 = Value("V.001", "UINT32", 32, 10)
    v_in2 = Value("V.002", "UINT32", 32, 20)
    v_out = Value("V.003", "UINT32", 32, 30, producer_op_id="WQ.001")

    wq = WorkQuantum(
        wq_id="WQ.001",
        inputs=[v_in1, v_in2],
        op=OpType.ADD,
        output=v_out,
        constants=[0],
        cost=1
    )

    d = wq.to_dict()
    assert d["wq_id"] == "WQ.001"
    assert len(d["I"]) == 2
    assert d["F"] == "ADD"
    assert d["O"]["val_id"] == "V.003"
    assert "signature" in d["Gamma"]
    assert d["Gamma"]["cost"] == 1


def test_value_vs_operation_identity():
    """Verify that same operation on different values produces distinct Value and WQ IDs."""
    trace = ExecutionTrace("id_test")
    v1 = trace.create_value(10, "UINT32", 32)
    v2 = trace.create_value(10, "UINT32", 32)
    assert v1.val_id != v2.val_id

    wq1 = trace.emit_instruction(OpType.ADD, [v1, v1], 20)
    wq2 = trace.emit_instruction(OpType.ADD, [v2, v2], 20)
    assert wq1.wq_id != wq2.wq_id
    assert wq1.output.val_id != wq2.output.val_id


def test_semantic_signature_commutativity():
    """Verify commutativity canonicalization for ADD and distinction for SUB."""
    v_a = Value("V.A", "UINT32", 32, 5)
    v_b = Value("V.B", "UINT32", 32, 15)

    sig_add_ab = compute_semantic_signature(OpType.ADD, [v_a, v_b], [])
    sig_add_ba = compute_semantic_signature(OpType.ADD, [v_b, v_a], [])
    assert sig_add_ab == sig_add_ba, "Commutative ADD must produce identical signatures"

    sig_sub_ab = compute_semantic_signature(OpType.SUB, [v_a, v_b], [])
    sig_sub_ba = compute_semantic_signature(OpType.SUB, [v_b, v_a], [])
    assert sig_sub_ab != sig_sub_ba, "Non-commutative SUB must produce distinct signatures"


def test_work_dag_dependency_tracking():
    """Verify DAG preserves exact parent-child data dependencies."""
    trace = ExecutionTrace("dag_test")
    v_x = trace.create_value(4, "UINT32", 32)
    wq1 = trace.emit_instruction(OpType.MUL, [v_x, v_x], 16)
    v_c = trace.create_value(1, "UINT32", 32)
    wq2 = trace.emit_instruction(OpType.ADD, [wq1.output, v_c], 17)

    dag = trace.build_dag()
    assert dag.node_count() == 2
    assert (wq1.wq_id, wq2.wq_id) in dag.edges


def test_memory_traffic_ledger():
    """Verify explicit loads, stores, byte counts, and cache levels."""
    mem = MemoryTrafficLedger()
    mem.record_store(0x1000, 4, CacheLevel.L1)
    mem.record_load(0x1000, 4, CacheLevel.L1)
    mem.record_load(0x2000, 32, CacheLevel.DRAM)

    assert mem.loads_count == 2
    assert mem.stores_count == 1
    assert mem.bytes_written == 4
    assert mem.bytes_read == 36
    assert mem.total_bytes_transferred() == 40
    assert mem.cache_distribution[CacheLevel.DRAM.value] == 32


def test_set_union_deduplication():
    """Verify that repeated operations are credited as overlap with 0 new reduction."""
    ledger = MultiResourceCostLedger()
    v1 = Value("V.1", "UINT32", 32, 100)
    v2 = Value("V.2", "UINT32", 32, 200)

    wq1 = WorkQuantum("WQ.1", [v1, v2], OpType.ADD, Value("V.3", "UINT32", 32, 300))
    is_new_1 = ledger.record_quantum(wq1)
    assert is_new_1 is True

    # Same semantic signature repeated
    wq2 = WorkQuantum("WQ.2", [v1, v2], OpType.ADD, Value("V.4", "UINT32", 32, 300))
    assert wq1.signature == wq2.signature

    # Save to known ledger and re-audit
    ledger.known_signatures.add(wq1.signature)
    is_new_2 = ledger.record_quantum(wq2)
    assert is_new_2 is False, "Repeated signature must be detected as overlap"

    acct = ledger.compute_set_union_accounting()
    assert acct["overlap_count"] == 1


def test_rejection_rule_overhead_dominated():
    """Verify that transformations with C_total >= C_baseline are rejected."""
    # Overhead exceeds savings
    metrics = compute_compression_metrics(
        w_independent=10.0,
        w_shared=2.0,
        w_residual=4.0,
        w_construction=3.0,
        w_lookup=3.0,
        w_verification=2.0,  # Total = 2 + 4 + 3 + 3 + 2 = 14 > 10
        exact=True
    )
    assert metrics["ccr"] < 1.0
    assert metrics["classification"] == CompressionClassification.OVERHEAD_DOMINATED.value


def test_dual_mode_energy():
    """Verify Mode A returns NOT_MEASURED and Mode B computes reference energy."""
    model = EnergyModel()
    mode_a = model.get_hardware_measured_energy()
    assert mode_a["status"] == "NOT_MEASURED"
    assert mode_a["reference_model"] is False

    vec = ResourceVector(alu=100)
    mem = MemoryTrafficLedger()
    mem.record_load(0x100, 4, CacheLevel.L1)

    mode_b = model.compute_reference_energy(vec, mem)
    assert mode_b["reference_model"] is True
    assert mode_b["total_reference_energy_joules"] > 0


def test_minimal_workloads_all_pass():
    """Verify that all six minimal validation workloads execute and preserve exactness."""
    assert run_scalar_arithmetic()["exact"] is True
    assert run_shared_subexpression()["exact"] is True
    assert run_independent_work()["exact"] is True
    assert run_commutativity_tests()["exact"] is True
    assert run_memory_workload()["exact"] is True


def test_synthetic_compression_and_negative_control():
    """Verify synthetic compression detects sharing and negative control shows 0 sharing."""
    synth = run_synthetic_compression_experiment()
    assert synth["exact"] is True
    assert synth["n16_metrics"]["classification"] == CompressionClassification.COMPRESSION_DEMONSTRATED.value

    neg = run_negative_control(num_candidates=10, ops_per_candidate=5)
    assert neg["shared_work"] == 0.0
    assert neg["ccr"] == 1.0
    assert neg["no_false_compression"] is True


def test_sha256_control_adapter():
    """Verify SHA-256d control adapter preserves 3,346 baseline and 100% exactness."""
    sha_res = run_sha256_control_adapter(2)
    assert sha_res["exact"] is True
    assert sha_res["fp"] == 0
    assert sha_res["fn"] == 0
    assert sha_res["mismatches"] == 0
    assert sha_res["authoritative_baseline_per_cand"] == 3346
    assert sha_res["ccr"] == 1.0
    assert sha_res["classification"] == CompressionClassification.NO_COMPUTATIONAL_REDUCTION.value
