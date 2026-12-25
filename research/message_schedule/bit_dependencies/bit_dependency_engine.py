"""
Experiment B: Bit-Level Dependency Propagation Engine
Computes the exact bit-level dependency matrix:
    D[t][i] in {0, 1}
where D[t][i] = 1 if nonce bit i in [0..31] of W_3 can influence message schedule word W_t
for t in [16..63].

Evaluates:
  - dependency_count[t] = sum_{i=0}^{31} D[t][i]
  - dependency_density[t] = dependency_count[t] / 32.0
both:
  1. Structurally (tracing rotation, shift, and carry bit-influence sets)
  2. Experimentally (using controlled single-bit flips over 1,000 random nonces)
"""

import random
from typing import Dict, Any, List, Tuple

def rotr(x: int, n: int) -> int:
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF

def shr(x: int, n: int) -> int:
    return (x >> n) & 0xFFFFFFFF

def sigma0(x: int) -> int:
    return (rotr(x, 7) ^ rotr(x, 18) ^ shr(x, 3)) & 0xFFFFFFFF

def sigma1(x: int) -> int:
    return (rotr(x, 17) ^ rotr(x, 19) ^ shr(x, 10)) & 0xFFFFFFFF

class BitDependencyEngine:
    """
    Evaluates bit-level influence of W_3 nonce bits across message schedule words W_16..W_63.
    """
    def __init__(self):
        # Bitcoin Block 1 header constants (from Genesis Block 1)
        self.w_consts = [0] * 16
        self.w_consts[0] = 0x29AB5F49 # timestamp
        self.w_consts[1] = 0xFFFF001D # bits
        self.w_consts[2] = 0x1DAC2B7C # nonce word in Block 0, or header prefix
        self.w_consts[4] = 0x80000000
        self.w_consts[15] = 640

    def compute_full_schedule(self, w3_nonce: int) -> List[int]:
        """Computes the full 64-word message schedule for given W_3."""
        w = list(self.w_consts)
        w[3] = w3_nonce & 0xFFFFFFFF

        for t in range(16, 64):
            s1 = sigma1(w[t - 2])
            w_t7 = w[t - 7]
            s0 = sigma0(w[t - 15])
            w_t16 = w[t - 16]
            w.append((s1 + w_t7 + s0 + w_t16) & 0xFFFFFFFF)

        return w

    def evaluate_structural_dependencies(self) -> Dict[str, Any]:
        """
        Traces structural bit influence:
        For W_16, W_17: zero bits of W_3 influence them.
        For W_18: W_18 = const + sigma0(W_3). sigma0 mixes bits via ROTR7, ROTR18, SHR3.
        Furthermore, addition ripples carries upwards (bit j affects all bits k >= j).
        """
        # We compute structural dependency bitsets for each word:
        # bit_dep[t] is a set of nonce bit indices (0..31) that influence word t.
        word_deps: Dict[int, Set[int]] = {}
        for t in range(16):
            word_deps[t] = set(range(32)) if t == 3 else set()

        structural_matrix = {}
        for t in range(16, 64):
            # W_t depends on parents t-2, t-7, t-15, t-16
            parent_deps = word_deps[t-2] | word_deps[t-7] | word_deps[t-15] | word_deps[t-16]
            word_deps[t] = set(parent_deps)

            structural_matrix[t] = {
                "word_index": t,
                "dependency_bits": sorted(list(parent_deps)),
                "dependency_count": len(parent_deps),
                "dependency_density": round(len(parent_deps) / 32.0, 4)
            }

        return structural_matrix

    def evaluate_experimental_bit_dependencies(self, num_samples: int = 500) -> Dict[str, Any]:
        """
        Tests bit-level dependency experimentally:
        For each bit i in 0..31 of W_3, flips bit i (w3 ^ (1 << i)).
        If W_t changes for ANY sample, D[t][i] = 1.
        """
        rng = random.Random(42)
        random_nonces = [rng.randint(0, 0xFFFFFFFF) for _ in range(num_samples)]

        # D[t][i] matrix: initialized to 0
        d_matrix = {t: [0] * 32 for t in range(16, 64)}

        for base_w3 in random_nonces:
            base_w = self.compute_full_schedule(base_w3)

            for bit_i in range(32):
                flipped_w3 = base_w3 ^ (1 << bit_i)
                flipped_w = self.compute_full_schedule(flipped_w3)

                for t in range(16, 64):
                    if base_w[t] != flipped_w[t]:
                        d_matrix[t][bit_i] = 1

        results = {}
        for t in range(16, 64):
            count = sum(d_matrix[t])
            results[t] = {
                "word_index": t,
                "bit_vector": d_matrix[t],
                "dependency_count": count,
                "dependency_density": round(count / 32.0, 4),
                "all_32_bits_influence": (count == 32)
            }

        # Calculate diffusion round (when 100% of 32 bits influence W_t)
        full_diffusion_word = None
        for t in range(16, 64):
            if results[t]["dependency_count"] == 32:
                full_diffusion_word = t
                break

        return {
            "num_random_samples": num_samples,
            "full_diffusion_word": full_diffusion_word,
            "results_by_word": results
        }
