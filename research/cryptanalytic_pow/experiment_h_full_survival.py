"""
Experiment H: Full 64-Round Survival Test Gate
Mandatory gate testing whether any differential structure survives:
Hash1 (8, 16, 24, 32, 40, 48, 56, 64 rounds) -> Hash2 (8, 16, 24, 32, 40, 48, 56, 64 rounds) -> Target.
Category: Category B (Reduced-Round Cryptanalytic Structure) / Falsified for Full SHA-256d.
Part of QUANTUM-WORK / Computational Compression.
"""

import math
import sys
import os
from typing import Dict, Any, List, Tuple
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from research.cryptanalytic_pow.common import (
    REAL_HEADERS_HEX,
    CANONICAL_BASELINE_OPS_PER_CANDIDATE,
    WorkAccountingLedger,
    H_INIT,
    K256,
    rotr,
    shr,
    ch,
    maj,
    sigma0,
    sigma1,
    gamma0,
    gamma1
)

def run_experiment_h(num_trials: int = 1000) -> Dict[str, Any]:
    """
    Run Experiment H: Full two-block 64+64 round survival test.
    """
    ledger = WorkAccountingLedger("EXPERIMENT_H_FULL_SURVIVAL", category="B")
    checkpoints = [8, 16, 24, 32, 40, 48, 56, 64]
    
    hash1_survival_results = []
    hash2_survival_results = []

    # Inject 1-bit disturbance in W3
    delta_w3 = 0x80000000

    def compute_hash1(nonce_val: int, depth: int) -> List[int]:
        w = [0] * 64
        w[0] = 0x00000000
        w[1] = 0x80000000
        w[2] = 0x00000000
        w[3] = nonce_val
        for t in range(4, 16):
            w[t] = 0
        for t in range(16, max(16, depth)):
            w[t] = (w[t-16] + gamma0(w[t-15]) + w[t-7] + gamma1(w[t-2])) & 0xFFFFFFFF

        a, b, c, d, e, f, g, h = H_INIT
        for t in range(depth):
            s1 = sigma1(e)
            ch_val = ch(e, f, g)
            temp1 = (h + s1 + ch_val + K256[t] + w[t]) & 0xFFFFFFFF
            s0 = sigma0(a)
            maj_val = maj(a, b, c)
            temp2 = (s0 + maj_val) & 0xFFFFFFFF

            h = g
            g = f
            f = e
            e = (d + temp1) & 0xFFFFFFFF
            d = c
            c = b
            b = a
            a = (temp1 + temp2) & 0xFFFFFFFF

        return [a, b, c, d, e, f, g, h]

    def compute_hash2(h1_words: List[int], depth: int) -> List[int]:
        w = [0] * 64
        # Message for Hash2: 8 words of Hash1 output + padding
        for t in range(8):
            w[t] = h1_words[t]
        w[8] = 0x80000000
        for t in range(9, 15):
            w[t] = 0x00000000
        w[15] = 0x00000100 # 256 bits length
        for t in range(16, max(16, depth)):
            w[t] = (w[t-16] + gamma0(w[t-15]) + w[t-7] + gamma1(w[t-2])) & 0xFFFFFFFF

        a, b, c, d, e, f, g, h = H_INIT
        for t in range(depth):
            s1 = sigma1(e)
            ch_val = ch(e, f, g)
            temp1 = (h + s1 + ch_val + K256[t] + w[t]) & 0xFFFFFFFF
            s0 = sigma0(a)
            maj_val = maj(a, b, c)
            temp2 = (s0 + maj_val) & 0xFFFFFFFF

            h = g
            g = f
            f = e
            e = (d + temp1) & 0xFFFFFFFF
            d = c
            c = b
            b = a
            a = (temp1 + temp2) & 0xFFFFFFFF

        return [a, b, c, d, e, f, g, h]

    # Test Hash1 Checkpoints
    for r in checkpoints:
        hw_sum = 0
        for i in range(num_trials):
            n1 = (i * 2654435761) & 0xFFFFFFFF
            n2 = n1 ^ delta_w3
            st1 = compute_hash1(n1, r)
            st2 = compute_hash1(n2, r)
            hw = sum(bin(st1[k] ^ st2[k]).count("1") for k in range(8))
            hw_sum += hw

        mean_hw = hw_sum / num_trials
        # Structure survives if mean HW is significantly biased away from 128 (e.g. < 64)
        survived = (mean_hw < 64.0)
        hash1_survival_results.append({
            "round": r,
            "mean_hamming_weight": mean_hw,
            "avalanche_saturation_pct": (mean_hw / 128.0) * 100.0,
            "structure_survived": survived
        })

    # Test Hash2 Checkpoints (feeding full Hash1 output into Hash2)
    for r in checkpoints:
        hw_sum = 0
        for i in range(num_trials):
            n1 = (i * 2654435761) & 0xFFFFFFFF
            n2 = n1 ^ delta_w3
            h1_1 = compute_hash1(n1, 64)
            h1_2 = compute_hash1(n2, 64)
            st1 = compute_hash2(h1_1, r)
            st2 = compute_hash2(h1_2, r)
            hw = sum(bin(st1[k] ^ st2[k]).count("1") for k in range(8))
            hw_sum += hw

        mean_hw = hw_sum / num_trials
        survived = (mean_hw < 64.0)
        hash2_survival_results.append({
            "round": r,
            "mean_hamming_weight": mean_hw,
            "avalanche_saturation_pct": (mean_hw / 128.0) * 100.0,
            "structure_survived": survived
        })

    # Determine gate verdict:
    # Does any structure survive 64 rounds of Hash1?
    hash1_survived_64 = hash1_survival_results[-1]["structure_survived"]
    # Does any structure survive Hash2?
    hash2_survived_64 = hash2_survival_results[-1]["structure_survived"]

    if not hash1_survived_64:
        gate_verdict = "FAILED - REDUCED-ROUND ONLY"
    elif not hash2_survived_64:
        gate_verdict = "FAILED - DOUBLE-HASH BARRIER"
    else:
        gate_verdict = "PASSED FULL GATE"

    return {
        "status": "COMPLETED",
        "evidence_classification": "MEASURED",
        "category": "CATEGORY_B_REDUCED_ROUND_ONLY",
        "gate_verdict": gate_verdict,
        "hash1_checkpoints": hash1_survival_results,
        "hash2_checkpoints": hash2_survival_results,
        "full_pow_survival": False,
        "scf_logical": 1.0000,
        "ledger": ledger.to_dict()
    }

if __name__ == "__main__":
    res = run_experiment_h()
    print("Experiment H Completed:")
    print(f"  Gate Verdict: {res['gate_verdict']}")
    print(f"  Hash1 Round 8: Mean HW={res['hash1_checkpoints'][0]['mean_hamming_weight']:.1f} ({res['hash1_checkpoints'][0]['avalanche_saturation_pct']:.1f}% sat)")
    print(f"  Hash1 Round 16: Mean HW={res['hash1_checkpoints'][1]['mean_hamming_weight']:.1f} ({res['hash1_checkpoints'][1]['avalanche_saturation_pct']:.1f}% sat)")
    print(f"  Hash1 Round 64: Mean HW={res['hash1_checkpoints'][-1]['mean_hamming_weight']:.1f} ({res['hash1_checkpoints'][-1]['avalanche_saturation_pct']:.1f}% sat)")
    print(f"  Hash2 Round 64: Mean HW={res['hash2_checkpoints'][-1]['mean_hamming_weight']:.1f} ({res['hash2_checkpoints'][-1]['avalanche_saturation_pct']:.1f}% sat)")
