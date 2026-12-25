"""Stage 13: Computation DAG Node Representation.

Defines exact mathematical nodes for Boolean and 32-bit arithmetic operations.
Supports canonical hashing, commutativity canonicalization, and constant evaluation.
"""

from enum import Enum, auto
from typing import Tuple, Optional, Any, Dict


class OpType(Enum):
    CONST = auto()
    INPUT = auto()      # Nonce or external input wire
    AND = auto()
    OR = auto()
    XOR = auto()
    NOT = auto()
    ADD = auto()        # Addition modulo 2^32
    ROTR = auto()       # Right rotation (arg: shift)
    SHR = auto()        # Right shift (arg: shift)
    CH = auto()         # Ch(x, y, z) = (x & y) ^ (~x & z)
    MAJ = auto()        # Maj(x, y, z) = (x & y) ^ (x & z) ^ (y & z)


class DAGNode:
    """Represents a single deterministic operation or value in the computation DAG."""
    __slots__ = ('node_id', 'op', 'children', 'aux', 'is_const', 'const_value', '_hash')

    def __init__(
        self,
        node_id: int,
        op: OpType,
        children: Tuple[int, ...] = (),
        aux: Optional[Any] = None,
        is_const: bool = False,
        const_value: Optional[int] = None
    ):
        self.node_id = node_id
        self.op = op
        self.children = children
        self.aux = aux
        self.is_const = is_const
        self.const_value = const_value & 0xFFFFFFFF if const_value is not None else None
        self._hash = None

    def signature(self) -> Tuple:
        """Returns the canonical signature for Common Subexpression Elimination (CSE)."""
        if self.op == OpType.CONST:
            return (self.op, self.const_value)
        if self.op == OpType.INPUT:
            return (self.op, self.aux)
        if self.op in (OpType.XOR, OpType.AND, OpType.OR, OpType.ADD):
            # Commutative: sort children IDs for canonical form
            return (self.op, tuple(sorted(self.children)))
        if self.op == OpType.MAJ:
            # Symmetrically invariant across all 3 inputs: sort children
            return (self.op, tuple(sorted(self.children)))
        return (self.op, self.children, self.aux)

    def __hash__(self) -> int:
        if self._hash is None:
            self._hash = hash(self.signature())
        return self._hash

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, DAGNode):
            return False
        return self.signature() == other.signature()

    def __repr__(self) -> str:
        if self.is_const:
            return f"Node({self.node_id}, CONST={hex(self.const_value)})"
        return f"Node({self.node_id}, {self.op.name}, ch={self.children}, aux={self.aux})"
