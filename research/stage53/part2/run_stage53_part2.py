"""Generate Stage 53 Part 2 results, operation ledger, and report."""

from __future__ import annotations

import json
import os
from typing import Any

from research.stage53.part2.stage53_part2_reduced_state import run_stage53_part2

HERE = os.path.dirname(__file__)


def write_report(result: dict[str, Any], path: str) -> None:
    agg = result["aggregate"]
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 53 Part 2: Exact State-Transition Equivalence with Reduced States\n\n")
        handle.write(f"- Headers tested: {agg['headers_tested']}\n")
        handle.write(f"- Candidates tested: {agg['candidates_tested']}\n")
        handle.write(f"- Reduced-state definitions tested: {agg['reduced_state_definitions_tested']}\n")
        handle.write(f"- Transition points / checkpoints evaluated: {agg['transition_points']:,}\n")
        handle.write(f"- Candidate groups formed: {agg['candidate_groups']:,}\n")
        handle.write(f"- Groups containing multiple candidates: {agg['groups_containing_multiple_candidates']}\n")
        handle.write(f"- Largest reusable group size: {agg['largest_reusable_group']}\n")
        handle.write(f"- Candidates covered by reusable groups: {agg['candidates_covered_by_reusable_groups']}\n")
        handle.write(f"- SHA-256 operations eliminated: {agg['sha256_operations_eliminated']}\n")
        handle.write(f"- Grouping / reconstruction overhead: {agg['grouping_reconstruction_overhead']:,}\n")
        handle.write(f"- Net operations eliminated: {agg['net_operations_eliminated']:,}\n")
        handle.write(f"- Canonical baseline work: {agg['same_model_canonical_baseline_work']:,}\n")
        handle.write(f"- Canonical oracle verification work: {agg['canonical_oracle_verification_work']:,}\n")
        handle.write(f"- Total experimental work: {agg['total_experimental_work']:,}\n")
        handle.write(f"- Cumulative Compression Factor (CCF): {agg['CCF']:.6f}\n")
        handle.write(f"- Alpha measured: {agg['alpha_measured']}\n")
        handle.write(f"- State mismatches: {agg['state_mismatches']}\n")
        handle.write(f"- Digest mismatches: {agg['digest_mismatches']}\n")
        handle.write(f"- Predicate mismatches: {agg['predicate_mismatches']}\n")
        handle.write(f"- False Positives (FP): {agg['FP']}\n")
        handle.write(f"- False Negatives (FN): {agg['FN']}\n")
        handle.write(f"- Exact: {agg['exact']}\n\n")

        handle.write("## Per-Header Summary\n\n")
        handle.write("| Template | Candidates | Checkpoints Evaluated | Reduced State Groups | Groups > 1 | Largest Group | Reusable Candidates | Digest Mismatches |\n")
        handle.write("|---|---:|---:|---:|---:|---:|---:|---:|\n")
        for ds in result["definition_summaries"]:
            handle.write(
                f"| {ds['template_name']} | {ds['candidates_count']} | {ds['checkpoints_evaluated']:,} | "
                f"{ds['reduced_state_groups']:,} | {ds['groups_gt_1']} | {ds['largest_group']} | "
                f"{ds['reusable_candidates']} | {ds['digest_mismatches']} |\n"
            )
        handle.write("\n" + result["interpretation"] + "\n")


def main() -> None:
    result = run_stage53_part2()
    results_path = os.path.join(HERE, "stage53_part2_results.json")
    ledger_path = os.path.join(HERE, "stage53_part2_operation_ledger.json")
    report_path = os.path.join(HERE, "stage53_part2_report.md")

    with open(results_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)

    ledger = {
        "aggregate": result["aggregate"],
        "definition_summaries": result["definition_summaries"],
        "interpretation": result["interpretation"],
    }
    with open(ledger_path, "w", encoding="utf-8") as handle:
        json.dump(ledger, handle, indent=2, sort_keys=True)

    write_report(result, report_path)
    print(f"Stage 53 Part 2 complete: {results_path}")


if __name__ == "__main__":
    main()
