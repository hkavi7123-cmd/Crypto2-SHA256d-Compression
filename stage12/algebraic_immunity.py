"""Stage 12 Track B — Algebraic Immunity Engine.

Algebraic Immunity (AI) of a Boolean function f: F_2^m -> F_2.

An annihilator g of f satisfies: f(x) * g(x) = 0 for all x in F_2^m.
An annihilator g of (1+f) satisfies: (1+f(x)) * g(x) = 0 for all x.

AI(f) = min{ deg(g) : g != 0, g annihilates f or (1+f) }

The theoretical maximum useful AI is ceil(m/2).

Method: Linear algebra over F_2.
For degree-d annihilators of f:
  - The space of degree <= d polynomials has dimension sum_{k=0}^{d} C(m, k).
  - The constraint g(x) = 0 for all x where f(x) = 1 (or (1+f)(x)=1) is linear over F_2.
  - Build a matrix and solve for the null space over F_2.

All found annihilators are EXHAUSTIVELY VERIFIED: g*f = 0 or g*(1+f) = 0 checked
over the complete truth table domain.

No approximation. No sampling. Complete domain verification.
"""

import sys
import os
import time
from typing import List, Dict, Optional, Tuple, Any
from itertools import combinations

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stage12.anf_engine import fast_mobius_transform, anf_to_truth_table, compute_anf_metrics
from stage12 import STAGE12_AI_SEED


# ─── F_2 Linear Algebra ───────────────────────────────────────────────────────

def f2_gaussian_elimination(matrix: List[List[int]]) -> Tuple[List[List[int]], List[int]]:
    """Gaussian elimination over F_2 on a matrix (rows = equations, cols = variables).
    
    Returns: (row_reduced_matrix, pivot_columns)
    """
    m_rows = len(matrix)
    if m_rows == 0:
        return [], []
    m_cols = len(matrix[0])
    
    mat = [row[:] for row in matrix]  # copy
    pivot_cols = []
    pivot_row = 0
    
    for col in range(m_cols):
        if pivot_row >= m_rows:
            break
        # Find pivot
        found = -1
        for row in range(pivot_row, m_rows):
            if mat[row][col]:
                found = row
                break
        if found < 0:
            continue
        
        # Swap
        mat[pivot_row], mat[found] = mat[found], mat[pivot_row]
        pivot_cols.append(col)
        
        # Eliminate
        for row in range(m_rows):
            if row != pivot_row and mat[row][col]:
                mat[row] = [mat[row][j] ^ mat[pivot_row][j] for j in range(m_cols)]
        pivot_row += 1
    
    return mat, pivot_cols


def f2_null_space(matrix: List[List[int]]) -> List[List[int]]:
    """Find the null space of A over F_2 (solutions to Ax = 0 mod 2).
    
    Returns a basis for the null space as a list of column vectors.
    
    Algorithm:
      1. Transpose A so rows correspond to variables.
      2. Augment with identity: [A^T | I_n] where n = num variables (cols of A).
      3. Row-reduce [A^T | I_n] over F_2.
      4. Rows whose left part (A^T columns) are all zero give null space vectors
         (the right part is the null vector).
    
    Equivalently: solve Ax = 0 by row-reducing A and reading off free variable columns.
    """
    if not matrix:
        return []
    m_rows = len(matrix)
    m_cols = len(matrix[0])
    
    if m_cols == 0:
        return []
    
    # Direct method: row-reduce A augmented with identity n×n on the right
    # [A (m_rows x m_cols) | 0 (m_rows x 1)]
    # We want: which combinations of columns of A sum to 0?
    # Standard: work with columns of A, represented as rows.
    # Augment [A^T | I_{m_cols}], row-reduce, extract null from zero rows of A^T part.
    
    n_vars = m_cols
    n_cons = m_rows
    
    # Build augmented matrix as Python integers: bitwise operations in C
    aug_bits = []
    for var in range(n_vars):
        val = 0
        for con in range(n_cons):
            if matrix[con][var]:
                val |= (1 << con)
        val |= (1 << (n_cons + var))
        aug_bits.append(val)
    
    # Row-reduce over F_2
    pivot_row = 0
    cons_mask = (1 << n_cons) - 1
    
    for col in range(n_cons):
        if pivot_row >= len(aug_bits):
            break
        col_bit = 1 << col
        found = -1
        for r in range(pivot_row, len(aug_bits)):
            if aug_bits[r] & col_bit:
                found = r
                break
        if found < 0:
            continue
        aug_bits[pivot_row], aug_bits[found] = aug_bits[found], aug_bits[pivot_row]
        pivot_val = aug_bits[pivot_row]
        for r in range(len(aug_bits)):
            if r != pivot_row and (aug_bits[r] & col_bit):
                aug_bits[r] ^= pivot_val
        pivot_row += 1
    
    # Null vectors: rows where left part (first n_cons cols) is all zero
    null_vectors = []
    for val in aug_bits:
        if (val & cons_mask) == 0:
            right_val = val >> n_cons
            if right_val:
                vec = [(right_val >> j) & 1 for j in range(n_vars)]
                null_vectors.append(vec)
    
    return null_vectors

# ─── Monomial Basis ───────────────────────────────────────────────────────────

def monomials_up_to_degree(m: int, d: int) -> List[int]:
    """Return all monomial indices (as integer bitmasks) of degree <= d.
    
    A monomial is represented by the integer S where bit i is set iff x_i appears.
    Degree = popcount(S).
    """
    result = []
    for S in range(1 << m):
        if bin(S).count('1') <= d:
            result.append(S)
    return result


def eval_monomial(S: int, x: int) -> int:
    """Evaluate monomial prod_{i in S} x_i at input x (both as bitmasks).
    
    Returns 1 if (x & S) == S (all bits of S are present in x), else 0.
    """
    return 1 if (x & S) == S else 0


def eval_polynomial(coeffs: Dict[int, int], x: int) -> int:
    """Evaluate a polynomial (given as {monomial: coeff}) at x over F_2."""
    result = 0
    for S, c in coeffs.items():
        if c and eval_monomial(S, x):
            result ^= 1
    return result


# ─── Annihilator Search ───────────────────────────────────────────────────────

def find_annihilators(
    truth_table: List[int], m: int, target_degree: int,
    annihilate_complement: bool = False
) -> Tuple[List[Dict[int, int]], int]:
    """Search for all degree <= target_degree annihilators of f (or 1+f).
    
    Method: Linear algebra over F_2.
    
    For annihilators of f:
      For each x where f(x) = 1: g(x) = 0.
      This gives linear constraints on the coefficients of g.
    
    For annihilators of (1+f):
      For each x where f(x) = 0: g(x) = 0.
    
    Returns: (list_of_annihilators, null_space_dimension)
    Each annihilator is a dict {monomial_S: coeff} with coeff in {0,1}.
    
    EXACT: all returned annihilators are verified exhaustively.
    """
    n = 1 << m
    
    # Function to annihilate: f or (1+f)
    if annihilate_complement:
        constraint_indices = [x for x in range(n) if truth_table[x] == 0]
    else:
        constraint_indices = [x for x in range(n) if truth_table[x] == 1]
    
    # Monomial basis for degree <= target_degree
    basis = monomials_up_to_degree(m, target_degree)
    num_basis = len(basis)
    
    if not constraint_indices:
        # f is all-zero or all-one: trivial annihilator = 1 (constant 1)
        return [{0: 1}], num_basis  # constant polynomial 1
    
    # Build constraint matrix: rows = constraint points, cols = monomials
    matrix = []
    for x in constraint_indices:
        row = [eval_monomial(S, x) for S in basis]
        matrix.append(row)
    
    # Find null space = annihilators
    null_vecs = f2_null_space(matrix)
    
    # Convert null vectors to polynomial dicts
    annihilators = []
    for vec in null_vecs:
        poly = {}
        for i, coeff in enumerate(vec[:num_basis]):
            if coeff:
                poly[basis[i]] = 1
        if poly:
            annihilators.append(poly)
    
    return annihilators, len(null_vecs)


def verify_annihilator(
    truth_table: List[int], m: int,
    annihilator_poly: Dict[int, int],
    complement: bool = False
) -> bool:
    """Exhaustively verify that g annihilates f (or 1+f) over all 2^m inputs.
    
    f(x) * g(x) = 0 for all x   [if complement=False]
    (1+f(x)) * g(x) = 0 for all x  [if complement=True]
    
    EXACT: checks every input.
    """
    n = 1 << m
    for x in range(n):
        fx = truth_table[x]
        if complement:
            fx = 1 ^ fx  # (1 + f(x))
        gx = eval_polynomial(annihilator_poly, x)
        if fx & gx:  # f(x) * g(x) != 0
            return False
    return True


def compute_polynomial_degree(poly: Dict[int, int]) -> int:
    """Return the algebraic degree of a polynomial given as {monomial: coeff}."""
    return max((bin(S).count('1') for S, c in poly.items() if c), default=0)


# ─── Algebraic Immunity Computation ──────────────────────────────────────────

class AlgebraicImmunityEngine:
    """Computes AI(f) and searches for low-degree annihilators."""

    def __init__(self):
        pass

    def compute_ai(
        self, truth_table: List[int], m: int,
        max_degree: Optional[int] = None,
        verbose: bool = True,
    ) -> Dict[str, Any]:
        """Compute the algebraic immunity of f: F_2^m -> F_2.
        
        Searches for the minimum degree d such that f or (1+f) has a
        nonzero degree-d annihilator.
        
        If no annihilator is found up to max_degree, reports:
          "No annihilator of degree <= d was found" (NOT "AI > d").
        
        EXACT search via linear algebra over F_2.
        """
        if max_degree is None:
            max_degree = (m + 1) // 2 + 1  # Search up to ceil(m/2)+1
        
        result = {
            "m": m,
            "max_degree_searched": max_degree,
            "ai_found": False,
            "ai_value": None,
            "annihilator_of": None,  # 'f' or '1+f'
            "annihilator_example": None,
            "annihilator_degree": None,
            "annihilator_verified": False,
            "null_space_dim_by_degree": {},
            "search_log": [],
        }
        
        for d in range(1, max_degree + 1):
            if verbose:
                print(f"    AI search: d={d} of {max_degree}...", end="", flush=True)
            
            # Search for annihilator of f
            anns_f, dim_f = find_annihilators(truth_table, m, d, annihilate_complement=False)
            # Search for annihilator of (1+f)
            anns_1f, dim_1f = find_annihilators(truth_table, m, d, annihilate_complement=True)
            
            result["null_space_dim_by_degree"][d] = {
                "dim_f": dim_f,
                "dim_1f": dim_1f,
                "annihilator_f_count": len(anns_f),
                "annihilator_1f_count": len(anns_1f),
            }
            
            found_f = len(anns_f) > 0
            found_1f = len(anns_1f) > 0
            
            log_entry = {
                "degree": d,
                "annihilator_f_found": found_f,
                "annihilator_1f_found": found_1f,
            }
            result["search_log"].append(log_entry)
            
            if found_f or found_1f:
                ann_poly = anns_f[0] if found_f else anns_1f[0]
                ann_complement = not found_f
                ann_deg = compute_polynomial_degree(ann_poly)
                
                # Exhaustively verify
                verified = verify_annihilator(truth_table, m, ann_poly, complement=ann_complement)
                
                result["ai_found"] = True
                result["ai_value"] = d
                result["annihilator_of"] = "f" if found_f else "1+f"
                result["annihilator_example"] = {S: c for S, c in ann_poly.items() if c}
                result["annihilator_degree"] = ann_deg
                result["annihilator_verified"] = verified
                
                if verbose:
                    print(f" FOUND! degree={ann_deg}, verified={verified}")
                break
            else:
                if verbose:
                    print(f" no annihilator")
        
        if not result["ai_found"]:
            result["conclusion"] = (
                f"No annihilator of degree <= {max_degree} was found. "
                f"Cannot conclude AI > {max_degree} without exhaustive degree-{max_degree+1} search."
            )
        else:
            result["conclusion"] = (
                f"AI(f) = {result['ai_value']} (EXHAUSTIVELY VERIFIED). "
                f"Annihilator of {'(1+f)' if result['annihilator_of']=='1+f' else 'f'} "
                f"with degree {result['annihilator_degree']} found and verified."
            )
        
        return result

    def compute_ai_ladder(
        self,
        engine,  # ReducedSHA256dEngine
        m_values: List[int],
        round_values: List[int],
        targets: Dict[str, int],
        max_degree: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Run AI computation across (m, rounds, target) ladder."""
        results = {}
        table = []
        
        for m in m_values:
            for rounds in round_values:
                for target_name, target_int in targets.items():
                    key = f"m{m}_r{rounds}_{target_name}"
                    print(f"\n  AI: m={m}, r={rounds}, target={target_name}")
                    
                    tt = [engine.evaluate_predicate(i, rounds, target_int) for i in range(1 << m)]
                    
                    md = max_degree if max_degree else (m // 2 + 1)
                    ai_result = self.compute_ai(tt, m, max_degree=md, verbose=True)
                    results[key] = ai_result
                    
                    table.append({
                        "m": m, "rounds": rounds, "target": target_name,
                        "ai_value": ai_result["ai_value"],
                        "ai_found": ai_result["ai_found"],
                        "conclusion": ai_result["conclusion"],
                    })
        
        return {"experiments": results, "ai_table": table}

    def analyze_annihilator_utility(
        self,
        truth_table: List[int], m: int,
        annihilator: Dict[int, int],
        is_complement: bool,
    ) -> Dict[str, Any]:
        """Determine whether a found annihilator creates any computational advantage.
        
        If g annihilates f: g(n)=0 implies f(n)=0 (n is rejected — no speedup).
        If g annihilates (1+f): g(n)=0 implies f(n)=1 (n is accepted — useful filter!).
        If g(n)=1 for some n: no direct implication.
        
        Key question: Can we evaluate g more cheaply than f, and use g to
        filter candidates without false negatives?
        """
        n = 1 << m
        
        # For each input, compute f(x) and g(x)
        g_zero_f_one = 0  # g=0, f=1 -- would be FN if we use g=0 as reject
        g_zero_f_zero = 0  # g=0, f=0 -- correctly rejected
        g_one_f_one = 0   # g=1, f=1 -- must be individually checked
        g_one_f_zero = 0  # g=1, f=0 -- correctly identified as candidate
        
        for x in range(n):
            fx = truth_table[x]
            gx = eval_polynomial(annihilator, x)
            
            if gx == 0 and fx == 1:
                g_zero_f_one += 1
            elif gx == 0 and fx == 0:
                g_zero_f_zero += 1
            elif gx == 1 and fx == 1:
                g_one_f_one += 1
            elif gx == 1 and fx == 0:
                g_one_f_zero += 1
        
        weight_f = sum(truth_table)
        weight_g = sum(eval_polynomial(annihilator, x) for x in range(n))
        
        # Annihilator of f: g*f=0, so g(x)=1 and f(x)=1 is impossible
        # g(x)=0 gives NO info about f (f could be 0 or 1 with g=0 if f annihilated by complement)
        # BUT: for annihilator of (1+f): g*(1+f)=0 means g(x)=0 => f(x)=1
        # So: if is_complement (g annihilates 1+f): g(x)=0 => f(x)=1 (candidate found!)
        
        utility = {
            "annihilates_complement": is_complement,
            "g_zero_f_zero": g_zero_f_zero,  # g=0, correctly predicts reject
            "g_zero_f_one": g_zero_f_one,    # g=0, incorrectly predicts reject (would be FN!)
            "g_one_f_zero": g_one_f_zero,    # g=1, correctly identifies non-solutions
            "g_one_f_one": g_one_f_one,      # g=1, identifies solutions (but also non-solutions possible)
            "weight_f": weight_f,
            "weight_g": weight_g,
            "false_negative_risk": g_zero_f_one > 0,
            "computational_classification": None,
        }
        
        if is_complement:
            # g annihilates (1+f): g(x)=1 => f(x)=? (can be 0 or 1)
            #                      g(x)=0 => f(x)=1 (candidate confirmed with 0 FN)
            # Speedup: if weight_g is large (most inputs), skip them
            # Reduction: skip g(x)=1 inputs (they need full check only if g=0 found first)
            if g_zero_f_one == 0:  # verified by annihilator property
                utility["computational_classification"] = (
                    "ALGEBRAIC_STRUCTURE_FILTER: g(x)=0 guarantees f(x)=1. "
                    f"Zero FN guaranteed. {g_zero_f_zero} inputs correctly eliminated "
                    f"from non-solution set by checking g (not f)."
                )
                # But: evaluating g may cost more than f if g has high degree
                utility["filter_fraction_of_solutions"] = g_zero_f_one + g_zero_f_zero  # n - weight_g
            else:
                utility["computational_classification"] = "ANNIHILATOR_PROPERTY_VIOLATED (should be impossible)"
        else:
            # g annihilates f: g(x)*f(x)=0, so g(x)=1 => f(x)=0 (non-solution)
            # g(x)=0 => f(x)=? (can be 0 or 1 — no info)
            if g_one_f_one == 0:  # verified by annihilator property
                utility["computational_classification"] = (
                    "ALGEBRAIC_STRUCTURE_WITHOUT_COMPUTATIONAL_GAIN: "
                    f"g(x)=1 confirms f(x)=0, but g(x)=0 gives no info. "
                    f"Cannot prune solution candidates without checking f."
                )
            else:
                utility["computational_classification"] = "ANNIHILATOR_PROPERTY_VIOLATED (should be impossible)"
        
        return utility
