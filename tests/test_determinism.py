"""Unit tests for Deterministic Trace and Identity in ENTROPY-IR."""

import sys
import os
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from experiments.stage1.stage1_runner import run_determinism_test
from entropy.trace import ExecutionTrace
from entropy.operations import OpType


def test_determinism_double_execution():
    det = run_determinism_test()
    assert det["is_deterministic"] is True
    assert det["run1_nodes"] == det["run2_nodes"]
    assert det["run1_alu"] == det["run2_alu"]


def test_trace_deterministic_event_serialization():
    trace1 = ExecutionTrace("det_test")
    v1 = trace1.create_value(10)
    wq1 = trace1.emit_instruction(OpType.ADD, [v1, v1], 20)

    trace2 = ExecutionTrace("det_test")
    v2 = trace2.create_value(10)
    wq2 = trace2.emit_instruction(OpType.ADD, [v2, v2], 20)

    assert wq1.wq_id == wq2.wq_id
    assert wq1.signature == wq2.signature
    assert trace1.to_dict() == trace2.to_dict()
