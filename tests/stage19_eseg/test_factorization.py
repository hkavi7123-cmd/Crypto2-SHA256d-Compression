"""Tests for Stage 19 ESEG Factorization and Algebraic Normalization.
"""

import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from stage19_eseg.graph import ESEGraph, MASK32
from stage19_eseg.factorization import AlgebraicNormalizer, CrossOutputFactorizer
from stage19_eseg.discovery import SubexpressionDiscovery


def test_algebraic_identity_normalization():
    graph = ESEGraph()
    normalizer = AlgebraicNormalizer(graph)
    
    x = graph.add_input("x")
    c0 = graph.add_const(0)
    c1 = graph.add_const(1)
    
    # x + 0 simplifies to x
    simp_add = normalizer.simplify_identities("ADD", x, c0)
    assert simp_add == x
    
    # x ^ 0 simplifies to x
    simp_xor = normalizer.simplify_identities("XOR", x, c0)
    assert simp_xor == x
    
    # x * 1 simplifies to x
    simp_mul = normalizer.simplify_identities("MUL", x, c1)
    assert simp_mul == x
    
    # x * 0 simplifies to 0
    simp_mul0 = normalizer.simplify_identities("MUL", x, c0)
    assert graph.nodes[simp_mul0].is_const()
    assert graph.nodes[simp_mul0].args[0] == 0


def test_cross_output_factorization():
    graph = ESEGraph()
    factorizer = CrossOutputFactorizer(graph)
    
    a = graph.add_input("A")
    b = graph.add_input("B")
    c1 = graph.add_const(1)
    c2 = graph.add_const(2)
    c3 = graph.add_const(3)
    
    # Family: Y1 = (A+B)+1, Y2 = (A+B)+2, Y3 = (A+B)+3
    expressions = [
        (a, b, c1),
        (a, b, c2),
        (a, b, c3)
    ]
    
    t_node, outputs = factorizer.factor_common_pairs(expressions)
    assert t_node >= 0
    assert len(outputs) == 3
    # Check that T is shared as operand in all 3 outputs
    for y in outputs:
        node = graph.nodes[y]
        assert t_node in node.args


def test_subexpression_discovery_sharing():
    graph = ESEGraph()
    a = graph.add_input("a")
    b = graph.add_const(10)
    t = graph.add_op("ADD", (a, b))
    
    # Two outputs reuse t
    y1 = graph.add_op("MUL", (t, graph.add_const(2)))
    y2 = graph.add_op("MUL", (t, graph.add_const(3)))
    graph.mark_output(y1)
    graph.mark_output(y2)
    
    discovery = SubexpressionDiscovery(graph)
    analysis = discovery.analyze_sharing()
    assert analysis["shared_op_nodes"] >= 1
