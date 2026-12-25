"""Deterministic execution trace generation for ENTROPY-IR."""

from typing import List, Dict, Any, Optional
from entropy.operations import OpType, get_default_canonical_cost
from entropy.values import Value
from entropy.resources import ResourceType
from entropy.work_quantum import WorkQuantum
from entropy.dag import WorkDAG


class TraceEvent:
    __slots__ = (
        'order', 'wq_id', 'op', 'inputs', 'output',
        'constants', 'resource', 'cost', 'signature',
        'dependencies', 'memory_effect'
    )

    def __init__(
        self,
        order: int,
        wq_id: str,
        op: OpType,
        inputs: List[Value],
        output: Value,
        constants: List[Any],
        resource: ResourceType,
        cost: int,
        signature: str,
        dependencies: List[str],
        memory_effect: Optional[Dict[str, Any]] = None
    ):
        self.order = order
        self.wq_id = wq_id
        self.op = op
        self.inputs = inputs
        self.output = output
        self.constants = constants
        self.resource = resource
        self.cost = cost
        self.signature = signature
        self.dependencies = dependencies
        self.memory_effect = memory_effect

    def to_dict(self) -> Dict[str, Any]:
        return {
            "order": self.order,
            "wq_id": self.wq_id,
            "op": self.op.value,
            "inputs": [v.to_dict() for v in self.inputs],
            "output": self.output.to_dict(),
            "constants": [str(c) for c in self.constants],
            "resource": self.resource.value,
            "cost": self.cost,
            "signature": self.signature,
            "dependencies": self.dependencies,
            "memory_effect": self.memory_effect
        }


class ExecutionTrace:
    """Stores a deterministic chronological sequence of computation trace events."""
    def __init__(self, name: str = "execution_trace"):
        self.name = name
        self.events: List[TraceEvent] = []
        self._next_wq_idx = 1
        self._next_val_idx = 1

    def create_value(
        self,
        concrete_val: Any,
        data_type: str = "UINT32",
        bit_width: int = 32,
        producer_op_id: Optional[str] = None
    ) -> Value:
        val_id = f"{self.name}.V.{self._next_val_idx:08d}"
        self._next_val_idx += 1
        return Value(val_id, data_type, bit_width, concrete_val, producer_op_id)

    def emit_instruction(
        self,
        op: OpType,
        inputs: List[Value],
        output_concrete: Any,
        constants: Optional[List[Any]] = None,
        resource: ResourceType = ResourceType.ALU,
        custom_cost: Optional[int] = None,
        memory_effect: Optional[Dict[str, Any]] = None
    ) -> WorkQuantum:
        """Records an atomic step, assigns deterministic IDs, and emits a WorkQuantum."""
        order = len(self.events) + 1
        wq_id = f"{self.name}.WQ.{self._next_wq_idx:08d}"
        self._next_wq_idx += 1

        cost = custom_cost if custom_cost is not None else get_default_canonical_cost(op)
        consts = constants or []

        # Find data dependencies from inputs
        deps = [v.producer_op_id for v in inputs if v.producer_op_id is not None]

        # Calculate dependency depth
        # For simplicity, depth is 1 + max dependency depth if known
        depth = 1

        out_val = self.create_value(output_concrete, producer_op_id=wq_id)

        wq = WorkQuantum(
            wq_id=wq_id,
            inputs=inputs,
            op=op,
            output=out_val,
            constants=consts,
            resource_type=resource,
            cost=cost,
            execution_order=order,
            dependency_depth=depth,
            memory_effect=memory_effect
        )

        event = TraceEvent(
            order=order,
            wq_id=wq_id,
            op=op,
            inputs=inputs,
            output=out_val,
            constants=consts,
            resource=resource,
            cost=cost,
            signature=wq.signature,
            dependencies=deps,
            memory_effect=memory_effect
        )
        self.events.append(event)
        return wq

    def build_dag(self) -> WorkDAG:
        """Compiles trace into an exact Work-DAG."""
        dag = WorkDAG(name=self.name)
        for ev in self.events:
            wq = WorkQuantum(
                wq_id=ev.wq_id,
                inputs=ev.inputs,
                op=ev.op,
                output=ev.output,
                constants=ev.constants,
                resource_type=ev.resource,
                cost=ev.cost,
                execution_order=ev.order,
                memory_effect=ev.memory_effect
            )
            dag.add_quantum(wq)
        return dag

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "total_events": len(self.events),
            "events": [ev.to_dict() for ev in self.events]
        }
