"""
Experiment G: Meet-in-the-Middle (MITM) Search Analysis
Investigates whether SHA-256d nonce search can be decomposed into PREFIX(n) + SUFFIX(n)
with a compact exact matching condition across internal state, feed-forward, and double-hash composition.
Measures forward table construction, backward propagation feasibility, memory requirement, and net logical work.
Part of QUANTUM-WORK / Computational Compression.
"""

import math
import sys
import os
from typing import Dict, Any, List, Tuple
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from research.pow_search_compression.common import (
    REAL_HEADERS_HEX,
    CANONICAL_BASELINE_OPS_PER_CANDIDATE,
    WorkAccountingLedger
)

def run_experiment_g() -> Dict[str, Any]:
    """
    Run Experiment G: Formal and empirical accounting of Meet-in-the-Middle on SHA-256d.
    """
    ledger = WorkAccountingLedger("EXPERIMENT_G_MITM")

    # MITM Parameterization:
    # Nonce N in [0, 2^32 - 1] partitioned into N_low (16 bits) and N_high (16 bits).
    # Forward path: from Block 1 round 0 -> midpoint round R_mid.
    # Backward path: from Target T at Hash2 output -> midpoint round R_mid.

    # 1. Forward Path Cost:
    # Can N_low proceed independently of N_high?
    # Nonce is W3 = N_low + (N_high << 16).
    # In round 3, W3 is added into T1 modulo 2^32.
    # High 16 bits of W3 directly affect carry propagation into bit 16..31.
    # Therefore, fixing only N_low leaves the upper 16 bits unknown, creating 2^16 branches
    # immediately at round 3!
    # Even if assuming a hypothetical ideal factorization where N_low alone determines a partial state:
    # Computing 2^16 forward states to Round 32:
    # Ops per round = 46. 32 rounds = 1,472 ops.
    forward_states = 1 << 16 # 65,536
    forward_construction_ops = forward_states * 1472 # 96,468,992 ops
    forward_table_memory_bytes = forward_states * 32 # 2,097,152 bytes (2 MB)

    # 2. Backward Path Cost (Hash2 Output -> Hash1 Midpoint):
    # From Target T (at Hash2 round 64) backward to Hash2 round 0:
    # As formally derived in Experiment C, each backward round without known message word branches by 2^32.
    # Total backward rounds = 64 (Hash2) + (64 - R_mid) (Hash1).
    # Even if Hash2 padding words W8..W15 are fixed:
    # Hash2 rounds 0..15 contain the output of Hash1 (W0..W7), which are unknown.
    # Backward propagation through Hash2 and Hash1 encounters >= 48 underdetermined rounds.
    # Branching factor = 2^32 per round.
    # Total backward states = 2^(32 * 48) = 2^1536 states.
    backward_cost_log2 = 1536.0

    # 3. Match Table Cost:
    # Exact 256-bit hash table lookup: 32 ops per lookup.
    lookup_ops = forward_states * 32

    # Accounting:
    total_mitm_ops = forward_construction_ops + lookup_ops # Lower bound neglecting astronomical backward cost
    # However, because backward states cannot be constructed in finite time, MITM search is mathematically infeasible.
    
    ledger.construction_ops = forward_construction_ops
    ledger.lookup_index_ops = lookup_ops
    ledger.memory_bytes = forward_table_memory_bytes
    ledger.candidates_examined = forward_states

    return {
        "status": "COMPLETED",
        "evidence_classification": "FORMALLY DERIVED",
        "mitm_decomposition_possible": False,
        "forward_table_states": forward_states,
        "forward_construction_ops": forward_construction_ops,
        "forward_table_memory_bytes": forward_table_memory_bytes,
        "backward_branching_depth_rounds": 48,
        "backward_search_complexity_log2": backward_cost_log2,
        "infeasibility_reason": "Backward path from target branches by 2^32 per round; Nonce bits N_low and N_high mix inextricably at Round 3 carry chain.",
        "scf_logical": 0.0,
        "ledger": ledger.to_dict()
    }

if __name__ == "__main__":
    res = run_experiment_g()
    print("Experiment G Completed:")
    print(f"  MITM Decomposition Possible: {res['mitm_decomposition_possible']}")
    print(f"  Forward Table Cost: {res['forward_construction_ops']} ops ({res['forward_table_memory_bytes']} bytes)")
    print(f"  Backward Complexity: 2^{res['backward_search_complexity_log2']:.0f} states")
    print(f"  Infeasibility Reason: {res['infeasibility_reason']}")
