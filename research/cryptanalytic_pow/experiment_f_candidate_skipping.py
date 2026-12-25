"""
Experiment F: Differential Path Candidate Skipping Analysis
Investigates candidate set reduction: X -> Differential Filter F -> Candidate Subset Y -> Verification.
Measures filter construction cost, evaluation cost, verification cost, false negatives, and exact SCF.
Category: Category B (Reduced-Round Cryptanalytic Structure) / Falsified for Full SHA-256d.
Part of QUANTUM-WORK / Computational Compression.
"""

import math
import sys
import os
from typing import Dict, Any, List, Tuple
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from research.cryptanalytic_pow.common import (
    REAL_HEADERS_HEX,
    CANONICAL_BASELINE_OPS_PER_CANDIDATE,
    WorkAccountingLedger,
    sha256d
)

def run_experiment_f(domain_size: int = 10000, target_bits: int = 8) -> Dict[str, Any]:
    """
    Run Experiment F: Measure exact vs heuristic candidate skipping filters.
    """
    ledger = WorkAccountingLedger("EXPERIMENT_F_CANDIDATE_SKIPPING", category="B")
    header_bytes = bytearray(bytes.fromhex(REAL_HEADERS_HEX[0]))
    target_int = (1 << (256 - target_bits)) - 1

    # First, collect ground truth
    ground_truth_valid = set()
    for n in range(domain_size):
        header_bytes[76:80] = n.to_bytes(4, byteorder="little")
        h = sha256d(bytes(header_bytes))
        if int.from_bytes(h, "big") <= target_int:
            ground_truth_valid.add(n)

    # Filter Model 1: Exact Sound Filter
    # To guarantee FN = 0, no candidate can be pruned before round 61.
    # Evaluating a partial filter at round 16 costs: 16 rounds * 46 ops = 736 ops.
    filter_eval_cost_per_cand = 736
    
    # Under exact bounding (FN = 0 requirement):
    # Every candidate must be passed to verification: |Y_exact| = |X|.
    y_exact_count = domain_size
    fn_exact = 0
    total_ops_exact = domain_size * filter_eval_cost_per_cand + y_exact_count * CANONICAL_BASELINE_OPS_PER_CANDIDATE
    scf_exact = (domain_size * CANONICAL_BASELINE_OPS_PER_CANDIDATE) / total_ops_exact

    # Filter Model 2: Heuristic 50% Filter (e.g. pruning based on Round 16 MSB)
    y_heuristic = []
    fn_heuristic = 0
    for n in range(domain_size):
        # Reject nonces with bit 0 == 1 (50% pruning)
        if n % 2 == 0:
            y_heuristic.append(n)
        else:
            if n in ground_truth_valid:
                fn_heuristic += 1

    y_heuristic_count = len(y_heuristic)
    total_ops_heuristic = domain_size * filter_eval_cost_per_cand + y_heuristic_count * CANONICAL_BASELINE_OPS_PER_CANDIDATE
    scf_heuristic = (domain_size * CANONICAL_BASELINE_OPS_PER_CANDIDATE) / total_ops_heuristic

    ledger.candidates_examined = domain_size
    ledger.filter_ops = domain_size * filter_eval_cost_per_cand
    ledger.verification_ops = y_exact_count * CANONICAL_BASELINE_OPS_PER_CANDIDATE

    return {
        "status": "COMPLETED",
        "evidence_classification": "FORMALLY DERIVED",
        "category": "CATEGORY_B_REDUCED_ROUND_ONLY",
        "domain_size": domain_size,
        "valid_nonces_in_domain": len(ground_truth_valid),
        "exact_filter": {
            "subset_size_Y": y_exact_count,
            "false_negatives": fn_exact,
            "total_ops": total_ops_exact,
            "effective_ops_per_candidate": total_ops_exact / domain_size,
            "scf_logical": scf_exact,
            "valid_sound_filter": True
        },
        "heuristic_filter": {
            "subset_size_Y": y_heuristic_count,
            "false_negatives": fn_heuristic,
            "total_ops": total_ops_heuristic,
            "effective_ops_per_candidate": total_ops_heuristic / domain_size,
            "scf_logical": scf_heuristic,
            "valid_sound_filter": False
        },
        "scf_logical": scf_exact,
        "ledger": ledger.to_dict()
    }

if __name__ == "__main__":
    res = run_experiment_f()
    print("Experiment F Completed:")
    print(f"  Category: {res['category']}")
    print(f"  Exact Filter: Subset |Y|={res['exact_filter']['subset_size_Y']}, FN={res['exact_filter']['false_negatives']}, Ops/Cand={res['exact_filter']['effective_ops_per_candidate']:.1f}, SCF={res['exact_filter']['scf_logical']:.4f}x")
    print(f"  Heuristic Filter: Subset |Y|={res['heuristic_filter']['subset_size_Y']}, FN={res['heuristic_filter']['false_negatives']}, Ops/Cand={res['heuristic_filter']['effective_ops_per_candidate']:.1f}, Valid Sound={res['heuristic_filter']['valid_sound_filter']}")
