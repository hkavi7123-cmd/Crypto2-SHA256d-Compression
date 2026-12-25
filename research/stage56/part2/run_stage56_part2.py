"""Generate Stage 56 Part 2 results, operation ledger, and report."""

from __future__ import annotations

import json
import os
from typing import Any

from research.stage56.part2.stage56_part2_scaling import run_stage56_part2

HERE = os.path.dirname(__file__)


def write_report(result: dict[str, Any], path: str) -> None:
    agg = result["aggregate"]
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 56 Part 2: Message-Schedule Factorization Scaling\n\n")
        handle.write(f"- Headers tested: {agg['headers_tested']}\n")
        handle.write(f"- Batch sizes tested: {agg['batch_sizes_tested']}\n")
        handle.write(f"- Total candidate evaluations: {agg['total_candidate_evaluations']:,}\n")
        handle.write(f"- Cumulative net operations eliminated: {agg['cumulative_net_operations_eliminated']:,}\n")
        handle.write(f"- Asymptotic scaling alpha (N=4096): {agg['asymptotic_alpha']:.6f}\n")
        handle.write(f"- Maximum Factorized Engine CCF (N=4096): {agg['max_engine_ccf']:.6f}\n")
        handle.write(f"- Total reconstruction mismatches: {agg['total_reconstruction_mismatches']}\n")
        handle.write(f"- Total state mismatches: {agg['total_state_mismatches']}\n")
        handle.write(f"- Total digest mismatches: {agg['total_digest_mismatches']}\n")
        handle.write(f"- Total predicate mismatches: {agg['total_predicate_mismatches']}\n")
        handle.write(f"- Total False Positives (FP): {agg['total_FP']}\n")
        handle.write(f"- Total False Negatives (FN): {agg['total_FN']}\n")
        handle.write(f"- Exact: {agg['exact']}\n\n")

        handle.write("## Scaling Metrics by Batch Size\n\n")
        handle.write("| Batch Size (N) | Total Candidates | Canon Sched Work | Fact Sched Work | Setup Ops | Gross Ops Saved | Net Ops Saved | Canon Baseline Work | Fact Engine Work | Engine CCF | Measured Alpha |\n")
        handle.write("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n")
        for br in result["batch_results"]:
            handle.write(
                f"| {br['batch_size']} | {br['candidates']:,} | {br['canonical_schedule_work']:,} | "
                f"{br['factorized_schedule_work']:,} | {br['setup_factorization_overhead']} | "
                f"{br['gross_operations_eliminated']:,} | {br['net_operations_eliminated']:,} | "
                f"{br['full_sha256d_baseline_work']:,} | {br['full_sha256d_factorized_work']:,} | "
                f"{br['Factorized_Engine_CCF']:.6f} | {br['measured_scaling_alpha']:.6f} |\n"
            )
        handle.write("\n" + result["interpretation"] + "\n")


def main() -> None:
    result = run_stage56_part2()
    results_path = os.path.join(HERE, "stage56_part2_results.json")
    ledger_path = os.path.join(HERE, "stage56_part2_operation_ledger.json")
    report_path = os.path.join(HERE, "stage56_part2_report.md")

    with open(results_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)

    ledger = {
        "aggregate": result["aggregate"],
        "batch_results": [
            {k: v for k, v in br.items() if k != "header_scaling_records"}
            for br in result["batch_results"]
        ],
        "interpretation": result["interpretation"],
    }
    with open(ledger_path, "w", encoding="utf-8") as handle:
        json.dump(ledger, handle, indent=2, sort_keys=True)

    write_report(result, report_path)
    print(f"Stage 56 Part 2 complete: {results_path}")


if __name__ == "__main__":
    main()
