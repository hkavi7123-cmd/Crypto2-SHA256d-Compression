"""Unit and Integration Tests for Stage 4 Transformation Cache Engine.

Tests:
  1. Cache creation & deterministic serialization
  2. Cache lookup, hit, and miss semantics
  3. Signature safety & precondition invalidation
  4. Transformation application for Types A, B, C, D, E, F
  5. Exact bitwise and numerical verification rules
  6. Break-even solver (N_break_even, asymptotic CCR, asymptotic mu)
  7. Policy 1 (NEVER_CACHE), Policy 2 (ALWAYS_CACHE), Policy 3 (COST_AWARE), Policy 4 (VERIFIED_COST_AWARE)
  8. Negative control rejection
  9. Cross-instance Work-DAG reuse (Tier 1 & Tier 2)
  10. SHA-256d transition rejection & authoritative 3346 ops baseline preservation
  11. Global ledger deduplication, overlap detection, and baseline-integrated accounting
"""

import pytest
import os
import sys
import json
import hashlib
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from cache.cache_entry import TransformationCacheEntry
from cache.break_even import BreakEvenAnalyzer
from cache.cache_policy import CachePolicy, CacheDecision, PolicyGate
from cache.cache_engine import TransformationCacheEngine, CacheExecutionResult
from cache.ledger_integration import Stage4LedgerAuditor
from cache.transform_types import (
    InvariantReuseTransform,
    ParameterDeltaTransform,
    SharedPrefixTransform,
    TransformationComposition,
    CrossInstanceMultipoleTransform,
    IncrementalTransformation
)
from experiments.stage4.sha256_cache_investigation import SHA256TransitionInvestigator, sha256d_oracle


# ---------------------------------------------------------------------------
# Test 1: Cache Entry Creation & Deterministic Serialization
# ---------------------------------------------------------------------------
def test_cache_entry_creation_and_deterministic_serialization():
    entry1 = InvariantReuseTransform().create_cache_entry(c_single_baseline=9.0)
    entry2 = InvariantReuseTransform().create_cache_entry(c_single_baseline=9.0)

    # Deterministic content and hashes
    assert entry1.transformation_id == entry2.transformation_id
    assert entry1.canonical_hash() == entry2.canonical_hash()

    d = entry1.to_dict()
    assert d["transformation_type"] == "TYPE_A"
    assert "n_break_even" in d["break_even"]

    # Roundtrip from_dict
    entry_rt = TransformationCacheEntry.from_dict(d)
    assert entry_rt.canonical_hash() == entry1.canonical_hash()


# ---------------------------------------------------------------------------
# Test 2: Cache Lookup, Hit, Miss, and Signature Invalidation
# ---------------------------------------------------------------------------
def test_cache_lookup_hit_miss_and_signature_safety():
    engine = TransformationCacheEngine()
    op = InvariantReuseTransform()
    op.construct(x_val=3.0)
    entry = op.create_cache_entry(c_single_baseline=9.0, preconditions={"invariant_state_valid": True})
    engine.register_transformation(entry)

    # 1. Exact Hit
    hit = engine.lookup_transformation(
        transformation_id=entry.transformation_id,
        input_sig=entry.input_signature,
        state_sig=entry.state_signature,
        context={"invariant_state_valid": True}
    )
    assert hit is not None
    assert hit.transformation_id == entry.transformation_id

    # 2. Miss on non-existent ID
    miss_id = engine.lookup_transformation(
        transformation_id="NON_EXISTENT_ID",
        input_sig=entry.input_signature,
        state_sig=entry.state_signature,
        context={"invariant_state_valid": True}
    )
    assert miss_id is None

    # 3. Invalid signature
    bad_sig = engine.lookup_transformation(
        transformation_id=entry.transformation_id,
        input_sig="WRONG_INPUT_SIG",
        state_sig=entry.state_signature,
        context={"invariant_state_valid": True}
    )
    assert bad_sig is None

    # 4. Precondition failure
    bad_context = engine.lookup_transformation(
        transformation_id=entry.transformation_id,
        input_sig=entry.input_signature,
        state_sig=entry.state_signature,
        context={"invariant_state_valid": False}
    )
    assert bad_context is None


# ---------------------------------------------------------------------------
# Test 3: Break-Even Analytical Solver
# ---------------------------------------------------------------------------
def test_break_even_analyzer():
    # Scenario: C(1) = 100, C_construct = 1000, marginal = 10 (lookup=2, apply=8)
    # Savings per query = 100 - 10 = 90
    # Fixed = 1000 => N_break_even = floor(1000 / 90) + 1 = 11 + 1 = 12
    n_be, ccr_inf, mu_inf = BreakEvenAnalyzer.compute_break_even(
        c_single_baseline=100.0,
        c_construction=1000.0,
        c_lookup_per_query=2.0,
        c_application_per_query=8.0,
        c_verification_per_query=0.0
    )
    assert n_be == 12
    assert pytest.approx(ccr_inf, 0.01) == 10.0
    assert pytest.approx(mu_inf, 0.01) == 0.10

    # Economic failure scenario: marginal cost >= baseline => N_break_even = inf
    n_be_bad, ccr_bad, mu_bad = BreakEvenAnalyzer.compute_break_even(
        c_single_baseline=10.0,
        c_construction=50.0,
        c_lookup_per_query=5.0,
        c_application_per_query=10.0  # 15 > 10
    )
    assert n_be_bad == float('inf')
    assert ccr_bad == 0.0
    assert mu_bad == 1.0


# ---------------------------------------------------------------------------
# Test 4: Transformation Types (A through F) Execution and Exactness
# ---------------------------------------------------------------------------
def test_transformation_types_a_through_f():
    # Type A: Invariant
    op_a = InvariantReuseTransform()
    op_a.construct(x_val=5.0)
    out_a, costs_a = op_a.apply(p_val=10.0)
    # (((5*2+3)*4+5)*6+7)*8+9 = (((13)*4+5)*6+7)*8+9 = ((57)*6+7)*8+9 = (349)*8+9 = 2792 + 9 = 2801. 2801 + 10 = 2811
    assert out_a == 2811.0
    ok, err = op_a.verify(out_a, 2811.0)
    assert ok and err == 0.0

    # Type B: Parameter Delta
    op_b = ParameterDeltaTransform()
    op_b.construct(base_x=0.0, base_fx=10.0, rate=2.5)
    out_b, costs_b = op_b.apply(delta=4.0)
    assert out_b == 20.0
    ok, err = op_b.verify(out_b, 20.0)
    assert ok and err <= 1e-12

    # Type C: Shared Prefix
    op_c = SharedPrefixTransform()
    op_c.construct(shared_data=42.0)
    out_c, costs_c = op_c.apply(residual_param=5.0)
    assert out_c == op_c.cached_prefix + 5.0
    ok, err = op_c.verify(out_c, op_c.cached_prefix + 5.0)
    assert ok and err <= 1e-12

    # Type D: Composition
    op_d = TransformationComposition()
    op_d.construct(a1=2.0, b1=3.0, a2=4.0, b2=5.0)
    # T1(x) = 2x + 3, T2(y) = 4y + 5 => T_comp(x) = 4(2x + 3) + 5 = 8x + 17
    out_d, costs_d = op_d.apply(x=10.0)
    assert out_d == 97.0
    ok, err = op_d.verify(out_d, 97.0)
    assert ok and err <= 1e-12

    # Type F: Incremental Welford Update
    op_f = IncrementalTransformation()
    op_f.construct(initial_samples=[2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0])
    (mean_f, var_f), costs_f = op_f.apply(new_val=5.0)
    assert pytest.approx(mean_f, 0.01) == 5.0


# ---------------------------------------------------------------------------
# Test 5: Policy Execution and Cost-Aware Gating
# ---------------------------------------------------------------------------
def test_policy_execution_and_gating():
    engine = TransformationCacheEngine()
    op = InvariantReuseTransform()
    op.construct(x_val=3.0)
    # Single baseline = 9.0, construction = 8.0, marginal = 3.0 => delta = 6.0 => n_break_even = 2

    inputs_1 = [1.0]
    ref_1 = [op.cached_invariant + 1.0]

    # At N=1 (below break even N=2):
    # Policy 1 (NEVER_CACHE) -> Baseline
    r_pol1 = engine.execute_with_policy(CachePolicy.NEVER_CACHE, "TypeA", 1, 9.0, op, inputs_1, ref_1)
    assert r_pol1.decision == CacheDecision.BASELINE_INTEGRATED
    assert r_pol1.c_total_cached == 9.0

    # Policy 2 (ALWAYS_CACHE) -> Forced cache, overhead dominated
    r_pol2 = engine.execute_with_policy(CachePolicy.ALWAYS_CACHE, "TypeA", 1, 9.0, op, inputs_1, ref_1)
    assert r_pol2.c_total_cached > 9.0  # 8 + 1 + 1 + 1 + 1 = 12 > 9
    assert r_pol2.decision == CacheDecision.OVERHEAD_DOMINATED

    # Policy 3 (COST_AWARE) -> Rejects N=1
    r_pol3 = engine.execute_with_policy(CachePolicy.COST_AWARE, "TypeA", 1, 9.0, op, inputs_1, ref_1)
    assert r_pol3.decision == CacheDecision.REJECTED

    # Policy 4 (VERIFIED_COST_AWARE) at N=4 (above break even N=2) -> Accepted!
    inputs_4 = [1.0, 2.0, 3.0, 4.0]
    ref_4 = [op.cached_invariant + p for p in inputs_4]
    r_pol4 = engine.execute_with_policy(CachePolicy.VERIFIED_COST_AWARE, "TypeA", 4, 9.0, op, inputs_4, ref_4)
    assert r_pol4.decision == CacheDecision.ACCEPTED
    assert r_pol4.ccr > 1.0


# ---------------------------------------------------------------------------
# Test 6: Negative Control Rejection
# ---------------------------------------------------------------------------
def test_negative_control_rejection():
    from experiments.stage4.stage4_bench import NegativeControlTransform
    engine = TransformationCacheEngine()
    op_neg = NegativeControlTransform()
    op_neg.construct()

    seeds = [10.0, 20.0, 30.0, 40.0]
    refs = [1.0, 2.0, 3.0, 4.0]

    # Negative control has marginal cost (13) > baseline (10) => n_break_even = inf
    res = engine.execute_with_policy(
        CachePolicy.VERIFIED_COST_AWARE,
        "NegCtrl",
        4,
        10.0,
        op_neg,
        seeds,
        refs
    )
    assert res.decision == CacheDecision.REJECTED
    assert res.c_total_cached == 40.0
    assert res.ccr == 1.0


# ---------------------------------------------------------------------------
# Test 7: SHA-256d Transition Investigation (Zero New Reduction)
# ---------------------------------------------------------------------------
def test_sha256d_transition_investigation():
    investigator = SHA256TransitionInvestigator()
    report = investigator.run_investigation_suite()

    summary = report["summary"]
    assert summary["authoritative_baseline_ops"] == 3346
    assert summary["new_stage4_operations_eliminated"] == 0
    assert summary["linear_shortcut_exact_matches"] == 0
    assert summary["linear_shortcut_invalid_count"] > 0
    assert summary["final_stage4_sha256_classical_cost"] == 3346


# ---------------------------------------------------------------------------
# Test 8: Global Ledger Deduplication & Historical Overlap
# ---------------------------------------------------------------------------
def test_global_ledger_deduplication():
    auditor = Stage4LedgerAuditor("test_ledger")

    # 1. Historical operation must be BASELINE_INTEGRATED with 0 credit
    hist_op = "SHA256:HISTORICAL:STAGE10_MSG_SCHEDULE_PREFIX_0"
    new_c, ov_c, base_c = auditor.audit_batch_eliminations([hist_op], "SHA_TEST")
    assert base_c == 1
    assert new_c == 0

    # 2. Genuinely new operation receives 1 credit
    rec1 = auditor.record_cache_operation("APPLY", "TRANS_TEST", 0, "WorkloadA", is_elimination=True)
    assert rec1["classification"] == "NEW"
    assert rec1["credit"] == 1

    # 3. Duplicate of same operation receives OVERLAP with 0 credit
    rec2 = auditor.record_cache_operation("APPLY", "TRANS_TEST", 0, "WorkloadA", is_elimination=True)
    assert rec2["classification"] == "OVERLAP"
    assert rec2["credit"] == 0


# ---------------------------------------------------------------------------
# Test 9: Cache Cost Accounting Breakdown
# ---------------------------------------------------------------------------
def test_cache_cost_accounting_breakdown():
    engine = TransformationCacheEngine()
    op = InvariantReuseTransform()
    op.construct(x_val=3.0)

    N = 10
    inputs = [float(i) for i in range(N)]
    refs = [op.cached_invariant + float(i) for i in range(N)]

    res = engine.execute_with_policy(
        CachePolicy.ALWAYS_CACHE, "TypeA", N, 9.0, op, inputs, refs
    )
    # Check all cost components are counted
    assert res.c_construction == 8.0
    assert res.c_storage == 1.0
    assert res.c_lookup == N * 1.0
    assert res.c_application == N * 1.0
    assert res.c_verification == N * 1.0
    expected_total = 8.0 + 1.0 + (N * 1.0) + (N * 1.0) + (N * 1.0)
    assert res.c_total_cached == expected_total


# ---------------------------------------------------------------------------
# Test 10: Cross-Instance Multipole Structure Reuse (Tier 1)
# ---------------------------------------------------------------------------
def test_cross_instance_multipole_reuse():
    from experiments.stage2.tier1_nbody.nbody_direct import generate_source_cluster, evaluate_nbody_direct_single
    from experiments.stage2.tier1_nbody.nbody_multipole import ClusterMultipole

    particles = generate_source_cluster(M=32, radius=5.0, seed=123)
    multipole = ClusterMultipole(particles)
    _, c_single = evaluate_nbody_direct_single((50.0, 50.0, 50.0), particles)

    op = CrossInstanceMultipoleTransform()
    op.construct(multipole)

    queries = [(50.0 + i, 50.0, 50.0) for i in range(4)]
    refs = [evaluate_nbody_direct_single(q, particles)[0] for q in queries]

    engine = TransformationCacheEngine()
    res = engine.execute_with_policy(
        CachePolicy.VERIFIED_COST_AWARE, "Tier1_Test", 4, c_single, op, queries, refs,
        context={"min_distance": 50.0, "cluster_radius": 5.0}
    )
    assert res.exactness_class == "NUMERICALLY_APPROXIMATE"
    assert res.error_metric <= 0.015


# ---------------------------------------------------------------------------
# Test 11: Parameter-Delta Transformation (Type B)
# ---------------------------------------------------------------------------
def test_parameter_delta_transformation():
    op = ParameterDeltaTransform()
    op.construct(base_x=0.0, base_fx=10.0, rate=3.0)
    # F(x0 + delta) = 10.0 + 3.0 * delta
    for d in [0.5, 1.0, 2.5, 10.0]:
        val, _ = op.apply(d)
        assert pytest.approx(val, 1e-10) == 10.0 + 3.0 * d


# ---------------------------------------------------------------------------
# Test 12: Incremental Transformation (Type F)
# ---------------------------------------------------------------------------
def test_incremental_transformation_update():
    op = IncrementalTransformation()
    op.construct([10.0, 20.0, 30.0])
    (m1, v1), _ = op.apply(40.0)
    assert pytest.approx(m1, 1e-10) == 25.0


# ---------------------------------------------------------------------------
# Test 13: Transformation Composition (Type D)
# ---------------------------------------------------------------------------
def test_transformation_composition():
    op = TransformationComposition()
    op.construct(a1=1.5, b1=2.0, a2=3.0, b2=4.0)
    # T1(x) = 1.5x + 2, T2(y) = 3y + 4 => T2(T1(x)) = 3(1.5x + 2) + 4 = 4.5x + 10
    val, _ = op.apply(2.0)
    assert pytest.approx(val, 1e-10) == 19.0


# ---------------------------------------------------------------------------
# Test 14: Invalid Transformation Rejection
# ---------------------------------------------------------------------------
def test_invalid_transformation_rejection():
    engine = TransformationCacheEngine()
    op = InvariantReuseTransform()
    op.construct(x_val=3.0)

    # Intentionally corrupt reference output to simulate transformation error
    inputs = [1.0, 2.0]
    corrupted_refs = [999999.0, 888888.0]

    res = engine.execute_with_policy(
        CachePolicy.ALWAYS_CACHE, "TypeA_Bad", 2, 9.0, op, inputs, corrupted_refs
    )
    assert res.decision == CacheDecision.INVALID_TRANSFORMATION


# ---------------------------------------------------------------------------
# Test 15: Manifest Export and Deterministic Reload
# ---------------------------------------------------------------------------
def test_manifest_export_and_deterministic_reload(tmp_path):
    manifest_file = os.path.join(str(tmp_path), "test_manifest.json")
    engine = TransformationCacheEngine(cache_dir=str(tmp_path))

    op_a = InvariantReuseTransform()
    op_a.construct(x_val=1.0)
    entry_a = op_a.create_cache_entry(c_single_baseline=9.0)
    engine.register_transformation(entry_a)

    engine.save_manifest(manifest_file)
    assert os.path.exists(manifest_file)

    with open(manifest_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    assert data["entries_count"] == 1
    assert data["entries"][0]["transformation_id"] == entry_a.transformation_id


# ---------------------------------------------------------------------------
# Test 16: Deterministic Repeatability
# ---------------------------------------------------------------------------
def test_deterministic_repeatability():
    op1 = InvariantReuseTransform()
    op1.construct(x_val=4.0)
    e1 = op1.create_cache_entry(c_single_baseline=9.0)

    op2 = InvariantReuseTransform()
    op2.construct(x_val=4.0)
    e2 = op2.create_cache_entry(c_single_baseline=9.0)

    assert e1.canonical_hash() == e2.canonical_hash()
