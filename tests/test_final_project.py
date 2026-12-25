"""Tests for Final Project Packaging — Crypto2."""

from __future__ import annotations

import json
import os

HERE = os.path.dirname(__file__)
ROOT_DIR = os.path.abspath(os.path.join(HERE, ".."))
RESEARCH_STAGE58 = os.path.join(ROOT_DIR, "research", "stage58")


def test_required_artifacts_exist():
    artifacts = [
        os.path.join(RESEARCH_STAGE58, "final_cross_stage_results.json"),
        os.path.join(RESEARCH_STAGE58, "final_operation_comparison.json"),
        os.path.join(RESEARCH_STAGE58, "final_validation_report.md"),
        os.path.join(RESEARCH_STAGE58, "final_results_summary.md"),
        os.path.join(ROOT_DIR, "FINAL_RESULTS.md"),
        os.path.join(ROOT_DIR, "FINAL_METHODOLOGY.md"),
        os.path.join(ROOT_DIR, "FINAL_CONCLUSION.md"),
        os.path.join(ROOT_DIR, "REPRODUCIBILITY.md"),
        os.path.join(ROOT_DIR, "README.md"),
        os.path.join(ROOT_DIR, "run_final_validation.py"),
    ]

    for path in artifacts:
        assert os.path.isfile(path), f"Required artifact missing: {path}"
        assert os.path.getsize(path) > 50, f"Artifact is empty or incomplete: {path}"


def test_load_final_result_jsons():
    results_path = os.path.join(RESEARCH_STAGE58, "final_cross_stage_results.json")
    comparison_path = os.path.join(RESEARCH_STAGE58, "final_operation_comparison.json")

    with open(results_path, "r", encoding="utf-8") as h:
        data_res = json.load(h)

    with open(comparison_path, "r", encoding="utf-8") as h:
        data_comp = json.load(h)

    assert "project_summary" in data_res
    assert "categorized_results" in data_res
    assert "baseline_canonical_sha256d" in data_comp
    assert "stage57_second_order_factorization" in data_comp


def test_stage58_synthesis_validity():
    results_path = os.path.join(RESEARCH_STAGE58, "final_cross_stage_results.json")
    with open(results_path, "r", encoding="utf-8") as h:
        data = json.load(h)

    summary = data["project_summary"]
    assert "Stage 57" in summary["strongest_validated_algorithmic_stage"]
    assert summary["strongest_stage_max_engine_ccf"] > 1.033
    assert summary["strongest_stage_asymptotic_alpha"] < 0.968
    assert summary["strongest_stage_cumulative_net_ops_eliminated"] == 4941426


def test_exactness_fields_valid():
    results_path = os.path.join(RESEARCH_STAGE58, "final_cross_stage_results.json")
    with open(results_path, "r", encoding="utf-8") as h:
        data = json.load(h)

    summary = data["project_summary"]
    assert summary["exactness_status"] is True
    assert summary["reconstruction_mismatches"] == 0
    assert summary["state_mismatches"] == 0
    assert summary["digest_mismatches"] == 0
    assert summary["predicate_mismatches"] == 0
    assert summary["FP"] == 0
    assert summary["FN"] == 0
