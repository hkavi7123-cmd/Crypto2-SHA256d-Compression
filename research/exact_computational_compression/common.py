"""
Common cryptographic routines, reference SHA-256d engine, historical Bitcoin headers,
and comprehensive 16-item Work Accounting Ledger for Stage: Exact Computational Compression of Bitcoin PoW.
Part of QUANTUM-WORK / Computational Compression.
"""

import struct
import hashlib
from typing import List, Tuple, Optional, Dict, Any

# Canonical Logical Baseline Constants
CANONICAL_BASELINE_OPS_PER_CANDIDATE = 3346
PREVIOUS_ARCHITECTURAL_SPEEDUP = 68.0

# SHA-256 round constants
K256 = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5,
    0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3,
    0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc,
    0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7,
    0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
    0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3,
    0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5,
    0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208,
    0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
]

# Initial SHA-256 state
H_INIT = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
]

# Bitwise utility operations
def rotr(x: int, n: int) -> int:
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF

def shr(x: int, n: int) -> int:
    return (x >> n) & 0xFFFFFFFF

def ch(x: int, y: int, z: int) -> int:
    return ((x & y) ^ (~x & z)) & 0xFFFFFFFF

def maj(x: int, y: int, z: int) -> int:
    return ((x & y) ^ (x & z) ^ (y & z)) & 0xFFFFFFFF

def sigma0(x: int) -> int:
    return rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)

def sigma1(x: int) -> int:
    return rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)

def gamma0(x: int) -> int:
    return rotr(x, 7) ^ rotr(x, 18) ^ shr(x, 3)

def gamma1(x: int) -> int:
    return rotr(x, 17) ^ rotr(x, 19) ^ shr(x, 10)

def sha256d(header: bytes) -> bytes:
    """Exact Bitcoin double SHA-256: SHA256(SHA256(header))."""
    h1 = hashlib.sha256(header).digest()
    h2 = hashlib.sha256(h1).digest()
    return h2

def bits_to_target(bits: int) -> int:
    """Convert compact 32-bit nBits field to 256-bit integer target."""
    exponent = bits >> 24
    mantissa = bits & 0x007FFFFF
    if exponent <= 3:
        target = mantissa >> (8 * (3 - exponent))
    else:
        target = mantissa << (8 * (exponent - 3))
    return target

# Real Historical Headers from Bitcoin Mainnet
REAL_HEADERS_HEX = [
    # Genesis Block (Height 0)
    "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c",
    # Block 1 (Height 1)
    "010000006fe28c0ab6f1b372c1a6a246ae63f74f931e8365e15a089c68d6190000000000982051fd1e4ba744bbbe680e1fee14677ba1a3c3540bf7b1cdb606e857233e0e61bc6649ffff001d01e36299",
    # Block 2 (Height 2)
    "0100000055bd840a78798ad0da853f68974f3d183e2bd1db6a842c1feecf222a00000000ff104ccb05421ab93e63f8c3ce5c2c2e9dbb37de2764b3a3175c8166562cac7d51b96a49ffff001d283e9e70",
    # Block 3 (Height 3)
    "010000007de867cc8adc5cc8fb6b898ca4462cf9fd667d7830a275277447e60800000000338f121232e169d3100edd82004dc2a1f0e1f030c6c488fa61eafa930b0528fe021f7449ffff001d36b4af9a",
    # Block 4 (Height 4)
    "01000000a7c3299ed2475e1d6ea5ed18d5bfe243224add249cce99c5c67cc9fb00000000601c73862a0a7238e376f497783c8ecca2cf61a4f002ec8898024230787f399cb575d949ffff001d3a5de07f",
]

class CompleteAccountingLedger:
    """
    Comprehensive 16-Item Work Accounting Ledger (Critical Definition).
    C_new MUST include all 16 items:
    1. preprocessing
    2. precomputation
    3. table construction
    4. memory-generation cost
    5. candidate transformation
    6. search/control logic
    7. decoding
    8. lookup cost
    9. collision resolution
    10. verification
    11. final SHA-256d verification
    12. amortization
    13. hidden iteration
    14. failed branches
    15. discarded candidates
    16. memory-dependent computation
    """
    def __init__(self, experiment_id: str):
        self.experiment_id = experiment_id
        # 16 Mandatory Cost Components (in fundamental logical operations)
        self.preprocessing_ops: int = 0
        self.precomputation_ops: int = 0
        self.table_construction_ops: int = 0
        self.memory_generation_ops: int = 0
        self.candidate_transformation_ops: int = 0
        self.search_control_ops: int = 0
        self.decoding_ops: int = 0
        self.lookup_ops: int = 0
        self.collision_resolution_ops: int = 0
        self.verification_ops: int = 0
        self.final_sha256d_ops: int = 0
        self.amortization_ops: int = 0
        self.hidden_iteration_ops: int = 0
        self.failed_branches_ops: int = 0
        self.discarded_candidates_ops: int = 0
        self.memory_dependent_ops: int = 0

        # Memory and Candidate Counters
        self.memory_bytes: int = 0
        self.candidates_examined: int = 0
        self.candidates_skipped: int = 0
        self.false_positives: int = 0
        self.false_negatives: int = 0
        self.mismatches: int = 0

    @property
    def total_cost(self) -> int:
        return (
            self.preprocessing_ops
            + self.precomputation_ops
            + self.table_construction_ops
            + self.memory_generation_ops
            + self.candidate_transformation_ops
            + self.search_control_ops
            + self.decoding_ops
            + self.lookup_ops
            + self.collision_resolution_ops
            + self.verification_ops
            + self.final_sha256d_ops
            + self.amortization_ops
            + self.hidden_iteration_ops
            + self.failed_branches_ops
            + self.discarded_candidates_ops
            + self.memory_dependent_ops
        )

    def effective_cost_per_candidate(self) -> float:
        total_candidates = self.candidates_examined + self.candidates_skipped
        if total_candidates == 0:
            return 0.0
        return self.total_cost / total_candidates

    def scf_logical(self) -> float:
        total_candidates = self.candidates_examined + self.candidates_skipped
        if total_candidates == 0 or self.total_cost == 0:
            return 1.0
        baseline_cost = total_candidates * CANONICAL_BASELINE_OPS_PER_CANDIDATE
        return baseline_cost / self.total_cost

    def to_dict(self) -> Dict[str, Any]:
        return {
            "experiment_id": self.experiment_id,
            "preprocessing_ops": self.preprocessing_ops,
            "precomputation_ops": self.precomputation_ops,
            "table_construction_ops": self.table_construction_ops,
            "memory_generation_ops": self.memory_generation_ops,
            "candidate_transformation_ops": self.candidate_transformation_ops,
            "search_control_ops": self.search_control_ops,
            "decoding_ops": self.decoding_ops,
            "lookup_ops": self.lookup_ops,
            "collision_resolution_ops": self.collision_resolution_ops,
            "verification_ops": self.verification_ops,
            "final_sha256d_ops": self.final_sha256d_ops,
            "amortization_ops": self.amortization_ops,
            "hidden_iteration_ops": self.hidden_iteration_ops,
            "failed_branches_ops": self.failed_branches_ops,
            "discarded_candidates_ops": self.discarded_candidates_ops,
            "memory_dependent_ops": self.memory_dependent_ops,
            "total_ops": self.total_cost,
            "memory_bytes": self.memory_bytes,
            "candidates_examined": self.candidates_examined,
            "candidates_skipped": self.candidates_skipped,
            "false_positives": self.false_positives,
            "false_negatives": self.false_negatives,
            "mismatches": self.mismatches,
            "scf_logical": self.scf_logical(),
            "effective_ops_per_candidate": self.effective_cost_per_candidate()
        }
