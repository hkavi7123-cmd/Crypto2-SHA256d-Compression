"""Generate Stage 55 Part 2 results, operation ledger, and report."""

from __future__ import annotations

import json
import os
from typing import Any

from research.stage55.part2.stage55_part2_schedule_scaling import run_stage55_part2

HERE = os.path.dirname(__file__)


def write_report(result: dict[str, Any], path: str) -> None:
    agg = result["aggregate"]
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 55 Part 2: Message-Schedule Factorization Scaling\n\n")
        handle.write(f"- Headers tested: {agg['headers_tested']}\n")
        handle.write(f"- Batch sizes tested: {agg['batch_sizes_tested']}\n")
        handle.write(f"- Total candidate evaluations: {agg['total_candidate_evaluations']:,}\n")
        handle.write(f"- Cumulative net operations eliminated: {agg['cumulative_net_operations_eliminated']:,}\n")
        handle.write(f"- Asymptotic alpha (N={agg['batch_sizes_tested'][-1]}): {agg['asymptotic_alpha']:.6f}\n")
        handle.write(f"- Maximum Factorized Engine CCF (N={agg['batch_sizes_tested'][-1]}): {agg['max_engine_ccf']:.6f}\n")
        handle.write(f"- Total schedule reconstruction mismatches: {agg['total_reconstruction_mismatches']}\n")
        handle.write(f"- Total state mismatches: {agg['total_state_mismatches']}\n")
        handle.write(f"- Total digest mismatches: {agg['total_digest_mismatches']}\n")
        handle.write(f"- Total predicate mismatches: {agg['total_predicate_mismatches']}\n")
        handle.write(f"- Total False Positives (FP): {agg['total_FP']}\n")
        handle.write(f"- Total False Negatives (FN): {agg['total_FN']}\n")
        handle.write(f"- Exact: {agg['exact']}\n\n")

        handle.write("## Scaling Metrics by Batch Size\n\n")
        handle.write(
            "| Batch Size (N) | Total Candidates | Canon Sched Work | Fact Sched Work "
            "| Reusable Sched Ops | Setup Ops | Cand-Specific Sched Ops "
            "| Gross Ops Saved | Net Ops Saved | Canon Baseline Work | Fact Engine Work "
            "| Engine CCF | Measured Alpha |\n"
        )
        handle.write(
            "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n"
        )
        for br in result["batch_results"]:
            handle.write(
                f"| {br['candidates_per_batch']} "
                f"| {br['total_candidates']:,} "
                f"| {br['canonical_schedule_work']:,} "
                f"| {br['factorized_schedule_work']:,} "
                f"| {br['reusable_schedule_operations']} "
                f"| {br['factorization_setup_operations']} "
                f"| {br['candidate_specific_schedule_operations']:,} "
                f"| {br['gross_operations_eliminated']:,} "
                f"| {br['net_operations_eliminated']:,} "
                f"| {br['full_sha256d_baseline_work']:,} "
                f"| {br['full_sha256d_factorized_work']:,} "
                f"| {br['Factorized_Engine_CCF']:.6f} "
                f"| {br['measured_alpha']:.6f} |\n"
            )

        handle.write("\n## Per-Header Scaling Records\n\n")
        handle.write("| Header | Batch Size | Setup Ops | Gross Eliminated | Net Eliminated | Canon Sched | Fact Sched |\n")
        handle.write("|---|---:|---:|---:|---:|---:|---:|\n")
        for br in result["batch_results"]:
            for hr in br["header_scaling_records"]:
                handle.write(
                    f"| {hr['template_name']} "
                    f"| {hr['batch_size']} "
                    f"| {hr['setup_ops']} "
                    f"| {hr['gross_ops_eliminated']:,} "
                    f"| {hr['net_ops_eliminated']:,} "
                    f"| {hr['canonical_schedule_work']:,} "
                    f"| {hr['factorized_schedule_work']:,} |\n"
                )

        handle.write("\n## Alpha Scaling\n\n")
        handle.write("| Batch Size | Alpha | Engine CCF |\n")
        handle.write("|---:|---:|---:|\n")
        for bs_key in sorted(agg["scaling_alpha_by_batch_size"].keys(), key=int):
            alpha = agg["scaling_alpha_by_batch_size"][bs_key]
            ccf = agg["engine_ccf_by_batch_size"][bs_key]
            handle.write(f"| {bs_key} | {alpha:.6f} | {ccf:.6f} |\n")

        handle.write(f"\n## Interpretation\n\n{result['interpretation']}\n")


def main() -> None:
    result = run_stage55_part2()
    results_path = os.path.join(HERE, "stage55_part2_results.json")
    ledger_path = os.path.join(HERE, "stage55_part2_operation_ledger.json")
    report_path = os.path.join(HERE, "stage55_part2_report.md")

    with open(results_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)

    # Operation ledger: exclude verbose header_scaling_records for compactness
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
    print(f"Stage 55 Part 2 complete: {results_path}")


if __name__ == "__main__":
    main()
