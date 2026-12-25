"""Run the isolate Stage 46 Part 2 reusable-operator substitution experiment."""

from __future__ import annotations

import json
import os
from typing import Any

from research.stage46.part2.reuse_substitution_test import REQUIRED_N_VALUES, run_stage46_part2

HERE = os.path.dirname(__file__)


def write_report(result: dict[str, Any], path: str) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 46 Part 2 — Reusable Operator Substitution Test\n\n")
        handle.write(f"- N values tested: {result['N_values']}\n")
        handle.write(f"- total candidates tested: {result['exactness']['tested_candidates']}\n")
        handle.write(f"- shared work: {result['aggregate']['shared_work']:,}\n")
        handle.write(f"- candidate-specific work: {result['aggregate']['candidate_specific_work']:,}\n")
        handle.write(f"- reuse overhead: {result['aggregate']['reuse_overhead']:,}\n")
        handle.write(f"- carry-dependent work: {result['aggregate']['carry_dependent_work']:,}\n")
        handle.write(f"- total work: {result['aggregate']['total_work']:,}\n")
        handle.write(f"- same-model baseline work: {result['aggregate']['same_model_baseline_work']:,}\n")
        handle.write(f"- CCF: {result['aggregate']['CCF']:.6f}\n")
        handle.write(f"- alpha: {result['scaling']['alpha']:.6f}\n")
        handle.write(f"- alpha 95% interval: {result['scaling']['alpha_95_percent_interval']}\n")
        handle.write(f"- reusable ops eliminated: {result['aggregate']['reuse_eliminated_ops']}\n")
        handle.write(f"- net reuse gain: {result['aggregate']['net_reuse_gain']}\n")
        handle.write(f"- reconstruction mismatches: {result['exactness']['reconstruction_mismatches']}\n")
        handle.write(f"- digest mismatches: {result['exactness']['digest_mismatches']}\n")
        handle.write(f"- FP: {result['exactness']['FP']}\n")
        handle.write(f"- FN: {result['exactness']['FN']}\n")
        handle.write("\n## per-N summary\n")
        for n in result["N_values"]:
            case = result["benchmark_cases"][n]
            handle.write(
                f"- N={n}: shared={case['shared_work']}, candidate_specific={case['candidate_specific_work']}, "
                f"reuse_overhead={case['reuse_overhead']}, eliminated={case['genuinely_eliminated_ops']}, "
                f"work_with_reuse={case['work_with_reuse']}, CCF={case['CCF']:.6f}\n"
            )


def main() -> None:
    result = run_stage46_part2()
    results_path = os.path.join(HERE, "stage46_part2_results.json")
    ledger_path = os.path.join(HERE, "stage46_part2_operation_ledger.json")
    report_path = os.path.join(HERE, "stage46_part2_report.md")

    with open(results_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)

    with open(ledger_path, "w", encoding="utf-8") as handle:
        json.dump({
            "aggregate": result["aggregate"],
            "per_N": {str(n): result["benchmark_cases"][n] for n in result["N_values"]},
            "exactness": result["exactness"],
            "scaling": result["scaling"],
        }, handle, indent=2, sort_keys=True)

    write_report(result, report_path)
    print(f"Stage 46 Part 2 complete: {results_path}")


if __name__ == "__main__":
    main()
