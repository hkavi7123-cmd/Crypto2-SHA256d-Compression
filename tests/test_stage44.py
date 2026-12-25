"""STAGE 44 — Automated Test Suite.

Validates all components of the Differential Transition Classes experiment:
1. SHA-256 engine correctness (genesis block, boundary nonces)
2. Differential computation correctness
3. Round-by-round trace integrity
4. Differential class measurement consistency
5. Operation accounting completeness
6. Exactness preservation (FP=0, FN=0)
7. Scaling exponent measurement
8. Falsification criteria evaluation
"""

import os
import sys
import struct
import hashlib
import math
import json
import pytest
from typing import List

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT_DIR)

from research.stage44.sha256_engine import (
    IV, K, MASK32,
    rotr, Ch, Maj, Sigma0, Sigma1, sigma0, sigma1,
    popcount32, sha256d, build_header,
    sha256_compress_with_trace, get_chunk2_trace,
    prepare_midstate, sha256d_candidate_trace,
)
from research.stage44.stage44_differential_transition import (
    xor_state, hamming_weight_state, state_to_tuple,
    compute_addition_carries, sha256_single_round,
    analyze_round_differential,
    measure_differential_transition_classes,
    sweep_differential_distances,
    run_scaling_experiment,
    compute_operation_ledger,
    verify_exactness,
    REQUIRED_N_VALUES,
    exact_future_transition_signature,
    run_benchmark_case,
    run_pair_mode_analysis,
    build_operation_ledger,
)
from stage13.src.baseline.baseline_sha256d import sha256d_reference


# ---- Test Header (Bitcoin Genesis Block, first 76 bytes) ----
GENESIS_HEADER_76 = bytes.fromhex(
    "01000000"
    "0000000000000000000000000000000000000000000000000000000000000000"
    "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
    "29ab5f49"
    "ffff001d"
)

GENESIS_NONCE = 0x1DAC2B7C
GENESIS_HASH = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"


# =============================================================================
# TEST GROUP 1: SHA-256 ENGINE CORRECTNESS
# =============================================================================

class TestSHA256Engine:
    """Validates the self-contained SHA-256 engine against known test vectors."""

    def test_genesis_block_hash(self):
        """Genesis block must produce the canonical Bitcoin genesis hash."""
        header80 = build_header(GENESIS_HEADER_76, GENESIS_NONCE)
        digest = sha256d(header80)
        hex_le = digest[::-1].hex()
        assert hex_le == GENESIS_HASH, f"Genesis mismatch: {hex_le}"

    def test_sha256d_matches_hashlib(self):
        """Our sha256d must match hashlib for 1000 random nonces."""
        for n in range(1000):
            hdr = build_header(GENESIS_HEADER_76, n)
            ours = sha256d(hdr)
            ref = hashlib.sha256(hashlib.sha256(hdr).digest()).digest()
            assert ours == ref, f"Mismatch at nonce {n}"

    def test_boundary_nonces(self):
        """Test extreme boundary nonces."""
        boundary = [0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFE, 0xFFFFFFFF]
        for n in boundary:
            hdr = build_header(GENESIS_HEADER_76, n)
            ours = sha256d(hdr)
            ref = hashlib.sha256(hashlib.sha256(hdr).digest()).digest()
            assert ours == ref, f"Boundary mismatch at nonce {n:#010x}"

    def test_single_bit_nonces(self):
        """Test all 32 single-bit nonces."""
        for bit in range(32):
            n = 1 << bit
            hdr = build_header(GENESIS_HEADER_76, n)
            ours = sha256d(hdr)
            ref = hashlib.sha256(hashlib.sha256(hdr).digest()).digest()
            assert ours == ref, f"Single-bit mismatch at bit {bit}"

    def test_trace_produces_correct_final_state(self):
        """Round trace must produce the same final hash as direct computation."""
        for n in [0, 42, 12345, 0xDEADBEEF]:
            meter = {}
            midstate = prepare_midstate(GENESIS_HEADER_76, meter)
            traced = sha256d_candidate_trace(GENESIS_HEADER_76, n, midstate, meter)
            assert traced["digest"] == sha256d_reference(build_header(GENESIS_HEADER_76, n))


# =============================================================================
# TEST GROUP 2: PRIMITIVE OPERATIONS
# =============================================================================

class TestPrimitives:
    """Validates SHA-256 primitive operations."""

    def test_rotr(self):
        assert rotr(0x80000000, 1) == 0x40000000
        assert rotr(1, 1) == 0x80000000
        assert rotr(0xDEADBEEF, 0) == 0xDEADBEEF

    def test_Ch(self):
        # Ch(1,1,0) = 1; Ch(0,1,0) = 0
        assert Ch(0xFFFFFFFF, 0xFFFFFFFF, 0x00000000) == 0xFFFFFFFF
        assert Ch(0x00000000, 0xFFFFFFFF, 0x00000000) == 0x00000000
        assert Ch(0x00000000, 0x00000000, 0xFFFFFFFF) == 0xFFFFFFFF

    def test_Maj(self):
        assert Maj(0xFFFFFFFF, 0xFFFFFFFF, 0x00000000) == 0xFFFFFFFF
        assert Maj(0xFFFFFFFF, 0x00000000, 0x00000000) == 0x00000000

    def test_popcount32(self):
        assert popcount32(0) == 0
        assert popcount32(0xFFFFFFFF) == 32
        assert popcount32(0xAAAAAAAA) == 16

    def test_compute_addition_carries(self):
        # No carries for small additions
        c = compute_addition_carries(1, 1)
        assert c == 1  # carry at bit 0 produces bit 1
        # All-ones + 1 wraps
        c = compute_addition_carries(0xFFFFFFFF, 1)
        assert popcount32(c) > 0


# =============================================================================
# TEST GROUP 3: DIFFERENTIAL OPERATIONS
# =============================================================================

class TestDifferentials:
    """Validates differential computation correctness."""

    def test_xor_state_identity(self):
        s = [0x12345678] * 8
        delta = xor_state(s, s)
        assert all(w == 0 for w in delta)

    def test_xor_state_inverse(self):
        s1 = [0x12345678, 0xDEADBEEF, 0, 0, 0, 0, 0, 0]
        s2 = [0x87654321, 0xBEEFCAFE, 0, 0, 0, 0, 0, 0]
        delta = xor_state(s1, s2)
        # Applying XOR again should recover s1 from s2
        recovered = xor_state(s2, delta)
        assert recovered == s1

    def test_hamming_weight_zero_state(self):
        assert hamming_weight_state([0] * 8) == 0

    def test_hamming_weight_full_state(self):
        assert hamming_weight_state([0xFFFFFFFF] * 8) == 256

    def test_state_to_tuple_hashable(self):
        s = [1, 2, 3, 4, 5, 6, 7, 8]
        t = state_to_tuple(s)
        assert isinstance(t, tuple)
        assert len(t) == 8
        d = {t: "test"}
        assert d[t] == "test"


# =============================================================================
# TEST GROUP 4: ROUND-BY-ROUND TRACE INTEGRITY
# =============================================================================

class TestTraceIntegrity:
    """Validates that chunk-2 traces are correct and consistent."""

    def test_midstate_invariant(self):
        """Two different nonces must produce identical midstate (trace[0])."""
        t0, _ = get_chunk2_trace(GENESIS_HEADER_76, 0)
        t1, _ = get_chunk2_trace(GENESIS_HEADER_76, 1)
        assert t0[0] == t1[0], "Midstate should be nonce-independent"

    def test_round3_divergence(self):
        """State should diverge at round 3 (nonce enters at W_3)."""
        t0, _ = get_chunk2_trace(GENESIS_HEADER_76, 0)
        t1, _ = get_chunk2_trace(GENESIS_HEADER_76, 1)

        # Rounds 0..2 should be identical
        for r in range(3):
            delta = xor_state(t0[r + 1], t1[r + 1])
            hw = hamming_weight_state(delta)
            assert hw == 0, f"States diverged before round 3 at round {r}"

        # Round 3 should diverge
        delta_r3 = xor_state(t0[4], t1[4])
        hw_r3 = hamming_weight_state(delta_r3)
        assert hw_r3 > 0, "States must diverge at round 3"

    def test_trace_length(self):
        """Trace should have 65 entries (initial + 64 rounds)."""
        t, _ = get_chunk2_trace(GENESIS_HEADER_76, 0)
        assert len(t) == 65

    def test_avalanche_by_round_8(self):
        """By round 8, differential should spread to most state bits."""
        t0, _ = get_chunk2_trace(GENESIS_HEADER_76, 0)
        t1, _ = get_chunk2_trace(GENESIS_HEADER_76, 1)
        delta = xor_state(t0[9], t1[9])  # trace[9] = state after round 8
        hw = hamming_weight_state(delta)
        assert hw > 80, f"Expected >80 active bits by round 8, got {hw}"


# =============================================================================
# TEST GROUP 5: DIFFERENTIAL TRANSITION CLASS MEASUREMENT
# =============================================================================

class TestDifferentialClasses:
    """Validates the core differential transition class experiment."""

    def test_rounds_0_to_2_anchor_independent(self):
        """Rounds 0-2 should show identical differentials (all zero) for all anchors."""
        anchors = list(range(0, 500, 50))  # 10 anchors
        res = measure_differential_transition_classes(
            GENESIS_HEADER_76, anchors, delta_n=1, max_rounds=6
        )
        for r in range(3):
            rr = res["round_results"][r]
            assert rr["unique_delta_T"] <= 1, (
                f"Round {r} should be anchor-independent, got {rr['unique_delta_T']} unique"
            )

    def test_round_3_has_structure(self):
        """Round 3 (nonce injection) should show limited differential classes."""
        anchors = list(range(0, 500, 50))
        res = measure_differential_transition_classes(
            GENESIS_HEADER_76, anchors, delta_n=1, max_rounds=6
        )
        rr3 = res["round_results"][3]
        # Round 3: nonce enters. The ΔW is identical (delta_n=1 always),
        # but the addition carries depend on the anchor value.
        # Still, many anchors may share the same carry pattern.
        assert rr3["unique_delta_T"] >= 1

    def test_carry_sensitivity_increases(self):
        """Unique differential classes should increase from round 3 to round 8."""
        anchors = list(range(0, 2000, 20))  # 100 anchors
        res = measure_differential_transition_classes(
            GENESIS_HEADER_76, anchors, delta_n=1, max_rounds=10
        )
        u3 = res["round_results"][3]["unique_delta_T"]
        u8 = res["round_results"][8]["unique_delta_T"] if len(res["round_results"]) > 8 else 100
        assert u8 >= u3, "Unique classes should increase with round depth"

    def test_phase_transition_exists(self):
        """Phase transition should occur at or before round 4."""
        anchors = list(range(0, 1000, 10))
        res = measure_differential_transition_classes(
            GENESIS_HEADER_76, anchors, delta_n=1, max_rounds=10
        )
        ptr = res["phase_transition_round"]
        assert 3 <= ptr <= 5, f"Phase transition at round {ptr}, expected 3-5"


# =============================================================================
# TEST GROUP 6: OPERATION ACCOUNTING
# =============================================================================

class TestOperationAccounting:
    """Validates completeness and correctness of the operation ledger."""

    def test_accounting_components_sum(self):
        """All accounting components must sum to C_total."""
        ledger = compute_operation_ledger(1000)
        component_sum = (
            ledger["C_shared"]
            + ledger["C_transition"]
            + ledger["C_diff_construct"]
            + ledger["C_classify"]
            + ledger["C_decode"]
            + ledger["C_verify"]
        )
        assert component_sum == ledger["C_total"], "Accounting leak detected"

    def test_candidate_cost_above_baseline(self):
        """Per-candidate cost with differentials must be >= baseline (overhead exists)."""
        ledger = compute_operation_ledger(10000)
        assert ledger["C_per_candidate"] >= 2454.0, "Cost below baseline is suspicious"

    def test_ccf_below_1(self):
        """CCF should be <= 1.0 if differential overhead is honest."""
        ledger = compute_operation_ledger(10000)
        assert ledger["ccf_vs_baseline"] <= 1.01, f"CCF={ledger['ccf_vs_baseline']}"

    def test_accounting_scales_linearly(self):
        """C_total should scale approximately linearly with N."""
        l1 = compute_operation_ledger(1000)
        l2 = compute_operation_ledger(10000)
        ratio = l2["C_total"] / l1["C_total"]
        assert 9.5 < ratio < 10.5, f"Scaling ratio {ratio}, expected ~10"


# =============================================================================
# TEST GROUP 7: EXACTNESS
# =============================================================================

class TestExactness:
    """Validates FP=0, FN=0 across all test vectors."""

    def test_exactness_boundary(self):
        nonces = [0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF]
        res = verify_exactness(GENESIS_HEADER_76, nonces)
        assert res["exact"], f"Exactness failed: {res}"

    def test_exactness_sequential(self):
        nonces = list(range(10000))
        res = verify_exactness(GENESIS_HEADER_76, nonces)
        assert res["mismatches"] == 0
        assert res["fp"] == 0
        assert res["fn"] == 0

    def test_exactness_single_bit_nonces(self):
        nonces = [1 << b for b in range(32)]
        res = verify_exactness(GENESIS_HEADER_76, nonces)
        assert res["exact"]


# =============================================================================
# TEST GROUP 8: SCALING
# =============================================================================

class TestScaling:
    """Validates scaling experiment measurements."""

    def test_alpha_approximately_1(self):
        """Scaling exponent alpha should be approximately 1.0."""
        result = run_scaling_experiment(
            GENESIS_HEADER_76, [16, 64, 256], delta_n=1, max_rounds=10
        )
        assert result["alpha_round4"] > 0.9, f"alpha_r4={result['alpha_round4']}"

    def test_scaling_monotonic(self):
        """Unique classes should increase monotonically with N."""
        result = run_scaling_experiment(
            GENESIS_HEADER_76, [16, 64, 256], delta_n=1, max_rounds=10
        )
        u_vals = [sr["unique_delta_T_r4"] for sr in result["scaling_table"]]
        for i in range(1, len(u_vals)):
            assert u_vals[i] >= u_vals[i - 1], "Non-monotonic scaling"


# =============================================================================
# TEST GROUP 9: FALSIFICATION
# =============================================================================

class TestFalsification:
    """Validates that falsification criteria are correctly evaluated."""

    def test_F2_carry_destroys_transitions(self):
        """Carry propagation must destroy anchor-independence by round 4."""
        anchors = list(range(0, 1000, 10))
        res = measure_differential_transition_classes(
            GENESIS_HEADER_76, anchors, delta_n=1, max_rounds=6
        )
        # Round 4 should show multiple unique delta_T values
        rr4 = res["round_results"][4] if len(res["round_results"]) > 4 else None
        if rr4:
            assert rr4["unique_delta_T"] > 1, "Expected carry sensitivity at round 4"

    def test_F7_alpha_near_1(self):
        """Alpha must be approximately 1.0 (falsification condition F7)."""
        result = run_scaling_experiment(
            GENESIS_HEADER_76, [16, 64, 256, 1024], delta_n=1, max_rounds=10
        )
        assert result["alpha_round4"] > 0.95, f"Unexpected alpha={result['alpha_round4']}"


class TestStage44ExactAccounting:
    def test_signature_requires_complete_valid_suffix_inputs(self):
        trace = struct.pack(">520I", *range(520))
        schedule = struct.pack(">64I", *range(64))
        final = struct.pack(">8I", *range(8))
        initial = struct.pack(">8I", *range(8, 16))
        first = exact_future_transition_signature(8, trace, schedule, final, trace, schedule, final, initial, initial)
        same = exact_future_transition_signature(8, trace, schedule, final, trace, schedule, final, initial, initial)
        changed_trace = bytearray(trace)
        changed_trace[8 * 32] ^= 1
        different = exact_future_transition_signature(
            8, bytes(changed_trace), schedule, final, trace, schedule, final, initial, initial
        )
        assert first == same
        assert first != different
        with pytest.raises(ValueError):
            exact_future_transition_signature(64, trace, schedule, final, trace, schedule, final, initial, initial)

    def test_required_benchmark_sizes_are_configured(self):
        assert REQUIRED_N_VALUES == [16, 64, 256, 1024, 4096, 16384]

    def test_deterministic_benchmark_and_independent_exactness(self):
        first = run_benchmark_case(GENESIS_HEADER_76, 2)
        second = run_benchmark_case(GENESIS_HEADER_76, 2)
        assert first["operation_counts"] == second["operation_counts"]
        assert first["round_class_statistics"] == second["round_class_statistics"]
        assert first["pass2_round_class_statistics"] == second["pass2_round_class_statistics"]
        assert first["exactness"] == second["exactness"]
        assert first["transition_count"] == 2 * 2 * 64
        assert first["exactness"]["exact"]
        assert first["exactness"]["mismatches"] == 0
        assert first["exactness"]["false_positives"] == 0
        assert first["exactness"]["false_negatives"] == 0

    def test_pair_modes_are_reproducible_and_exact(self):
        first = run_pair_mode_analysis(GENESIS_HEADER_76, sample_count=1)
        second = run_pair_mode_analysis(GENESIS_HEADER_76, sample_count=1)
        for mode in ("fixed_distance_257", "seeded_random"):
            assert first[mode]["round_class_statistics"] == second[mode]["round_class_statistics"]
            assert first[mode]["pass2_round_class_statistics"] == second[mode]["pass2_round_class_statistics"]
            assert first[mode]["exactness"] == {
                "mismatches": 0, "false_positives": 0, "false_negatives": 0,
            }

    def test_operation_ledger_sums_all_categories(self):
        benchmark = run_benchmark_case(GENESIS_HEADER_76, 1)
        pairs = run_pair_mode_analysis(GENESIS_HEADER_76, sample_count=1)
        ledger = build_operation_ledger({
            "benchmark_results": [benchmark],
            "pair_mode_analysis": pairs,
        })
        assert ledger["accounting_identity_holds"]
        assert ledger["C_total"] == sum(ledger["category_totals"].values())
        assert ledger["C_decode"] == 0

    def test_generated_benchmark_covers_all_required_sizes(self):
        artifact_path = os.path.join(ROOT_DIR, "research", "stage44", "stage44_benchmark_results.json")
        with open(artifact_path, encoding="utf-8") as handle:
            artifact = json.load(handle)
        assert artifact["required_N_values"] == REQUIRED_N_VALUES
        assert [row["N"] for row in artifact["benchmark_results"]] == REQUIRED_N_VALUES
        assert all(len(row["pass2_round_class_statistics"]) == 64 for row in artifact["benchmark_results"])
        assert artifact["exactness"]["mismatches"] == 0
        assert artifact["exactness"]["false_positives"] == 0
        assert artifact["exactness"]["false_negatives"] == 0
