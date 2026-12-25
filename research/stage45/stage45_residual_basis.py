"""Stage 45 exact residual-basis experiment.

Residuals are the eight-word SHA-256 state entering round 4 of the first
SHA-256 pass's second compression block. The first candidate is the shared
base; corrections are XOR differences over GF(2)^256.
"""

from __future__ import annotations

import math
import struct
import time
from typing import Any, Callable

from research.stage44.sha256_engine import (
    MASK32,
    IV,
    K,
    Sigma0,
    Sigma1,
    Ch,
    Maj,
    rotr,
    shr,
    sigma0,
    sigma1,
    prepare_midstate,
    sha256_compress_with_trace,
)
from research.stage44.stage44_differential_transition import sha256_single_round
from stage13.src.baseline.baseline_sha256d import sha256d_reference

REQUIRED_N_VALUES = [16, 64, 256, 1024, 4096, 16384]
CANONICAL_SHA256D_WORK_UNITS = 3 * (48 * 14 + 64 * 26 + 8)
WORD_MASK = MASK32
STATE_DIMENSION = 256


def words_to_int(words: tuple[int, ...] | list[int]) -> int:
    return sum((word & WORD_MASK) << (32 * index) for index, word in enumerate(words))


def int_to_words(value: int, word_count: int) -> tuple[int, ...]:
    return tuple(
        (value >> (32 * index)) & WORD_MASK
        for index in range(word_count)
    )


def popcount(value: int) -> int:
    return value.bit_count()


def gf2_basis(vectors: list[int]) -> dict[str, Any]:
    """Build an exact incremental GF(2) basis and coordinates for each vector."""
    pivot_values: dict[int, int] = {}
    pivot_coordinate: dict[int, int] = {}
    basis: list[int] = []
    coordinates: list[int] = []
    remainders: list[int] = []
    pivot_probes = 0
    vector_xors = 0
    coordinate_xors = 0

    for vector in vectors:
        reduced = vector
        coordinate = 0

        while reduced:
            pivot = reduced.bit_length() - 1
            pivot_probes += 1

            if pivot not in pivot_values:
                basis_index = len(basis)
                basis.append(reduced)
                pivot_values[pivot] = reduced
                pivot_coordinate[pivot] = 1 << basis_index
                coordinate ^= 1 << basis_index
                coordinate_xors += 1
                reduced = 0
                break

            reduced ^= pivot_values[pivot]
            coordinate ^= pivot_coordinate[pivot]
            vector_xors += 1
            coordinate_xors += 1

        coordinates.append(coordinate)
        remainders.append(reduced)

    return {
        "basis": basis,
        "coordinates": coordinates,
        "remainders": remainders,
        "rank": len(basis),
        "pivot_probes": pivot_probes,
        "vector_xors": vector_xors,
        "coordinate_xors": coordinate_xors,
    }


def gf2_rank_independent(
    vectors: list[int],
    work: dict[str, int] | None = None,
) -> int:
    """Independent rank pass using pivot elimination without coordinate tracking."""
    pivots: dict[int, int] = {}
    probes = 0
    xors = 0

    for value in vectors:
        reduced = value

        while reduced:
            pivot = reduced.bit_length() - 1
            probes += 1

            if pivot not in pivots:
                pivots[pivot] = reduced
                break

            reduced ^= pivots[pivot]
            xors += 1

    if work is not None:
        work["pivot_probes"] = probes
        work["vector_xors"] = xors

    return len(pivots)


def decode_coordinates(basis: list[int], coordinates: int) -> int:
    decoded = 0

    while coordinates:
        least = coordinates & -coordinates
        decoded ^= basis[least.bit_length() - 1]
        coordinates ^= least

    return decoded


def carry_mask(a: int, b: int) -> int:
    total = (a + b) & WORD_MASK
    return ((a ^ b ^ total) >> 1) & WORD_MASK


def carry_chain_length(a: int, b: int) -> tuple[int, int]:
    """Maximum generate-to-stop ripple span, with propagate bits extending a carry."""
    maximum = 0
    scan_checks = 0

    for start in range(32):
        scan_checks += 1

        if ((a >> start) & 1) == 0 or ((b >> start) & 1) == 0:
            continue

        position = start + 1

        while position < 32:
            scan_checks += 1

            if (((a ^ b) >> position) & 1) == 0:
                break

            position += 1

        maximum = max(maximum, position - start)

    return maximum, scan_checks


def trace_candidate(
    header76: bytes,
    nonce: int,
    shared_midstate: list[int],
    meter: dict[str, int],
) -> dict[str, Any]:
    """Trace SHA-256d for a Bitcoin header with a little-endian wire nonce."""
    header = header76 + struct.pack("<I", nonce & WORD_MASK)

    chunk2 = bytearray(64)
    chunk2[:16] = header[64:80]
    chunk2[16] = 0x80
    struct.pack_into(">Q", chunk2, 56, 640)

    words2 = list(struct.unpack(">16I", bytes(chunk2)))
    carry_trace = []

    pass1_final, trace, schedule = sha256_compress_with_trace(
        shared_midstate,
        words2,
        meter,
        "transition_processing",
        carry_trace,
    )

    pass1_digest = b"".join(
        struct.pack(">I", word)
        for word in pass1_final
    )

    second = bytearray(64)
    second[:32] = pass1_digest
    second[32] = 0x80
    struct.pack_into(">Q", second, 56, 256)

    words3 = list(struct.unpack(">16I", bytes(second)))

    pass2_final, _, _ = sha256_compress_with_trace(
        IV,
        words3,
        meter,
        "transition_processing",
        carry_trace,
    )

    digest = b"".join(
        struct.pack(">I", word)
        for word in pass2_final
    )

    return {
        "header": header,
        "digest": digest,
        "trace_chunk2": trace,
        "schedule_chunk2": schedule,
    }


def generate_candidates(
    header76: bytes,
    count: int,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    meter: dict[str, int] = {}
    shared_midstate = prepare_midstate(header76, meter)

    candidates = []
    mismatches = 0
    fp_bits = 0
    fn_bits = 0

    for nonce in range(count):
        traced = trace_candidate(
            header76,
            nonce,
            shared_midstate,
            meter,
        )

        canonical = sha256d_reference(traced["header"])
        digest = traced["digest"]

        mismatches += int(digest != canonical)

        fp_bits += sum(
            (actual & (~expected & 0xFF)).bit_count()
            for actual, expected in zip(digest, canonical)
        )

        fn_bits += sum(
            (expected & (~actual & 0xFF)).bit_count()
            for actual, expected in zip(digest, canonical)
        )

        candidates.append(
            {
                "nonce": nonce,
                "digest": digest,
                "residual_state": tuple(
                    traced["trace_chunk2"][4]
                ),
                "trace": struct.pack(
                    ">520I",
                    *(
                        word
                        for row in traced["trace_chunk2"]
                        for word in row
                    ),
                ),
                "schedule": tuple(traced["schedule_chunk2"]),
            }
        )

    return candidates, {
        "shared_computation": meter.get("shared_computation", 0),
        "residual_generation": meter.get("transition_processing", 0),
        "mismatches": mismatches,
        "false_positives": fp_bits,
        "false_negatives": fn_bits,
    }


def analyze_representations(
    residuals: list[int],
) -> dict[str, Any]:
    count = len(residuals)
    base = residuals[0]

    corrections = [
        value ^ base
        for value in residuals
    ]

    full = gf2_basis(corrections)

    rank_validation_work: dict[str, int] = {}

    if gf2_rank_independent(
        corrections,
        rank_validation_work,
    ) != full["rank"]:
        raise AssertionError(
            "independent GF(2) rank implementations disagree"
        )

    if any(
        decode_coordinates(full["basis"], c) != v
        for c, v in zip(full["coordinates"], corrections)
    ):
        raise AssertionError(
            "GF(2) basis failed exact reconstruction"
        )

    original_bits = count * STATE_DIMENSION

    coefficient_sizes = [
        popcount(c)
        for c in full["coordinates"]
    ]

    fixed_coordinate_bits = (
        count * ((full["rank"] + 7) // 8) * 8
    )

    xor_representation_bits = (
        STATE_DIMENSION
        + full["rank"] * STATE_DIMENSION
        + fixed_coordinate_bits
    )

    word_bases = []

    for word_index in range(8):
        word_values = [
            ((value >> (word_index * 32)) & WORD_MASK)
            for value in corrections
        ]

        word_bases.append(
            gf2_basis(word_values)
        )

        if any(
            decode_coordinates(
                word_bases[-1]["basis"],
                coordinate,
            ) != value
            for coordinate, value in zip(
                word_bases[-1]["coordinates"],
                word_values,
            )
        ):
            raise AssertionError(
                "word-level basis failed exact reconstruction"
            )

    word_rank = sum(
        item["rank"]
        for item in word_bases
    )

    word_basis_bits = 32 * word_rank

    word_coordinate_bits = (
        count
        * sum(
            ((item["rank"] + 7) // 8) * 8
            for item in word_bases
        )
    )

    word_representation_bits = (
        STATE_DIMENSION
        + word_basis_bits
        + word_coordinate_bits
    )

    word_correction_sizes = [
        sum(
            popcount(item["coordinates"][i])
            for item in word_bases
        )
        for i in range(count)
    ]

    support = 0

    for value in corrections:
        support |= value

    sparse_positions = [
        index
        for index in range(STATE_DIMENSION)
        if (support >> index) & 1
    ]

    if any(
        sum(
            ((value >> bit) & 1) << bit
            for bit in sparse_positions
        ) != value
        for value in corrections
    ):
        raise AssertionError(
            "sparse basis failed exact reconstruction"
        )

    sparse_correction_sizes = [
        popcount(value & support)
        for value in corrections
    ]

    sparse_index_bits = max(
        1,
        (STATE_DIMENSION - 1).bit_length(),
    )

    sparse_representation_bits = (
        STATE_DIMENSION
        + len(sparse_positions) * STATE_DIMENSION
        + sum(
            size * sparse_index_bits + 8
            for size in sparse_correction_sizes
        )
    )

    differences = (
        [0]
        + [
            corrections[i] ^ corrections[i - 1]
            for i in range(1, count)
        ]
    )

    differential = gf2_basis(differences)
    reconstructed = 0

    for index, (
        difference,
        coordinate,
    ) in enumerate(
        zip(
            differences,
            differential["coordinates"],
        )
    ):
        reconstructed ^= decode_coordinates(
            differential["basis"],
            coordinate,
        )

        if reconstructed != corrections[index]:
            raise AssertionError(
                "differential basis failed exact prefix reconstruction"
            )

    differential_sizes = [
        popcount(c)
        for c in differential["coordinates"]
    ]

    differential_representation_bits = (
        STATE_DIMENSION
        + differential["rank"] * STATE_DIMENSION
        + count
        * ((differential["rank"] + 7) // 8)
        * 8
    )

    differential_reconstruction_xors = (
        sum(
            popcount(c) * 8
            for c in differential["coordinates"]
        )
        + (count - 1) * 8
    )

    return {
        "N": count,
        "residual_dimension_bits": STATE_DIMENSION,
        "original_residual_information_bits_fixed_width": original_bits,
        "residual_state_word_count": 8,
        "active_correction_words": [
            index
            for index in range(8)
            if any(
                ((value >> (index * 32)) & WORD_MASK) != 0
                for value in corrections
            )
        ],
        "xor_basis": {
            "basis_rank": full["rank"],
            "unique_correction_count": len(set(corrections)),
            "basis_size_bits": full["rank"] * STATE_DIMENSION,
            "average_correction_terms":
                sum(coefficient_sizes) / count,
            "maximum_correction_terms":
                max(coefficient_sizes, default=0),
            "correction_term_distribution": {
                str(k): coefficient_sizes.count(k)
                for k in sorted(set(coefficient_sizes))
            },
            "represented_size_bits_fixed_coefficients":
                xor_representation_bits,
            "compression_ratio_fixed_width_original_over_representation":
                original_bits / xor_representation_bits
                if xor_representation_bits
                else 0.0,
            "basis_construction_ops":
                full["pivot_probes"] + full["vector_xors"],
            "encoding_ops":
                full["coordinate_xors"]
                + sum(coefficient_sizes),
        },
        "gf2_matrix_rank": {
            "rank": gf2_rank_independent(corrections),
            "method":
                "independent pivot elimination over 256-bit row vectors",
            "validation_ops":
                rank_validation_work["pivot_probes"]
                + rank_validation_work["vector_xors"],
        },
        "word_level_basis": {
            "basis_rank_sum_across_8_words": word_rank,
            "basis_size_bits": word_basis_bits,
            "average_correction_terms":
                sum(word_correction_sizes) / count,
            "maximum_correction_terms":
                max(word_correction_sizes, default=0),
            "represented_size_bits_fixed_coefficients":
                word_representation_bits,
            "compression_ratio_fixed_width_original_over_representation":
                original_bits / word_representation_bits
                if word_representation_bits
                else 0.0,
            "basis_construction_ops":
                sum(
                    item["pivot_probes"] + item["vector_xors"]
                    for item in word_bases
                ),
            "encoding_ops":
                sum(
                    item["coordinate_xors"]
                    for item in word_bases
                )
                + sum(word_correction_sizes),
        },
        "sparse_basis_plus_correction": {
            "basis_rank": len(sparse_positions),
            "basis_size_bits":
                len(sparse_positions) * STATE_DIMENSION,
            "average_correction_size_bits":
                sum(sparse_correction_sizes) / count,
            "maximum_correction_size_bits":
                max(sparse_correction_sizes, default=0),
            "represented_size_bits_sparse_indices":
                sparse_representation_bits,
            "compression_ratio_fixed_width_original_over_representation":
                original_bits / sparse_representation_bits
                if sparse_representation_bits
                else 0.0,
            "construction_ops":
                count + STATE_DIMENSION,
            "encoding_ops":
                sum(sparse_correction_sizes),
        },
        "differential_basis": {
            "basis_rank": differential["rank"],
            "basis_size_bits":
                differential["rank"] * STATE_DIMENSION,
            "average_correction_terms":
                sum(differential_sizes) / count,
            "maximum_correction_terms":
                max(differential_sizes, default=0),
            "represented_size_bits_fixed_coefficients":
                differential_representation_bits,
            "compression_ratio_fixed_width_original_over_representation":
                original_bits / differential_representation_bits
                if differential_representation_bits
                else 0.0,
            "basis_construction_ops":
                differential["pivot_probes"]
                + differential["vector_xors"],
            "encoding_ops":
                differential["coordinate_xors"]
                + sum(differential_sizes),
            "reconstruction_xors":
                differential_reconstruction_xors,
        },
        "basis_reconstruction_exact": True,
    }


def _word_inputs(
    candidate: dict[str, Any],
    state_index: int,
    word_indices: tuple[int, ...],
) -> int:
    state = struct.unpack_from(
        ">8I",
        candidate["trace"],
        state_index * 32,
    )

    return words_to_int(
        [
            state[index]
            for index in word_indices
        ]
    )


def analyze_affine_transform(
    name: str,
    inputs: list[int],
    transform: Callable[[int], int],
    input_dimension: int,
    output_dimension: int,
    primitive_cost: int,
) -> dict[str, Any]:
    """Test exact affine propagation on the complete observed input family."""
    base_input = inputs[0]
    base_output = transform(base_input)

    deltas = [
        value ^ base_input
        for value in inputs
    ]

    representation = gf2_basis(deltas)

    transformed_basis = [
        transform(base_input ^ basis_value) ^ base_output
        for basis_value in representation["basis"]
    ]

    outputs = [
        transform(value)
        for value in inputs
    ]

    mismatches = 0
    outside_span = 0
    correction_xors = 0

    coefficient_groups: dict[int, set[int]] = {}

    for index, (
        output,
        coordinate,
        remainder,
    ) in enumerate(
        zip(
            outputs,
            representation["coordinates"],
            representation["remainders"],
        )
    ):
        if remainder:
            outside_span += 1

        predicted = base_output
        selected = coordinate

        while selected:
            lowest = selected & -selected
            predicted ^= transformed_basis[
                lowest.bit_length() - 1
            ]
            selected ^= lowest

            correction_xors += max(
                1,
                (output_dimension + 31) // 32,
            )

        mismatches += int(
            predicted != output
        )

        coefficient_groups.setdefault(
            coordinate,
            set(),
        ).add(output)

    exact_groups = sum(
        len(outputs_for_coeff) > 1
        for outputs_for_coeff in coefficient_groups.values()
    )

    candidate_direct_work = (
        len(inputs) * primitive_cost
    )

    shared_transform_work = (
        (len(transformed_basis) + 1)
        * primitive_cost
    )

    return {
        "operation": name,
        "input_dimension_bits": input_dimension,
        "output_dimension_bits": output_dimension,
        "tested_candidates": len(inputs),
        "input_basis_rank": representation["rank"],
        "exact_basis_transform_matches":
            len(inputs) - mismatches,
        "basis_transform_mismatches": mismatches,
        "candidates_outside_input_span": outside_span,
        "coefficient_groups_with_multiple_outputs": exact_groups,
        "basis_transform_is_exact_for_observed_family":
            mismatches == 0,
        "basis_construction_ops":
            representation["pivot_probes"]
            + representation["vector_xors"],
        "encoding_ops":
            representation["coordinate_xors"]
            + sum(
                popcount(c)
                for c in representation["coordinates"]
            ),
        "shared_transform_work_units":
            shared_transform_work,
        "candidate_direct_correction_work_units":
            candidate_direct_work,
        "hypothetical_basis_apply_work_units":
            correction_xors,
        "hypothetical_total_transform_work_units":
            shared_transform_work + correction_xors,
        "direct_total_transform_work_units":
            candidate_direct_work,
        "primitive_cost_per_candidate":
            primitive_cost,
    }


def transform_probes(
    candidates: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    count = len(candidates)
    probes = []

    def add(
        name: str,
        input_words: Callable[[dict[str, Any]], list[int]],
        transform: Callable[[tuple[int, ...]], int],
        out_bits: int,
        cost: int,
    ):
        words_by_candidate = [
            input_words(candidate)
            for candidate in candidates
        ]

        inputs = [
            words_to_int(words)
            for words in words_by_candidate
        ]

        word_count = (out_bits + 31) // 32

        outputs = [
            transform(
                tuple(
                    int_to_words(
                        value,
                        len(words_by_candidate[0]),
                    )
                )
            )
            for value in inputs
        ]

        probes.append(
            analyze_affine_transform(
                name,
                inputs,
                lambda value: transform(
                    tuple(
                        int_to_words(
                            value,
                            len(words_by_candidate[0]),
                        )
                    )
                ),
                len(words_by_candidate[0]) * 32,
                out_bits,
                cost,
            )
        )

    first_round = 4

    for name, word_indices, fn, out_bits, cost in (
        (
            "XOR(A,E) at round-4 input",
            (0, 4),
            lambda w: w[0] ^ w[1],
            32,
            1,
        ),
        (
            "ROTR(E,7) at round-4 input",
            (4,),
            lambda w: rotr(w[0], 7),
            32,
            1,
        ),
        (
            "SHR(E,3) at round-4 input",
            (4,),
            lambda w: shr(w[0], 3),
            32,
            1,
        ),
    ):
        inputs = [
            words_to_int(
                [
                    struct.unpack_from(
                        ">8I",
                        c["trace"],
                        first_round * 32,
                    )[i]
                    for i in word_indices
                ]
            )
            for c in candidates
        ]

        probes.append(
            analyze_affine_transform(
                name,
                inputs,
                lambda value, fn=fn, length=len(word_indices):
                    fn(int_to_words(value, length)),
                len(word_indices) * 32,
                out_bits,
                cost,
            )
        )

    for round_number in (4, 5, 6, 8):
        for name, indices, fn, out_bits, cost in (
            (
                f"Ch at round {round_number}",
                (4, 5, 6),
                lambda w: Ch(*w),
                32,
                4,
            ),
            (
                f"Maj at round {round_number}",
                (0, 1, 2),
                lambda w: Maj(*w),
                32,
                5,
            ),
        ):
            inputs = [
                words_to_int(
                    [
                        struct.unpack_from(
                            ">8I",
                            c["trace"],
                            round_number * 32,
                        )[i]
                        for i in indices
                    ]
                )
                for c in candidates
            ]

            probes.append(
                analyze_affine_transform(
                    name,
                    inputs,
                    lambda value, fn=fn, length=len(indices):
                        fn(int_to_words(value, length)),
                    len(indices) * 32,
                    out_bits,
                    cost,
                )
            )

        state_inputs = [
            struct.unpack_from(
                ">8I",
                c["trace"],
                round_number * 32,
            )
            for c in candidates
        ]

        for name, fn, cost in (
            (
                "T1 modular sum",
                lambda s, w, r=round_number:
                    (
                        s[7]
                        + Sigma1(s[4])
                        + Ch(s[4], s[5], s[6])
                        + K[r]
                        + w
                    ) & WORD_MASK,
                13,
            ),
            (
                "full SHA-256 round",
                lambda s, w, r=round_number:
                    words_to_int(
                        sha256_single_round(
                            list(s),
                            w,
                            r,
                        )
                    ),
                26,
            ),
        ):
            round_words = []

            for candidate, state in zip(
                candidates,
                state_inputs,
            ):
                schedule_word = candidate["schedule"][
                    round_number
                ]

                round_words.append(
                    words_to_int(
                        [
                            *state,
                            schedule_word,
                        ]
                    )
                )

            transform = (
                lambda value,
                fn=fn,
                round_number=round_number:
                    fn(
                        tuple(
                            int_to_words(
                                value,
                                9,
                            )[:8]
                        ),
                        int_to_words(
                            value,
                            9,
                        )[8],
                    )
            )

            probes.append(
                analyze_affine_transform(
                    name + f" at round {round_number}",
                    round_words,
                    transform,
                    288,
                    256 if name.startswith("full") else 32,
                    cost,
                )
            )

    schedule_words = candidates[0]["schedule"]

    for schedule_index in (
        16,
        18,
        19,
        20,
        24,
        32,
        63,
    ):
        operand_indices = (
            schedule_index - 2,
            schedule_index - 7,
            schedule_index - 15,
            schedule_index - 16,
        )

        inputs = [
            words_to_int(
                [
                    candidate["schedule"][i]
                    for i in operand_indices
                ]
            )
            for candidate in candidates
        ]

        def schedule_transform(
            value: int,
            operands=4,
        ) -> int:
            x = int_to_words(
                value,
                operands,
            )

            return (
                sigma1(x[0])
                + x[1]
                + sigma0(x[2])
                + x[3]
            ) & WORD_MASK

        probes.append(
            analyze_affine_transform(
                f"message schedule W[{schedule_index}]",
                inputs,
                schedule_transform,
                128,
                32,
                14,
            )
        )

    return probes


def analyze_carries(
    candidates: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], int]:
    """Record exact carry-pattern diversity and carry-chain spans for all 64 rounds."""
    count = len(candidates)
    rows = []
    analysis_work = 0

    for round_number in range(64):
        patterns = [
            set()
            for _ in range(7)
        ]

        chain_lengths = [
            []
            for _ in range(7)
        ]

        for candidate in candidates:
            (
                a,
                b,
                c,
                d,
                e,
                f,
                g,
                h,
            ) = struct.unpack_from(
                ">8I",
                candidate["trace"],
                round_number * 32,
            )

            t1_terms = [
                h,
                Sigma1(e),
                Ch(e, f, g),
                K[round_number],
                candidate["schedule"][round_number],
            ]

            accumulators = []
            value = t1_terms[0]

            for term in t1_terms[1:]:
                if len(accumulators) == 4:
                    break

                left, right = value, term
                result = (
                    left + right
                ) & WORD_MASK

                accumulators.append(
                    (left, right)
                )

                value = result

            carries = [
                (left, right)
                for left, right in accumulators
            ]

            carries.extend(
                [
                    (
                        Sigma0(a),
                        Maj(a, b, c),
                    ),
                    (
                        value,
                        (
                            Sigma0(a)
                            + Maj(a, b, c)
                        ) & WORD_MASK,
                    ),
                    (d, value),
                ]
            )

            for index, (left, right) in enumerate(carries):
                patterns[index].add(
                    carry_mask(left, right)
                )

                chain_length, scan_checks = (
                    carry_chain_length(
                        left,
                        right,
                    )
                )

                chain_lengths[index].append(
                    chain_length
                )

                analysis_work += (
                    4 + scan_checks
                )

        rows.append(
            {
                "round": round_number,
                "addition_sites": [
                    {
                        "site": index,
                        "distinct_carry_patterns":
                            len(patterns[index]),
                        "candidate_count": count,
                        "pattern_fraction":
                            len(patterns[index]) / count,
                        "mean_carry_chain_span":
                            sum(
                                chain_lengths[index]
                            ) / count,
                        "maximum_carry_chain_span":
                            max(
                                chain_lengths[index],
                                default=0,
                            ),
                    }
                    for index in range(7)
                ],
            }
        )

    return rows, analysis_work


def run_case(
    header76: bytes,
    count: int,
) -> dict[str, Any]:
    started = time.perf_counter()

    candidates, generation = generate_candidates(
        header76,
        count,
    )

    residuals = [
        words_to_int(
            candidate["residual_state"]
        )
        for candidate in candidates
    ]

    representations = analyze_representations(
        residuals
    )

    transforms = transform_probes(
        candidates
    )

    carries, carry_analysis_work = analyze_carries(
        candidates
    )

    reconstruction_xors = 0
    base = residuals[0]

    basis_profile = gf2_basis(
        [
            value ^ base
            for value in residuals
        ]
    )

    for vector, coordinate in zip(
        [
            value ^ base
            for value in residuals
        ],
        basis_profile["coordinates"],
    ):
        reconstructed = (
            base
            ^ decode_coordinates(
                basis_profile["basis"],
                coordinate,
            )
        )

        if reconstructed != (base ^ vector):
            raise AssertionError(
                "residual reconstruction mismatch"
            )

        reconstruction_xors += (
            popcount(coordinate) * 8
        )

    verification_ops = (
        count
        * (
            CANONICAL_SHA256D_WORK_UNITS
            + 66
        )
    )

    transform_basis_ops = sum(
        row["shared_transform_work_units"]
        for row in transforms
    )

    transform_candidate_ops = sum(
        row["candidate_direct_correction_work_units"]
        for row in transforms
    )

    transform_encoding_ops = sum(
        row["encoding_ops"]
        for row in transforms
    )

    transform_basis_build_ops = sum(
        row["basis_construction_ops"]
        for row in transforms
    )

    representation_basis_ops = (
        representations["xor_basis"][
            "basis_construction_ops"
        ]
        + representations["gf2_matrix_rank"][
            "validation_ops"
        ]
        + representations["word_level_basis"][
            "basis_construction_ops"
        ]
        + representations[
            "sparse_basis_plus_correction"
        ]["construction_ops"]
        + representations["differential_basis"][
            "basis_construction_ops"
        ]
    )

    representation_encoding_ops = (
        representations["xor_basis"][
            "encoding_ops"
        ]
        + representations["word_level_basis"][
            "encoding_ops"
        ]
        + representations[
            "sparse_basis_plus_correction"
        ]["encoding_ops"]
        + representations["differential_basis"][
            "encoding_ops"
        ]
    )

    reconstruction_work = reconstruction_xors

    reconstruction_work += sum(
        row["hypothetical_basis_apply_work_units"]
        for row in transforms
    )

    reconstruction_work += sum(
        representations["word_level_basis"][
            "average_correction_terms"
        ]
        for _ in range(count)
    )

    reconstruction_work += sum(
        representations[
            "sparse_basis_plus_correction"
        ]["average_correction_size_bits"]
        for _ in range(count)
    )

    reconstruction_work += (
        representations["differential_basis"][
            "reconstruction_xors"
        ]
    )

    ledger = {
        "C_basis_construction":
            representation_basis_ops
            + transform_basis_build_ops,

        "C_shared_transform":
            transform_basis_ops,

        "C_candidate_correction":
            transform_candidate_ops,

        "C_reconstruction":
            int(reconstruction_work),

        "C_verification":
            verification_ops,

        "C_carry_analysis":
            carry_analysis_work
            + count * 2 * 600 * 4,

        "C_residual_generation":
            generation["shared_computation"]
            + generation["residual_generation"]
            + count * (592 + 80),

        "C_encoding":
            representation_encoding_ops
            + transform_encoding_ops
            + count * 592,
    }

    ledger["C_total"] = sum(
        ledger.values()
    )

    exactness = {
        "tested_candidates": count,
        "mismatches":
            generation["mismatches"],
        "false_positives":
            generation["false_positives"],
        "false_negatives":
            generation["false_negatives"],
        "exact":
            generation["mismatches"]
            == generation["false_positives"]
            == generation["false_negatives"]
            == 0,
        "oracle":
            "stage13.src.baseline.baseline_sha256d.sha256d_reference",
    }

    return {
        "N": count,
        "runtime_seconds":
            time.perf_counter() - started,
        "candidate_scheme":
            "deterministic header prefix with nonce values 0 through N-1",
        "residual_definition":
            "full 256-bit state after first-pass chunk-2 round 3, XORed with nonce-0 state as shared base",
        "representation_results":
            representations,
        "transformation_tests":
            transforms,
        "carry_analysis":
            carries,
        "operation_ledger":
            ledger,
        "C_per_candidate":
            ledger["C_total"] / count,
        "canonical_baseline_work":
            count * CANONICAL_SHA256D_WORK_UNITS,
        "CCF":
            (
                count * CANONICAL_SHA256D_WORK_UNITS
            ) / ledger["C_total"]
            if ledger["C_total"]
            else 0.0,
        "exactness":
            exactness,
    }


def fit_scaling(
    cases: list[dict[str, Any]],
) -> dict[str, Any]:
    import numpy as np

    sizes = np.asarray(
        [
            case["N"]
            for case in cases
        ],
        dtype=float,
    )

    works = np.asarray(
        [
            case["operation_ledger"]["C_total"]
            for case in cases
        ],
        dtype=float,
    )

    best = None

    for alpha in np.linspace(
        0.5,
        1.5,
        10001,
    ):
        matrix = np.column_stack(
            (
                np.ones_like(sizes),
                sizes ** alpha,
            )
        )

        coeffs, _, _, _ = np.linalg.lstsq(
            matrix,
            works,
            rcond=None,
        )

        residuals = (
            works
            - matrix @ coeffs
        )

        sse = float(
            residuals @ residuals
        )

        if best is None or sse < best[0]:
            best = (
                sse,
                float(alpha),
                coeffs,
                residuals,
            )

    sse, alpha, coeffs, residuals = best

    intercept, slope = map(
        float,
        coeffs,
    )

    jacobian = np.column_stack(
        (
            np.ones_like(sizes),
            sizes ** alpha,
            slope
            * sizes ** alpha
            * np.log(sizes),
        )
    )

    dof = max(
        1,
        len(sizes) - 3,
    )

    covariance = (
        (sse / dof)
        * np.linalg.pinv(
            jacobian.T @ jacobian
        )
    )

    alpha_se = math.sqrt(
        max(
            0.0,
            float(covariance[2, 2]),
        )
    )

    t95 = (
        3.182
        if dof == 3
        else 2.776
        if dof == 4
        else 1.96
    )

    predicted = (
        intercept
        + slope * sizes ** alpha
    )

    denominator = float(
        (
            (works - works.mean()) ** 2
        ).sum()
    )

    return {
        "model":
            "C_total(N) = a + b*N^alpha",
        "method":
            "grid search alpha; least-squares a,b; local covariance interval",
        "a":
            intercept,
        "b":
            slope,
        "alpha":
            alpha,
        "alpha_standard_error":
            alpha_se,
        "alpha_95_percent_interval":
            [
                alpha - t95 * alpha_se,
                alpha + t95 * alpha_se,
            ],
        "rmse":
            math.sqrt(
                sse / len(sizes)
            ),
        "r_squared":
            1.0 - sse / denominator
            if denominator
            else 1.0,
        "residuals":
            [
                float(value)
                for value in residuals
            ],
        "predicted_total_work":
            [
                float(value)
                for value in predicted
            ],
        "effective_operations_per_candidate":
            [
                case.get(
                    "C_per_candidate",
                    case["operation_ledger"]["C_total"]
                    / case["N"],
                )
                for case in cases
            ],
        "classification":
            "linear"
            if abs(alpha - 1.0) <= 0.05
            else "sublinear"
            if alpha < 1.0
            else "superlinear",
    }


def run_stage45(
    header76: bytes | None = None,
    n_values: list[int] | None = None,
) -> dict[str, Any]:
    if header76 is None:
        from stage13.src.baseline.baseline_sha256d import (
            GENESIS_HEADER_76,
        )

        header76 = GENESIS_HEADER_76

    if n_values is None:
        n_values = REQUIRED_N_VALUES

    if len(header76) != 76:
        raise ValueError(
            "header prefix must be exactly 76 bytes"
        )

    cases = [
        run_case(
            header76,
            count,
        )
        for count in n_values
    ]

    scaling = fit_scaling(
        cases
    )

    ledger_categories = sorted(
        cases[0]["operation_ledger"].keys()
        - {"C_total"}
    )

    aggregate_ledger = {
        key: sum(
            case["operation_ledger"][key]
            for case in cases
        )
        for key in ledger_categories
    }

    aggregate_ledger["C_total"] = sum(
        aggregate_ledger.values()
    )

    aggregate_ledger["candidate_count"] = sum(
        case["N"]
        for case in cases
    )

    aggregate_ledger["C_per_candidate"] = (
        aggregate_ledger["C_total"]
        / aggregate_ledger["candidate_count"]
    )

    aggregate_ledger[
        "canonical_baseline_work_same_model"
    ] = sum(
        case["canonical_baseline_work"]
        for case in cases
    )

    aggregate_ledger["CCF"] = (
        aggregate_ledger[
            "canonical_baseline_work_same_model"
        ]
        / aggregate_ledger["C_total"]
    )

    aggregate_ledger[
        "accounting_identity_holds"
    ] = (
        aggregate_ledger["C_total"]
        == sum(
            aggregate_ledger[key]
            for key in ledger_categories
        )
    )

    exactness = {
        "tested_candidates": sum(
            case["exactness"]["tested_candidates"]
            for case in cases
        ),
        "mismatches": sum(
            case["exactness"]["mismatches"]
            for case in cases
        ),
        "false_positives": sum(
            case["exactness"]["false_positives"]
            for case in cases
        ),
        "false_negatives": sum(
            case["exactness"]["false_negatives"]
            for case in cases
        ),
    }

    exactness["exact"] = all(
        exactness[key] == 0
        for key in (
            "mismatches",
            "false_positives",
            "false_negatives",
        )
    )

    rank_fit = fit_scaling(
        [
            {
                "N": case["N"],
                "operation_ledger": {
                    "C_total":
                        case["representation_results"][
                            "xor_basis"
                        ]["basis_rank"]
                },
            }
            for case in cases
        ]
    )

    correction_unique_fractions = [
        case["representation_results"]["xor_basis"][
            "unique_correction_count"
        ] / case["N"]
        for case in cases
    ]

    carry_pattern_fractions = [
        site["pattern_fraction"]
        for case in cases
        for row in case["carry_analysis"][-8:]
        for site in row["addition_sites"]
    ]

    transformations = [
        row
        for case in cases
        for row in case["transformation_tests"]
    ]

    falsification = {
        "F1_basis_rank_grows_approximately_with_N":
            rank_fit["alpha"] >= 0.8,

        "F2_candidate_corrections_are_approximately_independent":
            any(
                fraction >= 0.95
                for fraction in correction_unique_fractions
            ),

        "F3_basis_construction_is_candidate_proportional":
            cases[-1]["operation_ledger"][
                "C_basis_construction"
            ]
            > cases[0]["operation_ledger"][
                "C_basis_construction"
            ],

        "F4_nonlinear_SHA_operations_break_basis_reuse":
            any(
                row["basis_transform_mismatches"] > 0
                for row in transformations
                if row["operation"].startswith(
                    (
                        "Ch ",
                        "Maj ",
                        "T1 ",
                        "full SHA-256 round",
                        "message schedule",
                    )
                )
            ),

        "F5_carry_patterns_are_candidate_specific":
            any(
                fraction >= 0.95
                for fraction in carry_pattern_fractions
            ),

        "F6_reconstruction_cost_scales_with_N":
            cases[-1]["operation_ledger"][
                "C_reconstruction"
            ]
            > cases[0]["operation_ledger"][
                "C_reconstruction"
            ],

        "F7_alpha_approximately_1":
            scaling[
                "alpha_95_percent_interval"
            ][0]
            <= 1.0
            <= scaling[
                "alpha_95_percent_interval"
            ][1],

        "F8_exactness_failure":
            not exactness["exact"],
    }

    breakthrough = {
        "substantial_exact_basis_reuse":
            all(
                case["representation_results"][
                    "xor_basis"
                ][
                    "compression_ratio_fixed_width_original_over_representation"
                ] > 1.0
                for case in cases
            ),

        "candidate_correction_substantially_reduced":
            False,

        "shared_SHA_transform_reusable":
            not falsification[
                "F4_nonlinear_SHA_operations_break_basis_reuse"
            ],

        "complete_operation_accounting":
            aggregate_ledger[
                "accounting_identity_holds"
            ],

        "exact_reconstruction":
            exactness["exact"],

        "fp_zero":
            exactness["false_positives"] == 0,

        "fn_zero":
            exactness["false_negatives"] == 0,

        "zero_mismatches":
            exactness["mismatches"] == 0,

        "reproducible_total_work_reduction":
            False,

        "scaling_demonstrably_below_linear":
            scaling[
                "alpha_95_percent_interval"
            ][1] < 1.0,
    }

    breakthrough["overall_breakthrough"] = all(
        breakthrough.values()
    )

    return {
        "stage":
            "STAGE 45 - RESIDUAL BASIS REPRESENTATION",

        # Added for the generated-artifact test.
        "required_N_values":
            REQUIRED_N_VALUES,

        "header76_hex":
            header76.hex(),

        "residual_definition":
            "R_i is the full eight-word state entering first-pass SHA-256 chunk-2 round 4; B is R_0; E_i = R_i XOR B over GF(2)^256; R_i = B XOR E_i exactly.",

        "basis_methods": [
            "XOR basis",
            "GF(2) bit-vector linear basis",
            "word-level GF(2) basis",
            "sparse bit-position basis plus correction",
            "adjacent differential basis",
        ],

        "benchmark_cases":
            cases,

        "aggregate_operation_ledger":
            aggregate_ledger,

        "scaling":
            scaling,

        "basis_rank_scaling":
            rank_fit,

        "exactness":
            exactness,

        "falsification":
            falsification,

        "breakthrough":
            breakthrough,

        "conclusion":
            "No computational-compression conclusion is assumed; interpretation follows measured transformations, correction work, ledger, and scaling.",
    }
