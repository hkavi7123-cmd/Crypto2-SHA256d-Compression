"""Compiler-ready Intermediate Representation (ENTROPY-IR v2).

Rich IR nodes tracking instances, regions, dependencies, invariants, and memory scopes.
Directly converts from execution traces and interfaces with Stage 1 WorkDAG.
"""

from typing import List, Dict, Any, Optional, Set, Tuple
from enum import Enum
import json
import hashlib

from entropy.operations import OpType, get_default_canonical_cost
from entropy.resources import ResourceType
from entropy.dag import WorkDAG
from entropy.work_quantum import WorkQuantum
from entropy.values import Value
from compiler.trace.execution_tracer import ExecutionTracer, CompilerTraceEvent


class ComputationCategory(str, Enum):
    INVARIANT = "INVARIANT"                     # Invariant across all ensemble instances
    SHARED = "SHARED"                           # Shared subgraph computed once
    INSTANCE_DEPENDENT = "INSTANCE_DEPENDENT"   # Specific to a particular candidate
    CONTROL_DEPENDENT = "CONTROL_DEPENDENT"     # Governed by dynamic branch condition
    MEMORY_DEPENDENT = "MEMORY_DEPENDENT"       # Dependent on sequential memory ordering


class IRNode:
    __slots__ = (
        'node_id', 'op_type', 'input_ids', 'output_id', 'constant_data',
        'semantic_signature', 'data_type', 'shape', 'instance_id',
        'region_id', 'dependencies', 'consumers', 'category', 'resource',
        'cost', 'concrete_val', 'metadata'
    )

    def __init__(
        self,
        node_id: str,
        op_type: OpType,
        input_ids: List[str],
        output_id: str,
        constant_data: List[Any],
        semantic_signature: str,
        data_type: str = "FLOAT64",
        shape: Tuple[int, ...] = (1,),
        instance_id: int = 0,
        region_id: str = "DEFAULT",
        dependencies: Optional[List[str]] = None,
        category: ComputationCategory = ComputationCategory.INSTANCE_DEPENDENT,
        resource: ResourceType = ResourceType.ALU,
        cost: int = 1,
        concrete_val: Any = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.node_id = node_id
        self.op_type = op_type
        self.input_ids = input_ids
        self.output_id = output_id
        self.constant_data = constant_data
        self.semantic_signature = semantic_signature
        self.data_type = data_type
        self.shape = shape
        self.instance_id = instance_id
        self.region_id = region_id
        self.dependencies = dependencies or []
        self.consumers: List[str] = []
        self.category = category
        self.resource = resource
        self.cost = cost
        self.concrete_val = concrete_val
        self.metadata = metadata or {}

    def is_invariant(self) -> bool:
        return self.category == ComputationCategory.INVARIANT

    def is_shared(self) -> bool:
        return self.category in (ComputationCategory.INVARIANT, ComputationCategory.SHARED)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "op_type": self.op_type.value,
            "input_ids": self.input_ids,
            "output_id": self.output_id,
            "constant_data": [str(c) for c in self.constant_data],
            "semantic_signature": self.semantic_signature,
            "data_type": self.data_type,
            "shape": list(self.shape),
            "instance_id": self.instance_id,
            "region_id": self.region_id,
            "dependencies": self.dependencies,
            "consumers": self.consumers,
            "category": self.category.value,
            "resource": self.resource.value,
            "cost": self.cost,
            "concrete_val": str(self.concrete_val) if self.concrete_val is not None else None,
            "metadata": self.metadata
        }


class IRProgram:
    """Complete computational graph composed of IRNodes across ensemble instances."""
    def __init__(self, name: str = "compiler_ir_program"):
        self.name = name
        self.nodes: Dict[str, IRNode] = {}
        self.val_producers: Dict[str, str] = {}  # val_id -> node_id
        self.val_data: Dict[str, Any] = {}       # val_id -> concrete value
        self.val_names: Dict[str, str] = {}      # val_id -> semantic name
        self.instances: Set[int] = set()
        self.signature_index: Dict[str, List[str]] = {}

    def add_node(self, node: IRNode) -> None:
        self.nodes[node.node_id] = node
        self.val_producers[node.output_id] = node.node_id
        if node.concrete_val is not None:
            self.val_data[node.output_id] = node.concrete_val
        self.instances.add(node.instance_id)

        # Update signature index
        sig = node.semantic_signature
        if sig not in self.signature_index:
            self.signature_index[sig] = []
        self.signature_index[sig].append(node.node_id)

        # Update consumer lists on producer nodes
        for inp_val in node.input_ids:
            if inp_val in self.val_producers:
                prod_id = self.val_producers[inp_val]
                if prod_id in self.nodes:
                    if node.node_id not in self.nodes[prod_id].consumers:
                        self.nodes[prod_id].consumers.append(node.node_id)

    @classmethod
    def from_tracer(cls, tracer: ExecutionTracer, program_name: Optional[str] = None) -> 'IRProgram':
        """Constructs an IRProgram directly from an ExecutionTracer."""
        prog = cls(name=program_name or tracer.trace_name)

        # Copy over concrete input values and semantic names
        for val_id, val in tracer._val_map.items():
            prog.val_data[val_id] = val
        prog.val_names = dict(tracer._val_names)

        for ev in tracer.events:
            # Determine initial category
            category = ComputationCategory.INSTANCE_DEPENDENT
            if ev.control_deps:
                category = ComputationCategory.CONTROL_DEPENDENT
            elif ev.reads or ev.writes:
                category = ComputationCategory.MEMORY_DEPENDENT

            ir_node = IRNode(
                node_id=ev.op_id,
                op_type=ev.op_type,
                input_ids=ev.input_val_ids,
                output_id=ev.output_val_id,
                constant_data=ev.constants,
                semantic_signature=ev.signature,
                instance_id=ev.instance_id,
                region_id=ev.region_id,
                dependencies=ev.dependencies,
                category=category,
                resource=ev.resource,
                cost=ev.cost,
                concrete_val=ev.concrete_output
            )
            prog.add_node(ir_node)

        return prog

    def topological_order(self) -> List[str]:
        """Returns node IDs in topologically sorted execution order."""
        visited: Set[str] = set()
        order: List[str] = []

        def dfs(node_id: str):
            visited.add(node_id)
            node = self.nodes.get(node_id)
            if not node:
                return
            for dep in node.dependencies:
                if dep in self.nodes and dep not in visited:
                    dfs(dep)
            order.append(node_id)

        for n_id in sorted(self.nodes.keys()):
            if n_id not in visited:
                dfs(n_id)

        return order

    def to_work_dag(self) -> WorkDAG:
        """Converts IRProgram to Stage 1 WorkDAG for compatibility."""
        dag = WorkDAG(name=self.name)
        for order_idx, node_id in enumerate(self.topological_order(), start=1):
            node = self.nodes[node_id]
            inputs = [
                Value(val_id=inp, data_type=node.data_type, concrete_value=self.val_data.get(inp))
                for inp in node.input_ids
            ]
            output = Value(val_id=node.output_id, data_type=node.data_type, concrete_value=node.concrete_val, producer_op_id=node.node_id)
            wq = WorkQuantum(
                wq_id=node.node_id,
                inputs=inputs,
                op=node.op_type,
                output=output,
                constants=node.constant_data,
                resource_type=node.resource,
                cost=node.cost,
                execution_order=order_idx
            )
            dag.add_quantum(wq)
        return dag

    def total_cost(self) -> int:
        return sum(node.cost for node in self.nodes.values())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "total_nodes": len(self.nodes),
            "total_instances": len(self.instances),
            "nodes": {k: v.to_dict() for k, v in self.nodes.items()}
        }
