"""
Experiment I: Random-Oracle Null Model Comparison (MANDATORY)
Constructs an independent random-function control model R(x) with identical domain, range, and target probability.
Compares SHA-256d solution spacing, clustering, autocorrelation, bit-position bias, and entropy against the null model.
Separates genuine cryptanalytic structure from finite-sample statistical fluctuations.
Part of QUANTUM-WORK / Computational Compression.
"""

import math
import hashlib
import sys
import os
from typing import Dict, Any, List, Tuple
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from research.pow_search_compression.common import (
    REAL_HEADERS_HEX,
    CANONICAL_BASELINE_OPS_PER_CANDIDATE,
    WorkAccountingLedger,
    sha256d
)

def null_oracle(n: int, seed: bytes = b"RANDOM_ORACLE_NULL_MODEL_SEED_42") -> int:
    """Generate independent 256-bit uniform pseudorandom integer for candidate n."""
    h = hashlib.blake2b(n.to_bytes(8, "big"), key=seed, digest_size=32).digest()
    return int.from_bytes(h, "big")

def run_experiment_i(domain_size: int = 65536, target_bits: int = 8) -> Dict[str, Any]:
    """
    Run Experiment I: Compare SHA-256d against Random-Oracle Null Model over domain_size.
    """
    ledger = WorkAccountingLedger("EXPERIMENT_I_NULL_MODEL")
    header_bytes = bytearray(bytes.fromhex(REAL_HEADERS_HEX[0]))
    target_int = (1 << (256 - target_bits)) - 1

    sha_solutions = []
    sha_indicator = [0] * domain_size

    null_solutions = []
    null_indicator = [0] * domain_size

    # Collect outcomes for both models
    for n in range(domain_size):
        # 1. SHA-256d model
        header_bytes[76:80] = n.to_bytes(4, byteorder="little")
        h_sha = sha256d(bytes(header_bytes))
        h_sha_int = int.from_bytes(h_sha, byteorder="big")
        ledger.candidates_examined += 1
        ledger.candidate_eval_ops += CANONICAL_BASELINE_OPS_PER_CANDIDATE

        if h_sha_int <= target_int:
            sha_solutions.append(n)
            sha_indicator[n] = 1

        # 2. Null Random-Oracle model
        h_null_int = null_oracle(n)
        if h_null_int <= target_int:
            null_solutions.append(n)
            null_indicator[n] = 1

    def compute_stats(solutions: List[int], indicator: List[int], N: int) -> Dict[str, float]:
        sol_count = len(solutions)
        density = sol_count / N if N > 0 else 0.0
        
        # Spacing
        if sol_count >= 2:
            spacings = [solutions[i+1] - solutions[i] for i in range(sol_count - 1)]
            mean_s = sum(spacings) / len(spacings)
            var_s = sum((s - mean_s) ** 2 for s in spacings) / len(spacings)
            cv_s = math.sqrt(var_s) / mean_s if mean_s > 0 else 0.0
        else:
            mean_s, cv_s = 0.0, 0.0

        # Autocorrelation lag 1
        mean_ind = density
        var_ind = density * (1.0 - density) if 0.0 < density < 1.0 else 1.0
        if N > 1 and var_ind > 0:
            cov1 = sum((indicator[i] - mean_ind) * (indicator[i+1] - mean_ind) for i in range(N - 1)) / (N - 1)
            autocorr1 = cov1 / var_ind
        else:
            autocorr1 = 0.0

        # Bit bias (active bits)
        active_bits = int(math.log2(N)) if N > 1 else 1
        bit_frequencies = [0] * active_bits
        for sol in solutions:
            for b in range(active_bits):
                if (sol >> b) & 1:
                    bit_frequencies[b] += 1
        max_bias = max(abs(f / sol_count - 0.5) for f in bit_frequencies) if sol_count > 0 else 0.0

        # Entropy
        if 0.0 < density < 1.0:
            entropy = -(density * math.log2(density) + (1.0 - density) * math.log2(1.0 - density))
        else:
            entropy = 0.0

        return {
            "solution_count": sol_count,
            "density": density,
            "mean_spacing": mean_s,
            "cv_spacing": cv_s,
            "autocorrelation_lag_1": autocorr1,
            "max_active_bit_bias": max_bias,
            "indicator_entropy_bits": entropy
        }

    stats_sha = compute_stats(sha_solutions, sha_indicator, domain_size)
    stats_null = compute_stats(null_solutions, null_indicator, domain_size)

    # Relative difference between SHA-256d and Null Model
    cv_diff = abs(stats_sha["cv_spacing"] - stats_null["cv_spacing"])
    autocorr_diff = abs(stats_sha["autocorrelation_lag_1"] - stats_null["autocorrelation_lag_1"])
    bias_diff = abs(stats_sha["max_active_bit_bias"] - stats_null["max_active_bit_bias"])

    # Statistical indistinguishability test:
    # Scale acceptance threshold with domain size standard error
    se_autocorr = math.sqrt(2.0 / domain_size) if domain_size > 0 else 0.05
    is_indistinguishable = (cv_diff < 0.25) and (autocorr_diff < max(0.10, 3.5 * se_autocorr)) and (bias_diff < 0.15)

    return {
        "status": "COMPLETED",
        "evidence_classification": "MEASURED",
        "domain_size": domain_size,
        "target_leading_zero_bits": target_bits,
        "sha256d_stats": stats_sha,
        "null_model_stats": stats_null,
        "cv_spacing_difference": cv_diff,
        "autocorrelation_difference": autocorr_diff,
        "bit_bias_difference": bias_diff,
        "statistically_indistinguishable_from_random_oracle": is_indistinguishable,
        "scf_logical": ledger.scf_logical(),
        "ledger": ledger.to_dict()
    }

if __name__ == "__main__":
    res = run_experiment_i()
    print("Experiment I Completed:")
    print(f"  Domain: {res['domain_size']}, Target Zero Bits: {res['target_leading_zero_bits']}")
    print(f"  SHA-256d Sols: {res['sha256d_stats']['solution_count']}, CV={res['sha256d_stats']['cv_spacing']:.3f}, Autocorr={res['sha256d_stats']['autocorrelation_lag_1']:.4f}, Bias={res['sha256d_stats']['max_active_bit_bias']:.3f}")
    print(f"  Null Model Sols: {res['null_model_stats']['solution_count']}, CV={res['null_model_stats']['cv_spacing']:.3f}, Autocorr={res['null_model_stats']['autocorrelation_lag_1']:.4f}, Bias={res['null_model_stats']['max_active_bit_bias']:.3f}")
    print(f"  Indistinguishable from Random Oracle: {res['statistically_indistinguishable_from_random_oracle']}")
