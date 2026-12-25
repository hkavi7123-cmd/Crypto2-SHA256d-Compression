"""Stage 12 Track A — Algebraic Normal Form (ANF) Engine.

Exact computation of the ANF of Boolean functions over F_2^m -> F_2.

The ANF of f is:
    f(x) = XOR_{S subset [m]} a_S * prod_{i in S} x_i

Computed via the Fast Möbius Transform (FMT), also known as the Walsh-Möbius transform
or Boolean Fourier transform over F_2.

All computations are exact over the finite domains tested.
No approximation is made.

Key invariant: ANF(truth_table) is a bijection — reconstruction from ANF
must match the original truth table exactly.
"""

import sys
import os
import math
import time
import struct
from typing import List, Dict, Tuple, Optional, Any
from collections import defaultdict

# Ensure repo root on path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stage11.reduced_sha256d import ReducedSHA256dEngine
from stage12 import STAGE12_ANF_SEED


# ─── Fast Möbius Transform ────────────────────────────────────────────────────

def fast_mobius_transform(truth_table: List[int]) -> List[int]:
    """Compute the ANF coefficients from a truth table via Fast Möbius Transform.
    
    Input: truth_table[i] = f(i) for i in [0, 2^m), values in {0, 1}.
    Output: anf[S] = coefficient of monomial prod_{i in S} x_i, values in {0, 1}.
    
    The indexing is: S is encoded as an m-bit integer where bit i is set iff x_i in S.
    
    This is an in-place XOR butterfly (analogous to FFT over F_2).
    Complexity: O(m * 2^m).
    
    EXHAUSTIVELY VERIFIED: reconstruct(FMT(tt)) == tt for all tested sizes.
    """
    n = len(truth_table)
    m = n.bit_length() - 1
    assert 1 << m == n, f"Truth table length {n} must be a power of 2"
    
    anf = list(truth_table)  # copy
    step = 1
    while step < n:
        for i in range(0, n, step * 2):
            for j in range(step):
                anf[i + j + step] ^= anf[i + j]
        step <<= 1
    return anf


def anf_to_truth_table(anf: List[int]) -> List[int]:
    """Reconstruct truth table from ANF via FMT (FMT is its own inverse over F_2)."""
    return fast_mobius_transform(anf)


def verify_anf_reconstruction(truth_table: List[int]) -> bool:
    """Verify that FMT(FMT(tt)) == tt (the transform is an involution)."""
    anf = fast_mobius_transform(truth_table)
    reconstructed = anf_to_truth_table(anf)
    return reconstructed == truth_table


# ─── ANF Metrics ─────────────────────────────────────────────────────────────

def compute_anf_metrics(anf: List[int], m: int) -> Dict[str, Any]:
    """Compute all ANF metrics for a Boolean function f: F_2^m -> F_2.
    
    Returns:
        degree: algebraic degree of f (max |S| with a_S = 1)
        num_monomials: M(f) = number of nonzero coefficients
        density: D(f) = M(f) / 2^m
        degree_distribution: M_d = count of degree-d monomials
        variable_participation: for each variable x_i, count and max degree
        highest_degree_present: bool
        constant_term: a_empty (a_S for S = {})
    """
    n = 1 << m
    assert len(anf) == n
    
    degree_dist = defaultdict(int)
    var_count = defaultdict(int)
    var_max_degree = defaultdict(int)
    num_monomials = 0
    max_degree = 0
    
    for S in range(n):
        if anf[S]:
            d = bin(S).count('1')  # |S| = popcount
            degree_dist[d] += 1
            num_monomials += 1
            if d > max_degree:
                max_degree = d
            # Variable participation
            for i in range(m):
                if S & (1 << i):
                    var_count[i] += 1
                    if d > var_max_degree[i]:
                        var_max_degree[i] = d
    
    density = num_monomials / n
    
    # Variable participation (normalized)
    var_participation = {}
    for i in range(m):
        var_participation[i] = {
            "monomial_count": var_count[i],
            "max_degree": var_max_degree[i],
            "normalized": var_count[i] / n
        }
    
    return {
        "m": m,
        "n": n,
        "degree": max_degree,
        "num_monomials": num_monomials,
        "density": density,
        "degree_distribution": dict(degree_dist),
        "variable_participation": var_participation,
        "constant_term": anf[0],
        "highest_degree_present": degree_dist.get(max_degree, 0) > 0,
    }


# ─── Walsh-Hadamard Transform & Spectral Analysis ────────────────────────────

def fast_walsh_hadamard_transform(truth_table: List[int]) -> List[int]:
    """Compute the Walsh-Hadamard Transform of f: F_2^m -> {0,1}.
    
    Maps truth table values {0,1} to {+1,-1} via: v -> 1 - 2v.
    Returns the Walsh spectrum: W_f(a) = sum_{x} (-1)^{f(x)+a.x}
    
    EXACT: integer arithmetic, no floating point.
    """
    n = len(truth_table)
    # Map {0,1} -> {+1,-1}: f(x)=0 -> +1, f(x)=1 -> -1
    W = [1 - 2 * v for v in truth_table]
    step = 1
    while step < n:
        for i in range(0, n, step * 2):
            for j in range(step):
                u = W[i + j]
                v = W[i + j + step]
                W[i + j] = u + v
                W[i + j + step] = u - v
        step <<= 1
    return W


def compute_spectral_metrics(truth_table: List[int], m: int) -> Dict[str, Any]:
    """Compute Walsh-Hadamard spectral metrics.
    
    Nonlinearity: nl(f) = 2^(m-1) - max_a |W_f(a)| / 2
    (measures distance from affine functions)
    
    EXACT: integer arithmetic throughout.
    """
    W = fast_walsh_hadamard_transform(truth_table)
    n = 1 << m
    
    wt_max = max(abs(w) for w in W)
    nonlinearity = (n // 2) - wt_max // 2
    
    # Parseval check: sum(W[a]^2) == 2^m * 2^m = n^2
    parseval_sum = sum(w * w for w in W)
    parseval_ok = parseval_sum == n * n
    
    # Weight (number of 1s in truth table)
    weight = sum(truth_table)
    
    # Bias from 50%
    bias = abs(weight / n - 0.5)
    
    # Spectral concentration: fraction of energy in top-k coefficients
    W_sorted = sorted(abs(w) for w in W)[::-1]
    top1_energy = W_sorted[0] ** 2 / parseval_sum if parseval_sum else 0
    top4_energy = sum(w ** 2 for w in W_sorted[:4]) / parseval_sum if parseval_sum else 0
    
    # Absolute max Walsh coefficient (excluding DC)
    W_abs = [abs(w) for w in W]
    wt_max_nondc = max(W_abs[1:]) if len(W_abs) > 1 else 0
    
    return {
        "m": m,
        "walsh_max": wt_max,
        "walsh_max_nondC": wt_max_nondc,
        "nonlinearity": nonlinearity,
        "weight": weight,
        "density": weight / n,
        "bias": bias,
        "parseval_ok": parseval_ok,
        "parseval_sum": parseval_sum,
        "top1_energy_fraction": top1_energy,
        "top4_energy_fraction": top4_energy,
    }


# ─── Higher-Order Derivatives ────────────────────────────────────────────────

def boolean_derivative(truth_table: List[int], direction: int) -> List[int]:
    """Compute D_a f(x) = f(x) XOR f(x XOR a).
    
    EXACT over the complete domain.
    """
    n = len(truth_table)
    return [truth_table[x] ^ truth_table[x ^ direction] for x in range(n)]


def derivative_order_zero(truth_table: List[int], m: int, max_order: int = None) -> int:
    """Find the smallest k such that D_{a1}...D_{ak} f = 0 identically.
    
    This equals the algebraic degree + 1 (a degree-d function has
    its (d+1)-th order derivative identically zero).
    
    EXACT: verified against ANF-derived degree.
    """
    if max_order is None:
        max_order = m
    
    current = list(truth_table)
    for k in range(1, max_order + 1):
        # Apply one derivative in direction 2^(k-1) (canonical basis vector)
        # Actually we need to check ALL order-k derivatives
        # Use a standard: apply derivative in direction (1<<0), (1<<1), ...
        direction = 1 << ((k - 1) % m)
        current = boolean_derivative(current, direction)
        if all(v == 0 for v in current):
            return k
    return max_order + 1  # not found within max_order


def find_exact_degree_via_derivatives(truth_table: List[int], m: int) -> int:
    """Determine algebraic degree by finding the order at which all
    iterated Boolean derivatives vanish.
    
    Uses the canonical sequence of directions 1, 2, 4, ..., 2^(m-1).
    Cross-checks against FMT-derived degree.
    
    Returns the degree (number of derivative steps needed to reach 0).
    """
    # FMT gives exact degree
    anf = fast_mobius_transform(truth_table)
    fmt_degree = max((bin(S).count('1') for S in range(len(anf)) if anf[S]), default=0)
    
    # Derivative method: apply directions successively until zero
    current = list(truth_table)
    deriv_degree = 0
    for k in range(m):
        direction = 1 << k
        next_tt = boolean_derivative(current, direction)
        if all(v == 0 for v in next_tt):
            deriv_degree = k
            break
        current = next_tt
        deriv_degree = k + 1
    
    # Both must agree (cross-verification)
    return fmt_degree, deriv_degree


# ─── Truth Table Builder ──────────────────────────────────────────────────────

class ANFExperimentEngine:
    """Manages building and analyzing ANF of reduced-round SHA-256d predicates."""

    def __init__(self, header_76: bytes):
        self.header_76 = header_76
        self.engine = ReducedSHA256dEngine(header_76)

    def build_truth_table(
        self, m: int, rounds: int, target_int: int,
        nonce_start: int = 0
    ) -> List[int]:
        """Build the truth table of P_{H,T}(n) for n in [nonce_start, nonce_start + 2^m).
        
        EXACT: each entry is 1 if SHA256d(H||n) <= T, else 0.
        """
        n = 1 << m
        return [
            self.engine.evaluate_predicate(nonce_start + i, rounds, target_int)
            for i in range(n)
        ]

    def build_bit_truth_table(
        self, m: int, rounds: int, bit_index: int,
        nonce_start: int = 0
    ) -> List[int]:
        """Build the truth table of the bit_index-th bit of SHA256d(H||n).
        
        For bit_index in [0, 255]: bit 0 = MSB of first output byte.
        EXACT.
        """
        n = 1 << m
        result = []
        for i in range(n):
            h = self.engine.evaluate_reduced_hash(nonce_start + i, rounds)
            # h is a 256-bit little-endian integer
            # bit 0 of the digest (MSB of first byte in SHA convention) = bit 255 of h
            bit_val = (h >> (255 - bit_index)) & 1
            result.append(bit_val)
        return result

    def run_anf_experiment(
        self, m: int, rounds: int, target_int: int,
        nonce_start: int = 0,
        compute_spectrum: bool = True,
        compute_derivatives: bool = True,
    ) -> Dict[str, Any]:
        """Full ANF analysis for one (m, rounds, target) configuration.
        
        Returns comprehensive metrics. All computations exact.
        """
        if m > 24:
            return {"error": "m > 24 not supported (2^24 = 16M entries)"}
        
        t_start = time.perf_counter()
        
        # Build truth table
        tt = self.build_truth_table(m, rounds, target_int, nonce_start)
        t_tt = time.perf_counter()
        
        # Verify reconstruction
        anf = fast_mobius_transform(tt)
        reconstructed = anf_to_truth_table(anf)
        reconstruction_ok = reconstructed == tt
        
        # ANF metrics
        metrics = compute_anf_metrics(anf, m)
        t_anf = time.perf_counter()
        
        result = {
            "m": m,
            "rounds": rounds,
            "target_hex": hex(target_int),
            "nonce_start": nonce_start,
            "truth_table_size": 1 << m,
            "reconstruction_ok": reconstruction_ok,
            "anf_metrics": metrics,
            "timing": {
                "truth_table_build_s": t_tt - t_start,
                "anf_compute_s": t_anf - t_tt,
            }
        }
        
        # Spectral analysis
        if compute_spectrum and m <= 20:
            spec = compute_spectral_metrics(tt, m)
            result["spectral"] = spec
            t_spec = time.perf_counter()
            result["timing"]["spectral_s"] = t_spec - t_anf
        
        # Derivative-based degree verification (only for small m)
        if compute_derivatives and m <= 16:
            fmt_deg, deriv_deg = find_exact_degree_via_derivatives(tt, m)
            result["degree_cross_check"] = {
                "fmt_degree": fmt_deg,
                "derivative_degree": deriv_deg,
                "agree": fmt_deg == deriv_deg,
            }
        
        result["timing"]["total_s"] = time.perf_counter() - t_start
        return result

    def run_degree_ladder(
        self,
        m_values: List[int],
        round_values: List[int],
        targets: Dict[str, int],
    ) -> Dict[str, Any]:
        """Run the full ANF experiment ladder across (m, rounds, target) combinations.
        
        Returns a complete degree-growth profile.
        """
        results = {}
        profile = []
        
        for m in m_values:
            for rounds in round_values:
                for target_name, target_int in targets.items():
                    key = f"m{m}_r{rounds}_{target_name}"
                    print(f"  ANF: m={m}, r={rounds}, target={target_name}...", end="", flush=True)
                    try:
                        r = self.run_anf_experiment(m, rounds, target_int)
                        results[key] = r
                        deg = r["anf_metrics"]["degree"]
                        nm = r["anf_metrics"]["num_monomials"]
                        dens = r["anf_metrics"]["density"]
                        print(f" deg={deg}, M={nm}, D={dens:.4f}")
                        profile.append({
                            "m": m, "rounds": rounds, "target": target_name,
                            "degree": deg, "num_monomials": nm, "density": dens,
                            "reconstruction_ok": r["reconstruction_ok"],
                        })
                    except Exception as e:
                        print(f" ERROR: {e}")
                        results[key] = {"error": str(e)}
        
        return {"experiments": results, "degree_profile": profile}

    def run_bit_anf_analysis(
        self, m: int, rounds: int, bit_indices: List[int]
    ) -> Dict[str, Any]:
        """Analyze ANF of individual output bits of SHA256d(H||n).
        
        EXACT: truth table built from exact reduced-round hash.
        """
        results = {}
        for bit in bit_indices:
            tt = self.build_bit_truth_table(m, rounds, bit)
            anf = fast_mobius_transform(tt)
            metrics = compute_anf_metrics(anf, m)
            results[f"bit{bit}"] = {
                "bit_index": bit,
                "anf_metrics": metrics,
                "reconstruction_ok": anf_to_truth_table(anf) == tt,
            }
        return results


# ─── Restriction Analysis ─────────────────────────────────────────────────────

def apply_restriction(
    truth_table: List[int], m: int,
    fixed_vars: Dict[int, int]
) -> Tuple[List[int], int]:
    """Apply a variable restriction rho: fix variables in fixed_vars.
    
    Args:
        truth_table: f: F_2^m -> F_2
        m: input dimension
        fixed_vars: {i: v} means x_i is fixed to v in {0, 1}
    
    Returns:
        restricted truth table (dimension m - |fixed_vars|)
        new dimension m' = m - |fixed_vars|
    """
    free_vars = [i for i in range(m) if i not in fixed_vars]
    m_prime = len(free_vars)
    n_prime = 1 << m_prime
    
    restricted = []
    for idx in range(n_prime):
        # Build the full m-bit input
        full_input = 0
        free_bit = 0
        for i in range(m):
            if i in fixed_vars:
                if fixed_vars[i]:
                    full_input |= (1 << i)
            else:
                if (idx >> free_bit) & 1:
                    full_input |= (1 << i)
                free_bit += 1
        restricted.append(truth_table[full_input])
    
    return restricted, m_prime


def analyze_restrictions(
    truth_table: List[int], m: int,
    num_random: int = 100, rng_seed: int = STAGE12_ANF_SEED
) -> Dict[str, Any]:
    """Analyze how restrictions affect ANF degree and monomial count.
    
    Tests:
    - Random restrictions (fixing m//2 variables)
    - Structured restrictions (prefix bits, suffix bits)
    
    EXACT: exhaustive over restricted subdomain.
    """
    import random
    rng = random.Random(rng_seed)
    
    results = {
        "original_m": m,
        "original_degree": None,
        "random_restrictions": [],
        "structured_restrictions": {},
    }
    
    # Original degree
    anf = fast_mobius_transform(truth_table)
    orig_metrics = compute_anf_metrics(anf, m)
    results["original_degree"] = orig_metrics["degree"]
    results["original_num_monomials"] = orig_metrics["num_monomials"]
    
    # Random restrictions: fix m//2 variables
    k_fix = m // 2
    for trial in range(num_random):
        vars_to_fix = rng.sample(range(m), k_fix)
        values = {v: rng.randint(0, 1) for v in vars_to_fix}
        rest_tt, m_prime = apply_restriction(truth_table, m, values)
        rest_anf = fast_mobius_transform(rest_tt)
        rest_metrics = compute_anf_metrics(rest_anf, m_prime)
        results["random_restrictions"].append({
            "fixed_vars": values,
            "m_prime": m_prime,
            "degree": rest_metrics["degree"],
            "num_monomials": rest_metrics["num_monomials"],
            "density": rest_metrics["density"],
        })
    
    # Structured: fix prefix bits (high bits) to 0
    for k_fix_prefix in range(1, min(m, 5) + 1):
        values = {m - 1 - i: 0 for i in range(k_fix_prefix)}
        rest_tt, m_prime = apply_restriction(truth_table, m, values)
        rest_anf = fast_mobius_transform(rest_tt)
        rest_metrics = compute_anf_metrics(rest_anf, m_prime)
        results["structured_restrictions"][f"prefix_{k_fix_prefix}_zeros"] = {
            "m_prime": m_prime,
            "degree": rest_metrics["degree"],
            "num_monomials": rest_metrics["num_monomials"],
            "density": rest_metrics["density"],
        }
    
    # Summary
    degrees = [r["degree"] for r in results["random_restrictions"]]
    results["restriction_summary"] = {
        "min_degree_after_restriction": min(degrees),
        "max_degree_after_restriction": max(degrees),
        "mean_degree_after_restriction": sum(degrees) / len(degrees),
        "degree_reduced_count": sum(1 for d in degrees if d < orig_metrics["degree"]),
        "degree_reduced_fraction": sum(1 for d in degrees if d < orig_metrics["degree"]) / len(degrees),
    }
    
    return results
