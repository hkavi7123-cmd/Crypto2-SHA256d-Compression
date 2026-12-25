"""Generate Stage 52 Part 1 results, operation ledger, and report."""

from __future__ import annotations

import json
import os
from typing import Any

from research.stage52.part1.nonce_subspace_partition import run_stage52_part1

HERE = os.path.dirname(__file__)


def _write_report(result: dict[str, Any], path: str) -> None:
    aggregate = result["aggregate"]
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 52 Part 1: Exact Nonce-Domain Subspace Partitioning\n\n")
        handle.write(f"- Header templates / partition trees: 2 / {aggregate['partition_trees']}\n")
        handle.write("- Initial cube: 8 nonce bits (256 candidates per header)\n")
        handle.write(f"- Candidate trace generation / same-model baseline: {aggregate['candidate_trace_generation_work']:,}\n")
        handle.write(f"- Partition construction / predicate classification: {aggregate['partition_construction_work']:,} / {aggregate['predicate_classification_work']:,}\n")
        handle.write(f"- Exact-signature indexing / canonical oracle verification: {aggregate['signature_index_work']:,} / {aggregate['canonical_oracle_verification_work']:,}\n")
        handle.write(f"- Total work / CCF: {aggregate['total_work']:,} / {aggregate['CCF']:.6f}\n")
        handle.write(f"- Maximum observed single-partition reuse potential: {aggregate['maximum_single_subspace_partition_reuse_potential']:,}\n")
        handle.write(f"- SHA work actually eliminated: {aggregate['sha_work_actually_eliminated']}\n")
        handle.write(f"- Digest/predicate mismatches / FP / FN: {aggregate['digest_mismatches']} / {aggregate['FP']} / {aggregate['FN']} / {aggregate['FN']}\n")
        handle.write(f"- Exact: {aggregate['exact']}\n\n")
        for partition in result["benchmark_cases"]:
            handle.write(f"## {partition['template']} / {partition['partition_order']}\n\n")
            handle.write(f"- Bit order: {partition['bit_order']}\n")
            handle.write(f"- Subspaces across all depths: {partition['subspace_count_across_all_depths']}\n")
            handle.write(f"- Partition construction work: {partition['partition_construction_work']:,}\n")
            handle.write(f"- Predicate classification / signature index work: {partition['predicate_classification_work']:,} / {partition['signature_index_work']:,}\n\n")
            handle.write("| Depth | Subspaces | Size histogram | Homogeneous | Heterogeneous | Shared schedule/round/feed-forward classes | Potential SHA work |\n")
            handle.write("|---:|---:|---|---:|---:|---|---:|\n")
            for depth in partition["depth_summaries"]:
                shared = (
                    f"{depth['shared_schedule_expansion_classes']}/"
                    f"{depth['shared_round_operation_classes']}/"
                    f"{depth['shared_feed_forward_classes']}"
                )
                handle.write(
                    f"| {depth['depth']} | {depth['subspace_count']} | {depth['subspace_size_histogram']} | "
                    f"{depth['homogeneous_subspaces']} | {depth['heterogeneous_subspaces']} | {shared} | "
                    f"{depth['potential_reusable_sha_work']:,}* |\n"
                )
            handle.write("\n*Potential is a post-hoc signature count; no SHA work was actually eliminated.\n\n")
        handle.write(result["interpretation"] + "\n")


def main() -> None:
    result = run_stage52_part1()
    results_path = os.path.join(HERE, "stage52_part1_results.json")
    ledger_path = os.path.join(HERE, "stage52_part1_operation_ledger.json")
    report_path = os.path.join(HERE, "stage52_part1_report.md")
    with open(results_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
    ledger = {
        "operation_model": result["operation_model"],
        "aggregate": result["aggregate"],
        "partition_summaries": [
            {key: value for key, value in partition.items() if key != "subspaces"}
            for partition in result["benchmark_cases"]
        ],
    }
    with open(ledger_path, "w", encoding="utf-8") as handle:
        json.dump(ledger, handle, indent=2, sort_keys=True)
    _write_report(result, report_path)
    print(f"Stage 52 Part 1 complete: {results_path}")


if __name__ == "__main__":
    main()