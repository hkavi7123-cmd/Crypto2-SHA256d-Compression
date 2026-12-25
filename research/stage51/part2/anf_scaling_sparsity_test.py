"""Scale the exact Stage 51 Part 1 predicate ANF to 8-, 10-, and 12-bit cubes."""

from __future__ import annotations

import math
from typing import Any

from research.stage51.part1.nonce_cube_anf_test import (
    COMPRESSION_WORK,
    _build_monomial_plan,
    deterministic_templates,
    evaluate_anf,
    mobius_transform,
    sha256d_reference,
)

CUBE_BIT_SIZES = [8, 10, 12]


def _fit_monomial_scaling(rows: list[dict[str, Any]]) -> dict[str, Any]:
    points = [
        (math.log(case["candidate_count"]), math.log(case["anf_monomial_count"]))
        for case in rows
    ]
    x_mean = sum(point[0] for point in points) / len(points)
    y_mean = sum(point[1] for point in points) / len(points)
    denominator = sum((x - x_mean) ** 2 for x, _ in points)
    beta = sum((x - x_mean) * (y - y_mean) for x, y in points) / denominator if denominator else 0.0
    intercept = y_mean - beta * x_mean
    residual_sum = sum((y - intercept - beta * x) ** 2 for x, y in points)
    total_sum = sum((y - y_mean) ** 2 for _, y in points)
    r_squared = 1.0 - residual_sum / total_sum if total_sum else 1.0
    return {
        "model": "M(N) = exp(intercept) * N^beta; descriptive log-log fit over three measured cube sizes",
        "beta": beta,
        "intercept": intercept,
        "r_squared": r_squared,
        "measured_points": [
            {"N": case["candidate_count"], "monomials": case["anf_monomial_count"]}
            for case in rows
        ],
        "ratios": [
            rows[index]["anf_monomial_count"] / rows[index - 1]["anf_monomial_count"]
            for index in range(1, len(rows))
        ],
        "extrapolation": "None; the fit describes only N=256, 1,024, and 4,096.",
    }


def _run_cube(template: dict[str, Any], bit_size: int) -> dict[str, Any]:
    candidate_count = 1 << bit_size
    header76 = bytes.fromhex(template["header76_hex"])
    target = int(template["target_int"])
    original_nonce = int(template["original_nonce"])
    nonce_mask = candidate_count - 1
    nonce_base = original_nonce & ~nonce_mask
    if nonce_base + nonce_mask > 0xFFFFFFFF:
        raise ValueError(f"Nonce cube exceeds 32 bits for {template['name']}, k={bit_size}")

    truth_values: list[bool] = []
    for low_bits in range(candidate_count):
        nonce = nonce_base | low_bits
        header80 = header76 + nonce.to_bytes(4, "little", signed=False)
        digest = sha256d_reference(header80)
        truth_values.append(int.from_bytes(digest, "little", signed=False) <= target)

    coefficients = mobius_transform(truth_values)
    term_masks = [mask for mask, coefficient in enumerate(coefficients) if coefficient]
    degree = max((mask.bit_count() for mask in term_masks), default=-1)
    monomial_plan = _build_monomial_plan(term_masks)
    predicted_values: list[bool] = []
    monomial_ands_per_nonce = 0
    xor_accumulation_per_nonce = 0
    for low_bits in range(candidate_count):
        prediction, monomial_ands_per_nonce, xor_accumulation_per_nonce = evaluate_anf(
            low_bits, term_masks, monomial_plan
        )
        predicted_values.append(prediction)

    false_positives = sum(predicted and not actual for predicted, actual in zip(predicted_values, truth_values))
    false_negatives = sum(not predicted and actual for predicted, actual in zip(predicted_values, truth_values))
    mismatches = sum(predicted != actual for predicted, actual in zip(predicted_values, truth_values))
    if not truth_values[original_nonce - nonce_base]:
        raise AssertionError(f"Original accepted nonce is outside or rejected in {template['name']} cube")
    if mismatches or false_positives or false_negatives:
        raise AssertionError(f"ANF exactness failure for {template['name']} k={bit_size}")

    canonical_baseline = COMPRESSION_WORK + candidate_count * 2 * COMPRESSION_WORK
    label_generation_work = canonical_baseline
    mobius_work = bit_size * (candidate_count // 2)
    support_extraction_work = candidate_count
    degree_scan_work = len(term_masks)
    monomial_plan_work = len(monomial_plan)
    target_decode_work = 4
    construction_work = (
        label_generation_work
        + mobius_work
        + support_extraction_work
        + degree_scan_work
        + monomial_plan_work
        + target_decode_work
    )
    input_extraction_work = candidate_count * bit_size
    anf_application_work = candidate_count * (
        monomial_ands_per_nonce + xor_accumulation_per_nonce
    )
    evaluation_work = anf_application_work + input_extraction_work
    verification_work = candidate_count
    total_work = construction_work + evaluation_work + verification_work

    return {
        "template": template["name"],
        "cube_bits": bit_size,
        "candidate_count": candidate_count,
        "header76_hex": template["header76_hex"],
        "compact_bits": template["compact_bits"],
        "target_int": target,
        "original_nonce": original_nonce,
        "nonce_base": nonce_base,
        "canonical_true_count": sum(truth_values),
        "canonical_false_count": candidate_count - sum(truth_values),
        "truth_table_bits": "".join("1" if value else "0" for value in truth_values),
        "anf_coefficient_bits": "".join(str(value) for value in coefficients),
        "anf_term_masks": term_masks,
        "anf_monomial_count": len(term_masks),
        "algebraic_degree": degree,
        "representation_size_bits": {
            "dense_coefficient_vector": candidate_count,
            "sparse_term_mask_list": len(term_masks) * bit_size,
        },
        "mobius_construction_work": mobius_work,
        "coefficient_support_extraction_work": support_extraction_work,
        "degree_scan_work": degree_scan_work,
        "monomial_plan_construction_work": monomial_plan_work,
        "target_decode_work": target_decode_work,
        "canonical_label_generation_work": label_generation_work,
        "anf_construction_work": construction_work,
        "anf_evaluation_work_per_nonce": {
            "monomial_and_ops": monomial_ands_per_nonce,
            "xor_accumulation_ops": xor_accumulation_per_nonce,
            "input_bit_extraction_ops": bit_size,
            "total_ops": monomial_ands_per_nonce + xor_accumulation_per_nonce + bit_size,
        },
        "anf_application_work": anf_application_work,
        "input_extraction_work": input_extraction_work,
        "anf_evaluation_work": evaluation_work,
        "verification_work": verification_work,
        "same_model_canonical_baseline_work": canonical_baseline,
        "total_work": total_work,
        "work_saved_vs_canonical_baseline": canonical_baseline - total_work,
        "CCF": canonical_baseline / total_work if total_work else 0.0,
        "predicate_mismatches": mismatches,
        "FP": false_positives,
        "FN": false_negatives,
        "exact": True,
    }


def run_stage51_part2() -> dict[str, Any]:
    templates = deterministic_templates()
    cases = [
        _run_cube(template, bit_size)
        for template in templates
        for bit_size in CUBE_BIT_SIZES
    ]
    by_template = {
        template["name"]: [case for case in cases if case["template"] == template["name"]]
        for template in templates
    }
    monomial_scaling = {
        name: _fit_monomial_scaling(rows)
        for name, rows in by_template.items()
    }
    aggregate = {
        "templates": len(templates),
        "cube_sizes": CUBE_BIT_SIZES,
        "total_candidate_evaluations": sum(case["candidate_count"] for case in cases),
        "total_anf_monomials_by_cube_size": {
            str(bit_size): sum(case["anf_monomial_count"] for case in cases if case["cube_bits"] == bit_size)
            for bit_size in CUBE_BIT_SIZES
        },
        "total_mobius_construction_work": sum(case["mobius_construction_work"] for case in cases),
        "total_canonical_label_generation_work": sum(case["canonical_label_generation_work"] for case in cases),
        "total_anf_construction_work": sum(case["anf_construction_work"] for case in cases),
        "total_anf_application_work": sum(case["anf_application_work"] for case in cases),
        "total_input_extraction_work": sum(case["input_extraction_work"] for case in cases),
        "total_anf_evaluation_work": sum(case["anf_evaluation_work"] for case in cases),
        "total_verification_work": sum(case["verification_work"] for case in cases),
        "same_model_canonical_baseline_work": sum(case["same_model_canonical_baseline_work"] for case in cases),
        "total_work": sum(case["total_work"] for case in cases),
        "work_saved_vs_canonical_baseline": sum(case["work_saved_vs_canonical_baseline"] for case in cases),
        "CCF": sum(case["same_model_canonical_baseline_work"] for case in cases) / sum(case["total_work"] for case in cases),
        "predicate_mismatches": sum(case["predicate_mismatches"] for case in cases),
        "FP": sum(case["FP"] for case in cases),
        "FN": sum(case["FN"] for case in cases),
        "exact": all(case["exact"] for case in cases),
    }
    return {
        "stage": "STAGE 51 PART 2 - ANF SCALING AND SPARSITY TEST",
        "source_part1_implementation": "research.stage51.part1.nonce_cube_anf_test",
        "cube_sizes_bits": CUBE_BIT_SIZES,
        "candidate_definition": "Same two real Bitcoin templates and little-endian nonce cubes centered on each template's original valid nonce.",
        "operation_model": {
            "compression_work": COMPRESSION_WORK,
            "same_model_canonical_baseline": "One shared first-block midstate plus two complete SHA-256 compressions per candidate.",
            "mobius_work": "k*2^(k-1) XORs per truth table",
            "anf_evaluator": "Part 1 memoized square-free monomial DAG; monomial plan construction is counted once per cube.",
            "input_extraction": "One operation per varied nonce bit per candidate",
            "verification": "One predicate equality comparison per candidate",
            "accounting_note": "Canonical truth-label generation, transform, support/degree scans, plan construction, ANF evaluation, nonce-bit extraction, and verification are all charged. No representation-width credit is used.",
        },
        "benchmark_cases": cases,
        "monomial_count_scaling": monomial_scaling,
        "aggregate": aggregate,
        "interpretation": "Monomial counts and fitted descriptive exponents apply only to the tested 8-, 10-, and 12-bit cubes. No extrapolation to larger cubes or the full nonce space is made.",
    }