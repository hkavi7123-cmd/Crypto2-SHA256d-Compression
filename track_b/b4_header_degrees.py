"""Track B4: Multiple Header Degrees of Freedom Analysis.

Investigates whether expanding the search space beyond the 32-bit nonce
to include additional mutable header fields:
1. Timestamp (header bytes 68..71)
2. Coinbase Extranonce / Merkle Root (header bytes 36..67)
3. Version Bits / BIP-8/9 signaling (header bytes 0..3)

admits a cheaper representation or reduces the per-candidate verification cost.

Rigorously models the exact header-switch setup overhead:
- Merkle Root Change: requires recomputing Block 0 midstate (1,288 ops) + Block 1 prefix (60 ops) = 1,348 ops.
- Timestamp Change: requires recomputing Block 1 prefix (60 ops).
- Version Change: requires recomputing Block 0 midstate (1,288 ops) + Block 1 prefix (60 ops) = 1,348 ops.
"""

from typing import List, Dict, Tuple, Any, Optional
import struct
import hashlib
import time


def analyze_header_switch_cost(nonces_per_header_values: List[int] = None) -> Dict[str, Any]:
    """Analyzes the amortized cost per candidate when searching over multiple header fields."""
    if nonces_per_header_values is None:
        nonces_per_header_values = [1, 16, 256, 1024, 65536, 1 << 24, 1 << 32]

    c_single_marginal = 3346  # Established verified record for single-header nonce scan
    c_overhead_merkle = 1348   # Recompute Block 0 midstate (1288) + Block 1 prefix (60)
    c_overhead_timestamp = 60  # Recompute Block 1 prefix only

    merkle_scaling = {}
    timestamp_scaling = {}

    for M in nonces_per_header_values:
        c_eff_merkle = c_single_marginal + (c_overhead_merkle / M)
        c_eff_ts = c_single_marginal + (c_overhead_timestamp / M)
        merkle_scaling[f"M_{M}"] = {
            "nonces_per_header": M,
            "overhead_total_ops": c_overhead_merkle,
            "effective_ops_per_candidate": c_eff_merkle,
            "relative_to_3346": c_eff_merkle / c_single_marginal
        }
        timestamp_scaling[f"M_{M}"] = {
            "nonces_per_header": M,
            "overhead_total_ops": c_overhead_timestamp,
            "effective_ops_per_candidate": c_eff_ts,
            "relative_to_3346": c_eff_ts / c_single_marginal
        }

    return {
        "marginal_cost_per_candidate": c_single_marginal,
        "merkle_extranonce_switch_overhead_ops": c_overhead_merkle,
        "timestamp_switch_overhead_ops": c_overhead_timestamp,
        "merkle_extranonce_scaling": merkle_scaling,
        "timestamp_scaling": timestamp_scaling,
        "asymptotic_limit_as_M_to_inf": c_single_marginal,
        "verdict": "NO_COST_REDUCTION",
        "reason": (
            "Expanding search across timestamp or extranonce enlarges total search space "
            "but strictly INCREASES or maintains per-candidate verification cost due to "
            "Block 0 midstate (+1,288 ops) and Block 1 prefix (+60 ops) invalidation. "
            "As M -> inf, effective cost approaches 3,346 ops/candidate from ABOVE."
        )
    }


def empirical_header_mutation_benchmark(base_header_80: bytes, trials: int = 100) -> Dict[str, Any]:
    """Empirically measures throughput differences between pure nonce scans vs mutating header fields."""
    header_76 = base_header_80[:76]

    # Benchmark pure nonce scan
    t0 = time.perf_counter()
    for n in range(trials):
        h = header_76 + n.to_bytes(4, 'little')
        _ = hashlib.sha256(hashlib.sha256(h).digest()).digest()
    pure_nonce_time = time.perf_counter() - t0

    # Benchmark mutating timestamp (bytes 68..71)
    t1 = time.perf_counter()
    for n in range(trials):
        # Mutate timestamp
        h_mut = header_76[:68] + (0x495fab29 + n).to_bytes(4, 'little') + header_76[72:] + (0).to_bytes(4, 'little')
        _ = hashlib.sha256(hashlib.sha256(h_mut).digest()).digest()
    mut_ts_time = time.perf_counter() - t1

    # Benchmark mutating merkle root (bytes 36..67)
    t2 = time.perf_counter()
    for n in range(trials):
        h_mut = header_76[:36] + n.to_bytes(32, 'little') + header_76[68:] + (0).to_bytes(4, 'little')
        _ = hashlib.sha256(hashlib.sha256(h_mut).digest()).digest()
    mut_merkle_time = time.perf_counter() - t2

    return {
        "trials": trials,
        "pure_nonce_scan_time_s": pure_nonce_time,
        "mutating_timestamp_time_s": mut_ts_time,
        "mutating_merkle_time_s": mut_merkle_time,
        "timestamp_mutation_ratio": mut_ts_time / pure_nonce_time,
        "merkle_mutation_ratio": mut_merkle_time / pure_nonce_time
    }


if __name__ == "__main__":
    res = analyze_header_switch_cost()
    print("Multiple Header Degrees of Freedom Analysis:")
    print(f"Merkle Switch Overhead: {res['merkle_extranonce_switch_overhead_ops']} ops")
    print(f"Timestamp Switch Overhead: {res['timestamp_switch_overhead_ops']} ops")
    print(f"Verdict: {res['verdict']}")
    print(f"Reason: {res['reason']}")
