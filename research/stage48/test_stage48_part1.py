"""Focused Stage 48 Part 1 exactness and differential-operator tests."""

from __future__ import annotations

from research.stage48.part1.algebraic_operator_discovery import (
    REQUIRED_N_VALUES,
    _evaluate_fitted_operator,
    run_stage48_part1,
)


def test_required_deterministic_candidate_sizes():
    assert REQUIRED_N_VALUES == [16, 64, 256, 1024]


def test_exact_pairwise_differential_operators_reconstruct_states():
    result = run_stage48_part1(n_values=[16])
    case = result["benchmark_cases"][0]
    families = case["operator_families"]
    assert families["pairwise_exact_xor_delta"]["exact"] is True
    assert families["pairwise_exact_xor_delta"]["state_mismatches"] == 0
    assert families["pairwise_exact_modular_add_delta"]["exact"] is True
    assert families["pairwise_exact_modular_add_delta"]["state_mismatches"] == 0
    assert families["trace_state_reconstruction_mismatches"] == 0


def test_fitted_operator_supports_identity_expression():
    outputs, work = _evaluate_fitted_operator([10, 20], [{"expression": "identity:1"}])
    assert outputs == [20]
    assert work == 1


def test_reused_operator_and_carry_failures_are_measured():
    result = run_stage48_part1(n_values=[16])
    case = result["benchmark_cases"][0]
    families = case["operator_families"]
    assert families["reusable_first_pair_xor_delta"]["state_mismatches_before_correction"] > 0
    assert families["reusable_first_pair_modular_add_delta"]["state_mismatches_before_correction"] > 0
    assert all(
        pair["reused_xor_operator_mismatches_after_correction"] == 0
        for pair in families["pair_records"]
    )
    assert families["reusable_first_pair_xor_delta"]["exact_after_correction"] is True
    assert families["reusable_first_pair_modular_add_delta"]["exact_after_correction"] is True
    assert families["reusable_message_schedule_xor_delta"]["exact_after_correction"] is True
    assert families["carry_differential_analysis"]["round"]["xor_linearization_failures"] > 0
    assert families["carry_differential_analysis"]["round"]["modular_add_delta_failures"] == 0


def test_full_requested_run_is_exact_and_does_not_claim_savings():
    result = run_stage48_part1()
    assert [case["N"] for case in result["benchmark_cases"]] == REQUIRED_N_VALUES
    aggregate = result["aggregate"]
    assert aggregate["state_mismatches"] == 0
    assert aggregate["digest_mismatches"] == 0
    assert aggregate["FP"] == 0
    assert aggregate["FN"] == 0
    assert aggregate["exact"] is True
    assert aggregate["sha256_operations_eliminated"] == 0
    assert aggregate["work_saved_vs_same_model_baseline"] < 0
