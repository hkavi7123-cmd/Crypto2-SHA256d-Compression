"""Exact ANF analysis of the Bitcoin PoW predicate on 8-bit nonce cubes."""

from __future__ import annotations

from typing import Any

from research.cryptanalytic_pow.common import REAL_HEADERS_HEX, bits_to_target
from stage13.src.baseline.baseline_sha256d import sha256d_reference

NONCE_BITS = 8
NONCE_CUBE_SIZE = 1 << NONCE_BITS
SCHEDULE_WORD_WORK = 14
ROUND_WORK = 26
FEED_FORWARD_WORK = 8
COMPRESSION_WORK = 48 * SCHEDULE_WORD_WORK + 64 * ROUND_WORK + FEED_FORWARD_WORK


def deterministic_templates() -> list[dict[str, Any]]:
    templates = []
    for name, header_hex in zip(("genesis", "block1"), REAL_HEADERS_HEX[:2]):
        full_header = bytes.fromhex(header_hex)
        if len(full_header) != 80:
            raise ValueError(f"{name} fixture must be an 80-byte Bitcoin header")
        header76 = full_header[:76]
        compact_bits = int.from_bytes(header76[72:76], "little", signed=False)
        if compact_bits & 0x00800000:
            raise ValueError(f"{name} fixture has a negative compact target")
        target = bits_to_target(compact_bits)
        if not 0 < target < (1 << 256):
            raise ValueError(f"{name} fixture target is outside the valid 256-bit range")
        original_nonce = int.from_bytes(full_header[76:80], "little", signed=False)
        nonce_base = original_nonce & ~((1 << NONCE_BITS) - 1)
        if nonce_base + NONCE_CUBE_SIZE - 1 > 0xFFFFFFFF:
            raise ValueError(f"{name} nonce cube exceeds the 32-bit nonce domain")
        templates.append({
            "name": name,
            "full_header_hex": full_header.hex(),
            "header76_hex": header76.hex(),
            "compact_bits": compact_bits,
            "target_int": target,
            "original_nonce": original_nonce,
            "nonce_base": nonce_base,
            "nonces": [nonce_base | low_bits for low_bits in range(NONCE_CUBE_SIZE)],
        })
    return templates


def mobius_transform(truth_values: list[bool]) -> list[int]:
    """Return ANF coefficients indexed by nonce-bit monomial masks."""
    if len(truth_values) == 0 or len(truth_values) & (len(truth_values) - 1):
        raise ValueError("truth table size must be a positive power of two")
    coefficients = [int(value) for value in truth_values]
    variable_count = len(truth_values).bit_length() - 1
    for bit_index in range(variable_count):
        bit_mask = 1 << bit_index
        for mask in range(len(coefficients)):
            if mask & bit_mask:
                coefficients[mask] ^= coefficients[mask ^ bit_mask]
    return coefficients


def _required_monomial_masks(term_masks: list[int]) -> list[int]:
    required: set[int] = set()
    for term_mask in term_masks:
        current = term_mask
        while current:
            required.add(current)
            current &= current - 1
    return sorted(required, key=lambda mask: (mask.bit_count(), mask))


def _build_monomial_plan(term_masks: list[int]) -> list[tuple[int, int, int]]:
    plan = []
    for mask in _required_monomial_masks(term_masks):
        low_bit = mask & -mask
        parent = mask ^ low_bit
        plan.append((mask, parent, low_bit.bit_length() - 1))
    return plan


def evaluate_anf(
    input_value: int,
    term_masks: list[int],
    monomial_plan: list[tuple[int, int, int]] | None = None,
) -> tuple[bool, int, int]:
    """Evaluate the ANF with memoized square-free monomials.

    Returns (value, AND count, XOR count). A nonzero monomial is computed
    once from its immediate lower-mask parent and one input bit.
    """
    if monomial_plan is None:
        monomial_plan = _build_monomial_plan(term_masks)
    monomial_values = {0: 1}
    for mask, parent, variable_index in monomial_plan:
        input_bit = (input_value >> variable_index) & 1
        monomial_values[mask] = monomial_values[parent] & input_bit
    if not term_masks:
        return False, len(monomial_plan), 0
    output = 0
    for term_mask in term_masks:
        output ^= monomial_values[term_mask]
    return bool(output), len(monomial_plan), len(term_masks) - 1


def _analyze_template(template: dict[str, Any]) -> dict[str, Any]:
    header76 = bytes.fromhex(template["header76_hex"])
    target = int(template["target_int"])
    nonce_base = int(template["nonce_base"])
    truth_values: list[bool] = []
    candidate_records: list[dict[str, Any]] = []
    for nonce in template["nonces"]:
        header80 = header76 + nonce.to_bytes(4, "little", signed=False)
        digest = sha256d_reference(header80)
        predicate = int.from_bytes(digest, "little", signed=False) <= target
        truth_values.append(predicate)
        candidate_records.append({
            "nonce": nonce,
            "nonce_low_cube_bits": nonce & ((1 << NONCE_BITS) - 1),
            "digest_hex": digest.hex(),
            "canonical_predicate": predicate,
        })

    coefficients = mobius_transform(truth_values)
    term_masks = [mask for mask, coefficient in enumerate(coefficients) if coefficient]
    algebraic_degree = max((mask.bit_count() for mask in term_masks), default=-1)
    monomial_plan = _build_monomial_plan(term_masks)
    predicted_values: list[bool] = []
    total_monomial_ands = 0
    total_xor_accumulation = 0
    and_ops_per_nonce = 0
    xor_ops_per_nonce = 0
    for record in candidate_records:
        predicted, and_ops, xor_ops = evaluate_anf(
            record["nonce_low_cube_bits"], term_masks, monomial_plan
        )
        record["anf_predicate"] = predicted
        record["predicate_match"] = predicted == record["canonical_predicate"]
        predicted_values.append(predicted)
        total_monomial_ands += and_ops
        total_xor_accumulation += xor_ops
        and_ops_per_nonce = and_ops
        xor_ops_per_nonce = xor_ops

    false_positives = sum(pred and not actual for pred, actual in zip(predicted_values, truth_values))
    false_negatives = sum(actual and not pred for pred, actual in zip(predicted_values, truth_values))
    predicate_mismatches = sum(pred != actual for pred, actual in zip(predicted_values, truth_values))

    canonical_baseline_work = COMPRESSION_WORK + NONCE_CUBE_SIZE * 2 * COMPRESSION_WORK
    mobius_construction_work = NONCE_BITS * (NONCE_CUBE_SIZE // 2)
    canonical_label_generation_work = canonical_baseline_work
    coefficient_support_extraction_work = NONCE_CUBE_SIZE
    degree_scan_work = len(term_masks)
    monomial_plan_construction_work = len(monomial_plan)
    target_decode_work = 4
    anf_construction_work = (
        canonical_label_generation_work
        + mobius_construction_work
        + coefficient_support_extraction_work
        + degree_scan_work
        + monomial_plan_construction_work
        + target_decode_work
    )
    input_bit_extraction_work = NONCE_CUBE_SIZE * NONCE_BITS
    anf_evaluation_work = (
        total_monomial_ands + total_xor_accumulation + input_bit_extraction_work
    )
    verification_work = NONCE_CUBE_SIZE
    total_experimental_work = anf_construction_work + anf_evaluation_work + verification_work

    exact = predicate_mismatches == 0 and false_positives == 0 and false_negatives == 0
    if not exact:
        raise AssertionError(f"ANF exactness gate failed for template {template['name']}")
    if not truth_values[template["original_nonce"] - nonce_base]:
        raise AssertionError(f"The original valid nonce is missing from the {template['name']} cube")

    return {
        "name": template["name"],
        "header76_hex": template["header76_hex"],
        "compact_bits": template["compact_bits"],
        "target_int": target,
        "original_nonce": template["original_nonce"],
        "nonce_base": nonce_base,
        "nonce_bits_varied": list(range(NONCE_BITS)),
        "candidate_count": NONCE_CUBE_SIZE,
        "canonical_true_count": sum(truth_values),
        "canonical_false_count": NONCE_CUBE_SIZE - sum(truth_values),
        "truth_table_bits": "".join("1" if value else "0" for value in truth_values),
        "anf_coefficient_bits": "".join(str(value) for value in coefficients),
        "anf_term_masks": term_masks,
        "anf_monomial_count": len(term_masks),
        "algebraic_degree": algebraic_degree,
        "representation_size_bits": {
            "dense_coefficient_vector": NONCE_CUBE_SIZE,
            "sparse_term_mask_list": len(term_masks) * NONCE_BITS,
        },
        "mobius_construction_work": mobius_construction_work,
        "coefficient_support_extraction_work": coefficient_support_extraction_work,
        "degree_scan_work": degree_scan_work,
        "monomial_plan_construction_work": monomial_plan_construction_work,
        "target_decode_work": target_decode_work,
        "canonical_label_generation_work": canonical_label_generation_work,
        "anf_construction_work": anf_construction_work,
        "anf_evaluation_work_per_nonce": {
            "monomial_and_ops": and_ops_per_nonce,
            "xor_accumulation_ops": xor_ops_per_nonce,
            "input_bit_extraction_ops": NONCE_BITS,
            "total_ops": and_ops_per_nonce + xor_ops_per_nonce + NONCE_BITS,
        },
        "anf_evaluation_work": anf_evaluation_work,
        "input_bit_extraction_work": input_bit_extraction_work,
        "verification_work": verification_work,
        "same_model_canonical_baseline_work": canonical_baseline_work,
        "total_experimental_work": total_experimental_work,
        "work_saved_vs_canonical_baseline": canonical_baseline_work - total_experimental_work,
        "CCF": canonical_baseline_work / total_experimental_work if total_experimental_work else 0.0,
        "predicate_mismatches": predicate_mismatches,
        "FP": false_positives,
        "FN": false_negatives,
        "exact": exact,
        "candidate_records": candidate_records,
    }


def run_stage51_part1() -> dict[str, Any]:
    templates = deterministic_templates()
    if len(templates) != 2:
        raise AssertionError("Stage 51 requires exactly two deterministic header templates")
    cases = [_analyze_template(template) for template in templates]
    baseline_work = sum(case["same_model_canonical_baseline_work"] for case in cases)
    total_work = sum(case["total_experimental_work"] for case in cases)
    aggregate = {
        "template_count": len(cases),
        "tested_candidates": sum(case["candidate_count"] for case in cases),
        "total_anf_monomials": sum(case["anf_monomial_count"] for case in cases),
        "maximum_algebraic_degree": max(case["algebraic_degree"] for case in cases),
        "canonical_true_count": sum(case["canonical_true_count"] for case in cases),
        "mobius_construction_work": sum(case["mobius_construction_work"] for case in cases),
        "coefficient_support_extraction_work": sum(case["coefficient_support_extraction_work"] for case in cases),
        "degree_scan_work": sum(case["degree_scan_work"] for case in cases),
        "monomial_plan_construction_work": sum(case["monomial_plan_construction_work"] for case in cases),
        "target_decode_work": sum(case["target_decode_work"] for case in cases),
        "canonical_label_generation_work": sum(case["canonical_label_generation_work"] for case in cases),
        "anf_evaluation_work": sum(case["anf_evaluation_work"] for case in cases),
        "input_bit_extraction_work": sum(case["input_bit_extraction_work"] for case in cases),
        "verification_work": sum(case["verification_work"] for case in cases),
        "same_model_canonical_baseline_work": baseline_work,
        "total_experimental_work": total_work,
        "work_saved_vs_canonical_baseline": baseline_work - total_work,
        "CCF": baseline_work / total_work if total_work else 0.0,
        "predicate_mismatches": sum(case["predicate_mismatches"] for case in cases),
        "FP": sum(case["FP"] for case in cases),
        "FN": sum(case["FN"] for case in cases),
        "exact": all(case["exact"] for case in cases),
    }
    return {
        "stage": "STAGE 51 PART 1 - FULL-PREDICATE NONCE-CUBE ANF TEST",
        "candidate_definition": "Two real Bitcoin 80-byte header fixtures; vary the least-significant 8 nonce bits in little-endian wire format around each fixture's original nonce.",
        "operation_model": {
            "schedule_word_work": SCHEDULE_WORD_WORK,
            "round_work": ROUND_WORK,
            "feed_forward_word_work": 1,
            "compression_work": COMPRESSION_WORK,
            "same_model_canonical_baseline": "One shared first-block midstate plus two complete SHA-256 compressions for each candidate.",
            "mobius_xor_work": "k*2^(k-1) XORs; counted exactly once per full truth table",
            "coefficient_processing_work": "One work unit per coefficient support scan, degree scan, and monomial-plan node.",
            "target_decode_work": "Four modeled word operations per compact nBits target.",
            "input_bit_extraction_work": "One modeled operation per varied nonce bit per candidate.",
            "anf_evaluator": "Memoized square-free monomial DAG; one AND per required nonzero monomial and one XOR per accumulation after the first term.",
            "verification_work": "One Boolean equality comparison per candidate against the canonical oracle predicate.",
            "accounting_note": "Canonical oracle label generation, Möbius construction, ANF application, and verification are all charged. Representation bit width is not credited as saved work.",
        },
        "nonce_cube_bits": NONCE_BITS,
        "benchmark_cases": cases,
        "aggregate": aggregate,
        "scaling": {
            "alpha": None,
            "note": "Not fitted: this Part 1 tests only the requested fixed N=256 cubes and does not extrapolate to the full nonce space.",
        },
        "interpretation": "Exact ANF construction and evaluation are measured on exhaustive 8-bit nonce cubes only. No conclusion is extrapolated to other nonces, headers, or the full 32-bit nonce domain.",
    }