"""Final Research Consolidation Test Suite — Crypto2 Project.

Verifies that the final research consolidation artifacts accurately encapsulate all
verified results from Stage 57, Stage 59 Part 1, and Stage 59 Part 2 without invent,
extrapolation, or mixing of metrics.
"""

from __future__ import annotations

import json
from pathlib import Path
import pytest


def test_final_results_json_structure_and_stage57_metrics():
    """Verify Stage 57 results in final_results.json."""
    results_path = Path("research/final/final_results.json")
    assert results_path.exists()

    with open(results_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    stage57 = data["strongest_validated_algorithmic_result"]
    assert stage57["max_engine_ccf"] == pytest.approx(1.033275, abs=1e-6)
    assert stage57["scaling_alpha"] == pytest.approx(0.967797, abs=1e-6)
    assert stage57["gross_ops_saved_per_candidate"] == 151
    assert stage57["header_setup_ops"] == 57
    assert stage57["cumulative_net_operations_eliminated"] == 4941426
    assert stage57["exactness"] is True
    assert stage57["reconstruction_mismatches"] == 0
    assert stage57["state_mismatches"] == 0
    assert stage57["digest_mismatches"] == 0
    assert stage57["predicate_mismatches"] == 0
    assert stage57["FP"] == 0
    assert stage57["FN"] == 0


def test_final_results_json_stage59_part1_and_part2_metrics():
    """Verify Stage 59 Part 1 & Part 2 ROC falsification results in final_results.json."""
    results_path = Path("research/final/final_results.json")
    with open(results_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    roc_p1 = data["stage59_roc_part1_results"]
    assert roc_p1["alpha1"] == 1.0
    assert roc_p1["alpha2"] == 1.0
    assert roc_p1["alpha3"] == 1.0
    assert roc_p1["OAF"] == 1.0
    assert roc_p1["additional_operations_eliminated"] == 0
    assert roc_p1["hypothesis_supported"] is False
    assert roc_p1["exactness"] is True
    assert roc_p1["reconstruction_mismatches"] == 0
    assert roc_p1["state_mismatches"] == 0

    roc_p2 = data["stage59_roc_part2_results"]
    assert roc_p2["construction_1_repeated_composition_ops_saved"] == 0
    assert roc_p2["construction_2_factorization_ops_saved"] == 0
    assert roc_p2["construction_3_block_transition_ops_saved"] == 0
    assert roc_p2["construction_4_operator_reuse_ops_saved"] == 0
    assert roc_p2["OAF"] == 1.0
    assert roc_p2["additional_operations_eliminated_beyond_stage57"] == 0
    assert roc_p2["hypothesis_supported"] is False
    assert roc_p2["exactness"] is True


def test_domain_separation_and_non_claims():
    """Verify domain separation and non-claims in final_results.json."""
    results_path = Path("research/final/final_results.json")
    with open(results_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    non_claims = data["scientific_non_claims"]
    assert non_claims["no_100x_algorithmic_compression_claim"] is True
    assert non_claims["no_1000x_algorithmic_compression_claim"] is True
    assert non_claims["no_universal_impossibility_claim"] is True
    assert non_claims["no_profitability_claim"] is True
    assert non_claims["no_guaranteed_mining_advantage_claim"] is True

    domain = data["domain_separation"]
    assert "Category_A_Algorithmic_Computational_Compression" in domain
    assert "Category_B_Energy_Efficiency" in domain
    assert "Category_C_Throughput_Parallelism" in domain
    assert "Category_D_Representation_Reduction" in domain


def test_final_operation_ledger_and_report_file_existence():
    """Verify existence and validity of final_operation_ledger.json, final_validation_report.md, and final_research_report.md."""
    ledger_path = Path("research/final/final_operation_ledger.json")
    val_report_path = Path("research/final/final_validation_report.md")
    report_path = Path("research/final/final_research_report.md")

    assert ledger_path.exists()
    assert val_report_path.exists()
    assert report_path.exists()

    with open(ledger_path, "r", encoding="utf-8") as f:
        ledger = json.load(f)
    assert ledger["stage57_second_order_factorization"]["max_engine_ccf"] == 1.033275

    val_text = val_report_path.read_text(encoding="utf-8")
    assert "Stage 57" in val_text
    assert "1.033275" in val_text
    assert "FALSIFIED" in val_text

    rep_text = report_path.read_text(encoding="utf-8")
    assert "Executive Summary" in rep_text
    assert "Stage 57" in rep_text
    assert "Stage 59" in rep_text
