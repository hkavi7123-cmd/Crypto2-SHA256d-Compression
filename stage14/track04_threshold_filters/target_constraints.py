"""Track 04: Target Representation & Word-Level Threshold Constraints."""

from typing import List, Tuple, Dict, Any
import struct


class TargetConstraints:
    """Decomposes 256-bit Bitcoin PoW targets into hierarchical word constraints."""

    @staticmethod
    def target_to_words_le(target_int: int) -> List[int]:
        """Converts 256-bit integer into 8 32-bit little-endian words."""
        target_bytes = target_int.to_bytes(32, 'little')
        return list(struct.unpack('<8I', target_bytes))

    @staticmethod
    def get_msw_target(target_int: int) -> int:
        """Returns the most significant 32-bit word of the 256-bit target in little-endian representation.
        In Bitcoin PoW: digest_int = int.from_bytes(sha256d_bytes, 'little').
        The highest word is (digest_int >> 224) & 0xFFFFFFFF.
        """
        return (target_int >> 224) & 0xFFFFFFFF

    @classmethod
    def evaluate_msw_necessary_condition(
        cls,
        digest_msw: int,
        target_int: int
    ) -> bool:
        """Necessary condition: digest_msw <= target_msw.
        If digest_msw > target_msw, digest_int <= target_int is GUARANTEED FALSE.
        Returns True if candidate CAN be valid (passes necessary condition), False if definitely invalid.
        """
        target_msw = cls.get_msw_target(target_int)
        return digest_msw <= target_msw
