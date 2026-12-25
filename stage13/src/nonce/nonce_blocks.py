"""Stage 13: Nonce Block Partitions and Invariant Bit Analysis."""

from dataclasses import dataclass
from typing import List, Tuple, Dict, Any


@dataclass(frozen=True)
class NonceBlock:
    """Represents a structured block of 2^k nonces: n = base + x for x in [0, 2^k - 1]."""
    k: int
    base: int

    def __post_init__(self):
        # Normalize base to be aligned to 2^k
        mask = (1 << self.k) - 1
        aligned_base = (self.base & ~mask) & 0xFFFFFFFF
        object.__setattr__(self, 'base', aligned_base)

    @property
    def size(self) -> int:
        return 1 << self.k

    @property
    def mask_variable(self) -> int:
        return (1 << self.k) - 1

    @property
    def mask_constant(self) -> int:
        return (~self.mask_variable) & 0xFFFFFFFF

    @property
    def constant_prefix_bits(self) -> int:
        return 32 - self.k

    def get_nonce(self, x: int) -> int:
        assert 0 <= x < self.size, f"Offset x={x} out of range [0, {self.size})"
        return (self.base | x) & 0xFFFFFFFF

    def enumerate_all(self) -> List[int]:
        return [self.get_nonce(x) for x in range(self.size)]

    def bit_invariance_profile(self) -> Dict[str, Any]:
        """Returns bit-level invariance metrics across the block."""
        return {
            "k": self.k,
            "block_size": self.size,
            "constant_bits": self.constant_prefix_bits,
            "variable_bits": self.k,
            "constant_prefix_hex": hex(self.base),
            "variable_bitmask_hex": hex(self.mask_variable),
        }
