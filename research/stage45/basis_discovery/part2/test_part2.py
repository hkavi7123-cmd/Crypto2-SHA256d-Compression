"""Focused tests for Stage 45 Part 2 basis-transform/carry probes."""

import json
import os
import sys

import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT_DIR)

from research.stage45.basis_discovery.part2.basis_transform_carry import (
    PART1_RESULTS_PATH,
    REQUIRED_N_VALUES,
    build_part1_basis_snapshots,
    run_case,
)
from stage13.src.baseline.baseline_sha256d import GENESIS_HEADER_76


def test_part1_basis_replay_matches_saved_rank_and_corrections():
    snapshot, generated = build_part1_basis_snapshots(GENESIS_HEADER_76, n_values=[16])
    assert snapshot["source"].startswith("Part 1")
    assert [int(value, 16) for value in snapshot["cases"][16]["basis_vectors_hex"]] == generated[16]["basis"]
    assert snapshot["cases"][16]["basis_replay_matches_part1_summary"]
    assert os.path.isfile(PART1_RESULTS_PATH)


def test_round_probe_detects_basis_failure_but_exact_correction_reconstructs():
    _, generated = build_part1_basis_snapshots(GENESIS_HEADER_76, n_values=[16])
    case = run_case(16, generated[16])
    assert len(case["rounds"]) == 60
    assert all(len(row["carry_sites"]) == 7 for row in case["rounds"])
    assert case["rounds"][0]["round"] == 4
    assert case["rounds"][0]["basis_prediction_mismatch_candidates"] > 0
    assert case["exactness"]["exact_candidate_correction_reconstruction"]
    assert case["exactness"]["final_state_reconstruction_mismatches"] == 0
    assert case["exactness"]["digest_mismatches"] == 0
    assert case["exactness"]["FP"] == case["exactness"]["FN"] == 0


def test_operation_categories_balance_and_include_oracle():
    _, generated = build_part1_basis_snapshots(GENESIS_HEADER_76, n_values=[16])
    case = run_case(16, generated[16])
    counts = case["operation_counts"]
    assert counts["C_total"] == sum(value for key, value in counts.items() if key != "C_total")
    assert counts["C_oracle"] == case["same_model_canonical_baseline"]
    assert counts["C_basis_transform"] > 0
    assert counts["C_carry_handling"] > 0


def test_required_part2_sizes_are_configured():
    assert REQUIRED_N_VALUES == [16, 64, 256, 1024, 4096, 16384]


def test_generated_part2_results_cover_every_size():
    path = os.path.join(os.path.dirname(__file__), "stage45_part2_results.json")
    if not os.path.isfile(path):
        pytest.skip("full Part 2 experiment artifacts have not been generated")
    with open(path, encoding="utf-8") as handle:
        result = json.load(handle)
    assert [case["N"] for case in result["benchmark_cases"]] == REQUIRED_N_VALUES
    assert result["aggregate_exactness"]["digest_mismatches"] == 0
    assert result["aggregate_exactness"]["FP"] == 0
    assert result["aggregate_exactness"]["FN"] == 0
    assert result["aggregate_exactness"]["round_state_reconstruction_mismatches"] == 0
    assert result["aggregate_exactness"]["final_state_reconstruction_mismatches"] == 0
    assert result["aggregate_operation_counts"]["C_total"] > 0
