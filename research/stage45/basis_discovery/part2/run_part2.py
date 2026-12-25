"""Run Stage 45 Part 2 basis transformation and carry divergence analysis."""

import json
import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT_DIR)

from research.stage45.basis_discovery.part2.basis_transform_carry import PART1_RESULTS_PATH, run_part2
from stage13.src.baseline.baseline_sha256d import GENESIS_HEADER_76

HERE = os.path.dirname(__file__)


def write_report(result, path):
    rows = []
    for case in result["benchmark_cases"]:
        mismatch_rounds = [row["round"] for row in case["rounds"] if row["basis_prediction_mismatch_candidates"]]
        rows.append(
            f"| {case['N']:,} | {case['part1_basis_rank']} | {case['part1_unique_corrections']:,} | "
            f"{mismatch_rounds[0] if mismatch_rounds else 'none'} | "
            f"{sum(row['basis_prediction_mismatch_candidates'] for row in case['rounds']):,} | "
            f"{case['exactness']['exact_candidate_correction_reconstruction']} | "
            f"{case['operation_counts']['C_total']:,} | {case['C_per_candidate']:.2f} | "
            f"{case['CCF_vs_same_model_baseline']:.6f} |"
        )
    largest = result["benchmark_cases"][-1]
    carry_rows = []
    for row in (largest["rounds"][0], largest["rounds"][12], largest["rounds"][32], largest["rounds"][-1]):
        carry_rows.append(
            f"| {row['round']} | {row['message_word_distinct_count']} | "
            f"{row['distinct_actual_input_states']} | "
            f"{row['basis_prediction_mismatch_candidates']}/{largest['N']} | "
            f"{', '.join(str(site['distinct_carry_patterns']) for site in row['carry_sites'])} | "
            f"{', '.join(str(site['maximum_carry_chain_span']) for site in row['carry_sites'])} |"
        )
    exactness = result["aggregate_exactness"]
    ledger = result["aggregate_operation_counts"]
    scaling = result["scaling"]
    report = f'''# Stage 45 Part 2 — Basis Transformation + Carry Divergence

## Scope
This experiment tests whether the Stage 45 Part 1 GF(2)^64 basis remains reusable through the remaining SHA-256 rounds. Part 1 does not serialize basis vectors or coefficients, so Part 2 deterministically replays Part 1 residual extraction, checks each N's rank/correction summary against the saved JSON, serializes the rebuilt basis in `stage45_part1_basis_replay.json`, and reloads it before probing.

## Method
For each round 4–63, transform the shared base state and each current basis delta using the base candidate's message word. Reconstruct predicted candidate outputs from Part 1 coefficients, compare to the recorded exact trace, and form explicit candidate-specific correction deltas. Record the exact modular-addition input pairs and carry masks at all seven round additions. Candidate trace generation, basis transforms, corrections, reconstruction, and canonical oracle work are all charged.

## Results
| N | Part 1 rank | Unique corrections | First prediction failure round | Prediction mismatches across rounds | Exact corrected reconstruction | Total work | Work/candidate | CCF |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(rows)}

## Carry and Sharing Sample: N={largest['N']:,}
| Round | Distinct schedule words | Distinct actual states | Basis prediction mismatches | Distinct carry masks by 7 addition sites | Max carry-run by site |
|---:|---:|---:|---:|---|---|
{chr(10).join(carry_rows)}

Every round record is in `stage45_part2_results.json`, including input/output XOR Hamming weights, state multiplicity, shared Sigma/Ch/Maj/T1/T2 counts, addition input diversity, carry-pattern count and chain span.

## Exactness
Candidates checked: {exactness['tested_candidates']:,}; per-round corrected-state reconstruction mismatches: {exactness['round_state_reconstruction_mismatches']}; final-state reconstruction mismatches: {exactness['final_state_reconstruction_mismatches']}; final SHA-256d mismatches: {exactness['digest_mismatches']}; FP: {exactness['FP']}; FN: {exactness['FN']}. All are required to be zero. Oracle: `{result['benchmark_cases'][0]['exactness']['oracle']}`.

## Operation Accounting
Aggregate categories: `{ledger}`. Aggregate C_total={result['aggregate_C_total']:,}; C_per_candidate={result['aggregate_C_per_candidate']:.2f}; same-model canonical baseline={result['same_model_canonical_baseline']:,}; CCF={result['aggregate_CCF']:.6f}. Full per-N ledger definitions are in `stage45_part2_operation_ledger.json`.

## Scaling
Fit `{scaling['model']}` by {scaling['method']}. $\\alpha={scaling['alpha']:.6f}$, original-work RMSE={scaling['work_unit_rmse']:.4g}, $R^2={scaling['work_unit_r_squared']:.6f}$. Classification: **{scaling['classification']}** over these six finite N values. No sublinear result is assumed.

## Interpretation
Representation compression is the Part 1 storage description. Reusable computation is tested by exact basis-prediction match rates and shared intermediate counts. Actual computational compression requires lower total work after candidate corrections, carry handling, reconstruction, and oracle verification. Here exact candidate corrections are explicitly retained; a smaller basis or shared intermediate count alone is not a compression claim.
'''
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(report)


def main():
    result = run_part2(GENESIS_HEADER_76, HERE, PART1_RESULTS_PATH)
    ledger = {
        "stage": result["stage"],
        "category_totals": result["aggregate_operation_counts"],
        "per_N": {str(case["N"]): case["operation_counts"] for case in result["benchmark_cases"]},
        "C_total": result["aggregate_C_total"],
        "C_per_candidate": result["aggregate_C_per_candidate"],
        "same_model_canonical_baseline": result["same_model_canonical_baseline"],
        "CCF": result["aggregate_CCF"],
        "accounting_identity_holds": result["aggregate_operation_counts"]["C_total"] == sum(
            value for key, value in result["aggregate_operation_counts"].items() if key != "C_total"
        ),
        "operation_definitions": {
            "C_basis_transform": "one 26-unit SHA round evaluation per current GF(2) basis vector, plus eight input and eight output XORs",
            "C_shared_rounds": "one 26-unit SHA round evaluation for the shared base at each remaining round",
            "C_candidate_correction": "Part 1 direct candidate trace work plus per-candidate exact XOR correction construction/application",
            "C_carry_handling": "seven addition-site carry-mask calculations and measured carry-run bit checks per candidate per round",
            "C_reconstruction": "basis coefficient applications, corrected-state assembly, feed-forward, and second SHA compression",
            "C_verification": "round-state comparison checks, final digest byte comparisons, and FP/FN bit comparisons",
            "C_oracle": "same-model canonical SHA-256d work: three compression blocks per candidate, 2,344 units each",
        },
    }
    result["operation_ledger"] = ledger
    with open(os.path.join(HERE, "stage45_part2_results.json"), "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
    with open(os.path.join(HERE, "stage45_part2_benchmark.json"), "w", encoding="utf-8") as handle:
        json.dump({"benchmark_cases": result["benchmark_cases"], "scaling": result["scaling"]}, handle, indent=2)
    with open(os.path.join(HERE, "stage45_part2_operation_ledger.json"), "w", encoding="utf-8") as handle:
        json.dump(ledger, handle, indent=2)
    write_report(result, os.path.join(HERE, "stage45_part2_report.md"))
    print("Stage 45 Part 2 complete")
    print("N:", [case["N"] for case in result["benchmark_cases"]])
    print("alpha:", result["scaling"]["alpha"], result["scaling"]["classification"])
    print("exactness:", result["aggregate_exactness"])
    print("C_total:", result["aggregate_C_total"], "CCF:", result["aggregate_CCF"])


if __name__ == "__main__":
    main()
