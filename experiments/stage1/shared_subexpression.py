"""Workload 2: Repeated Subexpression a = x + y; b = a * 3; c = a * 5."""

from typing import Dict, Any
from entropy.operations import OpType
from entropy.trace import ExecutionTrace
from entropy.ledger import MultiResourceCostLedger
from entropy.exactness import ExactnessValidator


def run_shared_subexpression(x_val: int = 10, y_val: int = 20) -> Dict[str, Any]:
    trace = ExecutionTrace("shared_subexpression")
    ledger = MultiResourceCostLedger()
    validator = ExactnessValidator()

    # Inputs x, y
    v_x = trace.create_value(x_val, "UINT32", 32)
    v_y = trace.create_value(y_val, "UINT32", 32)

    # Subexpression a = x + y (computed ONCE)
    a_val = (x_val + y_val) & 0xFFFFFFFF
    wq_a = trace.emit_instruction(OpType.ADD, [v_x, v_y], a_val)
    ledger.record_quantum(wq_a)

    # Branch 1: b = a * 3
    v_3 = trace.create_value(3, "UINT32", 32)
    b_val = (a_val * 3) & 0xFFFFFFFF
    wq_b = trace.emit_instruction(OpType.MUL, [wq_a.output, v_3], b_val)
    ledger.record_quantum(wq_b)

    # Branch 2: c = a * 5 (reuses wq_a.output without recomputing x + y)
    v_5 = trace.create_value(5, "UINT32", 32)
    c_val = (a_val * 5) & 0xFFFFFFFF
    wq_c = trace.emit_instruction(OpType.MUL, [wq_a.output, v_5], c_val)
    ledger.record_quantum(wq_c)

    # Exactness check
    validator.verify_pair((x_val + y_val) * 3, b_val)
    validator.verify_pair((x_val + y_val) * 5, c_val)

    dag = trace.build_dag()

    return {
        "workload": "Workload 2 — Repeated Subexpression",
        "inputs": {"x": x_val, "y": y_val},
        "outputs": {"b": b_val, "c": c_val},
        "exact": validator.is_exact(),
        "dag_nodes": dag.node_count(),
        "dag_edges": dag.edge_count(),
        "subexpression_reused": wq_a.output.val_id,
        "shared_work_ops": 1,  # x + y is shared
        "total_alu_ops": ledger.resource_totals.alu,
        "accounting": ledger.compute_set_union_accounting()
    }


if __name__ == "__main__":
    res = run_shared_subexpression()
    print("Workload 2 Results:")
    print(f"  Exact: {res['exact']}")
    print(f"  DAG nodes: {res['dag_nodes']}, edges: {res['dag_edges']}")
    print(f"  Total ALU ops: {res['total_alu_ops']}")
