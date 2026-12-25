"""Track 02: Multi-Candidate State Relations and Differential Trajectories."""

from typing import List, Dict, Any, Tuple
import struct
from ..core.sha256_reference import sha256_block_compression, SHA256_IV
from ..oracle.oracle import GENESIS_HEADER_76


class MultiCandidateStateTracker:
    """Computes round-by-round state traces and cross-candidate differences."""

    def __init__(self, header_76: bytes = GENESIS_HEADER_76):
        self.header_76 = header_76
        # Precompute midstate
        self.midstate, _ = sha256_block_compression(header_76[:64], SHA256_IV)

    def get_block1_trace(self, nonce: int) -> Tuple[List[int], List[Dict[str, Any]]]:
        """Runs Block 1 compression with nonce at W_3, recording step trace."""
        # Nonce is 4 bytes little-endian in header
        nonce_bytes = nonce.to_bytes(4, 'little')
        # Block 1 is remaining 12 bytes of header + 4 bytes nonce + 48 bytes padding
        # In header_76[64:76], there are 12 bytes. Nonce makes 16 bytes.
        block_1_prefix = self.header_76[64:76] + nonce_bytes
        # SHA-256 standard padding for 80-byte header:
        # Total length = 80 bytes = 640 bits.
        # Block 0: 64 bytes. Block 1: 16 bytes data + 0x80 + 39 zeros + 8 bytes length (0x280 = 640 bits)
        block1 = block_1_prefix + b'\x80' + (b'\x00' * 39) + struct.pack('>Q', 640)
        assert len(block1) == 64
        return sha256_block_compression(block1, self.midstate, record_trace=True)

    def compute_pairwise_differences(
        self,
        nonce1: int,
        nonce2: int
    ) -> List[Dict[str, Any]]:
        """Computes XOR and modular differences for each round between two nonces."""
        _, trace1 = self.get_block1_trace(nonce1)
        _, trace2 = self.get_block1_trace(nonce2)

        round_diffs = []
        for t in range(64):
            t1 = trace1[t]
            t2 = trace2[t]

            xor_diff_a = t1["a"] ^ t2["a"]
            xor_diff_e = t1["e"] ^ t2["e"]
            mod_diff_a = (t1["a"] - t2["a"]) & 0xFFFFFFFF
            mod_diff_e = (t1["e"] - t2["e"]) & 0xFFFFFFFF

            hw_diff_a = bin(xor_diff_a).count('1')
            hw_diff_e = bin(xor_diff_e).count('1')

            round_diffs.append({
                "round": t,
                "xor_diff_a": hex(xor_diff_a),
                "xor_diff_e": hex(xor_diff_e),
                "mod_diff_a": hex(mod_diff_a),
                "mod_diff_e": hex(mod_diff_e),
                "hamming_weight_a": hw_diff_a,
                "hamming_weight_e": hw_diff_e
            })

        return round_diffs
