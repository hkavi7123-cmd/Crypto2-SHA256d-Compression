"""Generate Stage 52 Part 2 results, operation ledger, and report."""

from __future__ import annotations

import json
import os
from typing import Any

from research.stage52.part2.stage52_part2_adaptive_partition import run_stage52_part2

HERE = os.path.dirname(__file__)


def write_report(result: dict[str, Any], path: str) -> None:
    agg = result["aggregate"]
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 52 Part 2: Nonce-Domain Adaptive Subspace Compression\n\n")
        handle.write(f"- Headers tested: {agg['headers_tested']}\n")
        handle.write(f"- Candidates tested: {agg['candidates_tested']}\n")
        handle.write(f"- Total adaptive subspaces (nodes): {agg['total_subspaces']}\n")
        handle.write(f"- Homogeneous subspaces: {agg['homogeneous_subspaces']}\n")
        handle.write(f"- Heterogeneous subspaces: {agg['heterogeneous_subspaces']}\n")
        handle.write(f"- Maximum recursion depth: {agg['maximum_recursion_depth']}\n")
        handle.write(f"- Largest final homogeneous subspace: {agg['largest_final_homogeneous_subspace']}\n")
        handle.write(f"- Candidates covered by homogeneous subspaces: {agg['candidates_covered_by_homogeneous_subspaces']}\n")
        handle.write(f"- Reusable SHA-256 operations: {agg['reusable_sha256_operations']}\n")
        handle.write(f"- Gross SHA-256 operations eliminated: {agg['gross_sha256_operations_eliminated']}\n")
        handle.write(f"- Partition construction overhead: {agg['partition_construction_overhead']:,}\n")
        handle.write(f"- Net SHA-256 operations eliminated: {agg['net_sha256_operations_eliminated']:,}\n")
        handle.write(f"- Canonical baseline work: {agg['same_model_canonical_baseline_work']:,}\n")
        handle.write(f"- Canonical oracle verification work: {agg['canonical_oracle_verification_work']:,}\n")
        handle.write(f"- Total experimental work: {agg['total_experimental_work']:,}\n")
        handle.write(f"- Cumulative Compression Factor (CCF): {agg['CCF']:.6f}\n")
        handle.write(f"- Alpha measured: {agg['alpha_measured']}\n")
        handle.write(f"- Predicate mismatches: {agg['predicate_mismatches']}\n")
        handle.write(f"- State mismatches: {agg['state_mismatches']}\n")
        handle.write(f"- Digest mismatches: {agg['digest_mismatches']}\n")
        handle.write(f"- False Positives (FP): {agg['FP']}\n")
        handle.write(f"- False Negatives (FN): {agg['FN']}\n")
        handle.write(f"- Exact: {agg['exact']}\n\n")

        handle.write("## Per-Order Summary\n\n")
        handle.write("| Template | Bit Order Strategy | Total Subspaces | Homogeneous | Heterogeneous | Max Depth | Largest Homogeneous | Covered Candidates | Partition Ops |\n")
        handle.write("|---|---|---:|---:|---:|---:|---:|---:|---:|\n")
        for res in result["partition_order_results"]:
            handle.write(
                f"| {res['template']} | {res['partition_order']} | {res['total_subspaces']} | "
                f"{res['homogeneous_subspaces']} | {res['heterogeneous_subspaces']} | {res['max_recursion_depth']} | "
                f"{res['largest_final_homogeneous_subspace']} | {res['candidates_covered_by_homogeneous_subspaces']} | "
                f"{res['partition_construction_ops']:,} |\n"
            )
        handle.write("\n" + result["interpretation"] + "\n")


def main() -> None:
    result = run_stage52_part2()
    results_path = os.path.join(HERE, "stage52_part2_results.json")
    ledger_path = os.path.join(HERE, "stage52_part2_operation_ledger.json")
    report_path = os.path.join(HERE, "stage52_part2_report.md")

    with open(results_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)

    ledger = {
        "aggregate": result["aggregate"],
        "partition_order_summaries": [
            {k: v for k, v in res.items() if k != "nodes"}
            for res in result["partition_order_results"]
        ],
        "interpretation": result["interpretation"],
    }
    with open(ledger_path, "w", encoding="utf-8") as handle:
        json.dump(ledger, handle, indent=2, sort_keys=True)

    write_report(result, report_path)
    print(f"Stage 52 Part 2 complete: {results_path}")


if __name__ == "__main__":
    main()
