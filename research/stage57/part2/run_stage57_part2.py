"""Runner script for Stage 57 Part 2: Second-Order Message-Schedule Factorization Scaling."""

from __future__ import annotations

import json
import os
from typing import Any

from research.stage57.part2.stage57_part2_scaling import run_stage57_part2

HERE = os.path.dirname(__file__)


def write_report(result: dict[str, Any], path: str) -> None:
    agg = result["aggregate"]
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 57 Part 2: Second-Order Message-Schedule Factorization Scaling\n\n")
        handle.write("## Executive Summary\n\n")
        handle.write(f"- Headers tested: {agg['headers_tested']}\n")
        handle.write(f"- Batch sizes tested: {agg['batch_sizes_tested']}\n")
        handle.write(f"- Total candidate evaluations: {agg['total_candidate_evaluations']:,}\n")
        handle.write(f"- Cumulative net operations eliminated: {agg['cumulative_net_operations_eliminated']:,}\n")
        handle.write(f"- Asymptotic scaling alpha: {agg['asymptotic_alpha']:.6f}\n")
        handle.write(f"- Maximum Factorized Engine CCF: {agg['max_engine_ccf']:.6f}\n")
        handle.write(f"- Total reconstruction mismatches: {agg['total_reconstruction_mismatches']}\n")
        handle.write(f"- Total state mismatches: {agg['total_state_mismatches']}\n")
        handle.write(f"- Total digest mismatches: {agg['total_digest_mismatches']}\n")
        handle.write(f"- Total predicate mismatches: {agg['total_predicate_mismatches']}\n")
        handle.write(f"- Total False Positives (FP): {agg['total_FP']}\n")
        handle.write(f"- Total False Negatives (FN): {agg['total_FN']}\n")
        handle.write(f"- Exactness status: {agg['exactness']}\n\n")

        handle.write("## Per-Batch Summary\n\n")
        handle.write("| Batch Size | Headers | Candidates | FO Setup Ops | SO Setup Ops | Total Setup Ops | Gross Ops Eliminated | Net Ops Eliminated | Baseline Full Work | Factorized Full Work | Engine CCF | Alpha |\n")
        handle.write("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n")
        for br in result["batch_results"]:
            handle.write(
                f"| {br['batch_size']} | {br['headers_tested']} | {br['total_candidates']:,} | "
                f"{br['first_order_setup_operations']} | {br['second_order_setup_operations']} | "
                f"{br['total_setup_overhead']} | {br['gross_operations_eliminated']:,} | "
                f"{br['net_operations_eliminated']:,} | {br['full_sha256d_baseline_work']:,} | "
                f"{br['optimized_full_sha256d_work']:,} | {br['Factorized_Engine_CCF']:.6f} | "
                f"{br['scaling_alpha']:.6f} |\n"
            )
        handle.write("\n" + result["interpretation"] + "\n")


def main() -> None:
    result = run_stage57_part2()
    results_path = os.path.join(HERE, "stage57_part2_results.json")
    ledger_path = os.path.join(HERE, "stage57_part2_operation_ledger.json")
    report_path = os.path.join(HERE, "stage57_part2_report.md")

    with open(results_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)

    ledger = {
        "aggregate": result["aggregate"],
        "batch_results": result["batch_results"],
        "interpretation": result["interpretation"],
    }
    with open(ledger_path, "w", encoding="utf-8") as handle:
        json.dump(ledger, handle, indent=2, sort_keys=True)

    write_report(result, report_path)
    print(f"Stage 57 Part 2 complete: {results_path}")


if __name__ == "__main__":
    main()
