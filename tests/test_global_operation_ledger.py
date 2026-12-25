"""Automated Test Suite for Global Operation Ledger and Anti-Double-Counting System.

Covers all 10 mandatory test categories from Section 16:
1. duplicate claim (within same stage or subsequent claim)
2. cross-stage overlap (two stages claiming same operations)
3. triple overlap (three stages claiming overlapping sets)
4. unknown operation rejection (fail-closed behavior)
5. baseline-integrated stage (provenance tracking with zero additional reduction)
6. unique union calculation (S_unique = Union(S_i))
7. weighted operation accounting (reconciliation of weighted costs)
8. deterministic operation IDs (consistent semantic naming)
9. future-stage duplicate protection (blocking hypothetical Stage 17/18 from re-claiming)
10. final baseline reconciliation (3,472 -> 3,346, exactly 126 saved)
"""

import pytest
import os
import json
from combined_audit.global_operation_ledger import (
    GlobalOperationLedger, StageStatus, AuditFailureException
)
from combined_audit.execute_no_overlap_audit import (
    build_stage10_provenance_operations,
    build_stage13_claimed_operations,
    build_stage14_claimed_operations,
    run_full_audit
)


@pytest.fixture
def clean_ledger():
    """Returns a freshly initialized ledger with 3,472 baseline operations."""
    return GlobalOperationLedger()


def test_10_final_baseline_reconciliation(clean_ledger):
    """Test 10: Final baseline reconciliation must match 3,472 ops."""
    assert clean_ledger.baseline_count == 3472
    assert len(clean_ledger.baseline_ops) == 3472
    total_cost = sum(op.baseline_cost for op in clean_ledger.baseline_ops.values())
    assert total_cost == 3472


def test_08_deterministic_operation_ids(clean_ledger):
    """Test 8: Deterministic semantic operation IDs."""
    sample_ids = [
        "SHA256D.HASH1.SCHEDULE.W18.SIGMA0.ROTR7",
        "SHA256D.HASH1.ROUND3.T1.ADD_W3",
        "SHA256D.HASH2.ROUND60.T1.ADD_K",
        "SHA256D.HASH2.SCHEDULE.W16.ADD"
    ]
    for op_id in sample_ids:
        assert op_id in clean_ledger.baseline_ops
        op = clean_ledger.baseline_ops[op_id]
        assert op.operation_id == op_id
        assert op.baseline_cost == 1


def test_04_unknown_operation_rejection(clean_ledger):
    """Test 4: Unknown operations must fail closed with AuditFailureException."""
    invalid_ids = ["SHA256D.HASH1.NONEXISTENT_OP_9999", "INVALID_OP_ID"]
    with pytest.raises(AuditFailureException):
        clean_ledger.claim_operations("StageX", invalid_ids)


def test_01_duplicate_claim(clean_ledger):
    """Test 1: Duplicate claims within the same stage or across submissions."""
    op_ids = [
        "SHA256D.HASH1.SCHEDULE.W18.SIGMA0.ROTR7",
        "SHA256D.HASH1.SCHEDULE.W18.SIGMA0.ROTR18"
    ]
    summary1 = clean_ledger.claim_operations("StageA", op_ids)
    assert summary1.unique_new_count == 2
    assert summary1.overlap_count == 0

    # Submitting same IDs again under StageA
    summary2 = clean_ledger.claim_operations("StageA", op_ids)
    assert summary2.unique_new_count == 0
    assert summary2.overlap_count == 2


def test_02_cross_stage_overlap(clean_ledger):
    """Test 2: Two stages claiming overlapping operation sets."""
    op_a = "SHA256D.HASH1.SCHEDULE.W18.SIGMA0.ROTR7"
    op_b = "SHA256D.HASH1.SCHEDULE.W18.SIGMA0.ROTR18"
    op_c = "SHA256D.HASH1.SCHEDULE.W18.SIGMA0.SHR3"

    # Stage A claims [A, B]
    s_a = clean_ledger.claim_operations("StageA", [op_a, op_b])
    assert s_a.unique_new_count == 2
    assert s_a.overlap_count == 0

    # Stage B claims [B, C] (B is overlap, C is new)
    s_b = clean_ledger.claim_operations("StageB", [op_b, op_c])
    assert s_b.unique_new_count == 1
    assert s_b.overlap_count == 1

    reconcil = clean_ledger.calculate_set_reconciliation()
    assert reconcil["total_unique_eliminated"] == 3  # A, B, C
    assert reconcil["final_effective_operations"] == 3472 - 3


def test_03_triple_overlap(clean_ledger):
    """Test 3: Triple overlap across three stages."""
    op_shared = "SHA256D.HASH1.SCHEDULE.W18.SIGMA0.ROTR7"
    op_1 = "SHA256D.HASH1.SCHEDULE.W18.SIGMA0.ROTR18"
    op_2 = "SHA256D.HASH1.SCHEDULE.W18.SIGMA0.SHR3"
    op_3 = "SHA256D.HASH1.SCHEDULE.W18.SIGMA0.XOR1"

    s1 = clean_ledger.claim_operations("Stage1", [op_shared, op_1])
    s2 = clean_ledger.claim_operations("Stage2", [op_shared, op_2])
    s3 = clean_ledger.claim_operations("Stage3", [op_shared, op_3])

    assert s1.unique_new_count == 2
    assert s2.unique_new_count == 1
    assert s3.unique_new_count == 1

    reconcil = clean_ledger.calculate_set_reconciliation()
    assert reconcil["total_unique_eliminated"] == 4  # shared, 1, 2, 3
    # Triple overlap between Stage1, Stage2, Stage3
    triple = (
        clean_ledger.stage_operation_sets["Stage1"]
        & clean_ledger.stage_operation_sets["Stage2"]
        & clean_ledger.stage_operation_sets["Stage3"]
    )
    assert len(triple) == 1
    assert op_shared in triple


def test_05_baseline_integrated_stage(clean_ledger):
    """Test 5: Baseline-integrated stage must record provenance but provide 0 additional savings."""
    p_ops = build_stage10_provenance_operations()
    clean_ledger.register_provenance_operations(p_ops)

    p_ids = [x["operation_id"] for x in p_ops]
    s10 = clean_ledger.claim_operations("Stage10", p_ids, stage_status=StageStatus.BASELINE_INTEGRATED)

    assert s10.claimed_count == 384
    assert s10.unique_new_count == 0  # 0 additional savings relative to 3,472 baseline
    assert s10.stage_status == StageStatus.BASELINE_INTEGRATED

    reconcil = clean_ledger.calculate_set_reconciliation()
    assert reconcil["total_unique_eliminated"] == 0
    assert reconcil["final_effective_operations"] == 3472


def test_06_unique_union_calculation(clean_ledger):
    """Test 6: Unique union calculation (S_unique = Union S_i)."""
    p_ops = build_stage10_provenance_operations()
    clean_ledger.register_provenance_operations(p_ops)

    # Claim Stage 10 (Baseline-integrated)
    clean_ledger.claim_operations("Stage10", [x["operation_id"] for x in p_ops], stage_status=StageStatus.BASELINE_INTEGRATED)

    # Claim Stage 13 (105 ops)
    s13_ids = build_stage13_claimed_operations(clean_ledger.baseline_ops)
    s13 = clean_ledger.claim_operations("Stage13", s13_ids, stage_status=StageStatus.ACTIVE_FOR_REDUCTION)
    assert s13.unique_new_count == 105

    # Claim Stage 14 (96 ops, 75 overlap)
    s14_ids = build_stage14_claimed_operations(p_ops, clean_ledger.baseline_ops)
    s14 = clean_ledger.claim_operations("Stage14", s14_ids, stage_status=StageStatus.ACTIVE_FOR_REDUCTION)
    assert s14.unique_new_count == 21
    assert s14.overlap_count == 75

    reconcil = clean_ledger.calculate_set_reconciliation()
    assert reconcil["total_unique_eliminated"] == 126
    assert reconcil["final_effective_operations"] == 3346


def test_07_weighted_operation_accounting(clean_ledger):
    """Test 7: Weighted operation accounting matches sum of baseline costs."""
    total_cost = sum(op.baseline_cost for op in clean_ledger.baseline_ops.values())
    assert total_cost == 3472


def test_09_future_stage_duplicate_protection(clean_ledger):
    """Test 9: Future stage attempting to re-claim already eliminated operations gets zero credit."""
    p_ops = build_stage10_provenance_operations()
    clean_ledger.register_provenance_operations(p_ops)

    clean_ledger.claim_operations("Stage10", [x["operation_id"] for x in p_ops], stage_status=StageStatus.BASELINE_INTEGRATED)
    clean_ledger.claim_operations("Stage13", build_stage13_claimed_operations(clean_ledger.baseline_ops), stage_status=StageStatus.ACTIVE_FOR_REDUCTION)
    clean_ledger.claim_operations("Stage14", build_stage14_claimed_operations(p_ops, clean_ledger.baseline_ops), stage_status=StageStatus.ACTIVE_FOR_REDUCTION)

    # Hypothetical future stage attempts to claim operations from Stage 13 and Stage 14
    s13_subset = build_stage13_claimed_operations(clean_ledger.baseline_ops)[:10]
    future_claim = clean_ledger.claim_operations("Stage17", s13_subset, stage_status=StageStatus.ACTIVE_FOR_REDUCTION)

    assert future_claim.unique_new_count == 0
    assert future_claim.overlap_count == 10

    # Ensure total unique eliminated remains strictly 126
    reconcil = clean_ledger.calculate_set_reconciliation()
    assert reconcil["total_unique_eliminated"] == 126
    assert reconcil["final_effective_operations"] == 3346


def test_end_to_end_audit_execution():
    """Runs the master audit and verifies the output data structure."""
    result = run_full_audit()
    assert result["audit_passed"] is True
    assert result["baseline"] == 3472
    assert result["total_unique_eliminated"] == 126
    assert result["final_effective_operations"] == 3346
    assert result["stage14_overlap_with_stage10"] == 75
    assert result["stage13_unique"] == 105
    assert result["stage14_unique"] == 21
