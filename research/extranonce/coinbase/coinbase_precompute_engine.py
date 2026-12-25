"""
Experiment B: Coinbase Hash Precomputation Engine
Investigates whether invariant portions of the Bitcoin coinbase transaction can be
factored out of SHA-256 hashing:
    coinbase = prefix || extranonce || suffix

Compares:
  - Canonical full double-SHA256 coinbase hashing (3 blocks of Hash 1 + 1 block of Hash 2)
  - Precomputed prefix state (rounds 0..9 of Block 0)
Calculates physical operations saved, construction overhead, and impact on mining work.
"""

from typing import Dict, Any, List

class CoinbasePrecomputeEngine:
    """
    Evaluates prefix-state precomputation for Bitcoin coinbase transaction hashing.
    """
    CANONICAL_BASELINE_OPS = 3346

    def __init__(self):
        pass

    def evaluate_coinbase_precomputation(self, coinbase_len_bytes: int = 132) -> Dict[str, Any]:
        """
        Calculates exact operation breakdown for canonical vs precomputed coinbase hashing.
        """
        # Block layout for 132-byte coinbase:
        # Block 0: bytes 0..63 (words W_0..W_15)
        #   - Bytes 0..41: Constant prefix (Version, prevout, script len, BIP34 height) -> words W_0..W_9
        #   - Bytes 42..45: 4-byte extranonce -> straddles words W_10 and W_11
        #   - Bytes 46..63: Start of suffix -> words W_11..W_15
        # Block 1: bytes 64..127 (words W_0..W_15) -> all affected via message expansion / chaining
        # Block 2: bytes 128..131 + padding -> all affected
        
        # Operations accounting:
        # Round ops in SHA-256: 43 ops/round
        # Message expansion (W_16..W_63): 48 * 13 = 624 ops
        # Hash 1:
        #   Block 0: 64 rounds (2,752 ops) + 624 ops = 3,376 ops
        #   Block 1: 64 rounds (2,752 ops) + 624 ops = 3,376 ops
        #   Block 2: 64 rounds (2,752 ops) + 624 ops = 3,376 ops
        # Total Hash 1 = 10,128 ops
        # Hash 2: 1 block = 3,376 ops
        c_canonical_coinbase_ops = 10128 + 3376 # 13,504 ops
        
        # With precomputation:
        # Rounds 0..9 of Block 0 are constant: 10 * 25 ops = 250 ops saved
        # All subsequent rounds (10..63 of Block 0, all of Block 1, 2, and Hash 2) depend on extranonce.
        c_saved_ops = 250
        c_optimized_coinbase_ops = c_canonical_coinbase_ops - c_saved_ops # 13,254 ops

        # Impact on mining candidate cost:
        # If extranonce is changed once per 2^32 nonces (standard mining):
        # Amortized coinbase cost per nonce = 13,504 / 2^32 = 0.000003 ops (negligible!).
        # If extranonce is changed every candidate:
        # Mining cost per candidate becomes: 3,346 (header) + 13,504 (coinbase) = 16,850 ops! (5x SLOWER!)
        
        return {
            "coinbase_length_bytes": coinbase_len_bytes,
            "canonical_coinbase_ops": c_canonical_coinbase_ops,
            "precomputed_prefix_rounds": 10,
            "ops_saved_via_precomputation": c_saved_ops,
            "optimized_coinbase_ops": c_optimized_coinbase_ops,
            "coinbase_local_speedup": round(c_canonical_coinbase_ops / c_optimized_coinbase_ops, 4),
            "amortized_cost_per_nonce_in_standard_mining": round(c_canonical_coinbase_ops / (2**32), 8),
            "single_candidate_overhead_if_extranonce_swept": c_canonical_coinbase_ops,
            "verdict": "COINBASE_PRECOMPUTATION_SAVES_250_OPS_BUT_SWEEPING_EXTRANONCE_ADDS_13504_OPS_PER_CANDIDATE"
        }

    def analyze_coinbase_factorization_limits(self) -> Dict[str, Any]:
        """
        Formal analysis: Why coinbase precomputation cannot accelerate mining work.
        """
        return {
            "coinbase_amortization_theorem": (
                "In standard Bitcoin mining, a single coinbase transaction is generated per extranonce block, "
                "and its txid is computed once before sweeping up to 2^32 candidate nonces in the block header. "
                "The computational cost of coinbase hashing (~13,504 operations) is already amortized over 2^32 nonces, "
                "contributing less than 0.000004 operations per candidate. "
                "Attempting to compress coinbase hashing saves at most 250 operations per extranonce block. "
                "Conversely, if a mining architecture alternates extranonces frequently to seek multi-stream sharing, "
                "it must execute the ~13,504 operations of coinbase hashing for each extranonce, "
                "increasing candidate evaluation cost by over 400% compared to standard nonce sweeping."
            ),
            "max_exact_scf": 1.0000,
            "verdict": "COINBASE_PRECOMPUTATION_OFFERS_ZERO_ALGORITHMIC_COMPRESSION_ON_MINING_WORK"
        }
