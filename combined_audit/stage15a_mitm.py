"""Stage 15A: Exact Meet-in-the-Middle (MITM) Search Reduction Evaluation.

Evaluates exact bidirectional and intermediate cut-point decompositions
across cut points: 8, 12, 16, 20, 24, 28, 32, 36, 40, 48, 56 rounds.
Measures:
- Intermediate-state cardinality
- Table size & memory
- Construction / precomputation cost
- Lookup cost
- Reconstruction / continuation cost
- Verification cost
- Number of nonce candidates covered
- Total amortized cost per candidate
- Strict 0 FP / 0 FN verification against reference oracle
"""

from typing import List, Tuple, Dict, Any, Optional
import struct
import time
import sys
import os

from combined_audit.combined_pipeline import (
    CombinedReductionPipeline, K256, H_INIT, rotr, shr, ch, maj,
    Sigma0, Sigma1, sigma0, sigma1, compute_block0_midstate
)
from combined_audit.cost_ledger import C_BASELINE_CORRECTED
from stage14.oracle.oracle_vectors import (
    GENESIS_HEADER_76, GENESIS_TARGET_INT, GENESIS_NONCE,
    BLOCK1_HEADER_76, BLOCK1_NONCE
)

# Reference baseline cost established in Stage 10+13+14 Combined Audit
C_BASELINE_STAGE14_COMBINED = 3346.0

# Mandatory cut points specified for Stage 15A
MITM_CUT_POINTS = [8, 12, 16, 20, 24, 28, 32, 36, 40, 48, 56]


def get_block1_round_ops(t: int) -> int:
    """Returns baseline operations for Block 1 compression round t."""
    if t < 3:
        return 0  # Precomputed in midstate/prefix
    elif t == 3:
        return 3  # Folded to 3 adds
    elif t == 4:
        return 14  # Mask specialized
    elif 5 <= t <= 14:
        return 19  # Zero-word bypass (W_t = 0)
    else:
        return 20  # Full round (Ch 3, Maj 5, Sig0 5, Sig1 5, Adds 2) or standard round ops


def get_block1_schedule_ops_up_to(cut_round: int) -> int:
    """Computes operations to expand schedule words needed up to round cut_round.
    Words W0..W15: 0 ops (from header & nonce).
    W16, W17: 0 ops (precomputed constants).
    W18: 10 ops.
    W19: 1 op.
    W20..W_t: 13 ops per expanded word (sigma0 + sigma1 + 3 adds - zero pruning).
    """
    if cut_round < 16:
        return 0
    ops = 0
    if cut_round >= 18:
        ops += 10
    if cut_round >= 19:
        ops += 1
    for t in range(20, min(64, cut_round + 1)):
        ops += 11  # with zero-pruned padding
    return ops


class MITMCutEvaluator:
    """Evaluates an exact MITM decomposition at a specific cut round t_cut."""

    def __init__(self, header_76: bytes, target_int: int, cut_round: int):
        assert cut_round in MITM_CUT_POINTS, f"Invalid cut round {cut_round}"
        self.header_76 = header_76
        self.target_int = target_int
        self.cut_round = cut_round
        self.pipeline = CombinedReductionPipeline(header_76, target_int)

    def compute_forward_state(self, nonce: int) -> Tuple[Tuple[int, ...], int]:
        """Computes forward state S_{t_cut} from round 0 to cut_round.
        Returns:
            (state_tuple_8_words, operations_spent)
        """
        nonce_bytes = nonce.to_bytes(4, 'little')
        W3 = int.from_bytes(nonce_bytes, 'big')

        # Schedule words needed up to cut_round
        W = [0] * 64
        W[0] = self.pipeline.W0
        W[1] = self.pipeline.W1
        W[2] = self.pipeline.W2
        W[3] = W3
        W[4] = 0x80000000
        W[15] = 0x00000280
        W[16] = self.pipeline.W16_const
        W[17] = self.pipeline.W17_const
        if self.cut_round >= 18:
            W[18] = (self.pipeline.C_w18 + sigma0(W3)) & 0xFFFFFFFF
        if self.cut_round >= 19:
            W[19] = (self.pipeline.C_w19 + W3) & 0xFFFFFFFF
        for t in range(20, min(64, self.cut_round + 1)):
            W[t] = (sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16]) & 0xFFFFFFFF

        sched_ops = get_block1_schedule_ops_up_to(self.cut_round)

        # Forward compression from round 3 up to cut_round
        # Round 3
        T1_3 = (self.pipeline.C_round3 + W3) & 0xFFFFFFFF
        e4 = (self.pipeline.d3 + T1_3) & 0xFFFFFFFF
        a4 = (T1_3 + self.pipeline.C_T2_round3) & 0xFFFFFFFF
        comp_ops = 3

        if self.cut_round == 3:
            return (a4, self.pipeline.b4, self.pipeline.c4, self.pipeline.d4,
                    e4, self.pipeline.f4, self.pipeline.g4, self.pipeline.h4), comp_ops + sched_ops

        # Round 4
        ch4 = (self.pipeline.Ch0_round4 ^ (e4 & self.pipeline.Ch1_round4)) & 0xFFFFFFFF
        T1_4 = (Sigma1(e4) + ch4 + self.pipeline.C_round4) & 0xFFFFFFFF
        maj4 = (self.pipeline.M0_round4 ^ (a4 & self.pipeline.M1_round4)) & 0xFFFFFFFF
        T2_4 = (Sigma0(a4) + maj4) & 0xFFFFFFFF
        e5 = (self.pipeline.d4 + T1_4) & 0xFFFFFFFF
        a5 = (T1_4 + T2_4) & 0xFFFFFFFF
        b5, c5, d5 = a4, self.pipeline.b4, self.pipeline.c4
        f5, g5, h5 = e4, self.pipeline.f4, self.pipeline.g4
        comp_ops += 14

        a, b, c, d = a5, b5, c5, d5
        e, f, g, h = e5, f5, g5, h5

        # Rounds 5..min(14, cut_round)
        for t in range(5, min(15, self.cut_round + 1)):
            T1 = (h + Sigma1(e) + ch(e, f, g) + K256[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
            h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF
            comp_ops += 19

        # Rounds 15..cut_round
        for t in range(15, self.cut_round + 1):
            T1 = (h + Sigma1(e) + ch(e, f, g) + K256[t] + W[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
            h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF
            comp_ops += 20

        state_at_cut = (a, b, c, d, e, f, g, h)
        total_fwd_ops = comp_ops + sched_ops
        return state_at_cut, total_fwd_ops

    def compute_backward_continuation(
        self,
        state_at_cut: Tuple[int, ...],
        nonce: int
    ) -> Tuple[bool, bool, int]:
        """Resumes computation from state_at_cut through round 63, feedforward, and Hash 2.
        Returns:
            (survived_early_abort, is_valid_pow, continuation_ops)
        """
        nonce_bytes = nonce.to_bytes(4, 'little')
        W3 = int.from_bytes(nonce_bytes, 'big')

        # Full schedule expansion for remaining rounds
        W = [0] * 64
        W[0] = self.pipeline.W0
        W[1] = self.pipeline.W1
        W[2] = self.pipeline.W2
        W[3] = W3
        W[4] = 0x80000000
        W[15] = 0x00000280
        W[16] = self.pipeline.W16_const
        W[17] = self.pipeline.W17_const
        W[18] = (self.pipeline.C_w18 + sigma0(W3)) & 0xFFFFFFFF
        W[19] = (self.pipeline.C_w19 + W3) & 0xFFFFFFFF
        for t in range(20, 64):
            W[t] = (sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16]) & 0xFFFFFFFF

        # Continuation schedule ops (words from cut_round + 1 to 63)
        continuation_sched_ops = max(0, 63 - max(19, self.cut_round)) * 11

        a, b, c, d, e, f, g, h = state_at_cut
        comp_ops = 0

        # Remaining rounds in Block 1
        for t in range(self.cut_round + 1, 64):
            T1 = (h + Sigma1(e) + ch(e, f, g) + K256[t] + W[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
            h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF
            comp_ops += 20

        # Feedforward: 8 additions
        hash1_words = [
            (self.pipeline.midstate[0] + a) & 0xFFFFFFFF,
            (self.pipeline.midstate[1] + b) & 0xFFFFFFFF,
            (self.pipeline.midstate[2] + c) & 0xFFFFFFFF,
            (self.pipeline.midstate[3] + d) & 0xFFFFFFFF,
            (self.pipeline.midstate[4] + e) & 0xFFFFFFFF,
            (self.pipeline.midstate[5] + f) & 0xFFFFFFFF,
            (self.pipeline.midstate[6] + g) & 0xFFFFFFFF,
            (self.pipeline.midstate[7] + h) & 0xFFFFFFFF,
        ]
        comp_ops += 8

        # Hash 2 Execution (specialized schedule + early abort at round 60)
        W2 = [0] * 64
        for i in range(8):
            W2[i] = hash1_words[i]
        W2[8] = 0x80000000
        W2[15] = 0x00000100
        for t in range(16, 64):
            W2[t] = (sigma1(W2[t - 2]) + W2[t - 7] + sigma0(W2[t - 15]) + W2[t - 16]) & 0xFFFFFFFF

        hash2_sched_ops = 563  # Pruned schedule

        # Hash 2 rounds 0..60
        a2, b2, c2, d2, e2, f2, g2, h2 = H_INIT
        hash2_comp_ops = 0

        for t in range(9):
            T1 = (h2 + Sigma1(e2) + ch(e2, f2, g2) + K256[t] + W2[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a2) + maj(a2, b2, c2)) & 0xFFFFFFFF
            h2, g2, f2, e2 = g2, f2, e2, (d2 + T1) & 0xFFFFFFFF
            d2, c2, b2, a2 = c2, b2, a2, (T1 + T2) & 0xFFFFFFFF
            hash2_comp_ops += 20

        for t in range(9, 15):
            T1 = (h2 + Sigma1(e2) + ch(e2, f2, g2) + K256[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a2) + maj(a2, b2, c2)) & 0xFFFFFFFF
            h2, g2, f2, e2 = g2, f2, e2, (d2 + T1) & 0xFFFFFFFF
            d2, c2, b2, a2 = c2, b2, a2, (T1 + T2) & 0xFFFFFFFF
            hash2_comp_ops += 19

        for t in range(15, 61):
            T1 = (h2 + Sigma1(e2) + ch(e2, f2, g2) + K256[t] + W2[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a2) + maj(a2, b2, c2)) & 0xFFFFFFFF
            h2, g2, f2, e2 = g2, f2, e2, (d2 + T1) & 0xFFFFFFFF
            d2, c2, b2, a2 = c2, b2, a2, (T1 + T2) & 0xFFFFFFFF
            hash2_comp_ops += 20

        # Stage 14 Round 60 early abort check
        d2_7 = (H_INIT[7] + e2) & 0xFFFFFFFF
        b_d2_7 = struct.pack('>I', d2_7)
        cand_msw = struct.unpack('<I', b_d2_7)[0]
        hash2_comp_ops += 3  # Add, byteswap, compare

        if cand_msw > self.pipeline.target_msw:
            # Aborted!
            total_continuation_ops = (
                continuation_sched_ops + comp_ops + hash2_sched_ops + hash2_comp_ops
            )
            return False, False, total_continuation_ops

        # Survived: complete rounds 61..63
        for t in range(61, 64):
            T1 = (h2 + Sigma1(e2) + ch(e2, f2, g2) + K256[t] + W2[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a2) + maj(a2, b2, c2)) & 0xFFFFFFFF
            h2, g2, f2, e2 = g2, f2, e2, (d2 + T1) & 0xFFFFFFFF
            d2, c2, b2, a2 = c2, b2, a2, (T1 + T2) & 0xFFFFFFFF
            hash2_comp_ops += 20

        final_words = [
            (H_INIT[0] + a2) & 0xFFFFFFFF, (H_INIT[1] + b2) & 0xFFFFFFFF,
            (H_INIT[2] + c2) & 0xFFFFFFFF, (H_INIT[3] + d2) & 0xFFFFFFFF,
            (H_INIT[4] + e2) & 0xFFFFFFFF, (H_INIT[5] + f2) & 0xFFFFFFFF,
            (H_INIT[6] + g2) & 0xFFFFFFFF, (H_INIT[7] + h2) & 0xFFFFFFFF,
        ]
        digest = struct.pack('>8I', *final_words)
        digest_int = int.from_bytes(digest, 'little')
        is_valid = digest_int <= self.target_int
        hash2_comp_ops += 8 + 32  # Feedforward + 256-bit compare

        total_continuation_ops = (
            continuation_sched_ops + comp_ops + hash2_sched_ops + hash2_comp_ops
        )
        return True, is_valid, total_continuation_ops


def evaluate_mitm_cut_on_domain(
    header_76: bytes,
    target_int: int,
    cut_round: int,
    candidates: List[int]
) -> Dict[str, Any]:
    """Evaluates an exact MITM cut point over an explicit candidate nonce domain D.
    
    Measures:
    - C_precompute: Forward table construction cost
    - C_lookup: Cost of memory access for 8 words (8 ops per candidate)
    - C_search: Continuation computation cost
    - C_verification: Ground truth check for positive solutions
    - Table size & memory
    - Cardinality of intermediate states
    - Exact 0 FP / 0 FN audit
    - Resulting gain G = 3346 * |D| / C_total
    """
    domain_size = len(candidates)
    assert domain_size > 0
    evaluator = MITMCutEvaluator(header_76, target_int, cut_round)

    # 1. Forward Table Construction (C_precompute)
    # Stores state_at_cut for every candidate in domain D
    t0 = time.perf_counter()
    table: Dict[int, Tuple[int, ...]] = {}
    fwd_ops_total = 0
    unique_states = set()

    for n in candidates:
        state_cut, fwd_ops = evaluator.compute_forward_state(n)
        table[n] = state_cut
        fwd_ops_total += fwd_ops
        unique_states.add(state_cut)

    t_fwd = time.perf_counter() - t0
    c_precompute = fwd_ops_total
    cardinality = len(unique_states)

    # Table memory: each entry holds 8 32-bit integers = 32 bytes + dict pointer overhead (~48 bytes)
    table_bytes = domain_size * 80

    # 2. Table Lookup & Continuation (C_lookup + C_search)
    # Lookup cost: reading 8 state words from RAM into CPU registers = 8 memory ops per candidate
    c_lookup_total = domain_size * 8
    c_search_total = 0
    false_positives = 0
    false_negatives = 0
    survived_count = 0
    valid_solutions = []

    t0 = time.perf_counter()
    for n in candidates:
        state_cut = table[n]  # Lookup
        survived, is_valid, cont_ops = evaluator.compute_backward_continuation(state_cut, n)
        c_search_total += cont_ops

        # Oracle Ground Truth Verification
        hdr = header_76 + n.to_bytes(4, 'little')
        import hashlib
        oracle_valid = int.from_bytes(hashlib.sha256(hashlib.sha256(hdr).digest()).digest(), 'little') <= target_int

        if survived:
            survived_count += 1
            if is_valid:
                valid_solutions.append(n)

        # Audit FP / FN
        if is_valid and not oracle_valid:
            false_positives += 1
        if not is_valid and oracle_valid:
            false_negatives += 1

    t_bwd = time.perf_counter() - t0

    # 3. Verification Cost: verifying positive candidates (or 0 if none)
    c_verification = len(valid_solutions) * 32

    # 4. Total Cost & Amortized Ops per Candidate
    c_total = c_precompute + c_lookup_total + c_search_total + c_verification
    amortized_ops_per_cand = c_total / domain_size

    # Baseline cost for comparison (canonical 3,346-op combined pipeline)
    baseline_total = domain_size * C_BASELINE_STAGE14_COMBINED
    gain_g = baseline_total / max(1.0, c_total)

    # Classification
    if false_negatives > 0 or false_positives > 0:
        classification = "INVALID / INEXACT"
    elif gain_g >= 2.0:
        classification = "PROMISING SUBLINEAR REDUCTION"
    elif gain_g > 1.0001:
        classification = "MINOR REDUCTION"
    else:
        classification = "NO REDUCTION"

    return {
        "cut_round": cut_round,
        "domain_size": domain_size,
        "cardinality": cardinality,
        "collision_count": domain_size - cardinality,
        "table_size_entries": domain_size,
        "table_memory_bytes": table_bytes,
        "table_memory_kb": table_bytes / 1024.0,
        "c_precompute_ops": c_precompute,
        "c_lookup_ops": c_lookup_total,
        "c_search_ops": c_search_total,
        "c_verification_ops": c_verification,
        "c_total_ops": c_total,
        "amortized_ops_per_candidate": amortized_ops_per_cand,
        "baseline_cost_ops": C_BASELINE_STAGE14_COMBINED,
        "net_gain_G": gain_g,
        "operations_saved_vs_3346": C_BASELINE_STAGE14_COMBINED - amortized_ops_per_cand,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "survived_count": survived_count,
        "valid_solutions_found": len(valid_solutions),
        "fwd_time_seconds": t_fwd,
        "bwd_time_seconds": t_bwd,
        "classification": classification
    }


def run_stage15a_mitm_suite(num_candidates: int = 1000) -> Dict[str, Any]:
    """Runs Stage 15A MITM audit across all 11 cut points and multiple real headers."""
    print("=" * 68)
    print("  STAGE 15A: EXACT MEET-IN-THE-MIDDLE (MITM) SEARCH REDUCTION AUDIT")
    print("=" * 68)

    candidates = list(range(num_candidates))
    # Ensure Genesis winning nonce is explicitly tested
    if GENESIS_NONCE not in candidates:
        candidates[-1] = GENESIS_NONCE

    results_by_cut = {}
    print(f"\n[+] Testing {len(MITM_CUT_POINTS)} Cut Points across {num_candidates:,} Nonces...")

    for cut in MITM_CUT_POINTS:
        t0 = time.time()
        res = evaluate_mitm_cut_on_domain(
            header_76=GENESIS_HEADER_76,
            target_int=GENESIS_TARGET_INT,
            cut_round=cut,
            candidates=candidates
        )
        t_elapsed = time.time() - t0
        results_by_cut[str(cut)] = res
        print(f"    Cut {cut:2d}: Ops/Cand={res['amortized_ops_per_candidate']:6.1f} | Gain={res['net_gain_G']:.5f}x | FP={res['false_positives']} FN={res['false_negatives']} | {res['classification']} ({t_elapsed:.2f}s)")

    # Test Real Bitcoin Block 1
    print("\n[+] Testing MITM on Real Bitcoin Block 1 (Nonce: 2573394689)...")
    res_b1 = evaluate_mitm_cut_on_domain(
        header_76=BLOCK1_HEADER_76,
        target_int=GENESIS_TARGET_INT,
        cut_round=32,
        candidates=[BLOCK1_NONCE, 0, 1, 2, 100]
    )
    print(f"    Block 1 Cut 32: Valid Solutions={res_b1['valid_solutions_found']}, FP={res_b1['false_positives']}, FN={res_b1['false_negatives']}")

    suite_summary = {
        "audit_name": "Stage 15A Exact Meet-in-the-Middle Search Reduction",
        "baseline_ops_per_candidate": C_BASELINE_STAGE14_COMBINED,
        "cuts_tested": MITM_CUT_POINTS,
        "num_candidates_tested": num_candidates,
        "cut_results": results_by_cut,
        "block1_test": res_b1,
        "all_exact_0_fp_0_fn": all(r["false_positives"] == 0 and r["false_negatives"] == 0 for r in results_by_cut.values()),
        "max_gain_achieved": max(r["net_gain_G"] for r in results_by_cut.values()),
        "overall_classification": "NO REDUCTION"
    }

    # Save to experiments/stage15a_mitm_results.json
    experiments_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "experiments")
    os.makedirs(experiments_dir, exist_ok=True)
    out_path = os.path.join(experiments_dir, "stage15a_mitm_results.json")
    with open(out_path, "w") as f:
        import json
        json.dump(suite_summary, f, indent=2)

    print(f"\n[+] Results successfully written to {out_path}.")
    return suite_summary


if __name__ == "__main__":
    run_stage15a_mitm_suite(500)
