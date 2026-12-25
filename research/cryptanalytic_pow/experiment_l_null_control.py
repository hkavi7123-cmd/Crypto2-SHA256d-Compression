"""
Experiment L: Random-Oracle Control Validation (Mandatory Scientific Control)
Constructs an equivalent random-function control model R(x) using BLAKE2b with seed 42.
Compares SHA-256d differential behavior against the random oracle under identical pairs, targets, and tests.
Category: Category B (Reduced-Round Cryptanalytic Structure) / Falsified for Full SHA-256d.
Part of QUANTUM-WORK / Computational Compression.
"""

import math
import hashlib
import sys
import os
from typing import Dict, Any, List, Tuple
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from research.cryptanalytic_pow.common import (
    REAL_HEADERS_HEX,
    CANONICAL_BASELINE_OPS_PER_CANDIDATE,
    WorkAccountingLedger,
    sha256d
)

def random_oracle(n: int, seed: bytes = b"SHA256_CRYPTANALYTIC_NULL_SEED_42") -> int:
    """Generate independent uniform 256-bit random integer for candidate n."""
    h = hashlib.blake2b(n.to_bytes(8, "big"), key=seed, digest_size=32).digest()
    return int.from_bytes(h, "big")

def run_experiment_l(num_pairs: int = 5000, target_bits: int = 6) -> Dict[str, Any]:
    """
    Run Experiment L: Compare SHA-256d differential behaviour against Random-Oracle control model.
    """
    ledger = WorkAccountingLedger("EXPERIMENT_L_NULL_CONTROL", category="B")
    header_bytes = bytearray(bytes.fromhex(REAL_HEADERS_HEX[0]))
    target_int = (1 << (256 - target_bits)) - 1
    delta_nonce = 0x80000000

    sha_hamming_dists = []
    null_hamming_dists = []

    sha_identical_target = 0
    sha_discordant_target = 0

    null_identical_target = 0
    null_discordant_target = 0

    for i in range(num_pairs):
        n1 = (i * 2654435761) & 0xFFFFFFFF
        n2 = n1 ^ delta_nonce

        # 1. SHA-256d model
        header_bytes[76:80] = n1.to_bytes(4, byteorder="little")
        h1 = sha256d(bytes(header_bytes))
        h1_int = int.from_bytes(h1, "big")
        p1_sha = (h1_int <= target_int)

        header_bytes[76:80] = n2.to_bytes(4, byteorder="little")
        h2 = sha256d(bytes(header_bytes))
        h2_int = int.from_bytes(h2, "big")
        p2_sha = (h2_int <= target_int)

        ledger.candidates_examined += 2
        ledger.candidate_eval_ops += 2 * CANONICAL_BASELINE_OPS_PER_CANDIDATE

        hd_sha = bin(h1_int ^ h2_int).count("1")
        sha_hamming_dists.append(hd_sha)

        if p1_sha == p2_sha:
            sha_identical_target += 1
        else:
            sha_discordant_target += 1

        # 2. Random-Oracle control model
        r1_int = random_oracle(n1)
        r2_int = random_oracle(n2)
        p1_null = (r1_int <= target_int)
        p2_null = (r2_int <= target_int)

        hd_null = bin(r1_int ^ r2_int).count("1")
        null_hamming_dists.append(hd_null)

        if p1_null == p2_null:
            null_identical_target += 1
        else:
            null_discordant_target += 1

    mean_hd_sha = sum(sha_hamming_dists) / num_pairs
    mean_hd_null = sum(null_hamming_dists) / num_pairs

    agreement_rate_sha = sha_identical_target / num_pairs
    agreement_rate_null = null_identical_target / num_pairs

    # Statistical significance test:
    # Standard error of mean Hamming distance = sqrt(256 * 0.25 / num_pairs) = 8 / sqrt(5000) ~ 0.113
    se_hd = math.sqrt(64.0 / num_pairs)
    hd_diff = abs(mean_hd_sha - mean_hd_null)
    agreement_diff = abs(agreement_rate_sha - agreement_rate_null)

    is_indistinguishable = (hd_diff < 3.5 * se_hd) and (agreement_diff < 0.02)

    return {
        "status": "COMPLETED",
        "evidence_classification": "MEASURED",
        "category": "CATEGORY_B_REDUCED_ROUND_ONLY",
        "num_pairs_tested": num_pairs,
        "sha256d": {
            "mean_hamming_distance": mean_hd_sha,
            "target_agreement_rate": agreement_rate_sha,
            "discordant_pairs": sha_discordant_target
        },
        "random_oracle_control": {
            "mean_hamming_distance": mean_hd_null,
            "target_agreement_rate": agreement_rate_null,
            "discordant_pairs": null_discordant_target
        },
        "mean_hd_difference": hd_diff,
        "agreement_difference": agreement_diff,
        "statistically_indistinguishable_from_random_oracle": is_indistinguishable,
        "scf_logical": 1.0000,
        "ledger": ledger.to_dict()
    }

if __name__ == "__main__":
    res = run_experiment_l()
    print("Experiment L Completed:")
    print(f"  Category: {res['category']}")
    print(f"  SHA-256d Mean HD: {res['sha256d']['mean_hamming_distance']:.2f}, Agreement: {res['sha256d']['target_agreement_rate']:.4f} (Discordant: {res['sha256d']['discordant_pairs']})")
    print(f"  Random Oracle Mean HD: {res['random_oracle_control']['mean_hamming_distance']:.2f}, Agreement: {res['random_oracle_control']['target_agreement_rate']:.4f} (Discordant: {res['random_oracle_control']['discordant_pairs']})")
    print(f"  Statistically Indistinguishable: {res['statistically_indistinguishable_from_random_oracle']}")
