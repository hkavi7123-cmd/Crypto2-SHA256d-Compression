"""Test suite for Stage 59 Part 1: Residual Operator Compression (ROC).

Verifies exactness, equivalence levels (R0, R1, R2, R3), scaling alphas,
and falsification audit for Stage 59 Part 1.
"""

from __future__ import annotations

import pytest

from research.stage59.part1.stage59_part1_roc import (
    BATCH_SIZES,
    SIX_REAL_HEADERS_HEX,
    evaluate_roc_batch_size,
    fit_log_log_scaling_alpha,
    run_stage59_part1_roc,
)


def test_stage59_part1_headers_and_batch_sizes():
    """Verify that Stage 59 Part 1 tests 6 real Bitcoin headers and batch sizes up to N=4096."""
    assert len(SIX_REAL_HEADERS_HEX) == 6
    assert BATCH_SIZES == [16, 64, 256, 1024, 4096]


def test_stage59_part1_batch_evaluation_n16():
    """Test ROC evaluation for batch size N=16."""
    header_fixtures = []
    from research.stage51.part1.nonce_cube_anf_test import bits_to_target
    for idx, hex_str in enumerate(SIX_REAL_HEADERS_HEX):
        full_hdr = bytes.fromhex(hex_str)
        hdr76 = full_hdr[:76]
        bits = int.from_bytes(hdr76[72:76], "little", signed=False)
        target = bits_to_target(bits)
        orig_nonce = int.from_bytes(full_hdr[76:80], "little", signed=False)
        header_fixtures.append({
            "name": f"header_{idx}",
            "header76_hex": hdr76.hex(),
            "compact_bits": bits,
            "target_int": target,
            "original_nonce": orig_nonce,
        })

    res = evaluate_roc_batch_size(16, header_fixtures)

    assert res["batch_size"] == 16
    assert res["total_candidates"] == 96  # 6 headers * 16 nonces
    assert res["R0_raw_residuals"] == 96
    assert res["R1_exact_residual_classes"] == 96
    assert res["R2_exact_transition_classes"] == 96
    assert res["R3_exact_meta_transition_classes"] == 96
    assert res["largest_class_R1"] == 1
    assert res["largest_class_R2"] == 1
    assert res["largest_class_R3"] == 1
    assert res["reusable_residuals"] == 0
    assert res["reusable_transitions"] == 0
    assert res["reusable_meta_transitions"] == 0
    assert res["Operational_Amplification_Factor_OAF"] == pytest.approx(1.0, abs=1e-5)
    assert res["exactness"] is True
    assert res["reconstruction_mismatches"] == 0
    assert res["state_mismatches"] == 0
    assert res["digest_mismatches"] == 0
    assert res["predicate_mismatches"] == 0
    assert res["FP"] == 0
    assert res["FN"] == 0


def test_stage59_part1_scaling_alpha_fit():
    """Test log-log linear regression power-law scaling alpha fitting."""
    x_vals = [16, 64, 256, 1024, 4096]
    y_vals = [16, 64, 256, 1024, 4096]
    alpha = fit_log_log_scaling_alpha(x_vals, y_vals)
    assert alpha == pytest.approx(1.0, abs=1e-5)


def test_stage59_part1_full_run_and_falsification():
    """Test full Stage 59 Part 1 ROC execution and verify exactness and falsification report."""
    results = run_stage59_part1_roc()

    agg = results["aggregate"]
    assert agg["total_candidate_evaluations"] == (6 * sum(BATCH_SIZES))
    assert agg["exactness"] is True
    assert agg["total_reconstruction_mismatches"] == 0
    assert agg["total_state_mismatches"] == 0
    assert agg["total_digest_mismatches"] == 0
    assert agg["total_predicate_mismatches"] == 0
    assert agg["total_FP"] == 0
    assert agg["total_FN"] == 0

    # Verify scaling alphas are ~ 1.0 (linear scaling)
    assert agg["scaling_alpha_1_fitted"] == pytest.approx(1.0, abs=1e-3)
    assert agg["scaling_alpha_2_fitted"] == pytest.approx(1.0, abs=1e-3)
    assert agg["scaling_alpha_3_fitted"] == pytest.approx(1.0, abs=1e-3)

    # Verify OAF is ~ 1.0
    assert agg["average_OAF"] == pytest.approx(1.0, abs=1e-4)

    # Verify ROC hypothesis falsification
    assert agg["overall_roc_hypothesis_supported"] is False
    assert "FALSIFIED" in results["falsification_report"]
