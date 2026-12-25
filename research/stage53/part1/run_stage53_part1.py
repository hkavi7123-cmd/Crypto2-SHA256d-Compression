"""Generate Stage 53 Part 1 results, operation ledger, and report."""

from __future__ import annotations

import json
import os
from typing import Any

from research.stage53.part1.stage53_part1_state_equivalence import run_stage53_part1

HERE = os.path.dirname(__file__)


def write_report(result: dict[str, Any], path: str) -> None:
    agg = result["aggregate"]
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 53 Part 1: Exact State-Transition Equivalence Test\n\n")
        handle.write(f"- Headers tested: {agg['headers_tested']}\n")
        handle.write(f"- Candidates tested: {agg['candidates_tested']}\n")
        handle.write(f"- Transition points / state evaluations checked: {agg['transition_points_checked']:,}\n")
        handle.write(f"- Exact state-equivalence groups: {agg['exact_state_equivalence_groups']:,}\n")
        handle.write(f"- Number of groups containing >1 candidate: {agg['groups_containing_gt_1_candidate']}\n")
        handle.write(f"- Largest equivalence group size: {agg['largest_equivalence_group']}\n")
        handle.write(f"- Total candidates participating in reusable groups: {agg['total_candidates_in_reusable_groups']}\n")
        handle.write(f"- SHA-256 operations theoretically eliminated: {agg['sha256_operations_theoretically_eliminated']}\n")
        handle.write(f"- SHA-256 operations actually eliminated: {agg['sha256_operations_actually_eliminated']}\n")
        handle.write(f"- Candidate trace generation / canonical baseline work: {agg['same_model_canonical_baseline_work']:,}\n")
        handle.write(f"- Canonical oracle verification work: {agg['canonical_oracle_verification_work']:,}\n")
        handle.write(f"- Transition state grouping work: {agg['transition_state_grouping_work']:,}\n")
        handle.write(f"- Total experimental work: {agg['total_experimental_work']:,}\n")
        handle.write(f"- Cumulative Compression Factor (CCF): {agg['CCF']:.6f}\n")
        handle.write(f"- Alpha measured: {agg['alpha_measured']}\n")
        handle.write(f"- Predicate mismatches: {agg['predicate_mismatches']}\n")
        handle.write(f"- False Positives (FP): {agg['FP']}\n")
        handle.write(f"- False Negatives (FN): {agg['FN']}\n")
        handle.write(f"- Digest / state mismatches: {agg['digest_state_mismatches']}\n")
        handle.write(f"- Exact: {agg['exact']}\n\n")

        handle.write("## Per-Header Summary\n\n")
        handle.write("| Template | Candidates | Checkpoints Evaluated | State Equivalence Groups | Groups > 1 | Largest Group | Reusable Candidates | Digest Mismatches |\n")
        handle.write("|---|---:|---:|---:|---:|---:|---:|---:|\n")
        for hr in result["header_results"]:
            handle.write(
                f"| {hr['template_name']} | {hr['candidates_count']} | {hr['transition_checkpoints_checked']:,} | "
                f"{hr['state_equivalence_groups']:,} | {hr['groups_gt_1']} | {hr['largest_equivalence_group']} | "
                f"{hr['reusable_candidates_count']} | {hr['digest_mismatches']} |\n"
            )
        handle.write("\n" + result["interpretation"] + "\n")


def main() -> None:
    result = run_stage53_part1()
    results_path = os.path.join(HERE, "stage53_part1_results.json")
    ledger_path = os.path.join(HERE, "stage53_part1_operation_ledger.json")
    report_path = os.path.join(HERE, "stage53_part1_report.md")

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
    print(f"Stage 53 Part 1 complete: {results_path}")


if __name__ == "__main__":
    main()
