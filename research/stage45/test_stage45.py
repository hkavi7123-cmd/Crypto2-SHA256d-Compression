"""Focused tests for the isolated Stage 45 residual-basis experiment."""

import json
import os
import sys

import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT_DIR)

from research.stage45.stage45_residual_basis import (
    REQUIRED_N_VALUES,
    analyze_representations,
    carry_chain_length,
    gf2_basis,
    gf2_rank_independent,
    run_case,
    trace_candidate,
)
from stage13.src.baseline.baseline_sha256d import GENESIS_HEADER_76, sha256d_reference
from research.stage44.sha256_engine import prepare_midstate


def test_gf2_basis_rank_and_coordinates_are_exact():
    vectors = [0, 1, 2, 3, 4, 5, 7]
    result = gf2_basis(vectors)
    assert result["rank"] == gf2_rank_independent(vectors) == 3
    for vector, coordinates, remainder in zip(vectors, result["coordinates"], result["remainders"]):
        assert remainder == 0
        rebuilt = 0
        for index, basis_vector in enumerate(result["basis"]):
            if (coordinates >> index) & 1:
                rebuilt ^= basis_vector
        assert rebuilt == vector


def test_all_residual_representations_reconstruct():
    residuals = [0x0102030405060708090A0B0C0D0E0F10, 0, 0xA5A5A5A5, 0x0102030405060708090A0B0C0D0E0F10]
    result = analyze_representations(residuals)
    assert result["basis_reconstruction_exact"]
    assert result["xor_basis"]["basis_rank"] == result["gf2_matrix_rank"]["rank"]
    assert result["word_level_basis"]["basis_rank_sum_across_8_words"] >= 1
    assert result["sparse_basis_plus_correction"]["basis_rank"] > 0
    assert result["differential_basis"]["basis_rank"] > 0


def test_carry_chain_span_boundaries():
    assert carry_chain_length(0, 0)[0] == 0
    assert carry_chain_length(0xFFFFFFFF, 1)[0] == 32
    assert 0 <= carry_chain_length(0x7FFFFFFF, 1)[0] <= 32


def test_bitcoin_genesis_header_wire_order_and_digest():
    nonce = 0x7C2BAC1D
    traced = trace_candidate(GENESIS_HEADER_76, nonce, prepare_midstate(GENESIS_HEADER_76, {}), {})
    assert traced["header"][-4:] == bytes.fromhex("1dac2b7c")
    assert traced["digest"] == sha256d_reference(traced["header"])
    assert traced["digest"][::-1].hex() == "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"


def test_stage45_sample_is_deterministic_and_matches_independent_oracle():
    first = run_case(GENESIS_HEADER_76, 16)
    second = run_case(GENESIS_HEADER_76, 16)
    assert first["exactness"] == second["exactness"]
    assert first["exactness"]["exact"]
    assert first["exactness"]["mismatches"] == 0
    assert first["exactness"]["false_positives"] == 0
    assert first["exactness"]["false_negatives"] == 0
    assert first["representation_results"] == second["representation_results"]
    assert first["operation_ledger"]["C_total"] == sum(
        value for key, value in first["operation_ledger"].items() if key != "C_total"
    )


def test_transform_and_carry_observations_are_complete():
    result = run_case(GENESIS_HEADER_76, 16)
    names = {row["operation"] for row in result["transformation_tests"]}
    assert any(name.startswith("XOR(") for name in names)
    assert any(name.startswith("ROTR") for name in names)
    assert any(name.startswith("SHR") for name in names)
    assert any(name.startswith("Ch ") for name in names)
    assert any(name.startswith("Maj ") for name in names)
    assert any(name.startswith("T1 modular sum") for name in names)
    assert any(name.startswith("message schedule") for name in names)
    assert any(name.startswith("full SHA-256 round") for name in names)
    assert len(result["carry_analysis"]) == 64
    assert all(len(row["addition_sites"]) == 7 for row in result["carry_analysis"])


def test_required_benchmark_sizes_are_defined():
    assert REQUIRED_N_VALUES == [16, 64, 256, 1024, 4096, 16384]


def test_generated_artifact_contains_required_sizes():
    artifact_path = os.path.join(ROOT_DIR, "research", "stage45", "stage45_benchmark_results.json")
    if not os.path.isfile(artifact_path):
        pytest.skip("full Stage 45 benchmark artifacts have not been generated yet")
    with open(artifact_path, encoding="utf-8") as handle:
        artifact = json.load(handle)
    assert artifact["required_N_values"] == REQUIRED_N_VALUES
    assert [case["N"] for case in artifact["benchmark_cases"]] == REQUIRED_N_VALUES
    assert artifact["exactness"]["mismatches"] == 0
    assert artifact["exactness"]["false_positives"] == 0
    assert artifact["exactness"]["false_negatives"] == 0
