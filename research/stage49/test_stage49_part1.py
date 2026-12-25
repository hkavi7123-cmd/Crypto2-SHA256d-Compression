"""Focused exactness tests for Stage 49 Part 1 bidirectional compression."""

from __future__ import annotations

from research.stage49.part1.mitm_compression_discovery import (
    REQUIRED_N_VALUES,
    SPLIT_ROUNDS,
    _backward_to_round,
    _forward_to_round,
    run_stage49_part1,
)
from research.stage44.sha256_engine import prepare_midstate, sha256d_candidate_trace
from stage13.src.baseline.baseline_sha256d import GENESIS_HEADER_76


def test_required_candidate_sizes_and_split_points():
    assert REQUIRED_N_VALUES == [16, 64, 256, 1024]
    assert SPLIT_ROUNDS == [16, 32, 48]


def test_round_32_forward_and_backward_match_canonical_state():
    header76 = GENESIS_HEADER_76
    midstate = prepare_midstate(header76)
    trace = sha256d_candidate_trace(header76, 0, midstate)
    final_state = [int.from_bytes(trace["digest"][index:index + 4], "big") for index in range(0, 32, 4)]
    forward = _forward_to_round([0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A, 0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19], trace["schedule_pass2"], 32)
    backward = _backward_to_round(final_state, [0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A, 0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19], trace["schedule_pass2"], 32)
    assert forward == trace["trace_pass2"][32]
    assert backward == trace["trace_pass2"][32]


def test_requested_runs_reconstruct_all_states_exactly():
    result = run_stage49_part1()
    assert [case["N"] for case in result["benchmark_cases"]] == REQUIRED_N_VALUES
    aggregate = result["aggregate"]
    assert aggregate["forward_middle_state_mismatches"] == 0
    assert aggregate["backward_middle_state_mismatches"] == 0
    assert aggregate["reconstructed_final_state_mismatches"] == 0
    assert aggregate["digest_mismatches"] == 0
    assert aggregate["FP"] == 0
    assert aggregate["FN"] == 0
    assert aggregate["exact"] is True


def test_no_computational_savings_are_claimed_without_eliminated_sha_work():
    result = run_stage49_part1(n_values=[16])
    case = result["benchmark_cases"][0]
    assert case["total_work"] > case["same_model_canonical_baseline_work"]
    assert case["work_saved_vs_canonical_baseline"] < 0