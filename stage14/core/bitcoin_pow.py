"""Stage 14 Core: Bitcoin Proof-of-Work Predicate & Midstate Engine."""

from typing import List, Tuple, Dict, Any, Optional
import struct
from .sha256_reference import SHA256_IV, sha256_block_compression
from .sha256d_reference import sha256d_bytes


class BitcoinPoWValidator:
    """Manages Bitcoin block headers and evaluates the PoW comparison."""

    def __init__(self, header_76: bytes):
        assert len(header_76) == 76, "Header prefix must be 76 bytes"
        self.header_76 = header_76
        # Precompute Block 0 midstate (first 64 bytes)
        self.midstate, _ = sha256_block_compression(header_76[:64], SHA256_IV)

    def assemble_header(self, nonce: int) -> bytes:
        """Assembles full 80-byte header with nonce in little-endian format."""
        return self.header_76 + nonce.to_bytes(4, 'little')

    def evaluate_pow(self, nonce: int, target_int: int) -> Tuple[bool, int, bytes]:
        """Evaluates PoW predicate: SHA256d(header) <= target (little-endian comparison)."""
        hdr = self.assemble_header(nonce)
        digest = sha256d_bytes(hdr)
        digest_int = int.from_bytes(digest, 'little')
        is_valid = digest_int <= target_int
        return is_valid, digest_int, digest

    def target_from_compact(self, bits: int) -> int:
        """Decodes Bitcoin compact 'bits' representation into 256-bit target integer."""
        exponent = (bits >> 24) & 0xFF
        coefficient = bits & 0x007FFFFF
        if exponent <= 3:
            return coefficient >> (8 * (3 - exponent))
        else:
            return coefficient << (8 * (exponent - 3))
