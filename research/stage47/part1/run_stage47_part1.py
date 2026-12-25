"""Run the isolated Stage 47 Part 1 exact compressed final predicate experiment."""

from __future__ import annotations

import json
import os
from typing import Any

from research.stage47.part1.exact_final_predicate_discovery import REQUIRED_N_VALUES, run_stage47_part1

HERE = os.path.dirname(__file__)


def write_report(result: dict[str, Any], path: str) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 47 Part 1 — Exact Compressed Final Predicate Discovery\n\n")
        handle.write(f"- N values tested: {result['N_values']}\n")
        handle.write(f"- tested candidates: {result['aggregate']['tested_candidates']}\n")
        handle.write(f"- total work: {result['aggregate']['total_work']:,}\n")
        handle.write(f"- same-model baseline work: {result['aggregate']['same_model_baseline_work']:,}\n")
        handle.write(f"- CCF: {result['aggregate']['CCF']:.6f}\n")
        handle.write(f"- alpha: {result['scaling']['alpha']:.6f}\n")
        handle.write(f"- alpha 95% interval: {result['scaling']['alpha_95_percent_interval']}\n")
        handle.write(f"- best exact representation: {result['aggregate']['best_exact_representation']}\n")
        handle.write(f"- predicate mismatches: {result['aggregate']['predicate_mismatches']}\n")
        handle.write(f"- digest mismatches: {result['aggregate']['digest_mismatches']}\n")
        handle.write(f"- FP: {result['aggregate']['FP']}\n")
        handle.write(f"- FN: {result['aggregate']['FN']}\n")
        handle.write("\n## per-N summary\n")
        for case in result["benchmark_cases"]:
            best = case["best_exact_representation"]
            handle.write(
                f"- N={case['N']}: best_exact={best['name']} ({best['size_bits']} bits), "
                f"work={case['total_work']:,}, baseline={case['same_model_baseline_work']:,}, "
                f"CCF={case['CCF']:.6f}, exact={case['exactness']['exact']}\n"
            )


def main() -> None:
    result = run_stage47_part1(n_values=REQUIRED_N_VALUES)
    output_json = os.path.join(HERE, "stage47_part1_results.json")
    ledger_path = os.path.join(HERE, "stage47_part1_operation_ledger.json")
    report_path = os.path.join(HERE, "stage47_part1_report.md")

    with open(output_json, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)

    with open(ledger_path, "w", encoding="utf-8") as handle:
        json.dump({
            "aggregate": result["aggregate"],
            "per_N": {str(case["N"]): case for case in result["benchmark_cases"]},
            "scaling": result["scaling"],
        }, handle, indent=2, sort_keys=True)

    write_report(result, report_path)
    print(f"Stage 47 Part 1 complete: {output_json}")


if __name__ == "__main__":
    main()
