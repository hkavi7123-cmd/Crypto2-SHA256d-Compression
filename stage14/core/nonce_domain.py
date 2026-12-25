"""Stage 14 Core: Nonce Domain and Candidate Structure Generators."""

from typing import List, Iterator, Tuple, Dict, Any
import random


class NonceDomain:
    """Provides non-sequential, algebraic, and structural candidate traversals."""

    @staticmethod
    def sequential(start: int, count: int) -> List[int]:
        return [(start + i) & 0xFFFFFFFF for i in range(count)]

    @staticmethod
    def arithmetic_progression(a: int, step: int, count: int) -> List[int]:
        """n = a + k * step mod 2^32."""
        return [(a + k * step) & 0xFFFFFFFF for k in range(count)]

    @staticmethod
    def residue_class(modulus: int, residue: int, limit: int) -> List[int]:
        """All nonces < limit such that n = residue mod modulus."""
        assert 0 <= residue < modulus
        return [n for n in range(residue, limit, modulus)]

    @staticmethod
    def affine_subspace(base: int, basis_vectors: List[int]) -> List[int]:
        """Generates the 2^d dimensional affine subspace: { base ^ sum(c_i * v_i) }."""
        d = len(basis_vectors)
        subspace = []
        for c in range(1 << d):
            val = base
            for i in range(d):
                if (c >> i) & 1:
                    val ^= basis_vectors[i]
            subspace.append(val & 0xFFFFFFFF)
        return subspace

    @staticmethod
    def multidimensional_grid(
        base: int,
        steps: List[int],
        counts: List[int]
    ) -> List[int]:
        """Generates a multi-dimensional grid: base + sum(k_i * step_i) mod 2^32."""
        assert len(steps) == len(counts)
        points = [base]
        for step, cnt in zip(steps, counts):
            new_points = []
            for p in points:
                for k in range(cnt):
                    new_points.append((p + k * step) & 0xFFFFFFFF)
            points = new_points
        return points

    @staticmethod
    def boundary_candidates() -> List[int]:
        return [
            0x00000000, 0x00000001, 0x000000FF, 0x00000100,
            0x0000FFFF, 0x00010000, 0x00FFFFFF, 0x01000000,
            0x7FFFFFFF, 0x80000000, 0xFFFFFFFE, 0xFFFFFFFF
        ]

    @staticmethod
    def random_candidates(count: int, seed: int = 1400014) -> List[int]:
        rng = random.Random(seed)
        return [rng.randint(0, 0xFFFFFFFF) for _ in range(count)]
