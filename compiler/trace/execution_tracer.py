"""Deterministic execution tracing engine for the Computational Compression Compiler.

Captures atomic operations, operand values, constants, dependencies, instance IDs,
region/loop scopes, memory reads/writes, and control dependencies deterministically.
"""

from typing import List, Dict, Any, Optional, Set, Tuple
import hashlib
import json

from entropy.operations import OpType, get_default_canonical_cost
from entropy.values import Value
from entropy.resources import ResourceType


class CompilerTraceEvent:
    __slots__ = (
        'order', 'op_id', 'op_type', 'input_val_ids', 'output_val_id',
        'concrete_output', 'constants', 'resource', 'cost', 'signature',
        'dependencies', 'instance_id', 'region_id', 'reads', 'writes',
        'control_deps', 'source_loc'
    )

    def __init__(
        self,
        order: int,
        op_id: str,
        op_type: OpType,
        input_val_ids: List[str],
        output_val_id: str,
        concrete_output: Any,
        constants: List[Any],
        resource: ResourceType,
        cost: int,
        signature: str,
        dependencies: List[str],
        instance_id: int = 0,
        region_id: str = "DEFAULT",
        reads: Optional[List[str]] = None,
        writes: Optional[List[str]] = None,
        control_deps: Optional[List[str]] = None,
        source_loc: Optional[str] = None
    ):
        self.order = order
        self.op_id = op_id
        self.op_type = op_type
        self.input_val_ids = input_val_ids
        self.output_val_id = output_val_id
        self.concrete_output = concrete_output
        self.constants = constants
        self.resource = resource
        self.cost = cost
        self.signature = signature
        self.dependencies = dependencies
        self.instance_id = instance_id
        self.region_id = region_id
        self.reads = reads or []
        self.writes = writes or []
        self.control_deps = control_deps or []
        self.source_loc = source_loc

    def to_dict(self) -> Dict[str, Any]:
        return {
            "order": self.order,
            "op_id": self.op_id,
            "op_type": self.op_type.value,
            "input_val_ids": self.input_val_ids,
            "output_val_id": self.output_val_id,
            "concrete_output": str(self.concrete_output),
            "constants": [str(c) for c in self.constants],
            "resource": self.resource.value,
            "cost": self.cost,
            "signature": self.signature,
            "dependencies": self.dependencies,
            "instance_id": self.instance_id,
            "region_id": self.region_id,
            "reads": self.reads,
            "writes": self.writes,
            "control_deps": self.control_deps,
            "source_loc": self.source_loc
        }


class ExecutionTracer:
    """
    Deterministic execution tracer that logs computations with zero dependency
    on host memory addresses, timestamps, or hash seed randomization.
    """
    def __init__(self, trace_name: str = "compiler_trace"):
        self.trace_name = trace_name
        self.events: List[CompilerTraceEvent] = []
        self._val_counter = 0
        self._op_counter = 0
        self._val_map: Dict[str, Any] = {}
        self._val_names: Dict[str, str] = {}
        self._producer_map: Dict[str, str] = {}  # val_id -> op_id
        self._current_instance_id = 0
        self._current_region_id = "DEFAULT"

    def set_context(self, instance_id: int, region_id: str = "DEFAULT") -> None:
        """Sets current execution context."""
        self._current_instance_id = instance_id
        self._current_region_id = region_id

    def create_input_value(self, name: str, concrete_val: Any) -> str:
        """Registers a named input value deterministically."""
        self._val_counter += 1
        val_id = f"VAL.{self.trace_name}.INP.{self._current_instance_id}.{name}.{self._val_counter:06d}"
        self._val_map[val_id] = concrete_val
        self._val_names[val_id] = name
        return val_id

    def create_constant(self, concrete_val: Any) -> Tuple[str, Any]:
        """Registers a compile-time constant."""
        self._val_counter += 1
        val_id = f"VAL.{self.trace_name}.CONST.{self._val_counter:06d}"
        self._val_map[val_id] = concrete_val
        self._val_names[val_id] = f"CONST:{concrete_val}"
        return val_id, concrete_val

    def record_op(
        self,
        op_type: OpType,
        input_val_ids: List[str],
        concrete_output: Any,
        constants: Optional[List[Any]] = None,
        resource: ResourceType = ResourceType.ALU,
        custom_cost: Optional[int] = None,
        reads: Optional[List[str]] = None,
        writes: Optional[List[str]] = None,
        control_deps: Optional[List[str]] = None,
        source_loc: Optional[str] = None
    ) -> Tuple[str, str]:
        """
        Records an atomic operation event.
        Returns:
            (op_id, output_val_id)
        """
        self._op_counter += 1
        self._val_counter += 1
        order = len(self.events) + 1

        op_id = f"OP.{self.trace_name}.I{self._current_instance_id:04d}.{self._current_region_id}.{self._op_counter:06d}"
        output_val_id = f"VAL.{self.trace_name}.I{self._current_instance_id:04d}.{self._val_counter:06d}"

        self._val_map[output_val_id] = concrete_output
        self._producer_map[output_val_id] = op_id

        consts = constants or []
        cost = custom_cost if custom_cost is not None else get_default_canonical_cost(op_type)

        # Compute data dependencies (producers of input values)
        deps = [self._producer_map[vid] for vid in input_val_ids if vid in self._producer_map]

        # Deterministic semantic signature
        sig_data = {
            "op": op_type.value,
            "inputs": input_val_ids,
            "constants": [str(c) for c in consts],
            "region": self._current_region_id
        }
        sig_str = json.dumps(sig_data, sort_keys=True)
        sig = hashlib.sha256(sig_str.encode('utf-8')).hexdigest()[:16]

        event = CompilerTraceEvent(
            order=order,
            op_id=op_id,
            op_type=op_type,
            input_val_ids=input_val_ids,
            output_val_id=output_val_id,
            concrete_output=concrete_output,
            constants=consts,
            resource=resource,
            cost=cost,
            signature=sig,
            dependencies=deps,
            instance_id=self._current_instance_id,
            region_id=self._current_region_id,
            reads=reads or [],
            writes=writes or [],
            control_deps=control_deps or [],
            source_loc=source_loc
        )
        self.events.append(event)
        return op_id, output_val_id

    def get_value(self, val_id: str) -> Any:
        return self._val_map.get(val_id)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "trace_name": self.trace_name,
            "total_events": len(self.events),
            "events": [ev.to_dict() for ev in self.events]
        }
