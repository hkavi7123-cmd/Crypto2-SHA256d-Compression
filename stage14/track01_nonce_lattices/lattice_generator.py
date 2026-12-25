"""Track 01: Lattice and Partition Generator for Non-Sequential Candidate Spaces."""

from typing import List, Tuple, Dict, Any, Iterator
import itertools


class LatticeGenerator:
    """Generates algebraic lattices, residue partitions, and affine subspaces for nonce exploration."""

    @staticmethod
    def arithmetic_lattice(base: int, step: int, count: int) -> List[int]:
        """Generates 1D arithmetic progression lattice: { base + k * step mod 2^32 }."""
        return [(base + k * step) & 0xFFFFFFFF for k in range(count)]

    @staticmethod
    def dyadic_coset(fixed_lower_bits: int, num_bits: int, count: int) -> List[int]:
        """Generates dyadic coset: nonces where lower num_bits are fixed."""
        mask = (1 << num_bits) - 1
        base = fixed_lower_bits & mask
        step = 1 << num_bits
        return [(base + k * step) & 0xFFFFFFFF for k in range(count)]

    @staticmethod
    def modular_residue_partition(modulus: int, max_n: int) -> Dict[int, List[int]]:
        """Partitions [0, max_n) into residue classes modulo modulus."""
        partition: Dict[int, List[int]] = {r: [] for r in range(modulus)}
        for n in range(max_n):
            partition[n % modulus].append(n)
        return partition

    @staticmethod
    def affine_subspace_basis(dim: int, base: int = 0) -> List[int]:
        """Generates canonical affine subspace of dimension dim (size 2^dim)."""
        basis = [1 << i for i in range(dim)]
        points = []
        for mask in range(1 << dim):
            val = base
            for i in range(dim):
                if (mask >> i) & 1:
                    val ^= basis[i]
            points.append(val & 0xFFFFFFFF)
        return points

    @staticmethod
    def gray_code_ordering(num_bits: int) -> List[int]:
        """Generates Gray code permutation of 2^num_bits nonces (successive candidates differ by 1 bit)."""
        count = 1 << num_bits
        return [i ^ (i >> 1) for i in range(count)]

    @staticmethod
    def multidimensional_grid(
        base: int,
        dimension_steps: List[int],
        dimension_sizes: List[int]
    ) -> List[int]:
        """Generates grid: base + sum(k_i * step_i) mod 2^32."""
        ranges = [range(s) for s in dimension_sizes]
        points = []
        for combo in itertools.product(*ranges):
            val = base
            for k, step in zip(combo, dimension_steps):
                val = (val + k * step) & 0xFFFFFFFF
            points.append(val)
        return points
