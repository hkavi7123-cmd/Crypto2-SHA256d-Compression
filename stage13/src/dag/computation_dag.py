"""Stage 13: Computation DAG Graph Container and Evaluator."""

from typing import Dict, List, Tuple, Optional, Set, Any
from .dag_node import DAGNode, OpType


class ComputationDAG:
    """Directed Acyclic Graph storing SHA-256d computation nodes."""

    def __init__(self):
        self.nodes: Dict[int, DAGNode] = {}
        self.signature_to_id: Dict[Tuple, int] = {}
        self.next_node_id: int = 0
        self.output_nodes: List[int] = []

    def get_or_create_const(self, val: int) -> int:
        val = val & 0xFFFFFFFF
        sig = (OpType.CONST, val)
        if sig in self.signature_to_id:
            return self.signature_to_id[sig]

        nid = self.next_node_id
        self.next_node_id += 1
        node = DAGNode(nid, OpType.CONST, (), is_const=True, const_value=val)
        self.nodes[nid] = node
        self.signature_to_id[sig] = nid
        return nid

    def get_or_create_input(self, name: str) -> int:
        sig = (OpType.INPUT, name)
        if sig in self.signature_to_id:
            return self.signature_to_id[sig]

        nid = self.next_node_id
        self.next_node_id += 1
        node = DAGNode(nid, OpType.INPUT, (), aux=name, is_const=False)
        self.nodes[nid] = node
        self.signature_to_id[sig] = nid
        return nid

    def add_node(
        self,
        op: OpType,
        children: Tuple[int, ...],
        aux: Optional[Any] = None,
        is_const: bool = False,
        const_value: Optional[int] = None
    ) -> int:
        # Check canonical signature
        temp_node = DAGNode(-1, op, children, aux, is_const, const_value)
        sig = temp_node.signature()

        if sig in self.signature_to_id:
            return self.signature_to_id[sig]

        nid = self.next_node_id
        self.next_node_id += 1
        node = DAGNode(nid, op, temp_node.children, aux, is_const, const_value)
        self.nodes[nid] = node
        self.signature_to_id[sig] = nid
        return nid

    def register_output(self, node_id: int):
        self.output_nodes.append(node_id)

    def size(self) -> int:
        """Total node count in DAG."""
        return len(self.nodes)

    def count_computational_operations(self) -> int:
        """Counts exact operations according to the Stage 10 accounting model.
        CONST and INPUT nodes have 0 operation cost.
        Single logic/arithmetic nodes cost 1 op each (or macro equivalents).
        """
        ops = 0
        for node in self.nodes.values():
            if node.op in (OpType.CONST, OpType.INPUT):
                continue
            elif node.op in (OpType.AND, OpType.OR, OpType.XOR, OpType.NOT, OpType.ADD, OpType.ROTR, OpType.SHR):
                ops += 1
            elif node.op == OpType.CH:
                ops += 3  # (x & y) ^ (~x & z)
            elif node.op == OpType.MAJ:
                ops += 5  # (x & y) ^ (x & z) ^ (y & z)
        return ops

    def evaluate(self, inputs: Dict[str, int]) -> Dict[int, int]:
        """Evaluates all reachable nodes for the given input dictionary."""
        values: Dict[int, int] = {}

        def eval_node(nid: int) -> int:
            if nid in values:
                return values[nid]
            node = self.nodes[nid]
            if node.op == OpType.CONST:
                val = node.const_value
            elif node.op == OpType.INPUT:
                val = inputs[node.aux] & 0xFFFFFFFF
            elif node.op == OpType.NOT:
                val = (~eval_node(node.children[0])) & 0xFFFFFFFF
            elif node.op == OpType.AND:
                c1 = eval_node(node.children[0])
                c2 = eval_node(node.children[1])
                val = (c1 & c2) & 0xFFFFFFFF
            elif node.op == OpType.OR:
                c1 = eval_node(node.children[0])
                c2 = eval_node(node.children[1])
                val = (c1 | c2) & 0xFFFFFFFF
            elif node.op == OpType.XOR:
                c1 = eval_node(node.children[0])
                c2 = eval_node(node.children[1])
                val = (c1 ^ c2) & 0xFFFFFFFF
            elif node.op == OpType.ADD:
                c1 = eval_node(node.children[0])
                c2 = eval_node(node.children[1])
                val = (c1 + c2) & 0xFFFFFFFF
            elif node.op == OpType.ROTR:
                c = eval_node(node.children[0])
                s = node.aux
                val = ((c >> s) | (c << (32 - s))) & 0xFFFFFFFF
            elif node.op == OpType.SHR:
                c = eval_node(node.children[0])
                s = node.aux
                val = (c >> s) & 0xFFFFFFFF
            elif node.op == OpType.CH:
                x = eval_node(node.children[0])
                y = eval_node(node.children[1])
                z = eval_node(node.children[2])
                val = ((x & y) ^ (~x & z)) & 0xFFFFFFFF
            elif node.op == OpType.MAJ:
                x = eval_node(node.children[0])
                y = eval_node(node.children[1])
                z = eval_node(node.children[2])
                val = ((x & y) ^ (x & z) ^ (y & z)) & 0xFFFFFFFF
            else:
                raise ValueError(f"Unknown op {node.op}")

            values[nid] = val
            return val

        for out_id in self.output_nodes:
            eval_node(out_id)
        return values
