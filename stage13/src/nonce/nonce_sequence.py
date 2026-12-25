"""Stage 13: Nonce Sequence Generators and Boundary Definitions."""

from typing import List, Iterator, Tuple
import random


class NonceSequenceGenerator:
    """Generates deterministic and structured sequences of 32-bit nonces."""

    @staticmethod
    def sequential(start: int, count: int) -> List[int]:
        """Returns [start, start + 1, ..., start + count - 1] with 32-bit wrap-around."""
        return [(start + i) & 0xFFFFFFFF for i in range(count)]

    @staticmethod
    def stride(start: int, count: int, step: int) -> List[int]:
        """Returns [start, start + step, ..., start + (count-1)*step] mod 2^32."""
        return [(start + i * step) & 0xFFFFFFFF for i in range(count)]

    @staticmethod
    def gray_code(start_prefix: int, bits: int) -> List[int]:
        """Generates a Gray-code sequence for the lowest `bits` bits."""
        count = 1 << bits
        base = start_prefix & ~((1 << bits) - 1)
        res = []
        for i in range(count):
            gray = i ^ (i >> 1)
            res.append((base | gray) & 0xFFFFFFFF)
        return res

    @staticmethod
    def boundary_cases() -> List[int]:
        """Returns critical boundary nonces: min, max, byte and word boundaries."""
        return [
            0x00000000,
            0x00000001,
            0x000000FF,
            0x00000100,
            0x0000FFFF,
            0x00010000,
            0x00FFFFFF,
            0x01000000,
            0x7FFFFFFF,
            0x80000000,
            0xFFFFFFFE,
            0xFFFFFFFF,
        ]

    @staticmethod
    def random_sample(count: int, seed: int = 1337) -> List[int]:
        """Returns reproducible pseudorandom 32-bit nonces."""
        rng = random.Random(seed)
        return [rng.randint(0, 0xFFFFFFFF) for _ in range(count)]
