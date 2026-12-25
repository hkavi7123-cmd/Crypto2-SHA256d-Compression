"""Generate Stage 47 Part 2 results, operation ledger, and report."""

from __future__ import annotations

import json
import os
from typing import Any

from research.stage47.part2.early_exit_predicate_test import run_stage47_part2

HERE = os.path.dirname(__file__)


def write_report(result: dict[str, Any], path: str) -> None:
    aggregate = result["aggregate"]
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 47 Part 2: Early-Exit Computational Predicate Test\n\n")
        handle.write(f"- N values: {result['N_values']}\n")
        handle.write(f"- candidates: {aggregate['tested_candidates']}\n")
        handle.write(f"- full canonical SHA work: {aggregate['full_canonical_sha_work']:,}\n")
        handle.write(f"- early-exit SHA work: {aggregate['early_exit_sha_work']:,}\n")
        handle.write(f"- SHA work saved: {aggregate['sha_work_saved']:,}\n")
        handle.write(f"- early-exit overhead: {aggregate['early_exit_overhead']:,}\n")
        handle.write(f"- net work saved after overhead: {aggregate['net_work_saved_after_overhead']:,}\n")
        handle.write(f"- optimized-path CCF: {aggregate['CCF']:.9f}\n")
        handle.write(f"- total experimental work, including oracle checks: {aggregate['total_experimental_work']:,}\n")
        handle.write(f"- scaling alpha: {result['scaling']['alpha']:.6f}\n")
        handle.write(f"- predicate mismatches / FP / FN: {aggregate['predicate_mismatches']} / {aggregate['FP']} / {aggregate['FN']}\n")
        handle.write(f"- exact: {aggregate['exact']}\n\n")
        handle.write("## Early-Exit Proof\n\n")
        for name, proof in result["proof"].items():
            handle.write(f"- {name}: {proof}\n")
        handle.write("\n## Per-N Measurements\n\n")
        for case in result["benchmark_cases"]:
            points = case["early_exit_points"]
            handle.write(
                f"- N={case['N']}: canonical SHA={case['full_canonical_sha_work']:,}, "
                f"early SHA={case['early_exit_sha_work']:,}, saved={case['sha_work_saved']:,}, "
                f"overhead={case['early_exit_overhead']:,}, net saved={case['net_work_saved_after_overhead']:,}, "
                f"CCF={case['CCF']:.9f}, word-1 checks={points['reached_final_word_1_check']['percentage']:.6f}%, "
                f"mismatches={case['predicate_mismatches']}, FP={case['FP']}, FN={case['FN']}\n"
            )


def main() -> None:
    result = run_stage47_part2()
    results_path = os.path.join(HERE, "stage47_part2_results.json")
    ledger_path = os.path.join(HERE, "stage47_part2_operation_ledger.json")
    report_path = os.path.join(HERE, "stage47_part2_report.md")
    with open(results_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
    ledger = {
        "operation_model": result["operation_model"],
        "aggregate": result["aggregate"],
        "per_N": {str(case["N"]): {key: value for key, value in case.items() if key != "candidate_records"} for case in result["benchmark_cases"]},
        "scaling": result["scaling"],
    }
    with open(ledger_path, "w", encoding="utf-8") as handle:
        json.dump(ledger, handle, indent=2, sort_keys=True)
    write_report(result, report_path)
    print(f"Stage 47 Part 2 complete: {results_path}")


if __name__ == "__main__":
    main()