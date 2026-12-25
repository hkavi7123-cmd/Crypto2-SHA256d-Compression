"""Generate Stage 55 Part 1 results, operation ledger, and report."""

from __future__ import annotations

import json
import os
from typing import Any

from research.stage55.part1.stage55_part1_message_schedule import run_stage55_part1

HERE = os.path.dirname(__file__)


def write_report(result: dict[str, Any], path: str) -> None:
    agg = result["aggregate"]
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 55 Part 1: Message-Schedule Factorization\n\n")
        handle.write(f"- Headers tested: {agg['headers_tested']}\n")
        handle.write(f"- Candidates tested: {agg['candidates_tested']}\n")
        handle.write(f"- Schedule words evaluated: {agg['schedule_words_evaluated']:,}\n")
        handle.write(f"- Reusable intermediate groups: {agg['reusable_intermediate_groups']}\n")
        handle.write(f"- Largest reusable group size: {agg['largest_reusable_group']}\n")
        handle.write(f"- Schedule operations eliminated: {agg['schedule_operations_eliminated']:,}\n")
        handle.write(f"- Total SHA-256 operations eliminated: {agg['total_sha256_operations_eliminated']:,}\n")
        handle.write(f"- Canonical baseline work: {agg['same_model_canonical_baseline_work']:,}\n")
        handle.write(f"- Factorized execution work: {agg['factorized_execution_work']:,}\n")
        handle.write(f"- Canonical oracle verification work: {agg['canonical_oracle_verification_work']:,}\n")
        handle.write(f"- Total experimental work: {agg['total_experimental_work']:,}\n")
        handle.write(f"- Factorized engine CCF: {agg['CCF_factorized_engine']:.6f}\n")
        handle.write(f"- Total experimental CCF: {agg['CCF']:.6f}\n")
        handle.write(f"- Alpha measured: {agg['alpha_measured']:.6f}\n")
        handle.write(f"- Schedule reconstruction mismatches: {agg['schedule_reconstruction_mismatches']}\n")
        handle.write(f"- State mismatches: {agg['state_mismatches']}\n")
        handle.write(f"- Digest mismatches: {agg['digest_mismatches']}\n")
        handle.write(f"- Predicate mismatches: {agg['predicate_mismatches']}\n")
        handle.write(f"- False Positives (FP): {agg['FP']}\n")
        handle.write(f"- False Negatives (FN): {agg['FN']}\n")
        handle.write(f"- Exact: {agg['exact']}\n\n")

        handle.write("## Per-Header Summary\n\n")
        handle.write("| Template | Candidates | Schedule Words Evaluated | Factorized Words/Candidate | Reusable Groups | Largest Group | Schedule Ops Eliminated | Digest Mismatches |\n")
        handle.write("|---|---:|---:|---:|---:|---:|---:|---:|\n")
        for hr in result["header_results"]:
            handle.write(
                f"| {hr['template_name']} | {hr['candidates_count']} | {hr['schedule_words_evaluated']:,} | "
                f"{hr['factorized_words_per_candidate']} | {hr['reusable_groups']} | {hr['largest_reusable_group']} | "
                f"{hr['schedule_ops_eliminated']:,} | {hr['digest_mismatches']} |\n"
            )
        handle.write("\n" + result["interpretation"] + "\n")


def main() -> None:
    result = run_stage55_part1()
    results_path = os.path.join(HERE, "stage55_part1_results.json")
    ledger_path = os.path.join(HERE, "stage55_part1_operation_ledger.json")
    report_path = os.path.join(HERE, "stage55_part1_report.md")

    with open(results_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)

    ledger = {
        "aggregate": result["aggregate"],
        "header_results": result["header_results"],
        "interpretation": result["interpretation"],
    }
    with open(ledger_path, "w", encoding="utf-8") as handle:
        json.dump(ledger, handle, indent=2, sort_keys=True)

    write_report(result, report_path)
    print(f"Stage 55 Part 1 complete: {results_path}")


if __name__ == "__main__":
    main()
