"""Tests for Stage 19 ESEG Graph construction and hash-consing.
"""

import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from stage19_eseg.graph import ESEGraph, Node, MASK32


def test_graph_hash_consing_deduplication():
    graph = ESEGraph()
    x = graph.add_input("x")
    y = graph.add_input("y")
    
    # Add op twice
    op1 = graph.add_op("ADD", (x, y))
    op2 = graph.add_op("ADD", (x, y))
    assert op1 == op2, "Hash-consing must return the same node ID for identical expressions"


def test_graph_commutative_normalization():
    graph = ESEGraph()
    x = graph.add_input("x")
    y = graph.add_input("y")
    
    # Commutative: ADD(x, y) should equal ADD(y, x)
    op1 = graph.add_op("ADD", (x, y))
    op2 = graph.add_op("ADD", (y, x))
    assert op1 == op2, "Commutative operator must normalize argument order"
    
    # XOR is commutative
    xor1 = graph.add_op("XOR", (x, y))
    xor2 = graph.add_op("XOR", (y, x))
    assert xor1 == xor2


def test_graph_constant_folding():
    graph = ESEGraph()
    c1 = graph.add_const(10)
    c2 = graph.add_const(20)
    
    # 10 + 20 should immediately fold to CONST(30)
    res = graph.add_op("ADD", (c1, c2))
    assert graph.nodes[res].is_const()
    assert graph.nodes[res].args[0] == 30


def test_graph_topological_sort():
    graph = ESEGraph()
    x = graph.add_input("x")
    c1 = graph.add_const(5)
    t1 = graph.add_op("ADD", (x, c1))
    t2 = graph.add_op("MUL", (t1, c1))
    graph.mark_output(t2)
    
    order = graph.topological_sort()
    assert order.index(x) < order.index(t1)
    assert order.index(c1) < order.index(t1)
    assert order.index(t1) < order.index(t2)
