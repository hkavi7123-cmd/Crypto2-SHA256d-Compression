"""Stage 13: Symbolic Nonce Representation.

Represents nonces symbolically over a block: n = n_0 + x, where x in [0, 2^k - 1].
Tracks invariant bits, variable masks, and arithmetic properties.
"""

from typing import Tuple, Dict, Any


class SymbolicNonce:
    """Represents a symbolic nonce n = base + offset for a block of size 2^k."""

    def __init__(self, base: int, k: int):
        assert 1 <= k <= 32, "k must be between 1 and 32"
        self.k = k
        self.mask = (1 << k) - 1
        self.base = (base & ~self.mask) & 0xFFFFFFFF
        self.block_size = 1 << k

    def evaluate(self, x: int) -> int:
        """Returns the concrete 32-bit nonce value for offset x."""
        assert 0 <= x < self.block_size, f"Offset {x} out of range [0, {self.block_size})"
        return (self.base | x) & 0xFFFFFFFF

    def constant_high_bits(self) -> int:
        """Returns the number of constant most-significant bits."""
        return 32 - self.k

    def to_dict(self) -> Dict[str, Any]:
        return {
            "base_hex": hex(self.base),
            "k": self.k,
            "block_size": self.block_size,
            "variable_mask_hex": hex(self.mask),
            "constant_bits": self.constant_high_bits(),
        }
