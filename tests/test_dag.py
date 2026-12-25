"""Unit tests for WorkDAG in ENTROPY-IR."""

import sys
import os
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from entropy.dag import WorkDAG
from entropy.values import Value
from entropy.operations import OpType
from entropy.work_quantum import WorkQuantum


def test_work_dag_construction_and_edges():
    dag = WorkDAG("test_dag")
    v1 = Value("V1", "UINT32", 32, 5)
    v2 = Value("V2", "UINT32", 32, 10)
    v3 = Value("V3", "UINT32", 32, 15, producer_op_id="WQ1")

    wq1 = WorkQuantum("WQ1", [v1, v2], OpType.ADD, v3)
    dag.add_quantum(wq1)

    v4 = Value("V4", "UINT32", 32, 30, producer_op_id="WQ2")
    wq2 = WorkQuantum("WQ2", [v3, v1], OpType.MUL, v4)
    dag.add_quantum(wq2)

    assert dag.node_count() == 2
    assert ("WQ1", "WQ2") in dag.edges
    assert len(dag.signature_index) == 2


def test_work_dag_memory_dependencies():
    dag = WorkDAG("mem_dag")
    dag.add_memory_dependency("STORE_1", "LOAD_1")
    assert len(dag.memory_edges) == 1
    assert ("STORE_1", "LOAD_1") in dag.memory_edges
