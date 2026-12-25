"""STAGE 40 - TRACK 1: Carry-Save & Nonce-Domain Algebra in Message Schedule.
Investigates:
1. Linearity and distributivity of SHA-256 sigma functions over Carry-Save representations.
2. Degree of non-linearity and carry error propagation when rotating redundant (S, C) pairs.
3. Operation count of carry-save message schedule vs standard scalar/SIMD.
"""

import numpy as np
import json
import time

def rotr(x: int, n: int) -> int:
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF

def shr(x: int, n: int) -> int:
    return (x >> n) & 0xFFFFFFFF

def sigma0(x: int) -> int:
    return rotr(x, 7) ^ rotr(x, 18) ^ shr(x, 3)

def sigma1(x: int) -> int:
    return rotr(x, 17) ^ rotr(x, 19) ^ shr(x, 10)

def test_carry_save_sigma_distributivity(num_trials: int = 10000):
    """Tests whether sigma0(S + C) can be computed from (sigma0(S), sigma0(C)) without carry propagation."""
    rng = np.random.default_rng(42)
    A = rng.integers(0, 0xFFFFFFFF, size=num_trials, dtype=np.uint32)
    B = rng.integers(0, 0xFFFFFFFF, size=num_trials, dtype=np.uint32)

    distributive_xor_matches = 0
    distributive_add_matches = 0
    hamming_distances_xor = []
    hamming_distances_add = []

    for a, b in zip(A, B):
        a = int(a)
        b = int(b)
        exact_sum = (a + b) & 0xFFFFFFFF
        exact_sig = sigma0(exact_sum)

        # Candidate 1: sigma0(a) ^ sigma0(b)
        approx_xor = sigma0(a) ^ sigma0(b)
        # Candidate 2: (sigma0(a) + sigma0(b)) & 0xFFFFFFFF
        approx_add = (sigma0(a) + sigma0(b)) & 0xFFFFFFFF

        if approx_xor == exact_sig:
            distributive_xor_matches += 1
        if approx_add == exact_sig:
            distributive_add_matches += 1

        hd_xor = bin(approx_xor ^ exact_sig).count('1')
        hd_add = bin(approx_add ^ exact_sig).count('1')
        hamming_distances_xor.append(hd_xor)
        hamming_distances_add.append(hd_add)

    mean_hd_xor = float(np.mean(hamming_distances_xor))
    mean_hd_add = float(np.mean(hamming_distances_add))

    result = {
        "num_trials": num_trials,
        "distributive_xor_matches": distributive_xor_matches,
        "distributive_add_matches": distributive_add_matches,
        "mean_hamming_distance_xor": mean_hd_xor,
        "mean_hamming_distance_add": mean_hd_add,
        "falsified": (distributive_xor_matches == 0 and distributive_add_matches == 0)
    }
    return result

if __name__ == "__main__":
    res = test_carry_save_sigma_distributivity(100000)
    print("Track 1 - Carry-Save Distributivity Experiment:")
    print(json.dumps(res, indent=2))
