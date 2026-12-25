"""Focused tests for Stage 51 Part 1 nonce-cube ANF exactness."""

from __future__ import annotations

from research.stage51.part1.nonce_cube_anf_test import (
    NONCE_CUBE_SIZE,
    deterministic_templates,
    evaluate_anf,
    mobius_transform,
    run_stage51_part1,
)


def test_mobius_transform_round_trips_a_small_boolean_function():
    truth = [bool((value & 0b011) == 0b011) for value in range(8)]
    coefficients = mobius_transform(truth)
    terms = [mask for mask, coefficient in enumerate(coefficients) if coefficient]
    assert terms == [0b011]
    assert [evaluate_anf(value, terms)[0] for value in range(8)] == truth


def test_two_real_header_templates_have_valid_nonce_cubes():
    templates = deterministic_templates()
    assert [template["name"] for template in templates] == ["genesis", "block1"]
    for template in templates:
        assert len(bytes.fromhex(template["full_header_hex"])) == 80
        assert len(template["nonces"]) == NONCE_CUBE_SIZE
        assert template["original_nonce"] in template["nonces"]


def test_canonical_predicate_and_anf_match_every_cube_point():
    result = run_stage51_part1()
    assert len(result["benchmark_cases"]) == 2
    assert all(case["candidate_count"] == 256 for case in result["benchmark_cases"])
    for case in result["benchmark_cases"]:
        assert case["predicate_mismatches"] == 0
        assert case["FP"] == 0
        assert case["FN"] == 0
        assert case["exact"] is True
        assert case["canonical_true_count"] >= 1
        assert all(record["predicate_match"] for record in case["candidate_records"])


def test_experiment_charges_construction_and_does_not_claim_savings():
    aggregate = run_stage51_part1()["aggregate"]
    assert aggregate["total_experimental_work"] > aggregate["same_model_canonical_baseline_work"]
    assert aggregate["work_saved_vs_canonical_baseline"] < 0
    assert aggregate["CCF"] < 1.0