"""Formal Work Quantum tuple WQ = (I, F, O, Gamma) for ENTROPY-IR."""

from typing import List, Dict, Any, Optional
from entropy.operations import OpType, get_default_canonical_cost
from entropy.values import Value
from entropy.resources import ResourceType
from entropy.signatures import compute_semantic_signature


class WorkQuantum:
    """Represents an atomic or composite Work Quantum WQ = (I, F, O, Gamma)."""
    __slots__ = (
        'wq_id', 'inputs', 'op', 'output', 'constants',
        'resource_type', 'cost', 'signature', 'execution_order',
        'dependency_depth', 'memory_effect', 'gamma'
    )

    def __init__(
        self,
        wq_id: str,
        inputs: List[Value],
        op: OpType,
        output: Value,
        constants: Optional[List[Any]] = None,
        resource_type: ResourceType = ResourceType.ALU,
        cost: Optional[int] = None,
        execution_order: int = 0,
        dependency_depth: int = 0,
        memory_effect: Optional[Dict[str, Any]] = None,
        extra_gamma: Optional[Dict[str, Any]] = None
    ):
        self.wq_id = wq_id
        self.inputs = inputs
        self.op = op
        self.output = output
        self.constants = constants or []
        self.resource_type = resource_type
        self.cost = cost if cost is not None else get_default_canonical_cost(op)
        self.execution_order = execution_order
        self.dependency_depth = dependency_depth
        self.memory_effect = memory_effect

        # Compute deterministic semantic signature
        self.signature = compute_semantic_signature(
            op=self.op,
            inputs=self.inputs,
            constants=self.constants,
            data_type=self.output.data_type,
            bit_width=self.output.bit_width
        )

        # Gamma encapsulates execution metadata and applicability constraints
        self.gamma = {
            "resource_type": self.resource_type.value,
            "cost": self.cost,
            "execution_order": self.execution_order,
            "dependency_depth": self.dependency_depth,
            "memory_effect": self.memory_effect,
            **(extra_gamma or {})
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "wq_id": self.wq_id,
            "I": [v.to_dict() for v in self.inputs],
            "F": self.op.value,
            "O": self.output.to_dict(),
            "Gamma": {
                **self.gamma,
                "signature": self.signature,
                "constants": [str(c) for c in self.constants]
            }
        }

    def __repr__(self) -> str:
        return f"WorkQuantum({self.wq_id}, op={self.op.value}, out={self.output.val_id})"
