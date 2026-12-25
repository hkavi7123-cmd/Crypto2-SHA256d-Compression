"""Stage 13: Itemized Operation Counter.

Tracks operations conforming strictly to the Stage 10 cost ledger:
XOR, AND, OR, NOT, ROTR/SHR, ADD, CMP, and Precomputation.
"""

from dataclasses import dataclass, asdict
from typing import Dict, Any


@dataclass
class ExactOpCounter:
    xor_ops: int = 0
    and_ops: int = 0
    or_ops: int = 0
    not_ops: int = 0
    rot_ops: int = 0
    add_ops: int = 0
    cmp_ops: int = 0
    precompute_ops: int = 0

    def total(self) -> int:
        return (
            self.xor_ops + self.and_ops + self.or_ops + self.not_ops +
            self.rot_ops + self.add_ops + self.cmp_ops
        )

    def total_with_amortized(self, n: int) -> float:
        return self.total() + (self.precompute_ops / max(1, n))

    def add(self, other: 'ExactOpCounter') -> 'ExactOpCounter':
        return ExactOpCounter(
            xor_ops=self.xor_ops + other.xor_ops,
            and_ops=self.and_ops + other.and_ops,
            or_ops=self.or_ops + other.or_ops,
            not_ops=self.not_ops + other.not_ops,
            rot_ops=self.rot_ops + other.rot_ops,
            add_ops=self.add_ops + other.add_ops,
            cmp_ops=self.cmp_ops + other.cmp_ops,
            precompute_ops=self.precompute_ops + other.precompute_ops,
        )

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["total_computational"] = self.total()
        return d
