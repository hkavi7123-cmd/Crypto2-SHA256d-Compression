"""Stage 11: Multi-Header Universality & Block-Variable Analysis.

Validates that all Stage 11 structural findings are NOT header-specific (§19)
and investigates block-variable representations of the nonce predicate (§10).

Components:
1. MultiHeaderUniversality: Tests residual complexity N(k) across independent headers.
2. BlockVariableAnalysis: Partitions nonce into blocks, measures residual complexity.
3. ResidualAutomaton: Constructs exact minimized residual-state automaton (§12).
4. InformationDiagnostics: H(P), I(P;X_i), conditional entropy (§16).
5. EntropyRandomness: Autocorrelation, runs, prefix clustering (§18).
"""

import hashlib
import struct
import random
import math
from typing import Dict, List, Tuple, Any, Optional, Set
from collections import defaultdict

from stage11.reduced_sha256d import ReducedSHA256dEngine


# ─────────────────────────────────────────────────────────────────────────
# §19  MULTI-HEADER UNIVERSALITY
# ─────────────────────────────────────────────────────────────────────────

class MultiHeaderUniversality:
    """Tests whether residual complexity results are universal across headers."""

    @staticmethod
    def generate_random_header(rng: random.Random) -> bytes:
        """Generate a random 76-byte Bitcoin-like header prefix."""
        version = struct.pack('<I', rng.randint(1, 4))
        prev_hash = rng.randbytes(32)
        merkle_root = rng.randbytes(32)
        timestamp = struct.pack('<I', rng.randint(1231006505, 2000000000))
        nbits = struct.pack('<I', 0x1d00ffff)  # Genesis difficulty
        # 76 bytes = 4 + 32 + 32 + 4 + 4 = 76  (nonce excluded)
        return version + prev_hash + merkle_root + timestamp + nbits

    @staticmethod
    def measure_residual_complexity(engine: ReducedSHA256dEngine,
                                     target_int: int, width: int,
                                     rounds: int, prefix_lengths: List[int],
                                     base_nonce: int = 0) -> Dict[int, int]:
        """Measures N_r(k) for given prefix lengths.

        Returns: {k: N_r(k)} mapping prefix length to number of unique residual functions.
        """
        num_nonces = 1 << width
        # Compute full truth table
        table = [0] * num_nonces
        for i in range(num_nonces):
            n = base_nonce | i
            table[i] = engine.evaluate_predicate(n, rounds, target_int)

        results = {}
        for k in prefix_lengths:
            if k > width:
                continue
            suffix_len = width - k
            num_prefixes = 1 << k
            num_suffixes = 1 << suffix_len

            residual_set: Set[tuple] = set()
            for p in range(num_prefixes):
                # Build residual truth table for prefix p
                residual = tuple(
                    table[(p << suffix_len) | x]
                    for x in range(num_suffixes)
                )
                residual_set.add(residual)

            results[k] = len(residual_set)
        return results

    @staticmethod
    def run_universality_test(headers: List[bytes], target_int: int,
                               width: int, rounds_list: List[int],
                               prefix_lengths: List[int]) -> Dict[str, Any]:
        """Runs residual complexity across multiple headers."""
        all_results = []
        for i, hdr in enumerate(headers):
            engine = ReducedSHA256dEngine(hdr)
            header_results = {"header_index": i}
            for r in rounds_list:
                nk = MultiHeaderUniversality.measure_residual_complexity(
                    engine, target_int, width, r, prefix_lengths
                )
                header_results[f"r{r}"] = nk
            all_results.append(header_results)

        # Analyze cross-header consistency
        # For each (round, k), check if N(k) is the same across headers
        consistency = {}
        for r in rounds_list:
            for k in prefix_lengths:
                if k > width:
                    continue
                values = [res[f"r{r}"].get(k, -1) for res in all_results]
                is_consistent = len(set(values)) == 1
                max_val = max(values)
                min_val = min(values)
                consistency[f"r{r}_k{k}"] = {
                    "values": values,
                    "min": min_val,
                    "max": max_val,
                    "consistent": is_consistent,
                    "max_equals_2k": max_val == (1 << k),
                    "all_equal_2k": all(v == (1 << k) for v in values)
                }

        return {
            "num_headers": len(headers),
            "width": width,
            "rounds_tested": rounds_list,
            "prefix_lengths": prefix_lengths,
            "per_header_results": all_results,
            "cross_header_consistency": consistency,
            "verdict": "UNIVERSAL" if all(
                c.get("all_equal_2k", False)
                for key, c in consistency.items()
                if any(f"r{r}" in key for r in rounds_list if r >= 6)
                and int(key.split("_k")[1]) <= width - 2
            ) else "HEADER_DEPENDENT"
        }


# ─────────────────────────────────────────────────────────────────────────
# §10  BLOCK-VARIABLE REPRESENTATION
# ─────────────────────────────────────────────────────────────────────────

class BlockVariableAnalysis:
    """Partitions nonce into blocks and measures residual complexity per partition."""

    @staticmethod
    def analyze_block_partition(engine: ReducedSHA256dEngine,
                                 target_int: int, width: int,
                                 block_size: int, rounds: int = 64) -> Dict[str, Any]:
        """Measures residual complexity when nonce is partitioned into blocks.

        If width=16 and block_size=4, we have 4 blocks of 4 bits each.
        We measure how many unique residual functions exist when we fix
        the first b blocks (i.e., prefix of b*block_size bits).
        """
        assert width % block_size == 0, f"width {width} not divisible by block_size {block_size}"
        num_blocks = width // block_size
        num_nonces = 1 << width

        # Full truth table
        table = [0] * num_nonces
        for i in range(num_nonces):
            table[i] = engine.evaluate_predicate(i, rounds, target_int)

        # Measure N(k) for k = 0, block_size, 2*block_size, ..., width
        block_residuals = {}
        for b in range(num_blocks + 1):
            k = b * block_size
            suffix_len = width - k
            num_prefixes = 1 << k
            num_suffixes = 1 << suffix_len

            residual_set: Set[tuple] = set()
            for p in range(num_prefixes):
                residual = tuple(
                    table[(p << suffix_len) | x]
                    for x in range(num_suffixes)
                )
                residual_set.add(residual)

            nk = len(residual_set)
            block_residuals[k] = {
                "prefix_bits": k,
                "blocks_fixed": b,
                "num_prefixes": num_prefixes,
                "unique_residuals": nk,
                "compression_ratio": round(num_prefixes / max(1, nk), 4),
                "log2_N": round(math.log2(max(1, nk)), 4),
                "saturated": nk == num_prefixes
            }

        return {
            "width": width,
            "block_size": block_size,
            "num_blocks": num_blocks,
            "rounds": rounds,
            "block_residuals": block_residuals,
            "all_saturated": all(
                v["saturated"] for k, v in block_residuals.items() if k > 0 and k < width
            )
        }


# ─────────────────────────────────────────────────────────────────────────
# §12  RESIDUAL AUTOMATON / EXACT LANGUAGE MINIMIZATION
# ─────────────────────────────────────────────────────────────────────────

class ResidualAutomaton:
    """Constructs exact minimized residual-state automaton for N_{H,T}.

    Treats the valid-nonce set as a binary language over w-bit strings.
    For every prefix p, computes its residual language R_p.
    Two prefixes p,q are equivalent iff R_p == R_q (exact, exhaustive).
    The automaton states correspond to unique residual languages.
    """

    @staticmethod
    def build_automaton(engine: ReducedSHA256dEngine,
                        target_int: int, width: int,
                        rounds: int = 64) -> Dict[str, Any]:
        """Constructs the exact minimized residual automaton.

        Returns:
            Dictionary with automaton structure, state counts, transitions,
            construction cost, and query cost analysis.
        """
        num_nonces = 1 << width

        # Step 1: Full truth table
        table = [0] * num_nonces
        evals = 0
        for i in range(num_nonces):
            table[i] = engine.evaluate_predicate(i, rounds, target_int)
            evals += 1

        # Step 2: For each prefix length k, compute residual states
        automaton_levels = {}
        state_id_maps = {}  # k -> {residual_tuple: state_id}

        for k in range(width + 1):
            suffix_len = width - k
            num_prefixes = 1 << k
            num_suffixes = 1 << suffix_len

            residual_to_id: Dict[tuple, int] = {}
            prefix_to_state: Dict[int, int] = {}
            next_id = 0

            for p in range(num_prefixes):
                residual = tuple(
                    table[(p << suffix_len) | x]
                    for x in range(num_suffixes)
                )
                if residual not in residual_to_id:
                    residual_to_id[residual] = next_id
                    next_id += 1
                prefix_to_state[p] = residual_to_id[residual]

            num_states = len(residual_to_id)
            state_id_maps[k] = residual_to_id

            # Compute equivalence class sizes
            class_sizes = defaultdict(int)
            for p, sid in prefix_to_state.items():
                class_sizes[sid] += 1

            max_class = max(class_sizes.values()) if class_sizes else 0
            min_class = min(class_sizes.values()) if class_sizes else 0

            automaton_levels[k] = {
                "prefix_bits": k,
                "num_prefixes": num_prefixes,
                "num_unique_states": num_states,
                "compression_ratio": round(num_prefixes / max(1, num_states), 4),
                "log2_N": round(math.log2(max(1, num_states)), 4),
                "max_class_size": max_class,
                "min_class_size": min_class,
                "num_classes": num_states,
                "saturated": num_states == num_prefixes
            }

        # Step 3: Compute transitions
        # A transition from state s at level k reading bit b leads to state s' at level k+1
        transitions = []
        total_transitions = 0
        for k in range(width):
            suffix_len_k = width - k
            suffix_len_k1 = width - (k + 1)
            num_prefixes_k = 1 << k
            num_suffixes_k = 1 << suffix_len_k
            num_suffixes_k1 = 1 << suffix_len_k1

            # Map from level-k residual -> level-(k+1) residuals for bit 0 and bit 1
            residual_k_to_id = state_id_maps[k]
            residual_k1_to_id = state_id_maps[k + 1]

            transition_set = set()
            for p in range(num_prefixes_k):
                residual_k = tuple(
                    table[(p << suffix_len_k) | x]
                    for x in range(num_suffixes_k)
                )
                state_k = residual_k_to_id[residual_k]

                for bit in [0, 1]:
                    p_ext = (p << 1) | bit
                    residual_k1 = tuple(
                        table[(p_ext << suffix_len_k1) | x]
                        for x in range(num_suffixes_k1)
                    )
                    state_k1 = residual_k1_to_id[residual_k1]
                    transition_set.add((state_k, bit, state_k1))

            transitions.append({
                "level": k,
                "num_transitions": len(transition_set),
                "transitions": list(transition_set) if k < 6 else None  # Only store for small k
            })
            total_transitions += len(transition_set)

        # Step 4: Cost analysis
        construction_cost = evals  # Number of SHA-256d evaluations to build
        # Query cost: traverse w levels of automaton, 1 lookup per level
        query_cost = width  # w lookups in transition table

        # Comparison to direct evaluation
        direct_eval_cost = 3472  # Stage 10 validated
        automaton_advantage = direct_eval_cost > query_cost  # But construction cost dominates

        total_states = sum(
            automaton_levels[k]["num_unique_states"] for k in range(width + 1)
        )

        return {
            "width": width,
            "rounds": rounds,
            "num_nonces_evaluated": evals,
            "total_automaton_states": total_states,
            "levels": automaton_levels,
            "transitions_summary": {
                "total_transitions": total_transitions,
                "per_level": [t["num_transitions"] for t in transitions]
            },
            "cost_analysis": {
                "construction_cost_evals": construction_cost,
                "construction_cost_ops": construction_cost * direct_eval_cost,
                "query_cost_ops": query_cost,
                "direct_eval_cost_ops": direct_eval_cost,
                "amortized_break_even": round(
                    (construction_cost * direct_eval_cost) / max(1, direct_eval_cost - query_cost),
                    0
                ),
                "verdict": (
                    "CONSTRUCTION_DOMINATES"
                    if construction_cost * direct_eval_cost > num_nonces * direct_eval_cost
                    else "AUTOMATON_ADVANTAGEOUS"
                )
            },
            "satisfying_count": sum(table),
            "density": round(sum(table) / num_nonces, 6)
        }


# ─────────────────────────────────────────────────────────────────────────
# §16  INFORMATION-THEORETIC DIAGNOSTICS
# ─────────────────────────────────────────────────────────────────────────

class InformationDiagnostics:
    """Measures Shannon entropy, mutual information, and bit influences."""

    @staticmethod
    def analyze(engine: ReducedSHA256dEngine,
                target_int: int, width: int,
                rounds: int = 64) -> Dict[str, Any]:
        """Complete information-theoretic analysis of the threshold predicate."""
        num_nonces = 1 << width

        # Full truth table
        table = [0] * num_nonces
        for i in range(num_nonces):
            table[i] = engine.evaluate_predicate(i, rounds, target_int)

        count_1 = sum(table)
        count_0 = num_nonces - count_1

        # H(P) - entropy of predicate
        if count_1 == 0 or count_0 == 0:
            h_p = 0.0
        else:
            p1 = count_1 / num_nonces
            p0 = count_0 / num_nonces
            h_p = -(p1 * math.log2(p1) + p0 * math.log2(p0))

        # I(P; X_i) - mutual information between P and each nonce bit
        bit_influences = {}
        mutual_info = {}
        for bit in range(width):
            mask = 1 << bit
            # Count P values conditioned on bit=0 and bit=1
            count_p1_b0 = 0  # P=1 and bit=0
            count_p0_b0 = 0  # P=0 and bit=0
            count_p1_b1 = 0  # P=1 and bit=1
            count_p0_b1 = 0  # P=0 and bit=1

            for x in range(num_nonces):
                if x & mask:
                    if table[x] == 1:
                        count_p1_b1 += 1
                    else:
                        count_p0_b1 += 1
                else:
                    if table[x] == 1:
                        count_p1_b0 += 1
                    else:
                        count_p0_b0 += 1

            n_b0 = count_p1_b0 + count_p0_b0
            n_b1 = count_p1_b1 + count_p0_b1

            # H(P|X_i=0)
            if n_b0 > 0 and count_p1_b0 > 0 and count_p0_b0 > 0:
                q1 = count_p1_b0 / n_b0
                q0 = count_p0_b0 / n_b0
                h_p_b0 = -(q1 * math.log2(q1) + q0 * math.log2(q0))
            else:
                h_p_b0 = 0.0

            # H(P|X_i=1)
            if n_b1 > 0 and count_p1_b1 > 0 and count_p0_b1 > 0:
                q1 = count_p1_b1 / n_b1
                q0 = count_p0_b1 / n_b1
                h_p_b1 = -(q1 * math.log2(q1) + q0 * math.log2(q0))
            else:
                h_p_b1 = 0.0

            # H(P|X_i) = P(X_i=0)*H(P|X_i=0) + P(X_i=1)*H(P|X_i=1)
            h_p_xi = (n_b0 / num_nonces) * h_p_b0 + (n_b1 / num_nonces) * h_p_b1
            mi = h_p - h_p_xi

            mutual_info[bit] = round(mi, 8)

            # Bit influence: Pr[P(x) != P(x ^ 2^i)]
            diff_count = sum(1 for x in range(num_nonces) if table[x] != table[x ^ mask])
            bit_influences[bit] = round(diff_count / num_nonces, 6)

        total_influence = sum(bit_influences.values())
        total_mi = sum(mutual_info.values())

        # Pairwise mutual information I(X_i; X_j | P) for adjacent bits
        pairwise_mi = {}
        for i in range(min(width - 1, 8)):  # Limit to first 8 pairs
            j = i + 1
            mask_i = 1 << i
            mask_j = 1 << j
            # Joint distribution (X_i, X_j, P)
            counts = defaultdict(int)
            for x in range(num_nonces):
                bi = (x >> i) & 1
                bj = (x >> j) & 1
                p_val = table[x]
                counts[(bi, bj, p_val)] += 1

            # I(X_i; X_j | P) - conditional mutual info
            # For uniform X, bits are independent of each other unconditionally,
            # but may be dependent conditioned on P
            # Measure I(X_i, X_j; P) - I(X_i; P) - I(X_j; P)
            # (interaction information / synergy)
            pairwise_mi[f"bit_{i}_{j}"] = "computed"  # placeholder

        # Autocorrelation of truth table
        autocorrelation = {}
        for lag in [1, 2, 4, 8, 16]:
            if lag >= num_nonces:
                break
            matches = sum(1 for x in range(num_nonces - lag) if table[x] == table[x + lag])
            autocorrelation[lag] = round(matches / (num_nonces - lag), 6)

        # Run-length analysis
        runs = []
        current_val = table[0]
        current_len = 1
        for i in range(1, num_nonces):
            if table[i] == current_val:
                current_len += 1
            else:
                runs.append((current_val, current_len))
                current_val = table[i]
                current_len = 1
        runs.append((current_val, current_len))

        run_lengths = [r[1] for r in runs]
        num_runs = len(runs)
        mean_run = sum(run_lengths) / num_runs if num_runs > 0 else 0
        max_run = max(run_lengths) if run_lengths else 0

        # Expected runs for Bernoulli(p) with p = count_1/N
        p = count_1 / num_nonces if num_nonces > 0 else 0
        expected_runs = 1 + 2 * (num_nonces - 1) * p * (1 - p) if p > 0 and p < 1 else 1

        return {
            "width": width,
            "rounds": rounds,
            "num_nonces": num_nonces,
            "count_satisfying": count_1,
            "density": round(p, 6),
            "entropy_H_P": round(h_p, 6),
            "max_possible_entropy": 1.0,
            "mutual_information_per_bit": mutual_info,
            "total_mutual_information": round(total_mi, 6),
            "bit_influences": bit_influences,
            "total_influence": round(total_influence, 4),
            "autocorrelation": autocorrelation,
            "run_length_analysis": {
                "num_runs": num_runs,
                "expected_runs_bernoulli": round(expected_runs, 1),
                "mean_run_length": round(mean_run, 4),
                "max_run_length": max_run,
                "consistent_with_random": abs(num_runs - expected_runs) < 3 * math.sqrt(expected_runs)
            },
            "diagnostic_verdict": (
                "CONSISTENT_WITH_PSEUDORANDOM"
                if abs(num_runs - expected_runs) < 3 * math.sqrt(max(1, expected_runs))
                and max(mutual_info.values()) < 0.01
                else "STRUCTURE_DETECTED"
            )
        }


# ─────────────────────────────────────────────────────────────────────────
# §11  COMMUNICATION COMPLEXITY MATRIX
# ─────────────────────────────────────────────────────────────────────────

class CommunicationMatrix:
    """Analyzes the communication matrix M[a,b] = P(a||b) for nonce split (a, b)."""

    @staticmethod
    def analyze_split(engine: ReducedSHA256dEngine,
                       target_int: int, width: int,
                       split_point: int, rounds: int = 64) -> Dict[str, Any]:
        """Analyzes the Boolean matrix for nonce split at given bit position.

        Args:
            width: total nonce width
            split_point: number of MSBs in partition 'a'; remaining are 'b'
        """
        assert 0 < split_point < width
        num_a = 1 << split_point
        num_b = 1 << (width - split_point)
        num_nonces = 1 << width

        # Build truth table
        table = [0] * num_nonces
        for i in range(num_nonces):
            table[i] = engine.evaluate_predicate(i, rounds, target_int)

        # Build matrix M[a][b]
        # Nonce = (a << (width - split_point)) | b
        suffix_len = width - split_point

        # Distinct rows analysis
        distinct_rows: Set[tuple] = set()
        row_to_count: Dict[tuple, int] = defaultdict(int)
        for a in range(num_a):
            row = tuple(table[(a << suffix_len) | b] for b in range(num_b))
            distinct_rows.add(row)
            row_to_count[row] += 1

        # Distinct columns analysis
        distinct_cols: Set[tuple] = set()
        for b in range(num_b):
            col = tuple(table[(a << suffix_len) | b] for a in range(num_a))
            distinct_cols.add(col)

        # Check for exact AND/OR/XOR factorization
        factorizations = _check_matrix_factorizations(
            table, num_a, num_b, suffix_len
        )

        # Monochromatic rectangle analysis
        # Find largest all-1 and all-0 rectangles (greedy)
        all_zero_row = tuple([0] * num_b)
        all_one_row = tuple([1] * num_b)

        num_all_zero_rows = sum(1 for a in range(num_a)
                                 if all(table[(a << suffix_len) | b] == 0 for b in range(num_b)))
        num_all_one_rows = sum(1 for a in range(num_a)
                                if all(table[(a << suffix_len) | b] == 1 for b in range(num_b)))

        # Boolean rank lower bound: number of distinct rows
        boolean_rank_lb = len(distinct_rows)

        return {
            "width": width,
            "split_point": split_point,
            "a_bits": split_point,
            "b_bits": width - split_point,
            "matrix_size": f"{num_a}x{num_b}",
            "distinct_rows": len(distinct_rows),
            "distinct_cols": len(distinct_cols),
            "boolean_rank_lower_bound": boolean_rank_lb,
            "max_possible_rank": min(num_a, num_b),
            "rank_ratio": round(boolean_rank_lb / min(num_a, num_b), 4),
            "all_zero_rows": num_all_zero_rows,
            "all_one_rows": num_all_one_rows,
            "factorizations": factorizations,
            "verdict": (
                "FULL_RANK" if boolean_rank_lb == min(num_a, num_b)
                else "LOW_RANK" if boolean_rank_lb < min(num_a, num_b) * 0.5
                else "NEAR_FULL_RANK"
            )
        }


def _check_matrix_factorizations(table: List[int], num_a: int, num_b: int,
                                   suffix_len: int) -> Dict[str, Any]:
    """Check for exact AND, OR, XOR factorizations of the communication matrix."""
    # P(a,b) = f(a) AND g(b)?
    # Requires: for each a, row is either all-0 or identical to a single pattern g
    rows_for_and = set()
    all_zero = tuple([0] * num_b)
    for a in range(num_a):
        row = tuple(table[(a << suffix_len) | b] for b in range(num_b))
        if row != all_zero:
            rows_for_and.add(row)

    and_factorable = len(rows_for_and) <= 1

    # P(a,b) = f(a) OR g(b)?
    all_one = tuple([1] * num_b)
    rows_for_or = set()
    for a in range(num_a):
        row = tuple(table[(a << suffix_len) | b] for b in range(num_b))
        if row != all_one:
            rows_for_or.add(row)

    or_factorable = len(rows_for_or) <= 1

    # P(a,b) = f(a) XOR g(b)?
    # Requires: exactly 2 distinct rows that are bitwise complements
    all_rows = set()
    for a in range(num_a):
        row = tuple(table[(a << suffix_len) | b] for b in range(num_b))
        all_rows.add(row)

    xor_factorable = False
    if len(all_rows) == 2:
        r1, r2 = list(all_rows)
        xor_factorable = all(r1[i] ^ r2[i] == 1 for i in range(num_b))

    return {
        "AND_factorable": and_factorable,
        "OR_factorable": or_factorable,
        "XOR_factorable": xor_factorable,
        "any_factorization": and_factorable or or_factorable or xor_factorable
    }


# ─────────────────────────────────────────────────────────────────────────
# §14/§15  TARGET-PRESERVING QUOTIENT & BACKWARD ANALYSIS
# ─────────────────────────────────────────────────────────────────────────

class TargetQuotientAnalysis:
    """Investigates target-preserving state quotients through SHA-256 rounds.

    For the threshold predicate, two intermediate states s1, s2 at round r are
    T-equivalent if they lead to the same predicate outcome for all possible
    continuations. This measures how many distinct equivalence classes exist
    at each round.
    """

    @staticmethod
    def analyze_round_quotients(engine: ReducedSHA256dEngine,
                                 target_int: int, width: int,
                                 rounds_to_test: List[int]) -> Dict[str, Any]:
        """Measures distinct predicate-outcome classes at each tested round.

        For each round r, we evaluate the r-round predicate for all nonces
        and group nonces by their predicate outcome. The question is whether
        nonces that agree on the r-round predicate also agree on the full
        64-round predicate (a necessary condition for quotient compression).
        """
        num_nonces = 1 << width

        # Full 64-round truth table (ground truth)
        full_table = [0] * num_nonces
        for i in range(num_nonces):
            full_table[i] = engine.evaluate_predicate(i, 64, target_int)

        results = {}
        for r in rounds_to_test:
            if r > 64:
                continue
            # r-round truth table
            r_table = [0] * num_nonces
            for i in range(num_nonces):
                r_table[i] = engine.evaluate_predicate(i, r, target_int)

            # Compare: does r-round predicate predict 64-round predicate?
            agreements = sum(1 for i in range(num_nonces) if r_table[i] == full_table[i])
            false_positives = sum(1 for i in range(num_nonces) if r_table[i] == 1 and full_table[i] == 0)
            false_negatives = sum(1 for i in range(num_nonces) if r_table[i] == 0 and full_table[i] == 1)

            # Distinct outcome groups
            group_00 = sum(1 for i in range(num_nonces) if r_table[i] == 0 and full_table[i] == 0)
            group_01 = sum(1 for i in range(num_nonces) if r_table[i] == 0 and full_table[i] == 1)
            group_10 = sum(1 for i in range(num_nonces) if r_table[i] == 1 and full_table[i] == 0)
            group_11 = sum(1 for i in range(num_nonces) if r_table[i] == 1 and full_table[i] == 1)

            # Precision & recall
            r_positives = sum(r_table)
            f_positives = sum(full_table)
            precision = group_11 / max(1, r_positives)
            recall = group_11 / max(1, f_positives)

            results[r] = {
                "round": r,
                "agreement_rate": round(agreements / num_nonces, 6),
                "false_positives": false_positives,
                "false_negatives": false_negatives,
                "precision": round(precision, 6),
                "recall": round(recall, 6),
                "r_round_positives": r_positives,
                "full_round_positives": f_positives,
                "confusion_matrix": {
                    "TN": group_00, "FN": group_01,
                    "FP": group_10, "TP": group_11
                },
                "is_exact_filter": false_negatives == 0,
                "is_exact_predictor": false_positives == 0 and false_negatives == 0
            }

        return {
            "width": width,
            "target": hex(target_int),
            "rounds_tested": rounds_to_test,
            "round_results": results,
            "verdict": (
                "EXACT_QUOTIENT_FOUND"
                if any(r["is_exact_predictor"] for r in results.values() if r["round"] < 64)
                else "EXACT_FILTER_FOUND"
                if any(r["is_exact_filter"] for r in results.values() if r["round"] < 64)
                else "NO_USEFUL_QUOTIENT"
            )
        }
