"""Generate Stage 54 Part 1 results, operation ledger, and report."""

from __future__ import annotations

import json
import os
from typing import Any

from research.stage54.part1.stage54_part1_differential_automaton import run_stage54_part1

HERE = os.path.dirname(__file__)


def write_report(result: dict[str, Any], path: str) -> None:
    agg = result["aggregate"]
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 54 Part 1: Differential State Automaton Test\n\n")
        handle.write(f"- Headers tested: {agg['headers']}\n")
        handle.write(f"- Candidates tested: {agg['candidates']}\n")
        handle.write(f"- Transition points / checkpoints evaluated: {agg['transition_points']:,}\n")
        handle.write(f"- Unique differential states: {agg['unique_differential_states']:,}\n")
        handle.write(f"- Unique differential transitions: {agg['unique_differential_transitions']:,}\n")
        handle.write(f"- Repeated differential-transition classes: {agg['repeated_differential_transition_classes']}\n")
        handle.write(f"- Largest reusable class size: {agg['largest_reusable_class']}\n")
        handle.write(f"- Candidates represented by reusable classes: {agg['candidates_represented_by_reusable_classes']}\n")
        handle.write(f"- SHA-256 operations actually eliminated: {agg['sha256_operations_actually_eliminated']}\n")
        handle.write(f"- Candidate trace generation / canonical baseline work: {agg['same_model_canonical_baseline_work']:,}\n")
        handle.write(f"- Canonical oracle verification work: {agg['canonical_oracle_verification_work']:,}\n")
        handle.write(f"- Differential automaton state work: {agg['differential_automaton_state_work']:,}\n")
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
        handle.write("| Template | Candidates | Checkpoints Evaluated | Unique Diff States | Unique Diff Transitions | Repeated Classes | Largest Class | Reusable Candidates | Digest Mismatches |\n")
        handle.write("|---|---:|---:|---:|---:|---:|---:|---:|---:|\n")
        for hr in result["header_results"]:
            handle.write(
                f"| {hr['template_name']} | {hr['candidates_count']} | {hr['transition_checkpoints_checked']:,} | "
                f"{hr['unique_differential_states']:,} | {hr['unique_differential_transitions']:,} | "
                f"{hr['repeated_differential_transition_classes']} | {hr['largest_reusable_class']} | "
                f"{hr['reusable_candidates_count']} | {hr['digest_mismatches']} |\n"
            )
        handle.write("\n" + result["interpretation"] + "\n")


def main() -> None:
    result = run_stage54_part1()
    results_path = os.path.join(HERE, "stage54_part1_results.json")
    ledger_path = os.path.join(HERE, "stage54_part1_operation_ledger.json")
    report_path = os.path.join(HERE, "stage54_part1_report.md")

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
    print(f"Stage 54 Part 1 complete: {results_path}")


if __name__ == "__main__":
    main()
