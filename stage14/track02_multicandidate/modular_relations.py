"""Track 02: Modular and Message Schedule Relations Across Nonces."""

from typing import List, Dict, Any, Tuple
import struct
from ..core.sha256_reference import sigma0, sigma1


class ModularRelationAnalyzer:
    """Analyzes linear/modular dependencies in SHA-256 message schedule across nonces."""

    @staticmethod
    def expand_message_schedule(nonce: int, header_76: bytes) -> List[int]:
        """Computes 64-word message schedule for Block 1."""
        nonce_bytes = nonce.to_bytes(4, 'little')
        block1_prefix = header_76[64:76] + nonce_bytes
        block1 = block1_prefix + b'\x80' + (b'\x00' * 39) + struct.pack('>Q', 640)
        W = list(struct.unpack('>16I', block1)) + [0] * 48
        for t in range(16, 64):
            W[t] = (sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16]) & 0xFFFFFFFF
        return W

    @classmethod
    def test_message_schedule_linearity(
        cls,
        n1: int,
        n2: int,
        n3: int,
        header_76: bytes
    ) -> Dict[str, Any]:
        """Tests whether W_t(n1 + n2) == W_t(n1) + W_t(n2) or linear syzygies exist."""
        W1 = cls.expand_message_schedule(n1, header_76)
        W2 = cls.expand_message_schedule(n2, header_76)
        n_sum = (n1 + n2) & 0xFFFFFFFF
        W_sum = cls.expand_message_schedule(n_sum, header_76)

        linear_rounds = []
        for t in range(64):
            expected = (W1[t] + W2[t]) & 0xFFFFFFFF
            actual = W_sum[t]
            if expected == actual:
                linear_rounds.append(t)

        return {
            "n1": hex(n1),
            "n2": hex(n2),
            "linear_rounds_in_schedule": linear_rounds,
            "is_schedule_linear": len(linear_rounds) == 64
        }
