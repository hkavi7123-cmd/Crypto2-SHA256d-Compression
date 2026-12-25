"""Stage 13: Exact DAG Optimizer.

Implements the 5 mandated safe optimizations:
1. Common-subexpression elimination (CSE)
2. Constant propagation
3. Dead-node elimination
4. Canonicalization of commutative operands
5. Identical rotation/shift simplification
"""

from typing import Dict, List, Set, Tuple, Optional
from .dag_node import DAGNode, OpType
from .computation_dag import ComputationDAG
from ..baseline.baseline_sha256d import rotr, shr, ch, maj


class DAGOptimizer:
    """Performs exact, semantics-preserving optimization passes on a ComputationDAG."""

    def __init__(self, dag: ComputationDAG):
        self.src_dag = dag

    def optimize(self) -> ComputationDAG:
        """Executes the complete optimization pipeline and returns a compact optimized DAG."""
        # 1. Topological order traversal for constant propagation and algebraic folding
        # 2. Canonicalization and CSE in a new target DAG
        # 3. Dead-node elimination via output reachability

        opt_dag = ComputationDAG()
        # Mapping from old node_id to new node_id in opt_dag
        node_map: Dict[int, int] = {}

        # Sort nodes topologically (node_ids are generated in topological order by construction)
        sorted_ids = sorted(self.src_dag.nodes.keys())

        for old_id in sorted_ids:
            old_node = self.src_dag.nodes[old_id]

            if old_node.op == OpType.CONST:
                new_id = opt_dag.get_or_create_const(old_node.const_value)
                node_map[old_id] = new_id
                continue

            if old_node.op == OpType.INPUT:
                new_id = opt_dag.get_or_create_input(old_node.aux)
                node_map[old_id] = new_id
                continue

            # Map children to new IDs
            new_children = tuple(node_map[c] for c in old_node.children)

            # Check if all children are constant -> Constant Propagation
            children_nodes = [opt_dag.nodes[c] for c in new_children]
            all_const = all(c.is_const for c in children_nodes)

            if all_const:
                c_vals = [c.const_value for c in children_nodes]
                folded_val = self._evaluate_const_op(old_node.op, c_vals, old_node.aux)
                new_id = opt_dag.get_or_create_const(folded_val)
                node_map[old_id] = new_id
                continue

            # Algebraic Simplification with neutral elements
            simplified_id = self._simplify_algebraic(opt_dag, old_node.op, new_children, old_node.aux)
            if simplified_id is not None:
                node_map[old_id] = simplified_id
                continue

            # Add node with canonical signature (CSE handled automatically in add_node)
            new_id = opt_dag.add_node(old_node.op, new_children, old_node.aux)
            node_map[old_id] = new_id

        # Map outputs and perform Dead-Node Elimination
        for old_out in self.src_dag.output_nodes:
            if old_out in node_map:
                opt_dag.register_output(node_map[old_out])

        final_dag = self._dead_node_elimination(opt_dag)
        return final_dag

    def _evaluate_const_op(self, op: OpType, vals: List[int], aux: Any) -> int:
        """Folds operations on constant operands into exact 32-bit results."""
        if op == OpType.NOT:
            return (~vals[0]) & 0xFFFFFFFF
        elif op == OpType.AND:
            return (vals[0] & vals[1]) & 0xFFFFFFFF
        elif op == OpType.OR:
            return (vals[0] | vals[1]) & 0xFFFFFFFF
        elif op == OpType.XOR:
            return (vals[0] ^ vals[1]) & 0xFFFFFFFF
        elif op == OpType.ADD:
            return (vals[0] + vals[1]) & 0xFFFFFFFF
        elif op == OpType.ROTR:
            return rotr(vals[0], aux)
        elif op == OpType.SHR:
            return shr(vals[0], aux)
        elif op == OpType.CH:
            return ch(vals[0], vals[1], vals[2])
        elif op == OpType.MAJ:
            return maj(vals[0], vals[1], vals[2])
        raise ValueError(f"Unsupported constant folding for {op}")

    def _simplify_algebraic(
        self,
        dag: ComputationDAG,
        op: OpType,
        children: Tuple[int, ...],
        aux: Any
    ) -> Optional[int]:
        """Applies exact algebraic identities involving neutral elements."""
        n1 = dag.nodes[children[0]]

        # Rotation/Shift by 0 simplification
        if op in (OpType.ROTR, OpType.SHR) and aux == 0:
            return children[0]

        if op == OpType.ADD and len(children) == 2:
            n2 = dag.nodes[children[1]]
            if n1.is_const and n1.const_value == 0:
                return children[1]  # 0 + x -> x
            if n2.is_const and n2.const_value == 0:
                return children[0]  # x + 0 -> x

        elif op == OpType.XOR and len(children) == 2:
            n2 = dag.nodes[children[1]]
            if n1.is_const and n1.const_value == 0:
                return children[1]  # 0 ^ x -> x
            if n2.is_const and n2.const_value == 0:
                return children[0]  # x ^ 0 -> x
            if children[0] == children[1]:
                return dag.get_or_create_const(0)  # x ^ x -> 0

        elif op == OpType.AND and len(children) == 2:
            n2 = dag.nodes[children[1]]
            if n1.is_const and n1.const_value == 0:
                return dag.get_or_create_const(0)  # 0 & x -> 0
            if n2.is_const and n2.const_value == 0:
                return dag.get_or_create_const(0)  # x & 0 -> 0
            if n1.is_const and n1.const_value == 0xFFFFFFFF:
                return children[1]  # 0xFFFFFFFF & x -> x
            if n2.is_const and n2.const_value == 0xFFFFFFFF:
                return children[0]  # x & 0xFFFFFFFF -> x
            if children[0] == children[1]:
                return children[0]  # x & x -> x

        elif op == OpType.OR and len(children) == 2:
            n2 = dag.nodes[children[1]]
            if n1.is_const and n1.const_value == 0:
                return children[1]  # 0 | x -> x
            if n2.is_const and n2.const_value == 0:
                return children[0]  # x | 0 -> x
            if n1.is_const and n1.const_value == 0xFFFFFFFF:
                return dag.get_or_create_const(0xFFFFFFFF)  # 0xFFFFFFFF | x -> 0xFFFFFFFF
            if n2.is_const and n2.const_value == 0xFFFFFFFF:
                return dag.get_or_create_const(0xFFFFFFFF)  # x | 0xFFFFFFFF -> 0xFFFFFFFF
            if children[0] == children[1]:
                return children[0]  # x | x -> x

        return None

    def _dead_node_elimination(self, dag: ComputationDAG) -> ComputationDAG:
        """Retains only nodes reachable from output_nodes."""
        reachable: Set[int] = set()
        stack = list(dag.output_nodes)

        while stack:
            nid = stack.pop()
            if nid in reachable:
                continue
            reachable.add(nid)
            node = dag.nodes[nid]
            for child_id in node.children:
                if child_id not in reachable:
                    stack.append(child_id)

        clean_dag = ComputationDAG()
        id_remap: Dict[int, int] = {}

        # Re-insert reachable nodes in topological order
        sorted_reachable = sorted(reachable)
        for old_id in sorted_reachable:
            old_node = dag.nodes[old_id]
            new_children = tuple(id_remap[c] for c in old_node.children)
            if old_node.op == OpType.CONST:
                new_id = clean_dag.get_or_create_const(old_node.const_value)
            elif old_node.op == OpType.INPUT:
                new_id = clean_dag.get_or_create_input(old_node.aux)
            else:
                new_id = clean_dag.add_node(
                    old_node.op,
                    new_children,
                    aux=old_node.aux,
                    is_const=old_node.is_const,
                    const_value=old_node.const_value
                )
            id_remap[old_id] = new_id

        for out_id in dag.output_nodes:
            clean_dag.register_output(id_remap[out_id])

        return clean_dag
