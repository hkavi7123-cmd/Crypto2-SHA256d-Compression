"""Track 04: Exact Target-Specific Word Filter (Hash 2 Round-60 Early Abort)."""

from typing import List, Tuple, Dict, Any, Optional
import struct
from ..core.sha256_reference import (
    SHA256_IV, SHA256_K, Sigma0, Sigma1, sigma0, sigma1, ch, maj
)
from ..core.operation_counter import FilterOperationLedger, C_STAGE10_BASELINE
from ..core.correctness import Classification
from .target_constraints import TargetConstraints


def get_hash2_msw_from_e60(e_60: int) -> int:
    """Computes the MSW (highest 32-bit word) of SHA256d from Hash 2 round 60 state e_60.
    
    Proof:
    In SHA-256:
    round 61: f_61 = e_60
    round 62: g_62 = f_61 = e_60
    round 63: h_63 = g_62 = e_60
    
    Digest word out[7] = (IV[7] + h_63) mod 2^32 = (IV[7] + e_60) mod 2^32.
    In Bitcoin little-endian format, bytes 28..31 form the highest word:
    msw = struct.unpack('<I', struct.pack('>I', out[7]))[0]
    """
    out_7 = (SHA256_IV[7] + e_60) & 0xFFFFFFFF
    # Byte-swap from big-endian to little-endian word
    b = struct.pack('>I', out_7)
    msw = struct.unpack('<I', b)[0]
    return msw


class TargetWordFilter:
    """Exact target filter utilizing Hash 2 Round-60 early abort.
    
    If the computed MSW exceeds the target MSW, the candidate is GUARANTEED to fail PoW.
    This filter has PROVABLY ZERO FALSE NEGATIVES.
    """

    def __init__(self, target_int: int):
        self.target_int = target_int
        self.target_msw = TargetConstraints.get_msw_target(target_int)

    def evaluate_e60_condition(self, e_60: int) -> bool:
        """Returns True if candidate CAN satisfy PoW (passes MSW check), False if definitely invalid."""
        candidate_msw = get_hash2_msw_from_e60(e_60)
        return candidate_msw <= self.target_msw

    def run_hash2_with_early_abort(
        self,
        hash1_digest: bytes
    ) -> Tuple[bool, bool, Optional[bytes], int]:
        """Runs Hash 2 compression with round 60 early abort.
        
        Returns:
            (survived_filter, is_valid_pow, final_digest_or_none, operations_spent)
        """
        assert len(hash1_digest) == 32
        # Hash 2 block: 32 bytes hash1 + 0x80 + 23 zeros + 8 bytes length (256 bits = 0x100)
        block2 = hash1_digest + b'\x80' + (b'\x00' * 23) + struct.pack('>Q', 256)
        W = list(struct.unpack('>16I', block2)) + [0] * 48

        for t in range(16, 64):
            W[t] = (sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16]) & 0xFFFFFFFF

        a, b, c, d, e, f, g, h = SHA256_IV
        ops_spent = 0

        # Run rounds 0 to 60 (61 rounds)
        for t in range(61):
            T1 = (h + Sigma1(e) + ch(e, f, g) + SHA256_K[t] + W[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
            h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF
            ops_spent += 32

        # Round 60 just finished; e is e_60!
        e_60 = e
        passes_msw = self.evaluate_e60_condition(e_60)

        if not passes_msw:
            # Candidate GUARANTEED invalid! Prune without computing rounds 61, 62, 63!
            return False, False, None, ops_spent

        # Survived filter: compute remaining 3 rounds (61, 62, 63)
        for t in range(61, 64):
            T1 = (h + Sigma1(e) + ch(e, f, g) + SHA256_K[t] + W[t]) & 0xFFFFFFFF
            T2 = (Sigma0(a) + maj(a, b, c)) & 0xFFFFFFFF
            h, g, f, e = g, f, e, (d + T1) & 0xFFFFFFFF
            d, c, b, a = c, b, a, (T1 + T2) & 0xFFFFFFFF
            ops_spent += 32

        out_state = [
            (SHA256_IV[0] + a) & 0xFFFFFFFF, (SHA256_IV[1] + b) & 0xFFFFFFFF,
            (SHA256_IV[2] + c) & 0xFFFFFFFF, (SHA256_IV[3] + d) & 0xFFFFFFFF,
            (SHA256_IV[4] + e) & 0xFFFFFFFF, (SHA256_IV[5] + f) & 0xFFFFFFFF,
            (SHA256_IV[6] + g) & 0xFFFFFFFF, (SHA256_IV[7] + h) & 0xFFFFFFFF,
        ]
        digest = struct.pack('>8I', *out_state)
        digest_int = int.from_bytes(digest, 'little')
        is_valid = digest_int <= self.target_int

        return True, is_valid, digest, ops_spent
