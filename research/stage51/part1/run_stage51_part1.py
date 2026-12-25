"""Generate Stage 51 Part 1 results, operation ledger, and report."""

from __future__ import annotations

import json
import os
from typing import Any

from research.stage51.part1.nonce_cube_anf_test import run_stage51_part1

HERE = os.path.dirname(__file__)


def _write_report(result: dict[str, Any], path: str) -> None:
    aggregate = result["aggregate"]
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 51 Part 1: Full-Predicate Nonce-Cube ANF Test\n\n")
        handle.write(f"- Templates / candidates: {aggregate['template_count']} / {aggregate['tested_candidates']}\n")
        handle.write("- Cube width: 8 nonce bits (256 candidates per template)\n")
        handle.write(f"- Total ANF monomials across templates: {aggregate['total_anf_monomials']}\n")
        handle.write(f"- Maximum algebraic degree: {aggregate['maximum_algebraic_degree']}\n")
        handle.write(f"- Canonical accepting predicates: {aggregate['canonical_true_count']}\n")
        handle.write(f"- Möbius construction work: {aggregate['mobius_construction_work']:,}\n")
        handle.write(f"- Canonical label-generation work: {aggregate['canonical_label_generation_work']:,}\n")
        handle.write(
            f"- Coefficient/degree/monomial-plan/target setup: "
            f"{aggregate['coefficient_support_extraction_work'] + aggregate['degree_scan_work'] + aggregate['monomial_plan_construction_work'] + aggregate['target_decode_work']:,}\n"
        )
        handle.write(f"- ANF evaluation work: {aggregate['anf_evaluation_work']:,}\n")
        handle.write(f"- Nonce-bit extraction work: {aggregate['input_bit_extraction_work']:,}\n")
        handle.write(f"- Verification work: {aggregate['verification_work']:,}\n")
        handle.write(f"- Same-model canonical baseline / total experiment: {aggregate['same_model_canonical_baseline_work']:,} / {aggregate['total_experimental_work']:,}\n")
        handle.write(f"- Work saved / CCF: {aggregate['work_saved_vs_canonical_baseline']:,} / {aggregate['CCF']:.6f}\n")
        handle.write(f"- Predicate mismatches / FP / FN: {aggregate['predicate_mismatches']} / {aggregate['FP']} / {aggregate['FN']}\n")
        handle.write(f"- Exact: {aggregate['exact']}\n\n")
        handle.write("## Per-Template Results\n\n")
        for case in result["benchmark_cases"]:
            costs = case["anf_evaluation_work_per_nonce"]
            handle.write(
                f"- {case['name']}: nBits=0x{case['compact_bits']:08x}, "
                f"nonce base=0x{case['nonce_base']:08x}, accepts={case['canonical_true_count']}/256, "
                f"monomials={case['anf_monomial_count']}, degree={case['algebraic_degree']}, "
                f"representation={case['representation_size_bits']['dense_coefficient_vector']} dense bits / "
                f"{case['representation_size_bits']['sparse_term_mask_list']} sparse-list bits\n"
            )
            handle.write(
                f"  Work: baseline={case['same_model_canonical_baseline_work']:,}, "
                    f"construction={case['anf_construction_work']:,} (oracle labels + Möbius + support/plan/setup), "
                f"ANF evaluation={case['anf_evaluation_work']:,} ({costs['total_ops']} ops/candidate), "
                f"verification={case['verification_work']:,}, total={case['total_experimental_work']:,}, "
                f"CCF={case['CCF']:.6f}, mismatches={case['predicate_mismatches']}, "
                f"FP={case['FP']}, FN={case['FN']}\n"
            )
        handle.write("\n## Interpretation\n\n")
        handle.write(result["interpretation"] + "\n")
        handle.write("A coefficient vector or sparse term list is a representation metric only. The reported experiment charges the canonical SHA-256d work needed to obtain labels before applying the ANF.\n")


def main() -> None:
    result = run_stage51_part1()
    results_path = os.path.join(HERE, "stage51_part1_results.json")
    ledger_path = os.path.join(HERE, "stage51_part1_operation_ledger.json")
    report_path = os.path.join(HERE, "stage51_part1_report.md")
    with open(results_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
    ledger = {
        "operation_model": result["operation_model"],
        "aggregate": result["aggregate"],
        "per_template": {
            case["name"]: {key: value for key, value in case.items() if key != "candidate_records"}
            for case in result["benchmark_cases"]
        },
        "scaling": result["scaling"],
    }
    with open(ledger_path, "w", encoding="utf-8") as handle:
        json.dump(ledger, handle, indent=2, sort_keys=True)
    _write_report(result, report_path)
    print(f"Stage 51 Part 1 complete: {results_path}")


if __name__ == "__main__":
    main()