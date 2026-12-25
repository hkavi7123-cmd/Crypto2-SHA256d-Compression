"""Exact Work-DAG G = (V, E) representation for ENTROPY-IR."""

from typing import Dict, List, Tuple, Set, Optional, Any
from entropy.work_quantum import WorkQuantum
from entropy.values import Value


class WorkDAG:
    """Exact computational graph preserving data, memory, and control dependencies."""
    def __init__(self, name: str = "default_dag"):
        self.name = name
        self.quantums: Dict[str, WorkQuantum] = {}
        self.values: Dict[str, Value] = {}
        self.edges: List[Tuple[str, str]] = []  # (producer_wq_id, consumer_wq_id)
        self.memory_edges: List[Tuple[str, str]] = []  # Sequential memory dependencies
        self.signature_index: Dict[str, List[str]] = {}  # signature -> [wq_ids]

    def add_value(self, val: Value) -> None:
        self.values[val.val_id] = val

    def add_quantum(self, wq: WorkQuantum) -> None:
        """Adds a Work Quantum node and connects data and memory edges."""
        self.quantums[wq.wq_id] = wq
        self.add_value(wq.output)

        # Register data dependencies
        for inp in wq.inputs:
            if inp.val_id not in self.values:
                self.add_value(inp)
            if inp.producer_op_id and inp.producer_op_id in self.quantums:
                self.edges.append((inp.producer_op_id, wq.wq_id))

        # Register semantic signature
        if wq.signature not in self.signature_index:
            self.signature_index[wq.signature] = []
        self.signature_index[wq.signature].append(wq.wq_id)

    def add_memory_dependency(self, prev_op_id: str, next_op_id: str) -> None:
        """Enforces strict memory read-after-write or write-after-write ordering."""
        self.memory_edges.append((prev_op_id, next_op_id))

    def node_count(self) -> int:
        return len(self.quantums)

    def edge_count(self) -> int:
        return len(self.edges) + len(self.memory_edges)

    def get_shared_subgraph_signatures(self) -> Set[str]:
        """Returns semantic signatures that appear more than once across the graph."""
        return {sig for sig, wq_list in self.signature_index.items() if len(wq_list) > 1}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "node_count": self.node_count(),
            "edge_count": self.edge_count(),
            "data_edges_count": len(self.edges),
            "memory_edges_count": len(self.memory_edges),
            "unique_signatures_count": len(self.signature_index),
            "quantums": {k: v.to_dict() for k, v in self.quantums.items()},
            "edges": self.edges,
            "memory_edges": self.memory_edges
        }
