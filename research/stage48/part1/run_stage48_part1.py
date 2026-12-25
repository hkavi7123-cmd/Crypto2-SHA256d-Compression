"""Generate Stage 48 Part 1 result, operation ledger, and report."""

from __future__ import annotations

import json
import os
from typing import Any

from research.stage48.part1.algebraic_operator_discovery import run_stage48_part1

HERE = os.path.dirname(__file__)


def _write_report(result: dict[str, Any], path: str) -> None:
    aggregate = result["aggregate"]
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 48 Part 1: Algebraic/Differential Operator Composition Discovery\n\n")
        handle.write(f"- Candidate sets: {result['N_values']}\n")
        handle.write(f"- Candidates / adjacent pairs: {aggregate['tested_candidates']} / {aggregate['candidate_pairs']}\n")
        handle.write("- Exact pairwise XOR/add operator size: 280 bits per 256-bit state delta (including opcode tags)\n")
        handle.write(f"- Same-model canonical baseline: {aggregate['same_model_canonical_baseline_work']:,}\n")
        handle.write(f"- Operator construction / application: {aggregate['operator_construction_work']:,} / {aggregate['operator_application_work']:,}\n")
        handle.write(f"- Candidate-specific correction / verification: {aggregate['candidate_specific_correction_work']:,} / {aggregate['verification_work']:,}\n")
        handle.write(f"- Total work / CCF: {aggregate['total_work']:,} / {aggregate['CCF']:.9f}\n")
        handle.write(f"- Work saved / SHA operations eliminated: {aggregate['work_saved_vs_same_model_baseline']:,} / {aggregate['sha256_operations_eliminated']}\n")
        handle.write(f"- Scaling alpha: {result['scaling']['alpha']:.6f}\n")
        handle.write(f"- State mismatches / digest mismatches / FP / FN: {aggregate['state_mismatches']} / {aggregate['digest_mismatches']} / {aggregate['FP']} / {aggregate['FN']}\n")
        handle.write(f"- Exactness gate: {aggregate['exact']}\n\n")
        handle.write("## Per-N Measurements\n\n")
        for case in result["benchmark_cases"]:
            ops = case["operator_families"]
            carry = ops["carry_differential_analysis"]
            handle.write(
                f"- N={case['N']}: pairs={case['candidate_pairs']}, baseline={case['same_model_canonical_baseline_work']:,}, "
                f"total={case['total_work']:,}, CCF={case['CCF']:.9f}, exact={case['exact']}\n"
            )
            handle.write(
                f"  Reused XOR/add state mismatched words={ops['reusable_first_pair_xor_delta']['state_mismatches_before_correction']}/"
                f"{ops['reusable_first_pair_modular_add_delta']['state_mismatches_before_correction']}; "
                f"rotation/shift/Ch/Maj mismatched words={ops['reusable_rotation_shift_ch_maj_composition']['state_mismatches']}\n"
            )
            handle.write(
                f"  Carry-sensitive XOR differential failures: schedule={carry['schedule']['xor_linearization_failures']}, "
                f"round={carry['round']['xor_linearization_failures']}, feed-forward={carry['feed_forward']['xor_linearization_failures']}\n"
            )
        handle.write("\n## Interpretation\n\n")
        handle.write(result["interpretation"] + "\n")
        handle.write("A pair-specific XOR/add delta is an exact encoding of the observed difference, not a predictive shortcut: constructing it requires the canonical target state. Reusing the first pair's operator fails on later candidates and requires candidate-specific corrections. Carry-sensitive XOR propagation failures are counted per addition site.\n")


def main() -> None:
    result = run_stage48_part1()
    results_path = os.path.join(HERE, "stage48_part1_results.json")
    ledger_path = os.path.join(HERE, "stage48_part1_operation_ledger.json")
    report_path = os.path.join(HERE, "stage48_part1_report.md")
    with open(results_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
    ledger = {
        "operation_model": result["operation_model"],
        "aggregate": result["aggregate"],
        "per_N": {
            str(case["N"]): {key: value for key, value in case.items() if key != "operator_families"}
            | {"operator_families": case["operator_families"]}
            for case in result["benchmark_cases"]
        },
        "scaling": result["scaling"],
    }
    with open(ledger_path, "w", encoding="utf-8") as handle:
        json.dump(ledger, handle, indent=2, sort_keys=True)
    _write_report(result, report_path)
    print(f"Stage 48 Part 1 complete: {results_path}")


if __name__ == "__main__":
    main()