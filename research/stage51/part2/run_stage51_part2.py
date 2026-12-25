"""Generate Stage 51 Part 2 results, operation ledger, and report."""

from __future__ import annotations

import json
import os
from typing import Any

from research.stage51.part2.anf_scaling_sparsity_test import run_stage51_part2

HERE = os.path.dirname(__file__)


def _write_report(result: dict[str, Any], path: str) -> None:
    aggregate = result["aggregate"]
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 51 Part 2: ANF Scaling and Sparsity Test\n\n")
        handle.write(f"- Header templates: {aggregate['templates']}\n")
        handle.write(f"- Cube sizes: {result['cube_sizes_bits']} nonce bits\n")
        handle.write(f"- Total candidate evaluations: {aggregate['total_candidate_evaluations']:,}\n")
        handle.write(f"- Total monomials by cube size: {aggregate['total_anf_monomials_by_cube_size']}\n")
        handle.write(f"- Canonical label generation / Möbius work: {aggregate['total_canonical_label_generation_work']:,} / {aggregate['total_mobius_construction_work']:,}\n")
        handle.write(f"- ANF application / input extraction / verification: {aggregate['total_anf_application_work']:,} / {aggregate['total_input_extraction_work']:,} / {aggregate['total_verification_work']:,}\n")
        handle.write(f"- Same-model baseline / total work: {aggregate['same_model_canonical_baseline_work']:,} / {aggregate['total_work']:,}\n")
        handle.write(f"- Work saved / CCF: {aggregate['work_saved_vs_canonical_baseline']:,} / {aggregate['CCF']:.6f}\n")
        handle.write(f"- Predicate mismatches / FP / FN: {aggregate['predicate_mismatches']} / {aggregate['FP']} / {aggregate['FN']}\n")
        handle.write(f"- Exact: {aggregate['exact']}\n\n")
        handle.write("## Per-Cube Results\n\n")
        for case in result["benchmark_cases"]:
            costs = case["anf_evaluation_work_per_nonce"]
            handle.write(
                f"- {case['template']} k={case['cube_bits']} N={case['candidate_count']}: "
                f"accepts={case['canonical_true_count']}, monomials={case['anf_monomial_count']}, "
                f"degree={case['algebraic_degree']}, representation={case['representation_size_bits']['dense_coefficient_vector']} dense bits / "
                f"{case['representation_size_bits']['sparse_term_mask_list']} sparse bits, "
                f"ANF eval={costs['total_ops']} ops/candidate, total={case['total_work']:,}, "
                f"baseline={case['same_model_canonical_baseline_work']:,}, CCF={case['CCF']:.6f}, exact={case['exact']}\n"
            )
        handle.write("\n## Monomial-Count Scaling\n\n")
        for name, scaling in result["monomial_count_scaling"].items():
            handle.write(
                f"- {name}: beta={scaling['beta']:.6f}, R^2={scaling['r_squared']:.6f}, "
                f"measured points={scaling['measured_points']}, successive ratios={scaling['ratios']}\n"
            )
        handle.write("\n")
        handle.write(result["interpretation"] + "\n")
        handle.write("ANF term count and scaling are measured, not presumed sparse or extrapolated. Dense/sparse storage sizes are descriptive only; all computational costs are charged separately.\n")


def main() -> None:
    result = run_stage51_part2()
    results_path = os.path.join(HERE, "stage51_part2_results.json")
    ledger_path = os.path.join(HERE, "stage51_part2_operation_ledger.json")
    report_path = os.path.join(HERE, "stage51_part2_report.md")
    with open(results_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
    ledger = {
        "operation_model": result["operation_model"],
        "aggregate": result["aggregate"],
        "per_template_and_cube": {
            f"{case['template']}_k{case['cube_bits']}": {
                key: value for key, value in case.items()
                if key not in {"truth_table_bits", "anf_coefficient_bits", "anf_term_masks"}
            }
            for case in result["benchmark_cases"]
        },
        "monomial_count_scaling": result["monomial_count_scaling"],
    }
    with open(ledger_path, "w", encoding="utf-8") as handle:
        json.dump(ledger, handle, indent=2, sort_keys=True)
    _write_report(result, report_path)
    print(f"Stage 51 Part 2 complete: {results_path}")


if __name__ == "__main__":
    main()