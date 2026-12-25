"""Run Stage 45 residual-basis experiments and write isolated artifacts."""

import json
import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT_DIR)

from research.stage45.stage45_residual_basis import REQUIRED_N_VALUES, run_stage45
from stage13.src.baseline.baseline_sha256d import GENESIS_HEADER_76


def build_ledger(result):
    categories = sorted(result["benchmark_cases"][0]["operation_ledger"].keys() - {"C_total"})
    rows = [{
        "N": case["N"],
        "category_work_units": {key: case["operation_ledger"][key] for key in categories},
        "C_total": case["operation_ledger"]["C_total"],
        "C_per_candidate": case["C_per_candidate"],
        "canonical_baseline_work_same_model": case["canonical_baseline_work"],
        "CCF": case["CCF"],
    } for case in result["benchmark_cases"]]
    categories_total = {key: sum(row["category_work_units"][key] for row in rows) for key in categories}
    total = sum(categories_total.values())
    candidate_count = sum(row["N"] for row in rows)
    baseline = sum(row["canonical_baseline_work_same_model"] for row in rows)
    return {
        "stage": result["stage"],
        "operation_unit": "one counted SHA logical operation, 32-bit XOR/add/Boolean event, basis pivot probe/vector XOR, coefficient operation, carry scan check, signature/state word processed, or digest comparison; not a hardware instruction count",
        "category_definitions": {
            "C_basis_construction": "Executed GF(2) pivot probes/vector XORs for global, word-level, differential, and operation-input bases, plus sparse-support scans.",
            "C_encoding": "Executed basis-coordinate generation, coefficient bit enumeration, and packed candidate trace/schedule/digest fields.",
            "C_shared_transform": "SHA primitive operation units used to evaluate each tested transform on each shared basis vector.",
            "C_candidate_correction": "Per-candidate direct transform evaluation units used to establish exact outputs for each tested operation.",
            "C_reconstruction": "Basis-coefficient application and exact reconstruction of XOR, word, sparse, and differential residual representations and transform predictions.",
            "C_verification": "Three SHA-256 compression blocks per canonical 80-byte SHA-256d oracle call at the same 14/26/8 operation model, plus one oracle call, digest equality, and byte-level FP/FN checks.",
            "C_carry_analysis": "Carry-mask generation and bit-scan checks across measured SHA candidate traces and the independent round-by-round carry-pattern sweep.",
            "C_residual_generation": "Instrumented shared midstate and candidate SHA schedule/round/feed-forward work, plus 80 header bytes and retained 32-bit trace/schedule/digest fields per candidate.",
        },
        "per_N": rows,
        "category_totals": categories_total,
        "C_total": total,
        "candidate_count": candidate_count,
        "C_per_candidate": total / candidate_count if candidate_count else 0.0,
        "canonical_baseline_work_same_model": baseline,
        "CCF": baseline / total if total else 0.0,
        "accounting_identity_holds": total == sum(categories_total.values()) == sum(row["C_total"] for row in rows),
        "baseline_note": "Same-model canonical SHA-256d baseline is three fixed compression blocks at 48*14 + 64*26 + 8 units per block; Stage 13's 3,472 validated operations/hash uses a different historical accounting convention and is not mixed into this CCF ratio.",
        "excluded_costs": [
            "Python interpreter/allocator overhead is reflected in runtime and retained-memory estimate, not logical work units.",
            "No storage-only reduction is counted as computational savings; every encode, basis transform, correction, reconstruction, and oracle verification is charged.",
        ],
    }


def write_report(result, ledger, path):
    cases = result["benchmark_cases"]
    rows = []
    for case in cases:
        reps = case["representation_results"]
        xor = reps["xor_basis"]
        word = reps["word_level_basis"]
        rows.append(
            f"| {case['N']:,} | {reps['residual_dimension_bits']} | {xor['basis_rank']} | "
            f"{xor['basis_size_bits']:,} | {xor['average_correction_terms']:.2f} | "
            f"{xor['maximum_correction_terms']} | {xor['represented_size_bits_fixed_coefficients']:,} | "
            f"{case['operation_ledger']['C_total']:,} | {case['runtime_seconds']:.2f} |"
        )

    largest = cases[-1]
    probe_rows = []
    for item in largest["transformation_tests"]:
        probe_rows.append(
            f"| {item['operation']} | {item['input_basis_rank']} | "
            f"{item['exact_basis_transform_matches']}/{item['tested_candidates']} | "
            f"{item['basis_transform_mismatches']} | {item['basis_transform_is_exact_for_observed_family']} |"
        )
    carry_lines = []
    for round_index in (3, 4, 8, 16, 32, 63):
        row = largest["carry_analysis"][round_index]
        values = ", ".join(str(site["distinct_carry_patterns"]) for site in row["addition_sites"])
        spans = ", ".join(str(site["maximum_carry_chain_span"]) for site in row["addition_sites"])
        carry_lines.append(f"- Round {round_index}: distinct masks by addition site [{values}], max chain spans [{spans}].")

    fit = result["scaling"]
    report = f'''# Stage 45 — Residual Basis Representation

## A. Objective
Determine whether exact SHA-256d residual states admit a reusable basis that reduces the candidate-specific work needed to transform and reconstruct those states. Storage reduction alone is not considered computational compression.

## B. Mathematical Representation
For candidate $i$, let $R_i$ be the 256-bit SHA-256 state entering round 4 of first-pass chunk 2. Choose $B=R_0$ and define $E_i=R_i\\oplus B$. Then $R_i=B\\oplus E_i$ exactly over GF(2). This choice describes the data; it does not imply SHA operations are GF(2)-linear.

## C. Basis-Construction Method
For each N, the experiment evaluates an incremental exact GF(2) XOR basis, an independent GF(2) rank pass, eight per-word GF(2) bases, a sparse bit-position basis with indexed corrections, and an adjacent-difference basis. Every encoded residual is reconstructed and compared bit-for-bit. Basis construction and encoding costs are counted.

## D. Basis-Rank Results
| N | Residual dimension | XOR basis rank | Basis size (bits) | Average correction terms | Maximum correction terms | XOR representation size (bits) | Total measured work | Runtime (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(rows)}

The largest-case word-level rank sum is {largest['representation_results']['word_level_basis']['basis_rank_sum_across_8_words']}; sparse support rank is {largest['representation_results']['sparse_basis_plus_correction']['basis_rank']}; adjacent-difference rank is {largest['representation_results']['differential_basis']['basis_rank']}.

## E. Correction-Size Results
The XOR basis correction distribution for N={largest['N']:,} is `{largest['representation_results']['xor_basis']['correction_term_distribution']}`. Sparse correction sizes average {largest['representation_results']['sparse_basis_plus_correction']['average_correction_size_bits']:.2f} bits and peak at {largest['representation_results']['sparse_basis_plus_correction']['maximum_correction_size_bits']} bits. These are representation/storage measurements only.

## F. SHA-256 Transformation Analysis
The finite-family test compares $T(B\\oplus E_i)$ with $T(B)\\oplus\\sum_j c_{{ij}}(T(B\\oplus b_j)\\oplus T(B))$. It tests XOR, rotation, shift, Ch, Maj, modular T1 addition, selected message-schedule words, and selected complete rounds. Each row reports exact output matches for all N candidates at the largest benchmark size.
| Operation | Input basis rank | Exact matches | Mismatches | Basis transform exact |
|---|---:|---:|---:|---|
{chr(10).join(probe_rows)}

An exact fit on this finite family is empirical, not a proof for unseen states. Shared-basis evaluations and candidate direct evaluations are both costed.

## G. Carry Analysis
For every candidate and all 64 first-pass chunk-2 rounds, the experiment records distinct carry masks at seven modular-addition sites and maximum generate-to-stop carry-chain spans. The chain-span definition follows a generated carry through consecutive propagate bits until a non-propagate bit or word end.
{chr(10).join(carry_lines)}

## H. Operation Accounting
Across all N runs, $C_{{total}}={ledger['C_total']:,}$ logical work units, $C_{{per candidate}}={ledger['C_per_candidate']:.2f}$, and same-model canonical CCF={ledger['CCF']:.6f}. Category totals: `{ledger['category_totals']}`. The detailed per-N ledger and definitions are in `stage45_operation_ledger.json`. The historical Stage 13 count of 3,472 operations/hash uses a different accounting convention and is not mixed into this ratio.

## I. Exactness Validation
Candidates checked: {result['exactness']['tested_candidates']:,}; mismatches: {result['exactness']['mismatches']}; FP digest bits: {result['exactness']['false_positives']}; FN digest bits: {result['exactness']['false_negatives']}. Oracle: `stage13.src.baseline.baseline_sha256d.sha256d_reference`. Basis state reconstruction is separately required to match every residual exactly.

## J. Scaling / α Analysis
Fit `{fit['model']}` using {fit['method']}. $a={fit['a']:.6g}$, $b={fit['b']:.6g}$, $\\alpha={fit['alpha']:.8f}$; approximate 95% covariance interval [{fit['alpha_95_percent_interval'][0]:.8f}, {fit['alpha_95_percent_interval'][1]:.8f}]. RMSE={fit['rmse']:.6g}, $R^2={fit['r_squared']:.8f}$, residuals=`{fit['residuals']}`. The fit is based on six deterministic sizes and the interval is model-fit uncertainty, not repeated-run uncertainty. Classification: **{fit['classification']}**.

## K. CCF
CCF is same-model direct canonical SHA-256d work divided by the full Stage 45 work, including residual generation, representation construction, encoding, transforms, correction, reconstruction, carry analysis, and verification. Aggregate CCF is {ledger['CCF']:.6f}. No storage ratio is substituted for CCF.

## L. Falsification Assessment
Observed flags: `{result['falsification']}`. Exact basis representation exists, but candidate corrections are distinct, candidate-proportional work remains, carry patterns vary, and nonlinear transforms fail the affine-basis prediction on the tested family where indicated by the probe table. Exactness failures: {result['falsification']['F8_exactness_failure']}.

## M. Breakthrough Assessment
Gate results: `{result['breakthrough']}`. Overall breakthrough: **{result['breakthrough']['overall_breakthrough']}**. No computational-compression claim is made. Basis rank/storage alone does not establish a cheaper exact SHA transformation.

## N. Recommendation for Stage 46
Do not pursue a basis as a standalone compression mechanism. If continuing, restrict work to a specific operation whose measured affine-preservation and candidate-correction costs are favorable, then verify that composition across multiple SHA rounds remains exact and below direct per-candidate work. No Stage 43 document was present in this checkout; Stage 44's report and implementation were inspected before this experiment.
'''
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(report)


def main():
    research_dir = os.path.dirname(__file__)
    result = run_stage45(GENESIS_HEADER_76)
    ledger = build_ledger(result)
    benchmark = {
        "stage": result["stage"],
        "required_N_values": REQUIRED_N_VALUES,
        "benchmark_cases": result["benchmark_cases"],
        "scaling": result["scaling"],
        "basis_rank_scaling": result["basis_rank_scaling"],
    }
    outputs = {
        "stage45_results.json": result,
        "stage45_benchmark_results.json": benchmark,
        "stage45_operation_ledger.json": ledger,
    }
    for filename, payload in outputs.items():
        with open(os.path.join(research_dir, filename), "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
    write_report(result, ledger, os.path.join(research_dir, "stage45_report.md"))
    print("STAGE 45 COMPLETE")
    print("N:", [case["N"] for case in result["benchmark_cases"]])
    print("Exactness:", result["exactness"])
    print("alpha:", result["scaling"]["alpha"], result["scaling"]["alpha_95_percent_interval"])
    print("C_total:", ledger["C_total"], "C_per_candidate:", ledger["C_per_candidate"], "CCF:", ledger["CCF"])
    print("Conclusion:", result["breakthrough"]["overall_breakthrough"])


if __name__ == "__main__":
    main()
