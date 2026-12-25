"""Runner script for Stage 57 Part 1: Second-Order Message-Schedule Factorization."""

from __future__ import annotations

import json
import os
from typing import Any

from research.stage57.part1.stage57_part1_second_order_schedule import run_stage57_part1

HERE = os.path.dirname(__file__)


def write_report(result: dict[str, Any], path: str) -> None:
    agg = result["aggregate"]
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 57 Part 1: Second-Order Message-Schedule Factorization\n\n")
        handle.write("## Executive Summary\n\n")
        handle.write(f"- Headers tested: {agg['headers_tested']}\n")
        handle.write(f"- Candidates tested: {agg['candidates_tested']}\n")
        handle.write(f"- First-order reusable operations (setup total): {agg['first_order_reusable_operations']}\n")
        handle.write(f"- Second-order reusable operations (setup total): {agg['second_order_reusable_operations']}\n")
        handle.write(f"- Second-order setup/factorization operations (total): {agg['second_order_setup_factorization_operations']}\n")
        handle.write(f"- Candidate-specific schedule operations: {agg['candidate_specific_operations']:,}\n")
        handle.write(f"- Gross operations eliminated: {agg['gross_operations_eliminated']:,}\n")
        handle.write(f"- Setup overhead: {agg['setup_overhead']}\n")
        handle.write(f"- Net operations eliminated: {agg['net_operations_eliminated']:,}\n")
        handle.write(f"- Canonical schedule work: {agg['canonical_schedule_work']:,}\n")
        handle.write(f"- Second-order factorized schedule work: {agg['second_order_factorized_schedule_work']:,}\n")
        handle.write(f"- Full SHA-256d baseline work: {agg['full_sha256d_baseline_work']:,}\n")
        handle.write(f"- Optimized full SHA-256d work: {agg['optimized_full_sha256d_work']:,}\n")
        handle.write(f"- Canonical oracle verification work: {agg['canonical_oracle_verification_work']:,}\n")
        handle.write(f"- Schedule verification work: {agg['schedule_verification_work']:,}\n")
        handle.write(f"- Total experimental work: {agg['total_experimental_work']:,}\n")
        handle.write(f"- Factorized Engine CCF: {agg['Factorized_Engine_CCF']:.6f}\n")
        handle.write(f"- Total Experimental CCF: {agg['Total_Experimental_CCF']:.6f}\n")
        handle.write(f"- Scaling alpha: {agg['scaling_alpha']:.6f}\n")
        handle.write(f"- Reconstruction mismatches: {agg['reconstruction_mismatches']}\n")
        handle.write(f"- State mismatches: {agg['state_mismatches']}\n")
        handle.write(f"- Digest mismatches: {agg['digest_mismatches']}\n")
        handle.write(f"- Predicate mismatches: {agg['predicate_mismatches']}\n")
        handle.write(f"- False Positives (FP): {agg['FP']}\n")
        handle.write(f"- False Negatives (FN): {agg['FN']}\n")
        handle.write(f"- Exactness result: {agg['exactness_result']}\n\n")

        handle.write("## Per-Header Summary\n\n")
        handle.write("| Template | Candidates | FO Ops | SO Ops | Setup Ops | Gross Ops Eliminated | Net Ops Eliminated | Canonical Sched Work | Factorized Sched Work |\n")
        handle.write("|---|---:|---:|---:|---:|---:|---:|---:|---:|\n")
        for hr in result["header_results"]:
            handle.write(
                f"| {hr['template_name']} | {hr['candidates_count']} | {hr['first_order_ops']} | "
                f"{hr['second_order_ops']} | {hr['setup_ops']} | {hr['gross_ops_eliminated']:,} | "
                f"{hr['net_ops_eliminated']:,} | {hr['canonical_schedule_work']:,} | "
                f"{hr['factorized_schedule_work']:,} |\n"
            )
        handle.write("\n" + result["interpretation"] + "\n")


def main() -> None:
    result = run_stage57_part1()
    results_path = os.path.join(HERE, "stage57_part1_results.json")
    ledger_path = os.path.join(HERE, "stage57_part1_operation_ledger.json")
    report_path = os.path.join(HERE, "stage57_part1_report.md")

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
    print(f"Stage 57 Part 1 complete: {results_path}")


if __name__ == "__main__":
    main()
