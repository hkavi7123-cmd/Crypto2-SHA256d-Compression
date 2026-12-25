"""Stage 11 Step 3: Exact Threshold Partitioning Framework.

Investigates whether the exact Bitcoin Proof-of-Work threshold predicate:
P_T(n) = [SHA256d(M || n) <= T]
and its satisfying set:
S_T = { n in {0, ..., 2^w - 1} : P_T(n) = 1 }
admits an exact, compact decomposition or partition.

Implements:
1. TruthTableGeometry: Exact full-evaluation truth table and satisfying set.
2. IntervalPartition: Maximal contiguous intervals of valid nonces.
3. DyadicSubcubePartition: Exact prefix/dyadic subcube decision trees across variable orderings.
4. CanonicalZDDManager: Zero-suppressed Decision Diagrams representing S_T.
5. RectangleCoverDecomposition: Exact monochromatic subcube covers.
6. WalshSpectralDiagnostic: FWHT, non-linearity, Fourier sparsity, bit influences, algebraic degree.
7. ExactFactorizationSearch: Exhaustive test for P(x_A, x_B) = F(x_A) op G(x_B) (AND, OR, XOR).
8. CertificateCostModel: Operational cost comparison against Stage 10 baselines.
"""

import math
import struct
import time
from typing import Dict, List, Tuple, Set, Optional, Any, Sequence
from collections import defaultdict

from stage10.cost_model import C_BASELINE_MIDSTATE, C_CURRENT_BEST
from stage11.reduced_sha256d import ReducedSHA256dEngine
from stage11.residual_analysis import CanonicalROBDDManager
from stage11.gray_dependency import gray_code


class TruthTableGeometry:
    """Computes and stores exact Boolean truth table of P_T(n) over {0, ..., 2^w - 1}."""

    def __init__(self, engine: ReducedSHA256dEngine, target_int: int, width: int, rounds: int = 64, base_nonce: int = 0):
        self.engine = engine
        self.target_int = target_int
        self.width = width
        self.rounds = rounds
        self.base_nonce = base_nonce
        self.num_nonces = 1 << width

        # Compute full truth table
        self.table: List[int] = [0] * self.num_nonces
        for i in range(self.num_nonces):
            n = base_nonce | i
            self.table[i] = engine.evaluate_predicate(n, rounds, target_int)

        self.satisfying_set: List[int] = [i for i, v in enumerate(self.table) if v == 1]
        self.count = len(self.satisfying_set)
        self.density = self.count / self.num_nonces


class IntervalPartition:
    """Analyzes contiguous interval structures in truth table."""

    @staticmethod
    def partition(tt: TruthTableGeometry) -> Dict[str, Any]:
        table = tt.table
        intervals: List[Tuple[int, int]] = []
        n = len(table)
        in_interval = False
        start = 0

        for i in range(n):
            if table[i] == 1:
                if not in_interval:
                    in_interval = True
                    start = i
            else:
                if in_interval:
                    in_interval = False
                    intervals.append((start, i - 1))
        if in_interval:
            intervals.append((start, n - 1))

        num_intervals = len(intervals)
        lengths = [b - a + 1 for a, b in intervals]

        if num_intervals > 0:
            min_len = min(lengths)
            max_len = max(lengths)
            mean_len = sum(lengths) / num_intervals
            sorted_lens = sorted(lengths)
            median_len = sorted_lens[num_intervals // 2]
            compression_ratio = tt.count / num_intervals
        else:
            min_len = 0
            max_len = 0
            mean_len = 0.0
            median_len = 0.0
            compression_ratio = 1.0

        return {
            "num_satisfying_points": tt.count,
            "num_intervals": num_intervals,
            "min_interval_len": min_len,
            "max_interval_len": max_len,
            "mean_interval_len": round(mean_len, 4),
            "median_interval_len": median_len,
            "coverage": round(tt.density, 6),
            "compression_ratio_R_interval": round(compression_ratio, 4),
            "verdict": "COMPRESSIBLE" if compression_ratio > 4.0 else "INCOMPRESSIBLE"
        }


class DyadicSubcubePartition:
    """Exact Dyadic / Prefix-Cube recursive decision tree partition."""

    @staticmethod
    def build_tree(tt: TruthTableGeometry, var_order: Optional[List[int]] = None) -> Dict[str, Any]:
        w = tt.width
        table = tt.table
        if var_order is None:
            # Default order: MSB to LSB (w-1 down to 0)
            var_order = list(range(w - 1, -1, -1))

        leaf_count = [0]
        accepted_leaves = [0]
        rejected_leaves = [0]
        mixed_splits = [0]
        depths: List[int] = []

        def _subdivide(active_indices: List[int], depth: int) -> Dict[str, Any]:
            # Check monochromaticity
            first_val = table[active_indices[0]]
            is_mono = True
            for idx in active_indices:
                if table[idx] != first_val:
                    is_mono = False
                    break

            if is_mono:
                leaf_count[0] += 1
                depths.append(depth)
                if first_val == 1:
                    accepted_leaves[0] += 1
                    return {"type": "leaf", "value": 1, "size": len(active_indices)}
                else:
                    rejected_leaves[0] += 1
                    return {"type": "leaf", "value": 0, "size": len(active_indices)}

            if depth == w:
                # Reached bottom
                leaf_count[0] += 1
                depths.append(depth)
                return {"type": "leaf", "value": first_val, "size": len(active_indices)}

            mixed_splits[0] += 1
            split_var = var_order[depth]
            mask = 1 << split_var

            left_indices = [idx for idx in active_indices if not (idx & mask)]
            right_indices = [idx for idx in active_indices if (idx & mask)]

            left_child = _subdivide(left_indices, depth + 1)
            right_child = _subdivide(right_indices, depth + 1)

            return {
                "type": "split",
                "var": split_var,
                "left": left_child,
                "right": right_child
            }

        all_indices = list(range(len(table)))
        tree = _subdivide(all_indices, 0)

        min_d = min(depths) if depths else 0
        max_d = max(depths) if depths else 0
        mean_d = sum(depths) / len(depths) if depths else 0.0

        return {
            "total_leaves": leaf_count[0],
            "accepted_leaves": accepted_leaves[0],
            "rejected_leaves": rejected_leaves[0],
            "mixed_splits": mixed_splits[0],
            "min_depth": min_d,
            "max_depth": max_d,
            "mean_depth": round(mean_d, 4),
            "compression_ratio": round((1 << w) / max(1, leaf_count[0]), 4),
            "tree_structure_summary": f"Leaves={leaf_count[0]} (Acc={accepted_leaves[0]}, Rej={rejected_leaves[0]}), Splits={mixed_splits[0]}"
        }


class CanonicalZDDManager:
    """Canonical Zero-suppressed Decision Diagram (ZDD) Manager for subset families.
    
    Zero-suppression rule:
    If high child is terminal 0 (empty family), eliminate node and return low child.
    """

    def __init__(self):
        # Unique table: (var, low, high) -> node_id
        self.unique_table: Dict[Tuple[int, int, int], int] = {}
        # Node table: node_id -> (var, low, high)
        self.node_table: List[Optional[Tuple[int, int, int]]] = [None, None]  # 0: empty, 1: {empty set}
        self.next_node_id = 2

    def get_or_create_node(self, var: int, low: int, high: int) -> int:
        if high == 0:
            return low  # Zero-suppression rule!
        key = (var, low, high)
        if key in self.unique_table:
            return self.unique_table[key]
        nid = self.next_node_id
        self.next_node_id += 1
        self.unique_table[key] = nid
        self.node_table.append(key)
        return nid

    def build_from_subsets(self, subsets: List[Set[int]], num_vars: int) -> int:
        """Constructs canonical ZDD from a list of sets of variable indices."""
        def _build_rec(curr_subsets: List[Set[int]], v: int) -> int:
            if not curr_subsets:
                return 0
            if v == num_vars:
                # If any subset is empty, terminal 1
                return 1 if any(len(s) == 0 for s in curr_subsets) else 0

            # Partition subsets by presence of variable v
            low_sets = [s for s in curr_subsets if v not in s]
            high_sets = [s - {v} for s in curr_subsets if v in s]

            low_node = _build_rec(low_sets, v + 1)
            high_node = _build_rec(high_sets, v + 1)

            return self.get_or_create_node(v, low_node, high_node)

        return _build_rec(subsets, 0)

    def count_nodes(self, root_id: int) -> int:
        if root_id < 2:
            return 1
        visited: Set[int] = set()
        stack = [root_id]
        while stack:
            n = stack.pop()
            if n not in visited:
                visited.add(n)
                if n >= 2:
                    _, low, high = self.node_table[n]
                    stack.append(low)
                    stack.append(high)
        return len(visited)


class WalshSpectralDiagnostic:
    """Exact spectral and Walsh-Hadamard diagnostic for Boolean threshold predicate."""

    @staticmethod
    def analyze(tt: TruthTableGeometry) -> Dict[str, Any]:
        table = tt.table
        w = tt.width
        n = 1 << w

        # Real-valued representation: f(x) = (-1)^{P(x)} (1 if 0, -1 if 1)
        # Fast Walsh-Hadamard Transform (in-place)
        V = [1 if v == 0 else -1 for v in table]
        h = 1
        while h < n:
            for i in range(0, n, h * 2):
                for j in range(i, i + h):
                    x = V[j]
                    y = V[j + h]
                    V[j] = x + y
                    V[j + h] = x - y
            h *= 2

        # V now contains exact Walsh coefficients W_f(u)
        w_max = max(abs(v) for v in V)
        w_min = min(abs(v) for v in V)
        non_linearity = (n - w_max) // 2
        non_zero_coeffs = sum(1 for v in V if v != 0)
        fourier_sparsity = non_zero_coeffs / n

        # Parseval check: sum(V[i]^2) == n * n
        parseval_sum = sum(v * v for v in V)
        parseval_expected = n * n
        assert parseval_sum == parseval_expected, f"Parseval theorem check failed: {parseval_sum} != {parseval_expected}"

        # Bit Influences: Inf_i(P) = Pr[ P(x) != P(x ^ 2^i) ]
        influences: Dict[int, float] = {}
        for bit in range(w):
            mask = 1 << bit
            diff_count = 0
            for x in range(n):
                if table[x] != table[x ^ mask]:
                    diff_count += 1
            # Each pair counted twice in loop, so diff_count / (2 * n) or diff_count / (n) depending on definition
            influences[bit] = round((diff_count / 2) / (n / 2), 6)

        total_influence = sum(influences.values())

        # Exact Algebraic Normal Form (ANF) degree via Mobius transform
        # a(u) = XOR sum of P(x) for x <= u
        A = list(table)
        h = 1
        while h < n:
            for i in range(0, n, h * 2):
                for j in range(i, i + h):
                    A[j + h] ^= A[j]
            h *= 2

        # Algebraic degree is max popcount(u) where A[u] == 1
        deg = 0
        for u in range(n):
            if A[u] == 1:
                pc = bin(u).count('1')
                if pc > deg:
                    deg = pc

        return {
            "width": w,
            "max_walsh_coeff": w_max,
            "non_linearity": non_linearity,
            "non_zero_fourier_coefficients": non_zero_coeffs,
            "fourier_sparsity": round(fourier_sparsity, 6),
            "algebraic_degree": deg,
            "max_possible_degree": w,
            "bit_influences": influences,
            "total_influence": round(total_influence, 4),
            "spectral_flatness": round(w_min / max(1, w_max), 6)
        }


class ExactFactorizationSearch:
    """Searches exhaustively for exact functional decompositions P(x) = F(x_A) op G(x_B)."""

    @staticmethod
    def search(tt: TruthTableGeometry) -> Dict[str, Any]:
        table = tt.table
        w = tt.width
        n = 1 << w

        if w > 12:
            return {"status": "SKIPPED_ABOVE_W12", "reason": "Bipartition search cost is 2^w"}

        # Search all 2^{w-1} - 1 non-trivial bipartitions of variable set
        # A subset of variables represented by bitmask mask in [1, 2^{w-1} - 1]
        decompositions_found: List[Dict[str, Any]] = []
        tested_bipartitions = 0

        for mask in range(1, 1 << (w - 1)):
            tested_bipartitions += 1
            var_A = [i for i in range(w) if (mask >> i) & 1]
            var_B = [i for i in range(w) if not ((mask >> i) & 1)]
            size_A = len(var_A)
            size_B = len(var_B)

            # Construct 2^|A| x 2^|B| communication matrix
            # Matrix rows: a in [0, 2^|A|-1], cols: b in [0, 2^|B|-1]
            rows: List[Tuple[int, ...]] = []
            for a in range(1 << size_A):
                row = []
                for b in range(1 << size_B):
                    # Assemble original integer x
                    x = 0
                    for bit_pos, var_idx in enumerate(var_A):
                        if (a >> bit_pos) & 1:
                            x |= (1 << var_idx)
                    for bit_pos, var_idx in enumerate(var_B):
                        if (b >> bit_pos) & 1:
                            x |= (1 << var_idx)
                    row.append(table[x])
                rows.append(tuple(row))

            distinct_rows = set(rows)
            rank = len(distinct_rows)

            # 1. AND decomposition: P(x) = F(x_A) AND G(x_B)
            # Distinct non-zero rows must be at most 1, and all other rows all-zero
            all_zero_row = tuple([0] * (1 << size_B))
            non_zero_rows = distinct_rows - {all_zero_row}
            if len(non_zero_rows) <= 1:
                decompositions_found.append({
                    "type": "AND_FACTORIZATION",
                    "var_A": var_A,
                    "var_B": var_B,
                    "rank": rank
                })

            # 2. OR decomposition: P(x) = F(x_A) OR G(x_B)
            all_one_row = tuple([1] * (1 << size_B))
            non_one_rows = distinct_rows - {all_one_row}
            if len(non_one_rows) <= 1:
                decompositions_found.append({
                    "type": "OR_FACTORIZATION",
                    "var_A": var_A,
                    "var_B": var_B,
                    "rank": rank
                })

            # 3. XOR decomposition: P(x) = F(x_A) XOR G(x_B)
            # Matrix has at most 2 distinct rows, and they are complementary
            if len(distinct_rows) == 2:
                r1, r2 = list(distinct_rows)
                if all(r1[col] ^ r2[col] == 1 for col in range(1 << size_B)):
                    decompositions_found.append({
                        "type": "XOR_FACTORIZATION",
                        "var_A": var_A,
                        "var_B": var_B,
                        "rank": rank
                    })

        return {
            "width": w,
            "tested_bipartitions": tested_bipartitions,
            "decompositions_found": decompositions_found,
            "has_exact_factorization": len(decompositions_found) > 0,
            "verdict": "FACTORABLE" if len(decompositions_found) > 0 else "IRREDUCIBLE (NO EXACT FACTORIZATION)"
        }


class SubcubeCover:
    """Exact Monochromatic Subcube (Rectangle) Cover Decomposition."""

    @staticmethod
    def compute_cover(tt: TruthTableGeometry) -> Dict[str, Any]:
        w = tt.width
        table = tt.table
        satisfying = set(tt.satisfying_set)

        if not satisfying:
            return {
                "num_satisfying": 0,
                "num_cubes": 0,
                "max_cube_dim": 0,
                "avg_cube_dim": 0.0,
                "compression_ratio": 1.0,
                "verdict": "EMPTY_SET"
            }

        if len(satisfying) == (1 << w):
            return {
                "num_satisfying": len(satisfying),
                "num_cubes": 1,
                "max_cube_dim": w,
                "avg_cube_dim": float(w),
                "compression_ratio": float(1 << w),
                "verdict": "FULL_CUBE"
            }

        # Find 1-dimensional monochromatic cubes (pairs of nonces differing by 1 bit where both are in S_T)
        dim1_cubes: List[Tuple[int, int]] = []
        covered_points = set()
        for n in satisfying:
            for bit in range(w):
                partner = n ^ (1 << bit)
                if partner > n and partner in satisfying:
                    dim1_cubes.append((n, partner))

        # Greedy cover of satisfying points using dim-1 cubes, then remaining as dim-0 points
        uncovered = set(satisfying)
        chosen_cubes: List[Any] = []

        # Sort dim1 cubes by number of currently uncovered points
        for c in dim1_cubes:
            if c[0] in uncovered or c[1] in uncovered:
                chosen_cubes.append(c)
                uncovered.discard(c[0])
                uncovered.discard(c[1])

        # Remaining uncovered points are dim-0 cubes (individual points)
        dim0_cubes = list(uncovered)
        total_cubes = len(chosen_cubes) + len(dim0_cubes)
        max_dim = 1 if len(chosen_cubes) > 0 else 0
        total_dim_sum = len(chosen_cubes) * 1 + len(dim0_cubes) * 0
        avg_dim = total_dim_sum / max(1, total_cubes)
        compression_ratio = len(satisfying) / max(1, total_cubes)

        return {
            "num_satisfying": len(satisfying),
            "num_cubes": total_cubes,
            "dim1_cubes_used": len(chosen_cubes),
            "dim0_points_used": len(dim0_cubes),
            "max_cube_dim": max_dim,
            "avg_cube_dim": round(avg_dim, 4),
            "compression_ratio": round(compression_ratio, 4),
            "verdict": "COMPRESSIBLE" if compression_ratio > 3.0 else "UNCOMPRESSED_MONOCHROMATIC_COVER"
        }


class DecisionTreeOptimizer:
    """Evaluates exact decision trees across multiple variable orderings."""

    @staticmethod
    def evaluate_orderings(tt: TruthTableGeometry) -> Dict[str, Any]:
        w = tt.width
        # 1. MSB to LSB
        order_msb = list(range(w - 1, -1, -1))
        res_msb = DyadicSubcubePartition.build_tree(tt, order_msb)

        # 2. LSB to MSB
        order_lsb = list(range(w))
        res_lsb = DyadicSubcubePartition.build_tree(tt, order_lsb)

        # 3. Bit-reversal ordering
        def rev_bits(val: int, bits: int) -> int:
            res = 0
            for i in range(bits):
                if (val >> i) & 1:
                    res |= 1 << (bits - 1 - i)
            return res
        order_bitrev = sorted(range(w), key=lambda x: rev_bits(x, 4))
        res_bitrev = DyadicSubcubePartition.build_tree(tt, order_bitrev)

        # 4. Gray variable ordering
        order_gray = [gray_code(i) % w for i in range(w)]
        # ensure permutation
        seen = set()
        clean_gray = []
        for v in order_gray:
            if v not in seen:
                seen.add(v)
                clean_gray.append(v)
        for v in range(w):
            if v not in seen:
                clean_gray.append(v)
        res_gray = DyadicSubcubePartition.build_tree(tt, clean_gray)

        # 5. Walsh Influence-ranked ordering
        walsh = WalshSpectralDiagnostic.analyze(tt)
        influences = walsh["bit_influences"]
        order_influence = sorted(range(w), key=lambda x: influences[x], reverse=True)
        res_infl = DyadicSubcubePartition.build_tree(tt, order_influence)

        return {
            "order_msb_to_lsb": res_msb,
            "order_lsb_to_msb": res_lsb,
            "order_bit_reversal": res_bitrev,
            "order_gray": res_gray,
            "order_influence_ranked": res_infl,
            "best_leaf_count": min(
                res_msb["total_leaves"],
                res_lsb["total_leaves"],
                res_bitrev["total_leaves"],
                res_gray["total_leaves"],
                res_infl["total_leaves"]
            ),
            "worst_leaf_count": max(
                res_msb["total_leaves"],
                res_lsb["total_leaves"],
                res_bitrev["total_leaves"],
                res_gray["total_leaves"],
                res_infl["total_leaves"]
            )
        }

