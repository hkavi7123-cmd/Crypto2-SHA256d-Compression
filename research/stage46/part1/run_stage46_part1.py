"""Run the isolated Stage 46 Part 1 experiment and persist JSON + report artifacts."""

from __future__ import annotations

import json
import os
from typing import Any

from research.stage46.part1.factorization_discovery import REQUIRED_N_VALUES, run_stage46_part1

HERE = os.path.dirname(__file__)


def write_report(result: dict[str, Any], path: str) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 46 Part 1 — SHA-256 Transformation Factorization Discovery\n\n")
        handle.write(f"- N values tested: {result['N_values']}\n")
        handle.write(f"- total candidates tested: {result['aggregate_exactness']['tested_candidates']}\n")
        handle.write(f"- total experimental work: {result['aggregate_operation_ledger']['C_total']:,}\n")
        handle.write(f"- work per candidate: {result['aggregate_operation_ledger']['C_per_candidate']:.6f}\n")
        handle.write(f"- same-model baseline work: {result['aggregate_operation_ledger']['same_model_baseline_work']:,}\n")
        handle.write(f"- CCF: {result['aggregate_operation_ledger']['CCF']:.6f}\n")
        handle.write(f"- alpha: {result['scaling']['alpha']:.6f}\n")
        handle.write(f"- alpha 95% interval: {result['scaling']['alpha_95_percent_interval']}\n")
        handle.write(f"- reconstruction mismatches: {result['aggregate_exactness']['reconstruction_mismatches']}\n")
        handle.write(f"- digest mismatches: {result['aggregate_exactness']['digest_mismatches']}\n")
        handle.write(f"- FP: {result['aggregate_exactness']['FP']}\n")
        handle.write(f"- FN: {result['aggregate_exactness']['FN']}\n")
        handle.write("\n")
        handle.write("## Per-N summary\n")
        for case in result["benchmark_cases"]:
            ledger = case["operation_ledger"]
            handle.write(
                f"- N={case['N']}: total={ledger['C_total']:,}, work_per_candidate={case['C_per_candidate']:.6f}, "
                f"common={ledger['C_common_transformation']}, candidate_specific={ledger['C_candidate_specific']}, "
                f"reusable={ledger['C_reusable_intermediates']}, factorization_overhead={ledger['C_factorization_overhead']}, "
                f"carry_dependent={ledger['C_carry_dependent']}, exact={case['exactness']['exact']}\n"
            )


def main() -> None:
    result = run_stage46_part1(n_values=REQUIRED_N_VALUES)
    results_path = os.path.join(HERE, "stage46_part1_results.json")
    ledger_path = os.path.join(HERE, "stage46_part1_operation_ledger.json")
    report_path = os.path.join(HERE, "stage46_part1_report.md")

    with open(results_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)

    with open(ledger_path, "w", encoding="utf-8") as handle:
        json.dump(result["aggregate_operation_ledger"], handle, indent=2, sort_keys=True)

    write_report(result, report_path)
    print(f"Stage 46 Part 1 complete: {results_path}")


if __name__ == "__main__":
    main()
