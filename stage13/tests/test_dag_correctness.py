"""Tests for Computation DAG Node and Graph Operations."""

import unittest
from stage13.src.dag.dag_node import DAGNode, OpType
from stage13.src.dag.computation_dag import ComputationDAG
from stage13.src.dag.dag_optimizer import DAGOptimizer


class TestDAGCorrectness(unittest.TestCase):

    def test_cse_identical_nodes(self):
        dag = ComputationDAG()
        c1 = dag.get_or_create_const(42)
        c2 = dag.get_or_create_const(42)
        self.assertEqual(c1, c2, "Identical constants must return identical node ID")

        # Commutative canonicalization: ADD(c1, c3) == ADD(c3, c1)
        c3 = dag.get_or_create_const(10)
        add1 = dag.add_node(OpType.ADD, (c1, c3))
        add2 = dag.add_node(OpType.ADD, (c3, c1))
        self.assertEqual(add1, add2, "Commutative ADD must canonicalize and merge")

    def test_constant_propagation(self):
        dag = ComputationDAG()
        c1 = dag.get_or_create_const(100)
        c2 = dag.get_or_create_const(200)
        add = dag.add_node(OpType.ADD, (c1, c2))
        dag.register_output(add)

        opt = DAGOptimizer(dag).optimize()
        self.assertEqual(opt.size(), 1)
        out_node = opt.nodes[opt.output_nodes[0]]
        self.assertTrue(out_node.is_const)
        self.assertEqual(out_node.const_value, 300)

    def test_neutral_element_simplifications(self):
        dag = ComputationDAG()
        x = dag.get_or_create_input("x")
        zero = dag.get_or_create_const(0)
        add = dag.add_node(OpType.ADD, (x, zero))
        dag.register_output(add)

        opt = DAGOptimizer(dag).optimize()
        out_node = opt.nodes[opt.output_nodes[0]]
        # x + 0 simplifies to x
        self.assertEqual(out_node.op, OpType.INPUT)
        self.assertEqual(out_node.aux, "x")

    def test_dead_node_elimination(self):
        dag = ComputationDAG()
        c1 = dag.get_or_create_const(10)
        c2 = dag.get_or_create_const(20)
        dead = dag.add_node(OpType.XOR, (c1, c2))  # Not registered as output

        live_in = dag.get_or_create_input("live")
        dag.register_output(live_in)

        opt = DAGOptimizer(dag).optimize()
        # dead node should be removed
        for n in opt.nodes.values():
            self.assertNotEqual(n.op, OpType.XOR)


if __name__ == '__main__':
    unittest.main()
