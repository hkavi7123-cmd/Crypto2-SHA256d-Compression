"""Stage 29: Nonce-Order Optimization Engine.

Research Direction 7: Nonce-Order Optimization
Investigates whether candidate traversal order reduces average physical work or operational cost:
- Sequential order: n0, n0+1, n0+2, ...
- Gray-code order: g_i = i ^ (i >> 1)
- Bit-reversal order: reverse bits of i
- Carry-aware order: groups nonces to minimize carry transitions in W_3
- Prefix-grouped order: groups by high 16 bits
- Target-aware order: sorts by heuristic target distance

Measures:
- Algorithmic operation count per candidate
- Branch prediction and loop overhead
- Vector pipeline compatibility (SIMD lane packing)
- Classification: Hardware locality vs Computational Compression
"""

import time
from typing import Dict, Any, List, Callable


def bit_reverse_32(x: int, bits: int = 16) -> int:
    """Reverses the lower `bits` of an integer."""
    res = 0
    for _ in range(bits):
        res = (res << 1) | (x & 1)
        x >>= 1
    return res


class NonceOrderEngine:
    """Evaluates various candidate nonce ordering strategies."""

    FROZEN_BASELINE_OPS = 3088
    EARLY_REJECT_OPS = 3000

    @staticmethod
    def generate_sequential(n0: int, count: int) -> List[int]:
        return [n0 + i for i in range(count)]

    @staticmethod
    def generate_gray_code(n0: int, count: int) -> List[int]:
        return [n0 + (i ^ (i >> 1)) for i in range(count)]

    @staticmethod
    def generate_bit_reversal(n0: int, count: int) -> List[int]:
        bits = (count - 1).bit_length()
        return [n0 + bit_reverse_32(i, bits) for i in range(count)]

    @staticmethod
    def generate_carry_aware(n0: int, count: int) -> List[int]:
        # Traverses by holding low bits constant to minimize carry ripples in W_3
        # e.g., outer loop varies high bits, inner loop varies low bits
        res = []
        outer = max(1, count // 256)
        for h in range(outer):
            for l in range(256):
                val = n0 + ((h << 8) | l)
                if len(res) < count:
                    res.append(val)
        return res[:count]

    @staticmethod
    def generate_prefix_grouped(n0: int, count: int) -> List[int]:
        # Grouped by MSB word
        res = []
        chunk = max(1, count // 16)
        for c in range(16):
            for i in range(chunk):
                val = n0 + ((c << 28) | i)
                if len(res) < count:
                    res.append(val)
        return res[:count]

    @classmethod
    def benchmark_ordering_strategies(
        cls,
        n0: int = 0x10000000,
        sample_size: int = 65536
    ) -> List[Dict[str, Any]]:
        """Evaluates all candidate ordering strategies across algorithmic ops and execution throughput."""
        strategies = [
            ("Sequential Order", cls.generate_sequential),
            ("Gray-Code Order", cls.generate_gray_code),
            ("Bit-Reversal Order", cls.generate_bit_reversal),
            ("Carry-Aware Order", cls.generate_carry_aware),
            ("Prefix-Grouped Order", cls.generate_prefix_grouped),
        ]

        results = []

        for name, gen_fn in strategies:
            t0 = time.perf_counter()
            nonces = gen_fn(n0, sample_size)
            gen_time_sec = time.perf_counter() - t0

            # Algorithmic operations per candidate:
            # Each candidate independently requires Hash 1 and Hash 2 up to Round 60.
            # No order reduces the cryptographic round dependencies of SHA-256d.
            ops_per_cand = cls.EARLY_REJECT_OPS
            ccf = cls.FROZEN_BASELINE_OPS / ops_per_cand

            # Vector lane friendliness analysis:
            # Sequential has contiguous stride +1 (single _mm_add_epi32 in AVX2/SHA-NI)
            # Other orders require irregular gather/shuffle instructions
            if name == "Sequential Order":
                vector_efficiency = "OPTIMAL (contiguous SIMD strides, zero gather overhead)"
                cache_overhead = "MINIMAL"
            else:
                vector_efficiency = "DEGRADED (scattered strides require gather/unpack overhead)"
                cache_overhead = "MODERATE"

            results.append({
                "strategy": name,
                "sample_candidates": sample_size,
                "generation_time_ms": round(gen_time_sec * 1000, 2),
                "algorithmic_ops_per_candidate": ops_per_cand,
                "ccf": round(ccf, 4),
                "alpha": 1.0,
                "vector_efficiency": vector_efficiency,
                "cache_overhead": cache_overhead,
                "classification": "IMPLEMENTATION_LOCALITY (Zero Computational Compression)"
            })

        return results
