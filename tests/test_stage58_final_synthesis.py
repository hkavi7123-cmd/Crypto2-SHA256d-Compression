"""Tests for Stage 58: Final Cross-Stage Synthesis and Validation."""

from __future__ import annotations

import json
import os

HERE = os.path.dirname(__file__)
RESEARCH_STAGE58 = os.path.abspath(os.path.join(HERE, "..", "research", "stage58"))


def test_final_artifacts_exist():
    results_json = os.path.join(RESEARCH_STAGE58, "final_cross_stage_results.json")
    comparison_json = os.path.join(RESEARCH_STAGE58, "final_operation_comparison.json")
    validation_report = os.path.join(RESEARCH_STAGE58, "final_validation_report.md")
    summary_report = os.path.join(RESEARCH_STAGE58, "final_results_summary.md")

    assert os.path.isfile(results_json), f"Missing {results_json}"
    assert os.path.isfile(comparison_json), f"Missing {comparison_json}"
    assert os.path.isfile(validation_report), f"Missing {validation_report}"
    assert os.path.isfile(summary_report), f"Missing {summary_report}"

    assert os.path.getsize(results_json) > 100
    assert os.path.getsize(comparison_json) > 100
    assert os.path.getsize(validation_report) > 500
    assert os.path.getsize(summary_report) > 300


def test_strongest_validated_result():
    results_json = os.path.join(RESEARCH_STAGE58, "final_cross_stage_results.json")
    with open(results_json, "r", encoding="utf-8") as h:
        data = json.load(h)

    summary = data["project_summary"]
    assert "Stage 57" in summary["strongest_validated_algorithmic_stage"]
    assert summary["strongest_stage_max_engine_ccf"] > 1.033
    assert summary["strongest_stage_asymptotic_alpha"] < 0.968
    assert summary["exactness_status"] is True
    assert summary["reconstruction_mismatches"] == 0
    assert summary["state_mismatches"] == 0
    assert summary["digest_mismatches"] == 0
    assert summary["predicate_mismatches"] == 0
    assert summary["FP"] == 0
    assert summary["FN"] == 0


def test_stage57_vs_stage56_comparison():
    comparison_json = os.path.join(RESEARCH_STAGE58, "final_operation_comparison.json")
    with open(comparison_json, "r", encoding="utf-8") as h:
        data = json.load(h)

    s56 = data["stage55_56_first_order_factorization"]
    s57 = data["stage57_second_order_factorization"]

    assert s56["gross_ops_eliminated_per_candidate"] == 28
    assert s57["gross_ops_eliminated_per_candidate"] == 151
    assert s57["total_setup_ops_per_header"] == 57
    assert s57["max_engine_ccf"] > s56["max_engine_ccf"]
    assert s57["asymptotic_alpha"] < s56["asymptotic_alpha"]

    improvement_factor = s57["improvement_factor_over_stage56"]
    assert abs(improvement_factor - (151 / 28)) < 1e-4


def test_category_separation():
    results_json = os.path.join(RESEARCH_STAGE58, "final_cross_stage_results.json")
    with open(results_json, "r", encoding="utf-8") as h:
        data = json.load(h)

    categories = data["categorized_results"]
    expected_categories = [
        "A_genuine_algorithmic_computational_compression",
        "B_energy_efficiency",
        "C_throughput_parallelism",
        "D_memory_optimization",
        "E_representation_predicate_reduction",
    ]
    for cat in expected_categories:
        assert cat in categories, f"Missing category {cat}"
        assert len(categories[cat]) > 0, f"Category {cat} is empty"

    cat_a = categories["A_genuine_algorithmic_computational_compression"]
    stages_in_a = [item["stage"] for item in cat_a]
    assert any("Stage 57" in s for s in stages_in_a)
    assert any("Stage 55" in s or "Stage 56" in s for s in stages_in_a)
