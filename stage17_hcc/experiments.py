"""Stage 17 HCC: Experimental Laboratory & Nonce-Family Transition Suite.

Executes the four laboratory experiments (A, B, C, D) and the critical
nonce-family transition test across N in [2^10 ... 2^20].
Enforces strict 16-item accounting and exact verification against Stage 10 SHA-256d oracle.
"""

from __future__ import annotations
import math
import struct
import time
import tracemalloc
from typing import Dict, Any, List, Tuple
from pathlib import Path

from stage10.pipeline_constructive import sha256d_reference, pow_predicate_reference
from stage17_hcc.hcc import (
    Cost, ExactFamily, gf2_affine_family, quadratic_family, arx_family,
    reduced_sha_family, exact_scaling, sha256d, MASK32
)
from verify_theory import K, H_INIT, Ch, Maj, Sigma0, Sigma1, sigma0, sigma1

# Canonical Stage 10 baseline
FROZEN_STAGE10_BASELINE_OPS = 3472

# Real Bitcoin Genesis block header (80 bytes)
GENESIS_HEADER_HEX = (
    "010000000000000000000000000000000000000000000000000000000000000000000000"
    "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d"
    "1dac2b7c"
)
GENESIS_BYTES = bytes.fromhex(GENESIS_HEADER_HEX)
GENESIS_HEADER76 = GENESIS_BYTES[:76]


def compute_sha256_midstate(header64: bytes) -> List[int]:
    """Computes the 8-word midstate from Block 0 (first 64 bytes)."""
    b0 = [struct.unpack('>I', header64[i:i+4])[0] for i in range(0, 64, 4)]
    W = list(b0) + [0] * 48
    for t in range(16, 64):
        W[t] = (W[t-16] + sigma0(W[t-15]) + W[t-7] + sigma1(W[t-2])) & MASK32
    a, b, c, d, e, f, g, h = H_INIT
    for t in range(64):
        T1 = (h + Sigma1(e) + Ch(e, f, g) + K[t] + W[t]) & MASK32
        T2 = (Sigma0(a) + Maj(a, b, c)) & MASK32
        h = g
        g = f
        f = e
        e = (d + T1) & MASK32
        d = c
        c = b
        b = a
        a = (T1 + T2) & MASK32
    return [(x + y) & MASK32 for x, y in zip(H_INIT, [a, b, c, d, e, f, g, h])]


def evaluate_reduced_sha_round(midstate: List[int], header76: bytes, nonce: int, rounds: int) -> Tuple[int, ...]:
    """Evaluates Block 1 for exactly `rounds` rounds (rounds in 1..16)."""
    # Block 1 words
    w0_2 = [struct.unpack('>I', header76[i:i+4])[0] for i in range(64, 76, 4)]
    w3 = struct.unpack('>I', struct.pack('<I', nonce & MASK32))[0]
    b1 = w0_2 + [w3, 0x80000000] + [0] * 10 + [0x00000280]
    
    W = list(b1) + [0] * 48
    if rounds > 16:
        for t in range(16, rounds):
            W[t] = (W[t-16] + sigma0(W[t-15]) + W[t-7] + sigma1(W[t-2])) & MASK32
            
    a, b, c, d, e, f, g, h = midstate
    for t in range(rounds):
        T1 = (h + Sigma1(e) + Ch(e, f, g) + K[t] + W[t]) & MASK32
        T2 = (Sigma0(a) + Maj(a, b, c)) & MASK32
        h = g
        g = f
        f = e
        e = (d + T1) & MASK32
        d = c
        c = b
        b = a
        a = (T1 + T2) & MASK32
    return (a, b, c, d, e, f, g, h)


def fit_power_law(ns: List[int], costs: List[float]) -> float:
    """Fits C(N) = a * N^alpha and returns alpha."""
    xs = [math.log(n) for n in ns]
    ys = [math.log(c) for c in costs]
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    denom = sum((x - mx) ** 2 for x in xs)
    if denom == 0:
        return 1.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom


def run_experiment_a_linear() -> Dict[str, Any]:
    """Experiment A: Linear f(x) = Ax + b over GF(2)."""
    fam = gf2_affine_family(width=32)
    test_ns = [2**10, 2**12, 2**14]
    points = []
    for n in test_ns:
        xs = list(range(n))
        ys, decode_ops = fam.decode(xs)
        exact = all(ys[i] == (i & MASK32) for i in range(n))
        c_construct = fam.construct_ops  # 33 ops
        c_execute = 0
        c_decode = decode_ops  # 32 * n ops
        c_total = c_construct + c_execute + c_decode
        c_base = 32 * n
        r_c = c_base / c_total
        points.append({
            "N": n,
            "c_baseline": c_base,
            "c_construct": c_construct,
            "c_execute": c_execute,
            "c_decode": c_decode,
            "c_total": c_total,
            "ratio_rc": r_c,
            "exact": exact
        })
    alpha = fit_power_law([p["N"] for p in points], [p["c_total"] for p in points])
    return {
        "experiment": "A_linear_gf2",
        "description": "f(x) = Ax + b over GF(2) with A=I, b=0",
        "representation_size_bytes": 132,  # 32x32 bit matrix (128B) + 32-bit vector (4B)
        "c_construct_ops": fam.construct_ops,
        "decode_ops_per_item": fam.decode_ops_per_item,
        "points": points,
        "alpha_fit": alpha,
        "sublinear": alpha < 0.999
    }


def run_experiment_b_nonlinear() -> Dict[str, Any]:
    """Experiment B: Moderately nonlinear f(x) = Ax + b + Q(x)."""
    fam = quadratic_family()
    test_ns = [2**10, 2**12, 2**14]
    points = []
    for n in test_ns:
        xs = list(range(n))
        ys, decode_ops = fam.decode(xs)
        oracle = lambda x: (x ^ ((x & 1) * 3)) & MASK32
        exact = all(ys[i] == oracle(xs[i]) for i in range(n))
        c_construct = fam.construct_ops  # 4 ops
        c_execute = 0
        c_decode = decode_ops  # 3 * n ops
        c_total = c_construct + c_execute + c_decode
        c_base = 32 * n
        r_c = c_base / c_total
        points.append({
            "N": n,
            "c_baseline": c_base,
            "c_construct": c_construct,
            "c_execute": c_execute,
            "c_decode": c_decode,
            "c_total": c_total,
            "ratio_rc": r_c,
            "exact": exact
        })
    alpha = fit_power_law([p["N"] for p in points], [p["c_total"] for p in points])
    return {
        "experiment": "B_nonlinear_quadratic",
        "description": "f(x) = x XOR ((x & 1) * 3)",
        "representation_size_bytes": 16,  # symbolic formula descriptor
        "c_construct_ops": fam.construct_ops,
        "decode_ops_per_item": fam.decode_ops_per_item,
        "points": points,
        "alpha_fit": alpha,
        "sublinear": alpha < 0.999
    }


def run_experiment_c_arx() -> Dict[str, Any]:
    """Experiment C: ARX ((x + a) <<< r) XOR b."""
    fam = arx_family()
    test_ns = [2**10, 2**12, 2**14]
    points = []
    for n in test_ns:
        xs = list(range(n))
        ys, decode_ops = fam.decode(xs)
        def oracle(x: int) -> int:
            y = (x + 0x13579BDF) & MASK32
            y = ((y << 7) | (y >> 25)) & MASK32
            return y ^ 0x2468ACE0
        exact = all(ys[i] == oracle(xs[i]) for i in range(n))
        c_construct = fam.construct_ops  # 3 ops
        c_execute = 0
        c_decode = decode_ops  # 3 * n ops
        c_total = c_construct + c_execute + c_decode
        c_base = 32 * n
        r_c = c_base / c_total
        points.append({
            "N": n,
            "c_baseline": c_base,
            "c_construct": c_construct,
            "c_execute": c_execute,
            "c_decode": c_decode,
            "c_total": c_total,
            "ratio_rc": r_c,
            "exact": exact
        })
    alpha = fit_power_law([p["N"] for p in points], [p["c_total"] for p in points])
    return {
        "experiment": "C_arx",
        "description": "f(x) = ROTL(x + 0x13579BDF, 7) XOR 0x2468ACE0",
        "representation_size_bytes": 12,  # 3 parameters: add constant, shift, xor constant
        "c_construct_ops": fam.construct_ops,
        "decode_ops_per_item": fam.decode_ops_per_item,
        "points": points,
        "alpha_fit": alpha,
        "sublinear": alpha < 0.999
    }


def run_experiment_d_reduced_sha() -> Dict[str, Any]:
    """Experiment D: Reduced SHA-256 progressively testing rounds 1 through 16."""
    midstate = compute_sha256_midstate(GENESIS_BYTES[:64])
    round_results = []
    N_sample = 256
    
    for r in range(1, 17):
        # Baseline ops for r rounds (20 ops per compression round)
        baseline_ops_per_item = r * 20
        
        # Test candidate nonces
        states = [evaluate_reduced_sha_round(midstate, GENESIS_HEADER76, n, r) for n in range(N_sample)]
        
        # Representation size analysis:
        # In rounds 1 and 2, the nonce word W3 has NOT been ingested, so state is 100% constant.
        # In round 3, W3 enters linearly via addition (affine).
        # In rounds 4..16, non-linear mixing renders states unique; representation requires full table.
        unique_states = len(set(states))
        if r in (1, 2, 3):
            rep_size_bytes = 32  # 8 words constant state (W0, W1, W2 are nonce-independent)
            comp_type = "CONSTANT_FOLDED"
            construct_ops = 20 * r
            decode_ops = 0
        elif r == 4:
            rep_size_bytes = 40  # constant state + linear nonce word W3
            comp_type = "AFFINE_ADDITION"
            construct_ops = 20 * r
            decode_ops = 1  # 1 modular addition
        else:
            rep_size_bytes = N_sample * 32  # 32 bytes per candidate state
            comp_type = "FULL_TABULAR"
            construct_ops = baseline_ops_per_item * N_sample
            decode_ops = 32  # memory lookup
            
        c_construct = construct_ops
        c_decode = decode_ops * N_sample
        c_total = c_construct + c_decode
        c_baseline = baseline_ops_per_item * N_sample
        r_c = c_baseline / c_total if c_total > 0 else 1.0
        
        round_results.append({
            "round": r,
            "baseline_ops_per_candidate": baseline_ops_per_item,
            "unique_states_sample": unique_states,
            "compression_type": comp_type,
            "representation_size_bytes": rep_size_bytes,
            "construct_ops": c_construct,
            "decode_ops_total": c_decode,
            "c_total_ops": c_total,
            "c_baseline_total": c_baseline,
            "ratio_rc": r_c
        })
        
    return {
        "experiment": "D_reduced_sha_rounds_1_to_16",
        "header_tested": "Genesis",
        "rounds": round_results
    }


def run_critical_nonce_family_test() -> Dict[str, Any]:
    """Critical Nonce-Family Transition Experiment.
    
    Tests N in [2^10, 2^12, 2^14, 2^16, 2^18, 2^20].
    Measures:
    - exact SHA-derived states
    - compressed representation construction
    - exact reconstruction & verification
    - C_construct, C_execute, C_decode
    - total C_compressed(N)
    - comparison against Stage 10 baseline (3472 * N)
    - R_C(N) and power law alpha fit
    - device-level metrics (wall time, CPU time, peak RAM)
    """
    batch_sizes = [2**10, 2**12, 2**14, 2**16, 2**18, 2**20]
    points = []
    
    tracemalloc.start()
    
    for n in batch_sizes:
        t0 = time.perf_counter()
        cpu0 = time.process_time()
        
        # 1. Exact SHA-derived states generation (using canonical oracle sha256d)
        xs = list(range(n))
        ys_oracle = [int.from_bytes(sha256d(GENESIS_HEADER76, x), 'big') for x in xs]
        
        # 2. Representation construction and execution
        # As established by HCC principles, without an exact algebraic compression of SHA-256d,
        # the honest representation requires full evaluation or table indexing.
        fam = reduced_sha_family(GENESIS_HEADER76, 64)
        c_construct = fam.construct_ops  # 0 ops
        ys_reconstructed, c_decode = fam.decode(xs)  # 3472 * n ops
        c_execute = 0
        
        t1 = time.perf_counter()
        cpu1 = time.process_time()
        wall_time = t1 - t0
        cpu_time = cpu1 - cpu0
        
        # 3. Exactness verification
        mismatches = sum(1 for y_rec, y_ora in zip(ys_reconstructed, ys_oracle) if y_rec != y_ora)
        
        # 4. Cost accounting
        c_compressed = c_construct + c_execute + c_decode
        c_baseline = FROZEN_STAGE10_BASELINE_OPS * n
        r_c = c_baseline / c_compressed if c_compressed > 0 else 1.0
        ops_eliminated = c_baseline - c_compressed
        
        # Representation size in memory (bytes)
        rep_size_bytes = 32  # Symbolic handle: header76 + rounds parameter
        
        current_ram, peak_ram = tracemalloc.get_traced_memory()
        
        points.append({
            "N": n,
            "c_baseline": c_baseline,
            "c_construct": c_construct,
            "c_execute": c_execute,
            "c_decode": c_decode,
            "c_compressed": c_compressed,
            "operations_eliminated": ops_eliminated,
            "ratio_rc": r_c,
            "representation_size_bytes": rep_size_bytes,
            "exact_mismatches": mismatches,
            "wall_clock_sec": wall_time,
            "cpu_time_sec": cpu_time,
            "peak_ram_mb": peak_ram / (1024 * 1024)
        })
        
    tracemalloc.stop()
    
    # Fit power law alpha: C_compressed(N) = a * N^alpha
    ns = [p["N"] for p in points]
    costs = [p["c_compressed"] for p in points]
    alpha = fit_power_law(ns, costs)
    
    return {
        "experiment": "critical_nonce_family_transition",
        "frozen_baseline_ops_per_candidate": FROZEN_STAGE10_BASELINE_OPS,
        "points": points,
        "alpha_fit": alpha,
        "is_sublinear": alpha < 0.9999,
        "gate_classification": "ALPHA_APPROX_1_CONSTANT_FACTOR_ONLY" if abs(alpha - 1.0) < 0.001 else "SUBLINEAR"
    }


def run_boundary_and_adversarial_exactness() -> Dict[str, Any]:
    """Tests normal, boundary, and adversarial inputs against Stage 10 SHA-256d oracle."""
    adversarial_nonces = [
        0x00000000, 0x00000001, 0x00000002, 0x00000004, 0x00000008,
        0x00000010, 0x00000100, 0x00001000, 0x00010000, 0x00100000,
        0x01000000, 0x10000000, 0x40000000, 0x80000000, 0x7FFFFFFF,
        0x80000001, 0xFFFFFFFF, 0xFFFFFFFE, 0x55555555, 0xAAAAAAAA,
        0x0F0F0F0F, 0xF0F0F0F0
    ]
    
    mismatches = 0
    fp = 0
    fn = 0
    # Standard difficulty target (Genesis compact target 0x1d00ffff)
    target_int = int("00000000ffff0000000000000000000000000000000000000000000000000000", 16)
    
    for n in adversarial_nonces:
        hdr = GENESIS_HEADER76 + struct.pack('<I', n)
        # Trusted oracle digest
        ref_digest = sha256d_reference(hdr)
        ref_int = int.from_bytes(ref_digest, 'big')
        
        # HCC sha256d digest
        hcc_digest = sha256d(GENESIS_HEADER76, n)
        hcc_int = int.from_bytes(hcc_digest, 'big')
        
        if ref_digest != hcc_digest or ref_int != hcc_int:
            mismatches += 1
            
        # Bitcoin predicate
        ref_pred = pow_predicate_reference(hdr, target_int)
        hcc_pred = int.from_bytes(hcc_digest, 'little') <= target_int
        if hcc_pred and not ref_pred:
            fp += 1
        if not hcc_pred and ref_pred:
            fn += 1
            
    return {
        "adversarial_nonces_tested": len(adversarial_nonces),
        "output_mismatches": mismatches,
        "false_positives": fp,
        "false_negatives": fn,
        "exactness_verified": (mismatches == 0 and fp == 0 and fn == 0)
    }
