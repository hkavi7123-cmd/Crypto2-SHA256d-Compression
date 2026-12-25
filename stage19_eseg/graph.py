"""Stage 19: Exact Shared Execution Graph (ESEG) Data Structures.

Provides a formal Directed Acyclic Computation Graph (DAG) with:
- Canonical hash-consing (subexpression deduplication)
- Commutative normalization
- Constant folding
- Strict 32-bit modular arithmetic
- Topological ordering for single-pass shared execution
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Tuple, List, Set, Optional, Any

MASK32 = 0xFFFFFFFF

# Commutative operators that can be canonically ordered
COMMUTATIVE_OPS = frozenset({"ADD", "MUL", "XOR", "AND", "OR"})


def rotr32(x: int, n: int) -> int:
    n %= 32
    return ((x >> n) | ((x << (32 - n)) & MASK32)) & MASK32


def rotl32(x: int, n: int) -> int:
    n %= 32
    return (((x << n) & MASK32) | (x >> (32 - n))) & MASK32


@dataclass
class Node:
    """A node in the Exact Shared Execution Graph."""
    id: int
    op: str                    # 'INPUT', 'CONST', 'ADD', 'XOR', etc.
    args: Tuple[int, ...]      # operand node IDs (or value for CONST, name for INPUT)
    cost: int = 1              # physical computational operations
    value: Optional[int] = None # evaluated result

    def is_const(self) -> bool:
        return self.op == "CONST"

    def is_input(self) -> bool:
        return self.op == "INPUT"


class ESEGraph:
    """Directed Acyclic Computation Graph with hash-consing deduplication."""
    def __init__(self):
        self.nodes: Dict[int, Node] = {}
        self.hash_cons_table: Dict[Tuple[str, Tuple], int] = {}
        self.const_table: Dict[int, int] = {}
        self.input_table: Dict[str, int] = {}
        self.inputs: List[int] = []
        self.outputs: List[int] = []
        self._next_id: int = 0

    def add_input(self, name: str) -> int:
        """Adds or retrieves an input node by unique variable name."""
        if name in self.input_table:
            return self.input_table[name]
        node_id = self._next_id
        self._next_id += 1
        node = Node(id=node_id, op="INPUT", args=(), cost=0)
        self.nodes[node_id] = node
        self.input_table[name] = node_id
        self.inputs.append(node_id)
        return node_id

    def add_const(self, val: int) -> int:
        """Adds or retrieves a 32-bit constant node."""
        val &= MASK32
        if val in self.const_table:
            return self.const_table[val]
        node_id = self._next_id
        self._next_id += 1
        node = Node(id=node_id, op="CONST", args=(val,), cost=0, value=val)
        self.nodes[node_id] = node
        self.const_table[val] = node_id
        return node_id

    def add_op(self, op: str, args: Tuple[int, ...], cost: int = 1) -> int:
        """Adds an operation node with commutative normalization, constant folding, and hash-consing."""
        # 1. Commutative normalization: sort args by node ID if op is commutative
        normalized_args = args
        if op in COMMUTATIVE_OPS and len(args) == 2:
            normalized_args = (min(args[0], args[1]), max(args[0], args[1]))

        # 2. Constant folding: if all args are CONST, evaluate immediately
        all_const = all(self.nodes[a].is_const() for a in normalized_args)
        if all_const:
            folded_val = self._evaluate_op(op, tuple(self.nodes[a].args[0] for a in normalized_args))
            return self.add_const(folded_val)

        # 3. Canonical Hash-Consing: if identical (op, normalized_args) exists, reuse it!
        key = (op, normalized_args)
        if key in self.hash_cons_table:
            return self.hash_cons_table[key]

        # 4. Create new operation node
        node_id = self._next_id
        self._next_id += 1
        node = Node(id=node_id, op=op, args=normalized_args, cost=cost)
        self.nodes[node_id] = node
        self.hash_cons_table[key] = node_id
        return node_id

    def mark_output(self, node_id: int):
        """Marks a node as an external output of the computation family."""
        self.outputs.append(node_id)

    def size(self) -> int:
        """Total node count."""
        return len(self.nodes)

    def op_node_count(self) -> int:
        """Count of non-input, non-constant operation nodes."""
        return sum(1 for n in self.nodes.values() if not n.is_input() and not n.is_const())

    def total_graph_operations(self) -> int:
        """Sum of operation costs across all unique nodes in the graph."""
        return sum(n.cost for n in self.nodes.values() if not n.is_input() and not n.is_const())

    def topological_sort(self) -> List[int]:
        """Returns node IDs in valid dependency evaluation order.
        Since nodes can only reference existing nodes, sorted keys are topologically valid.
        """
        return sorted(self.nodes.keys())

    def _evaluate_op(self, op: str, arg_vals: Tuple[int, ...]) -> int:
        """Pure evaluation of an operation given input integer values."""
        if op == "ADD":
            return (arg_vals[0] + arg_vals[1]) & MASK32
        elif op == "SUB":
            return (arg_vals[0] - arg_vals[1]) & MASK32
        elif op == "MUL":
            return (arg_vals[0] * arg_vals[1]) & MASK32
        elif op == "XOR":
            return (arg_vals[0] ^ arg_vals[1]) & MASK32
        elif op == "AND":
            return (arg_vals[0] & arg_vals[1]) & MASK32
        elif op == "OR":
            return (arg_vals[0] | arg_vals[1]) & MASK32
        elif op == "NOT":
            return (~arg_vals[0]) & MASK32
        elif op == "ROTR":
            return rotr32(arg_vals[0], arg_vals[1])
        elif op == "ROTL":
            return rotl32(arg_vals[0], arg_vals[1])
        elif op == "SHR":
            return (arg_vals[0] >> arg_vals[1]) & MASK32
        elif op == "SHL":
            return (arg_vals[0] << arg_vals[1]) & MASK32
        else:
            raise ValueError(f"Unknown operation: {op}")
