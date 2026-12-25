"""Automated tests for the Stage 45 residual basis discovery phase."""

import json
import os
import struct
import sys

import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT_DIR)

from research.stage45.basis_discovery.residual_basis_discovery import (
    REQUIRED_N_VALUES,
    aggregate_ledger,
    generate_residual_family,
    run_case,
    run_discovery,
)
from research.stage45.stage45_residual_basis import trace_candidate
from research.stage44.sha256_engine import prepare_midstate
from stage13.src.baseline.baseline_sha256d import GENESIS_HEADER_76, sha256d_reference


def test_stage42_residual_equations_and_shared_words_are_exact():
    generated = generate_residual_family(GENESIS_HEADER_76, 64)
    assert generated["stage42_formula_checks"] == 64
    assert generated["residual_formula_mismatches"] == 0
    assert generated["shared_state_mismatches"] == 0
    assert len(generated["candidates"][0]["residual"]) == 2


def test_basis_reconstruction_and_oracle_are_exact():
    case = run_case(GENESIS_HEADER_76, 16)
    exactness = case["exactness"]
    assert exactness["residual_reconstruction_mismatches"] == 0
    assert exactness["full_state_reconstruction_mismatches"] == 0
    assert exactness["mismatches"] == 0
    assert exactness["FP"] == 0
    assert exactness["FN"] == 0
    assert exactness["exact"]


def test_bitcoin_genesis_nonce_wire_order_and_hash():
    nonce = 0x7C2BAC1D
    midstate = prepare_midstate(GENESIS_HEADER_76, {})
    traced = trace_candidate(GENESIS_HEADER_76, nonce, midstate, {})
    assert traced["header"][-4:] == bytes.fromhex("1dac2b7c")
    assert traced["digest"] == sha256d_reference(traced["header"])
    assert traced["digest"][::-1].hex() == "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"


def test_operation_categories_balance():
    case = run_case(GENESIS_HEADER_76, 16)
    counts = case["operation_counts"]
    assert counts["C_total"] == sum(value for key, value in counts.items() if key != "C_total")
    assert counts["C_oracle"] == 16 * case["canonical_baseline_work_same_model"] // 16
    assert case["CCF_vs_same_model_baseline"] > 0


def test_all_required_sizes_are_present_in_configuration():
    assert REQUIRED_N_VALUES == [16, 64, 256, 1024, 4096, 16384]


def test_aggregate_ledger_and_exactness():
    results = run_discovery(GENESIS_HEADER_76, [16, 64])
    ledger = aggregate_ledger(results)
    assert ledger["accounting_identity_holds"]
    assert results["exactness"]["exact"]
    assert results["exactness"]["mismatches"] == 0
    assert results["exactness"]["FP"] == 0
    assert results["exactness"]["FN"] == 0


def test_generated_results_cover_all_sizes():
    path = os.path.join(os.path.dirname(__file__), "stage45_basis_discovery_results.json")
    if not os.path.isfile(path):
        pytest.skip("full required-N benchmark has not generated results yet")
    with open(path, encoding="utf-8") as handle:
        results = json.load(handle)
    assert [case["N"] for case in results["benchmark_cases"]] == REQUIRED_N_VALUES
    assert results["exactness"]["mismatches"] == 0
    assert results["exactness"]["FP"] == 0
    assert results["exactness"]["FN"] == 0
