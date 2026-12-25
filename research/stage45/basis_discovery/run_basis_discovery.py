"""Run the first Stage 45 phase: exact residual basis discovery only."""

import json
import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT_DIR)

from research.stage45.basis_discovery.residual_basis_discovery import (
    REQUIRED_N_VALUES,
    aggregate_ledger,
    rank_growth_summary,
    run_discovery,
)
from stage13.src.baseline.baseline_sha256d import GENESIS_HEADER_76

HERE = os.path.dirname(__file__)


def write_report(results, ledger, path):
    rows = []
    for case in results["benchmark_cases"]:
        rows.append(
            f"| {case['N']:,} | {case['residual_dimension_bits']} | {case['basis_rank']} | "
            f"{case['basis_element_count']} | {case['unique_candidate_corrections']:,} | "
            f"{case['average_coefficient_terms_per_candidate']:.2f} | "
            f"{case['maximum_coefficient_terms_per_candidate']} | "
            f"{case['average_candidate_specific_correction_hamming_weight_bits']:.2f} | "
            f"{case['total_represented_information_bits']:,} | "
            f"{case['operation_counts']['C_total']:,} | {case['runtime_seconds']:.2f} |"
        )
    report = f'''# Stage 45 — Residual Basis Discovery

## Scope
This is the first discovery experiment only. It tests the exact Stage 42 round-3 active residual $(A_3,E_3)$, constructs/reconstructs an XOR basis, and continues each reconstructed SHA-256d state to the independent oracle. It does **not** transform a basis through SHA-256 operations and makes no computational-compression claim.

## Residual and Basis
Each residual is 64 bits: the two active words $A_3$ and $E_3$ after the nonce enters round 3. Six other words are verified shared. The bit-vector basis is built over corrections $E_i=R_i\\oplus R_0$ in GF(2)^64. Coefficients are exact basis coordinates; residual reconstruction is checked against every original pair.

Bitcoin nonce wire order is little-endian. The integer nonce is converted to SHA message word W3 by interpreting those four wire bytes as a big-endian SHA word. Stage 42's active-word equations are checked candidate-by-candidate using that conversion.

## Results
| N | Residual bits | Rank | Basis elements | Unique corrections | Mean coefficient terms | Max coefficient terms | Mean correction HW | Represented bits | Total work | Runtime (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(rows)}

## Exactness
Aggregate candidate checks: {results['exactness']['tested_candidates']:,}; Stage 42 formula mismatches: {sum(case['residual_formula_mismatches'] for case in results['benchmark_cases'])}; shared-state mismatches: {sum(case['shared_state_mismatches'] for case in results['benchmark_cases'])}; residual reconstruction mismatches: {sum(case['exactness']['residual_reconstruction_mismatches'] for case in results['benchmark_cases'])}; full-state reconstruction mismatches: {sum(case['exactness']['full_state_reconstruction_mismatches'] for case in results['benchmark_cases'])}; digest mismatches: {results['exactness']['mismatches']}; FP: {results['exactness']['FP']}; FN: {results['exactness']['FN']}. Oracle: `{results['exactness'].get('oracle', 'stage13.src.baseline.baseline_sha256d.sha256d_reference')}`.

## Operation Accounting
Aggregate C_total={ledger['C_total']:,}; C_per_candidate={ledger['C_per_candidate']:.2f}; same-model canonical baseline={ledger['canonical_baseline_work_same_model']:,}; CCF={ledger['CCF_vs_same_model_baseline']:.6f}. Category totals: `{ledger['category_totals']}`. See `stage45_basis_discovery_operation_ledger.json` for definitions. The oracle work is counted using the same three-compression model as the direct baseline.

## Interpretation
Ranks across N are: {[case['basis_rank'] for case in results['benchmark_cases']]}. Unique corrections across N are: {[case['unique_candidate_corrections'] for case in results['benchmark_cases']]}. Rank describes the chosen finite residual family, not a reusable SHA transformation. The representation cost includes base, basis vectors, and fixed-width coefficients; it is not interpreted as computation saved. Full digest continuation and independent oracle checks are included in reported work.

Observed log-log rank-growth slope: {results['basis_rank_growth']['alpha_rank']:.6f}. {results['basis_rank_growth']['interpretation']}
'''
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(report)


def main():
    results = run_discovery(GENESIS_HEADER_76, REQUIRED_N_VALUES)
    results["basis_rank_growth"] = rank_growth_summary(results["benchmark_cases"])
    ledger = aggregate_ledger(results)
    results["aggregate_operation_ledger"] = ledger
    benchmark = {
        "required_N_values": REQUIRED_N_VALUES,
        "benchmark_cases": results["benchmark_cases"],
        "basis_rank_growth": results["basis_rank_growth"],
    }
    with open(os.path.join(HERE, "stage45_basis_discovery_results.json"), "w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2)
    with open(os.path.join(HERE, "stage45_basis_discovery_benchmark.json"), "w", encoding="utf-8") as handle:
        json.dump(benchmark, handle, indent=2)
    with open(os.path.join(HERE, "stage45_basis_discovery_operation_ledger.json"), "w", encoding="utf-8") as handle:
        json.dump(ledger, handle, indent=2)
    write_report(results, ledger, os.path.join(HERE, "stage45_basis_discovery_report.md"))
    print("Stage 45 Residual Basis Discovery complete")
    print("Ranks:", [case["basis_rank"] for case in results["benchmark_cases"]])
    print("Corrections:", [case["unique_candidate_corrections"] for case in results["benchmark_cases"]])
    print("Exactness:", results["exactness"])
    print("C_total:", ledger["C_total"], "CCF:", ledger["CCF_vs_same_model_baseline"])


if __name__ == "__main__":
    main()
