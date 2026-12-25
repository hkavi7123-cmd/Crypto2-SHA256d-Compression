"""Stage 19: Exact Shared Execution Graph (ESEG) Execution Engine.

Executes topologically ordered ESEGraph nodes such that each shared node
is evaluated EXACTLY ONCE.
Maintains strict, itemized physical accounting across:
- C_discovery
- C_construction
- C_shared_execution
- C_reconstruction
- C_verification
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Any, Optional
from stage19_eseg.graph import ESEGraph, Node, MASK32


@dataclass
class ESEGCostLedger:
    """Strict 5-part physical computational accounting ledger."""
    discovery_ops: int = 0
    construction_ops: int = 0
    shared_execution_ops: int = 0
    reconstruction_ops: int = 0
    verification_ops: int = 0

    @property
    def total_physical_ops(self) -> int:
        return (self.discovery_ops + self.construction_ops +
                self.shared_execution_ops + self.reconstruction_ops +
                self.verification_ops)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "discovery_ops": self.discovery_ops,
            "construction_ops": self.construction_ops,
            "shared_execution_ops": self.shared_execution_ops,
            "reconstruction_ops": self.reconstruction_ops,
            "verification_ops": self.verification_ops,
            "total_physical_ops": self.total_physical_ops
        }


class ESEGExecutor:
    """Executes a shared DAG with single-pass node evaluation and zero redundant work."""
    def __init__(self, graph: ESEGraph, ledger: Optional[ESEGCostLedger] = None):
        self.graph = graph
        self.ledger = ledger if ledger is not None else ESEGCostLedger()
        self.topo_order: List[int] = self.graph.topological_sort()

    def set_inputs(self, input_values: Dict[int, int]):
        """Binds input values to input nodes."""
        for nid, val in input_values.items():
            if nid in self.graph.nodes:
                self.graph.nodes[nid].value = val & MASK32

    def execute(self) -> Dict[int, int]:
        """Evaluates all required nodes in topological order.
        Each node is evaluated at most once.
        Returns mapping from output node IDs to their computed values.
        """
        for nid in self.topo_order:
            node = self.graph.nodes[nid]
            if node.value is not None:
                # Already computed (or input/const)
                continue

            # Gather argument values
            arg_vals = tuple(self.graph.nodes[arg].value for arg in node.args)
            assert all(v is not None for v in arg_vals), f"Uncomputed dependency for node {nid}"

            # Evaluate operation
            node.value = self.graph._evaluate_op(node.op, arg_vals)
            self.ledger.shared_execution_ops += node.cost

        # Collect outputs
        outputs = {out_id: self.graph.nodes[out_id].value for out_id in self.graph.outputs}
        return outputs

    def reset_values(self):
        """Clears cached values to allow re-execution with new inputs if needed."""
        for node in self.graph.nodes.values():
            if not node.is_const():
                node.value = None
