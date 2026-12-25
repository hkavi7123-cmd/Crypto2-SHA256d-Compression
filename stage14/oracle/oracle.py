"""Stage 14 Oracle: Reference Ground-Truth Oracle."""

from typing import List, Tuple, Dict, Any, Optional
import struct
from ..core.sha256d_reference import sha256d_bytes
from ..core.bitcoin_pow import BitcoinPoWValidator

GENESIS_HEX = (
    "010000000000000000000000000000000000000000000000000000000000000000000000"
    "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d"
    "1dac2b7c"
)
GENESIS_HEADER_76 = bytes.fromhex(GENESIS_HEX)[:76]


class Stage14Oracle:
    """Canonical ground truth oracle for all Stage 14 research tracks."""

    def __init__(self, header_76: bytes = GENESIS_HEADER_76):
        self.header_76 = header_76
        self.validator = BitcoinPoWValidator(header_76)

    def evaluate_pow_reference(self, nonce: int, target_int: int) -> bool:
        """Ground truth Bitcoin PoW predicate: SHA256d(header_76 || nonce_le) <= target_int."""
        is_valid, _, _ = self.validator.evaluate_pow(nonce, target_int)
        return is_valid

    def evaluate_hash_reference(self, nonce: int) -> bytes:
        """Ground truth double-SHA256 digest bytes."""
        hdr = self.validator.assemble_header(nonce)
        return sha256d_bytes(hdr)

    def evaluate_hash_int_reference(self, nonce: int) -> int:
        """Ground truth 256-bit little-endian integer hash value."""
        digest = self.evaluate_hash_reference(nonce)
        return int.from_bytes(digest, 'little')
