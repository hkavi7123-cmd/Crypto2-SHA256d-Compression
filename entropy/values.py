"""Value identity and typing for ENTROPY-IR."""

from typing import Any, Optional


class Value:
    """Represents an immutable SSA value produced or consumed in computation."""
    __slots__ = ('val_id', 'data_type', 'bit_width', 'concrete_value', 'producer_op_id')

    def __init__(
        self,
        val_id: str,
        data_type: str = "UINT32",
        bit_width: int = 32,
        concrete_value: Any = None,
        producer_op_id: Optional[str] = None
    ):
        self.val_id = val_id
        self.data_type = data_type
        self.bit_width = bit_width
        self.concrete_value = concrete_value
        self.producer_op_id = producer_op_id

    def to_dict(self) -> dict:
        val_repr = self.concrete_value
        if isinstance(self.concrete_value, int):
            val_repr = f"0x{self.concrete_value:08x}" if self.bit_width <= 32 else f"0x{self.concrete_value:016x}"
        return {
            "val_id": self.val_id,
            "data_type": self.data_type,
            "bit_width": self.bit_width,
            "concrete_value": val_repr,
            "producer_op_id": self.producer_op_id
        }

    def __repr__(self) -> str:
        return f"Value({self.val_id}, type={self.data_type}, val={self.concrete_value})"
