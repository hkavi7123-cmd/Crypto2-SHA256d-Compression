"""NEXUS Carry: Carry Coordinates & Topology Analysis Engine.

Implements Layer D (Carry Coordinates) and Layer F (Carry Topology):
- Extracts exact carry bit vectors C(x, y) = ((x + y) ^ x ^ y)
- Measures topological carry descriptors:
  * Onset bit position
  * Maximum run length of carry propagation
  * Termination bit position
  * Total carry depth (Hamming weight of carry vector)
- Analyzes carry topology reuse across nonce families
"""

from typing import List, Tuple, Dict, Any, Set
from research.stage28_nexus.core.sha256_exact import MASK32


class CarryTopologyEngine:
    """Analyzes exact carry coordinates and topology descriptors across SHA additions."""

    @staticmethod
    def extract_carry_vector(x: int, y: int) -> Tuple[int, int]:
        """Extracts carry vector C = ((x + y) ^ x ^ y). Returns (carry_vector, ops_charged)."""
        s = (x + y) & MASK32
        carry = (s ^ x ^ y) & MASK32
        ops = 3 # 1 addition + 2 XORs
        return carry, ops

    @staticmethod
    def analyze_topology(carry_vector: int) -> Dict[str, Any]:
        """Computes onset, run length, termination, and depth for a carry vector."""
        if carry_vector == 0:
            return {
                "onset": -1,
                "max_run_length": 0,
                "termination": -1,
                "depth": 0
            }

        bits = [(carry_vector >> b) & 1 for b in range(32)]
        onset = -1
        termination = -1
        max_run = 0
        cur_run = 0
        depth = 0

        for b in range(32):
            if bits[b] == 1:
                depth += 1
                if onset == -1:
                    onset = b
                termination = b
                cur_run += 1
                if cur_run > max_run:
                    max_run = cur_run
            else:
                cur_run = 0

        return {
            "onset": onset,
            "max_run_length": max_run,
            "termination": termination,
            "depth": depth
        }

    @classmethod
    def evaluate_carry_family(cls, base_val: int, count: int) -> Dict[str, Any]:
        """Evaluates carry topology distribution for base_val + i across i in [0, count-1]."""
        topologies: Set[Tuple[int, int, int, int]] = set()
        carry_vectors: Set[int] = set()

        total_ops = 0
        for i in range(count):
            c_vec, ops = cls.extract_carry_vector(base_val, i)
            total_ops += ops
            carry_vectors.add(c_vec)
            topo = cls.analyze_topology(c_vec)
            topologies.add((topo["onset"], topo["max_run_length"], topo["termination"], topo["depth"]))

        distinct_topologies = len(topologies)
        distinct_carries = len(carry_vectors)

        return {
            "tested_count": count,
            "distinct_carry_vectors": distinct_carries,
            "distinct_carry_topologies": distinct_topologies,
            "carry_vector_reuse_ratio": distinct_carries / count if count > 0 else 1.0,
            "topology_reuse_ratio": distinct_topologies / count if count > 0 else 1.0,
            "total_extraction_ops": total_ops
        }
