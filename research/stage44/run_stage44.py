"""Run Stage 44 and write its reproducible experiment artifacts."""

import os
import sys
import json
import time

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT_DIR)

from research.stage44.stage44_differential_transition import (
    REQUIRED_N_VALUES,
    build_operation_ledger,
    run_stage44_full,
)


def write_report(result, ledger, report_path):
    benchmark_rows = []
    for item in result["benchmark_results"]:
        stats = {entry["round"]: entry for entry in item["round_class_statistics"]}
        stats2 = {entry["round"]: entry for entry in item["pass2_round_class_statistics"]}
        benchmark_rows.append(
            f"| {item['N']:,} | {item['runtime_seconds']:.4f} | "
            f"{item['total_measured_work_units']:,} | {item['per_candidate_work_units']:.2f} | "
            f"{stats[4]['unique_exact_classes']:,} / {stats2[4]['unique_exact_classes']:,} | "
            f"{stats[4]['class_compression_ratio_dcr']:.6f} / {stats2[4]['class_compression_ratio_dcr']:.6f} | "
            f"{item['exactness']['mismatches']} |"
        )

    round_lines = []
    for round_idx in (0, 3, 4, 8, 16, 32, 63):
        observations = []
        for item in result["benchmark_results"]:
            for label, key in (("pass1", "round_class_statistics"), ("pass2", "pass2_round_class_statistics")):
                entry = item[key][round_idx]
                observations.append(
                    f"{label} N={item['N']:,}: {entry['unique_exact_classes']:,}/{entry['total_transitions']:,} classes, "
                    f"DCR {entry['class_compression_ratio_dcr']:.6f}, "
                    f"mean carry-diff bits {entry['mean_carry_changed_bits']:.2f}, "
                    f"schedule-diff bits {entry['mean_schedule_changed_bits']:.2f}"
                )
        round_lines.append(f"- Round {round_idx}: " + "; ".join(observations))

    scaling = result["scaling"]
    exactness = result["exactness"]
    pair_coverage = ", ".join(result["pair_mode_analysis"].keys())
    report = f'''# Stage 44 — Differential Transition Classes

## 1. Objective
Test whether XOR-differential transitions across Bitcoin-style SHA-256d candidates have exact reusable future structure that lowers candidate-specific work. No mining or pool activity is part of this experiment.

## 2. Mathematical Definition
For candidate states $X_i,X_j$, define $\\Delta X=X_i\\oplus X_j$. For SHA-256 round transition $T_r$, observe $\\Delta T_r=T_r(X_i)\\oplus T_r(X_j)$. Equality of $\\Delta T_r$ alone is not treated as class equivalence.

## 3. Differential Representation
The measured transition consists of the ordered pair of absolute 8-word states, their 8-word XOR difference, both round message words and their expanded schedules. State and schedule values are serialized as 32-bit words in canonical order.

## 4. Exact Future-Transition Equivalence Definition
The exact signature is: `{result['class_signature_definition']}`. Equal signatures imply identical observed deterministic future traces under the recorded schedules. This does not establish a transformation reusable for unseen states, and signatures are computed after both candidate paths have been evaluated.

## 5. Experimental Methodology
The six required N values are `{', '.join(f'{n:,}' for n in REQUIRED_N_VALUES)}`. Main benchmark pairs are deterministic adjacent nonces $(n,n+1)$ with anchors $n=0..N-1$; each run verifies all $N+1$ endpoints against `stage13.src.baseline.baseline_sha256d.sha256d_reference`. Additional fixed-distance and seeded-random pair samples use 64 pairs each: {pair_coverage}.

## 6. Round-by-Round Observations
Per-round statistics include input/output differential Hamming weight, changed-word count, schedule differential weight, carry-mask differential weight, exact class count, class-size distribution, and DCR.
{chr(10).join(round_lines)}

## 7. Carry Behavior
Carry masks are captured for the three message-schedule additions, seven additions in every compression round, and feed-forward additions. Differential construction accounting includes the carry-mask comparisons. The reported carry differential is a count of changed carry-mask bits, not a claim that carries alone explain diffusion.

## 8. Differential Class Statistics
Classes compare the complete serialized future signature, not only output XOR or Hamming weight. Both the nonce-dependent first-pass compression and the second-pass compression are analyzed independently. For each round and N, the JSON records total transitions, unique exact classes, DCR, and class-size distribution. The per-N/per-pass/per-round table is in `stage44_benchmark_results.json`.

## 9. Operation Accounting
Aggregate $C_{{total}}={ledger['C_total']:,}$ units over all benchmark and pair-mode experiments; $C_{{per candidate}}={ledger['C_per_candidate']:.2f}$ and CCF versus canonical baseline is {ledger['CCF_vs_baseline']:.6f}. See `stage44_operation_ledger.json` for every category, per-experiment totals, definitions, and exclusions. SHA work counts instrumented schedule, round, and feed-forward primitives. The independent oracle's fixed SHA-256d work is counted from its three standard compression blocks using the same logical-operation model. Signature fields, map operations, oracle calls, and FP/FN byte checks are included. Decode/reconstruction is zero because no compressed result is decoded.

## 10. Benchmark Results
| N pairs | Runtime (s) | Total work units | Work/candidate | Round-4 classes (pass1/pass2) | Round-4 DCR (pass1/pass2) | Mismatches |
|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(benchmark_rows)}

## 11. α Fit and Uncertainty
Fit: `{scaling['model']}`. Method: {scaling['method']}. $a={scaling['a']:.6g}$, $b={scaling['b']:.6g}$, $\\alpha={scaling['alpha']:.8f}$; approximate 95% interval [{scaling['alpha_95_percent_interval'][0]:.8f}, {scaling['alpha_95_percent_interval'][1]:.8f}], standard error {scaling['alpha_standard_error']:.8f}. RMSE={scaling['rmse']:.6g}, $R^2={scaling['r_squared']:.8f}$, residuals={scaling['residuals']}. This six-point fit is descriptive; its interval is covariance-based and not an independent-run confidence interval.

## 12. Exactness Results
Candidates tested: {exactness['tested_candidates']:,}; mismatches: {exactness['mismatches']}; FP digest bits: {exactness['false_positives']}; FN digest bits: {exactness['false_negatives']}. Oracle: repository Stage 13 baseline function, separate from the traced compression implementation.

## 13. Falsification Criteria
- F1, classes remain approximately unique: {result['falsification']['F1_classes_approximately_unique']} (round-8 DCR near 1 in both passes).
- F2, carry propagation disrupts a transition: {result['falsification']['F2_carry_differentials_present_by_round_4']} (based on round-4 carry-mask differential bits).
- F3, message schedule disperses: {result['falsification']['F3_message_schedule_differentials_present']} (nonzero schedule differential bits observed).
- F4, candidate-specific work remains linear: {result['falsification']['F4_candidate_specific_work_remains_linear']} (both candidate-dependent compression paths execute per candidate).
- F5, classification cost cancels savings: {result['falsification']['F5_classification_work_is_nonzero_without_reuse']} (classification is charged; round-8 DCR is 1).
- F6, decoding cost cancels savings: {result['falsification']['F6_decode_cost_not_applicable_no_decode_implemented']} (no decoder or reuse mechanism exists).
- F7, $\\alpha approximately 1: {result['falsification']['F7_alpha_consistent_with_linear_scaling']} (fit interval includes 1).

Observed flags: `{result['falsification']}`.

## 14. Breakthrough Criteria
Not met. Gate results: `{result['breakthrough']}`. Exact output matches, but round-8 DCR is 1 for all tested N in both passes, candidate-specific work is not reduced, and the fitted alpha interval includes 1. No computational-compression claim is made.

## 15. Limitations
The equivalence is exact for recorded deterministic suffix trajectories, not a general symbolic proof over all possible shared states. Exact signatures may cost more to build than the SHA work they classify. Logical work units are not hardware instructions. Benchmark timings are single-run measurements, and the fitted interval is approximate. FP/FN here count digest-bit disagreements, not proof-of-work predicate outcomes.

## 16. Recommendation for Stage 45
Do not pursue reuse based on these trajectory classes. If continuing, first investigate whether a compact, independently verifiable symbolic equivalence can be decided before executing candidate-specific SHA paths; otherwise test a distinct mechanism rather than interpreting equal observed traces as computational compression.
'''
    with open(report_path, "w", encoding="utf-8") as handle:
        handle.write(report)


def main():
    print("STAGE 44 MASTER RUNNER")
    print("=" * 72)

    result = run_stage44_full()

    research_dir = os.path.dirname(__file__)
    results_dir = os.path.join(ROOT_DIR, "results", "stage44")
    os.makedirs(results_dir, exist_ok=True)
    ledger = build_operation_ledger(result)
    benchmark_artifact = {
        "stage": result["stage"],
        "required_N_values": REQUIRED_N_VALUES,
        "pair_mode_analysis": result["pair_mode_analysis"],
        "benchmark_results": result["benchmark_results"],
        "scaling": result["scaling"],
        "exactness": result["exactness"],
        "falsification": result["falsification"],
        "breakthrough": result["breakthrough"],
    }
    artifacts = {
        os.path.join(results_dir, "stage44_results.json"): result,
        os.path.join(research_dir, "stage44_benchmark_results.json"): benchmark_artifact,
        os.path.join(research_dir, "stage44_operation_ledger.json"): ledger,
    }
    for path, payload in artifacts.items():
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
    report_path = os.path.join(research_dir, "stage44_report.md")
    write_report(result, ledger, report_path)
    print(f"\nResults saved to {os.path.join(results_dir, 'stage44_results.json')}")
    print(f"Benchmark saved to {os.path.join(research_dir, 'stage44_benchmark_results.json')}")
    print(f"Ledger saved to {os.path.join(research_dir, 'stage44_operation_ledger.json')}")
    print(f"Report saved to {report_path}")

    # Print summary
    print("\n" + "=" * 72)
    print("STAGE 44 SUMMARY")
    print("=" * 72)

    exact = result["exactness"]
    print(f"\nExactness: {'PASS' if exact['mismatches'] == exact['false_positives'] == exact['false_negatives'] == 0 else 'FAIL'}")
    print(f"  Tested: {exact['tested_candidates']}")
    print(f"  Mismatches: {result['exactness']['mismatches']}")
    print(f"  FP: {result['exactness']['false_positives']}")
    print(f"  FN: {result['exactness']['false_negatives']}")
    print(f"\nScaling exponent: alpha={result['scaling']['alpha']:.6f}")
    print(f"  95% interval: {result['scaling']['alpha_95_percent_interval']}")
    for item in result["benchmark_results"]:
        print(f"  N={item['N']:,}: work={item['total_measured_work_units']:,}, "
              f"per-candidate={item['per_candidate_work_units']:.2f}")
    print("\nConclusion: no computational compression demonstrated")

    elapsed = sum(item["runtime_seconds"] for item in result["benchmark_results"])
    elapsed += sum(item["runtime_seconds"] for item in result["pair_mode_analysis"].values())
    print(f"\nTotal measured experiment runtime: {elapsed:.2f}s")
    print("=" * 72)


if __name__ == "__main__":
    main()
