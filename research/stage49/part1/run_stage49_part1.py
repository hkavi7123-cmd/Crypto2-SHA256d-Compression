"""Generate Stage 49 Part 1 results, operation ledger, and report."""

from __future__ import annotations

import json
import os
from typing import Any

from research.stage49.part1.mitm_compression_discovery import run_stage49_part1

HERE = os.path.dirname(__file__)


def _write_report(result: dict[str, Any], path: str) -> None:
    aggregate = result["aggregate"]
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 49 Part 1: Bidirectional / Meet-in-the-Middle Compression Discovery\n\n")
        handle.write(f"- N values: {result['N_values']}\n")
        handle.write(f"- Split rounds per compression: {result['split_rounds']}\n")
        handle.write(f"- Same-model canonical baseline: {aggregate['same_model_canonical_baseline_work']:,}\n")
        handle.write(f"- Forward shared / candidate work: {aggregate['forward_shared_work']:,} / {aggregate['forward_candidate_work']:,}\n")
        handle.write(f"- Backward shared / candidate work: {aggregate['backward_shared_work']:,} / {aggregate['backward_candidate_work']:,}\n")
        handle.write(f"- Middle-state representation: {aggregate['middle_state_representation_cost_bits']:,} bits\n")
        handle.write(f"- Matching/indexing / reconstruction / verification: {aggregate['matching_indexing_work']:,} / {aggregate['reconstruction_work']:,} / {aggregate['verification_work']:,}\n")
        handle.write(f"- Total work / CCF: {aggregate['total_work']:,} / {aggregate['CCF']:.9f}\n")
        handle.write(f"- Work saved / SHA operations eliminated: {aggregate['work_saved_vs_canonical_baseline']:,} / {aggregate['sha256_operations_eliminated']}\n")
        handle.write(f"- Scaling alpha: {result['scaling']['alpha']:.6f}\n")
        handle.write(f"- Reusable middle structures: {aggregate['exact_reusable_middle_structures']}\n")
        handle.write(f"- Forward/backward/final/digest mismatches: {aggregate['forward_middle_state_mismatches']} / {aggregate['backward_middle_state_mismatches']} / {aggregate['reconstructed_final_state_mismatches']} / {aggregate['digest_mismatches']}\n")
        handle.write(f"- FP / FN / exact: {aggregate['FP']} / {aggregate['FN']} / {aggregate['exact']}\n\n")
        handle.write("## Per-N Summary\n\n")
        for case in result["benchmark_cases"]:
            handle.write(
                f"- N={case['N']}: baseline={case['same_model_canonical_baseline_work']:,}, "
                f"total={case['total_work']:,}, CCF={case['CCF']:.9f}, "
                f"middle bits={case['middle_state_representation_cost_bits']:,}, "
                f"reusable structures={sum(item['exact_reusable_middle_structures'] for split in case['split_summaries'] for item in split['compressions'])}, "
                f"exact={case['exact']}\n"
            )
            for split in case["split_summaries"]:
                for compression in split["compressions"]:
                    reuse = compression["exact_reusable_middle_structures"]
                    unique = compression["unique_state_and_remaining_schedule_pairs"]
                    handle.write(
                        f"  Round {split['split_round']} {compression['compression']}: "
                        f"unique state+suffix-schedule pairs={unique}/{case['N']}, reusable duplicate members={reuse}\n"
                    )
        handle.write("\n## Carry Analysis\n\n")
        for case in result["benchmark_cases"]:
            for compression, carry in case["carry_variation"].items():
                handle.write(
                    f"- N={case['N']} {compression}: carry-mask differences vs nonce 0: "
                    f"schedule={carry['carry_mask_differences_vs_nonce_0']['schedule']}, "
                    f"rounds={carry['carry_mask_differences_vs_nonce_0']['round']}, "
                    f"feed-forward={carry['carry_mask_differences_vs_nonce_0']['feed_forward']}\n"
                )
        handle.write("\n")
        handle.write(result["interpretation"] + "\n")


def main() -> None:
    result = run_stage49_part1()
    results_path = os.path.join(HERE, "stage49_part1_results.json")
    ledger_path = os.path.join(HERE, "stage49_part1_operation_ledger.json")
    report_path = os.path.join(HERE, "stage49_part1_report.md")
    with open(results_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
    ledger = {
        "operation_model": result["operation_model"],
        "aggregate": result["aggregate"],
        "per_N": {
            str(case["N"]): {key: value for key, value in case.items() if key != "carry_variation"}
            | {"carry_variation": case["carry_variation"]}
            for case in result["benchmark_cases"]
        },
        "scaling": result["scaling"],
    }
    with open(ledger_path, "w", encoding="utf-8") as handle:
        json.dump(ledger, handle, indent=2, sort_keys=True)
    _write_report(result, report_path)
    print(f"Stage 49 Part 1 complete: {results_path}")


if __name__ == "__main__":
    main()