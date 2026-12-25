"""Focused validation for Stage 47 Part 2 early-exit predicate testing."""

from __future__ import annotations

from research.stage47.part2.early_exit_predicate_test import (
    IV,
    _predicate_from_final_state,
    load_part1_artifacts,
    run_early_path,
    run_stage47_part2,
)


def test_early_exit_decisions_follow_finalized_output_words():
    predicate, checked, words = _predicate_from_final_state(IV, [1, 0, 0, 0, 0, 0, 0, 0])
    assert (predicate, checked, words) == (False, 1, [IV[0] + 1 & 0xFFFFFFFF])

    working = [(-IV[0]) & 0xFFFFFFFF, 1, 0, 0, 0, 0, 0, 0]
    predicate, checked, words = _predicate_from_final_state(IV, working)
    assert predicate is False
    assert checked == 2
    assert words == [0, (IV[1] + 1) & 0xFFFFFFFF]

    working = [(-IV[0]) & 0xFFFFFFFF, (-IV[1]) & 0xFFFFFFFF, 0, 0, 0, 0, 0, 0]
    predicate, checked, words = _predicate_from_final_state(IV, working)
    assert (predicate, checked, words) == (True, 2, [0, 0])


def test_part1_artifact_is_the_only_stage_configuration_source():
    artifacts = load_part1_artifacts()
    assert artifacts["N_values"] == [16, 64, 256, 1024]
    assert artifacts["aggregate"]["best_exact_representation"]["size_bits"] == 193


def test_early_path_decision_is_after_all_rounds():
    artifacts = load_part1_artifacts()
    header76 = bytes.fromhex(artifacts["header76_hex"])
    result = run_early_path(header76, 0)
    assert result["rounds_completed_before_decision"] == 64
    assert result["sha_work_saved"] in (6, 7)


def test_requested_sizes_match_canonical_predicate_and_save_work():
    result = run_stage47_part2()
    assert [case["N"] for case in result["benchmark_cases"]] == [16, 64, 256, 1024]
    assert result["aggregate"]["predicate_mismatches"] == 0
    assert result["aggregate"]["FP"] == 0
    assert result["aggregate"]["FN"] == 0
    assert result["aggregate"]["exact"] is True
    assert result["aggregate"]["sha_work_saved"] > 0
    assert result["aggregate"]["net_work_saved_after_overhead"] > 0
    for case in result["benchmark_cases"]:
        assert case["full_canonical_sha_work"] > case["early_exit_sha_work"]
        assert case["predicate_mismatches"] == case["FP"] == case["FN"] == 0
