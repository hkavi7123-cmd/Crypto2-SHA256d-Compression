"""Controlled multi-resource taxonomy and cost representation."""

from enum import Enum
from typing import Dict, Any


class ResourceType(str, Enum):
    ALU = "ALU"
    MEMORY = "MEMORY"
    LOOKUP = "LOOKUP"
    CONSTRUCTION = "CONSTRUCTION"
    VERIFICATION = "VERIFICATION"
    CONTROL = "CONTROL"
    TRANSFER = "TRANSFER"


class ResourceVector:
    """Multi-resource cost breakdown vector."""
    __slots__ = ('alu', 'memory', 'lookup', 'construction', 'verification', 'control', 'transfer')

    def __init__(
        self,
        alu: float = 0.0,
        memory: float = 0.0,
        lookup: float = 0.0,
        construction: float = 0.0,
        verification: float = 0.0,
        control: float = 0.0,
        transfer: float = 0.0
    ):
        self.alu = alu
        self.memory = memory
        self.lookup = lookup
        self.construction = construction
        self.verification = verification
        self.control = control
        self.transfer = transfer

    def add(self, other: 'ResourceVector') -> 'ResourceVector':
        return ResourceVector(
            alu=self.alu + other.alu,
            memory=self.memory + other.memory,
            lookup=self.lookup + other.lookup,
            construction=self.construction + other.construction,
            verification=self.verification + other.verification,
            control=self.control + other.control,
            transfer=self.transfer + other.transfer
        )

    def total_cost(self) -> float:
        """Returns scalar sum of canonical computational and overhead units."""
        return (
            self.alu + self.memory + self.lookup +
            self.construction + self.verification +
            self.control + self.transfer
        )

    def to_dict(self) -> Dict[str, float]:
        return {
            "ALU": self.alu,
            "MEMORY": self.memory,
            "LOOKUP": self.lookup,
            "CONSTRUCTION": self.construction,
            "VERIFICATION": self.verification,
            "CONTROL": self.control,
            "TRANSFER": self.transfer,
            "TOTAL": self.total_cost()
        }

    def __repr__(self) -> str:
        return (
            f"ResourceVector(ALU={self.alu}, MEM={self.memory}, LKP={self.lookup}, "
            f"CONST={self.construction}, VERIF={self.verification}, CTRL={self.control}, XFER={self.transfer})"
        )
