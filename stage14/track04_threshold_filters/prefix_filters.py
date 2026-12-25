"""Track 04: Prefix Filters for PoW Targets."""

from typing import List, Dict, Any, Tuple


class PrefixFilter:
    """Evaluates output prefix matching for Bitcoin PoW targets."""

    @staticmethod
    def extract_prefix_byte(digest_bytes: bytes) -> int:
        """Extracts the most significant byte of the digest in Bitcoin little-endian format.
        digest_bytes is 32 bytes. In little-endian, byte 31 is the most significant byte.
        """
        return digest_bytes[31]

    @classmethod
    def matches_target_prefix(cls, digest_bytes: bytes, target_prefix_byte: int) -> bool:
        """Checks if digest MSB <= target MSB."""
        return cls.extract_prefix_byte(digest_bytes) <= target_prefix_byte
