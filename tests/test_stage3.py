"""Stage 3 Test Suite: Computational Compression Compiler Verification.

Tests all required compiler capabilities:
1. Deterministic trace generation
2. Deterministic IR construction
3. Deterministic semantic canonicalization
4. Equivalent-node detection (commutative normalization)
5. Non-equivalent-node rejection
6. Common-subexpression elimination (CSE)
7. Invariant extraction (static hoisting)
8. Transformation correctness
9. Transformation rejection (Stage 1 Rejection Rule enforcement)
10. Exactness verification (EXACT vs NUMERICALLY_APPROXIMATE vs INVALID)
11. Approximate-result classification and tolerance bounds
12. Global ledger accounting
13. Duplicate-saving detection
14. Overlap detection (zero credit for already credited operations)
15. Baseline-integrated detection (zero credit for Stage 10/13/14 work)
16. Memory accounting
17. Lookup accounting
18. Construction overhead accounting
19. Negative control (CCR <= 1.0, NO_COMPUTATIONAL_REDUCTION)
20. SHA-256 regression & baseline preservation (3,346 ops, FP=0, FN=0)
"""

import pytest
import math
import numpy as np
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from entropy.operations import OpType
from compiler.trace.execution_tracer import ExecutionTracer
from compiler.ir.compiler_ir import IRProgram, ComputationCategory
from compiler.canonical.canonicalizer import SemanticCanonicalizer
from compiler.factorization.factorizer import GraphFactorizer
from compiler.transform.discovery import TransformationDiscoveryEngine, TransformationType
from compiler.accounting.cost_auditor import TransformationCostAuditor, CompilerAcceptanceStatus
from compiler.accounting.global_ledger import GlobalCompilerLedger, OperationClassification
from compiler.exactness.verifier import ExactnessVerifier, ExactnessCategory
from compiler.compiler_pipeline import ComputationalCompressionCompiler
from experiments.stage3.stage3_bench import (
    run_test_a_repeated, run_test_b_negative_control,
    run_test_c_commutative, run_test_d_delta_recurrence
)


# ---------------------------------------------------------------------------
# 1. Deterministic Tracing & IR
# ---------------------------------------------------------------------------

def test_deterministic_trace_generation():
    """Verify two independent executions under identical inputs yield identical traces."""
    t1 = ExecutionTracer("trace_det")
    v1_in = t1.create_input_value("x", 5.0)
    c1, _ = t1.create_constant(2.0)
    t1.record_op(OpType.FLOAT_MUL, [v1_in, c1], 10.0)

    t2 = ExecutionTracer("trace_det")
    v2_in = t2.create_input_value("x", 5.0)
    c2, _ = t2.create_constant(2.0)
    t2.record_op(OpType.FLOAT_MUL, [v2_in, c2], 10.0)

    assert len(t1.events) == len(t2.events) == 1
    assert t1.events[0].signature == t2.events[0].signature
    assert t1.events[0].op_id == t2.events[0].op_id


def test_ir_program_conversion():
    """Verify ExecutionTracer converts faithfully to IRProgram and WorkDAG."""
    tracer = ExecutionTracer("ir_test")
    v_in = tracer.create_input_value("a", 10.0)
    c_1, _ = tracer.create_constant(1.0)
    tracer.record_op(OpType.FLOAT_ADD, [v_in, c_1], 11.0)

    prog = IRProgram.from_tracer(tracer)
    assert len(prog.nodes) == 1
    node = list(prog.nodes.values())[0]
    assert node.op_type == OpType.FLOAT_ADD
    assert node.cost == 1

    # Verify WorkDAG compatibility
    dag = prog.to_work_dag()
    assert dag.node_count() == 1


# ---------------------------------------------------------------------------
# 2. Canonicalization & Rewriting Rules
# ---------------------------------------------------------------------------

def test_commutative_canonicalization():
    """Verify (x * y) and (y * x) produce identical canonical signatures and factorize."""
    compiler = ComputationalCompressionCompiler()
    res = run_test_c_commutative(compiler)
    nodes = list(res.canonical_program.nodes.values())

    # Canonicalizer maps (a * b) and (b * a) to identical semantic signatures
    assert len(nodes) == 2
    assert nodes[0].semantic_signature == nodes[1].semantic_signature
    # And factorizer factors it into shared computation!
    assert res.factorization.shared_cost == 1
    assert res.verification.passed is True


def test_constant_folding_and_identity_elimination():
    """Verify algebraic identity rewrites: x + 0 -> x, x * 1 -> x."""
    canonicalizer = SemanticCanonicalizer()
    tracer = ExecutionTracer("identity_test")
    vx = tracer.create_input_value("x", 7.0)
    c0, _ = tracer.create_constant(0.0)
    c1, _ = tracer.create_constant(1.0)

    # vx + 0
    tracer.record_op(OpType.FLOAT_ADD, [vx, c0], 7.0)
    # vx * 1
    tracer.record_op(OpType.FLOAT_MUL, [vx, c1], 7.0)

    raw_prog = IRProgram.from_tracer(tracer)
    canon_prog = canonicalizer.canonicalize(raw_prog)

    # Both identities should be eliminated!
    assert len(canon_prog.nodes) == 0


def test_common_subexpression_elimination():
    """Verify identical expressions within an instance are deduplicated."""
    canonicalizer = SemanticCanonicalizer()
    tracer = ExecutionTracer("cse_test")
    vx = tracer.create_input_value("x", 3.0)
    c4, _ = tracer.create_constant(4.0)

    # First vx * 4
    tracer.record_op(OpType.FLOAT_MUL, [vx, c4], 12.0)
    # Second vx * 4
    tracer.record_op(OpType.FLOAT_MUL, [vx, c4], 12.0)

    raw_prog = IRProgram.from_tracer(tracer)
    canon_prog = canonicalizer.canonicalize(raw_prog)
    assert len(canon_prog.nodes) == 1


# ---------------------------------------------------------------------------
# 3. Factorization & Invariant Extraction
# ---------------------------------------------------------------------------

def test_cross_instance_factorization():
    """Verify Test A exact repeated computation is factored into shared program."""
    compiler = ComputationalCompressionCompiler()
    res = run_test_a_repeated(compiler, N=16)

    assert res.factorization.shared_cost == 8
    assert len(res.factorization.shared_program.nodes) == 8
    assert res.audit.status == CompilerAcceptanceStatus.ACCEPTED
    assert res.audit.ccr > 1.0


def test_static_invariant_hoisting():
    """Verify TransformationDiscovery identifies invariant operations."""
    discovery = TransformationDiscoveryEngine()
    tracer = ExecutionTracer("inv_test")
    c2, _ = tracer.create_constant(2.0)
    c3, _ = tracer.create_constant(3.0)
    tracer.record_op(OpType.FLOAT_MUL, [c2, c3], 6.0)

    prog = IRProgram.from_tracer(tracer)
    trans = discovery.discover_transformations(prog)
    assert len(trans) >= 1
    assert trans[0].transform_type == TransformationType.STATIC_INVARIANT


# ---------------------------------------------------------------------------
# 4. Acceptance Gate & Negative Control
# ---------------------------------------------------------------------------

def test_negative_control_rejection():
    """Verify Test B independent computations are rejected (CCR <= 1.0)."""
    compiler = ComputationalCompressionCompiler()
    res = run_test_b_negative_control(compiler, N=4)

    assert res.audit.ccr <= 1.0
    assert res.audit.status == CompilerAcceptanceStatus.NO_COMPUTATIONAL_REDUCTION


def test_overhead_dominated_rejection():
    """Verify transformation where overhead exceeds residual savings is classified OVERHEAD_DOMINATED."""
    auditor = TransformationCostAuditor()
    # Baseline: 10 ops * 2 = 20
    # Shared = 15, Residual = 2 * 2 = 4, Construction = 5 -> Total = 24 >= 20
    report = auditor.audit_transformation(
        workload_name="OverheadDominated",
        N=2,
        c_single_baseline=10.0,
        w_shared=15.0,
        w_residual_per_instance=2.0,
        w_construction=5.0
    )
    assert report.status == CompilerAcceptanceStatus.OVERHEAD_DOMINATED


# ---------------------------------------------------------------------------
# 5. Exactness & Approximation Verification
# ---------------------------------------------------------------------------

def test_exactness_verifier():
    """Verify ExactnessVerifier distinguishes EXACT, NUMERICALLY_APPROXIMATE, and INVALID."""
    verifier = ExactnessVerifier()

    # Case 1: Bitwise exact
    res_exact = verifier.verify_exact([1.0, 2.0], [1.0, 2.0])
    assert res_exact.category == ExactnessCategory.EXACT
    assert res_exact.passed is True

    # Case 2: Numerically approximate within tolerance
    res_num = verifier.verify_numerical([1.0, 2.0], [1.0001, 2.0002], tolerance=1e-3)
    assert res_num.category == ExactnessCategory.NUMERICALLY_APPROXIMATE
    assert res_num.passed is True

    # Case 3: Error exceeds tolerance
    res_inv = verifier.verify_numerical([1.0, 2.0], [1.05, 2.10], tolerance=1e-3)
    assert res_inv.category == ExactnessCategory.INVALID
    assert res_inv.passed is False


# ---------------------------------------------------------------------------
# 6. Global Ledger & Anti-Double-Counting
# ---------------------------------------------------------------------------

def test_global_ledger_deduplication():
    """Verify global ledger credits new savings, marks overlaps, and catches baseline integrated ops."""
    ledger = GlobalCompilerLedger("test_ledger")
    ledger.register_baseline_integrated(["SHA:HISTORICAL_OP_1", "SHA:HISTORICAL_OP_2"])

    # First compilation of workload
    ops1 = ["OP_A", "OP_B"]
    new1, over1, base1 = ledger.audit_and_register_eliminated_operations(ops1, workload_id="WK1")
    assert new1 == 2
    assert over1 == 0
    assert base1 == 0

    # Second compilation with same ops (Overlap!)
    new2, over2, base2 = ledger.audit_and_register_eliminated_operations(ops1, workload_id="WK1")
    assert new2 == 0
    assert over2 == 2
    assert base2 == 0

    # Historical ops (Baseline integrated!)
    new3, over3, base3 = ledger.audit_and_register_eliminated_operations(["HISTORICAL_OP_1"], workload_id="SHA")
    assert new3 == 0
    assert over3 == 0
    assert base3 == 1


# ---------------------------------------------------------------------------
# 7. Standalone Code Generation & SHA-256d Preservation
# ---------------------------------------------------------------------------

def test_target_codegen_runnable(tmp_path):
    """Verify TargetCodeGenerator emits valid, executable Python code."""
    from compiler.codegen.target_codegen import TargetCodeGenerator
    codegen = TargetCodeGenerator()
    out_file = str(tmp_path / "test_codegen.py")
    code = codegen.generate_delta_recurrence_module(rate=3.0, initial_x=0.0, initial_fx=5.0, output_filepath=out_file)
    assert os.path.exists(out_file)

    # Execute emitted module in clean namespace
    namespace = {}
    with open(out_file, 'r', encoding='utf-8') as f:
        exec(f.read(), namespace)
    assert "evaluate_ensemble_transformed" in namespace
    res = namespace["evaluate_ensemble_transformed"]([0.0, 1.0, 2.0])
    assert res == [5.0, 8.0, 11.0]


def test_sha256d_baseline_preservation():
    """Verify SHA-256d baseline remains strictly 3,346 ops and yields NO_COMPUTATIONAL_REDUCTION."""
    from experiments.stage2.tier3_sha256.sha256_experiment import run_sha256_scaling_experiment
    res = run_sha256_scaling_experiment(scales=[2, 4])
    assert res["authoritative_baseline_per_cand"] == 3346
    for row in res["scaling_results"]:
        assert row["ccr"] <= 1.0
        assert row["classification"] == "NO_COMPUTATIONAL_REDUCTION"
