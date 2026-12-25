"""Stage 19: Common-Subexpression and Reusable Pattern Discovery.

Implements algorithms to:
- Detect exact reusable computation across multiple outputs
- Identify shared prefixes and suffixes in expression graphs
- Quantify usage frequency and determine profitability of node sharing
- Account for all discovery computational work (C_discovery)
"""

from __future__ import annotations
from typing import Dict, List, Set, Tuple, Any
from stage19_eseg.graph import ESEGraph, Node


class SubexpressionDiscovery:
    """Discovers and quantifies reusable common subexpressions in an ESEGraph."""
    def __init__(self, graph: ESEGraph):
        self.graph = graph
        self.discovery_cost_ops: int = 0

    def analyze_sharing(self) -> Dict[str, Any]:
        """Analyzes the graph to measure how many nodes are reused across multiple outputs."""
        ref_counts: Dict[int, int] = {node_id: 0 for node_id in self.graph.nodes}
        self.discovery_cost_ops += len(self.graph.nodes)

        # Count references from all nodes
        for node in self.graph.nodes.values():
            for arg in node.args:
                if isinstance(arg, int) and arg in ref_counts:
                    ref_counts[arg] += 1
                    self.discovery_cost_ops += 1

        # Count how many outputs depend on each node
        output_dependencies: Dict[int, Set[int]] = {out: set() for out in self.graph.outputs}
        
        def trace_deps(curr: int, out_id: int, visited: Set[int]):
            if curr in visited:
                return
            visited.add(curr)
            self.discovery_cost_ops += 1
            node = self.graph.nodes[curr]
            for arg in node.args:
                if isinstance(arg, int) and arg in self.graph.nodes:
                    output_dependencies[out_id].add(arg)
                    trace_deps(arg, out_id, visited)

        for out in self.graph.outputs:
            visited: Set[int] = set()
            trace_deps(out, out, visited)

        # Inverted index: node_id -> set of output_ids that use it
        node_usage_in_outputs: Dict[int, int] = {nid: 0 for nid in self.graph.nodes}
        for out_id, deps in output_dependencies.items():
            for dep in deps:
                node_usage_in_outputs[dep] += 1
                self.discovery_cost_ops += 1

        shared_nodes = sum(1 for nid, count in node_usage_in_outputs.items() 
                           if count > 1 and not self.graph.nodes[nid].is_input() and not self.graph.nodes[nid].is_const())
        
        total_op_nodes = self.graph.op_node_count()
        unshared_nodes = total_op_nodes - shared_nodes

        return {
            "total_nodes": self.graph.size(),
            "total_op_nodes": total_op_nodes,
            "shared_op_nodes": shared_nodes,
            "unshared_op_nodes": unshared_nodes,
            "sharing_percentage": (shared_nodes / max(1, total_op_nodes)) * 100.0,
            "discovery_cost_ops": self.discovery_cost_ops
        }


def find_common_prefix(traces: List[List[Any]]) -> List[Any]:
    """Finds the longest shared sequence prefix across multiple evaluation traces."""
    if not traces:
        return []
    prefix = []
    min_len = min(len(t) for t in traces)
    for i in range(min_len):
        val = traces[0][i]
        if all(t[i] == val for t in traces):
            prefix.append(val)
        else:
            break
    return prefix
