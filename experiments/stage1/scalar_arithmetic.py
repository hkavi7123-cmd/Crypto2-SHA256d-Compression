"""Workload 1: Scalar Arithmetic f(x) = (x + 7) * 3."""

from typing import Dict, Any
from entropy.operations import OpType
from entropy.trace import ExecutionTrace
from entropy.ledger import MultiResourceCostLedger
from entropy.exactness import ExactnessValidator


def run_scalar_arithmetic(x_val: int = 15) -> Dict[str, Any]:
    trace = ExecutionTrace("scalar_arithmetic")
    ledger = MultiResourceCostLedger()
    validator = ExactnessValidator()

    # Step 1: Input x
    v_x = trace.create_value(x_val, "UINT32", 32)
    wq_input = trace.emit_instruction(OpType.INPUT, [], x_val, constants=[x_val])
    ledger.record_quantum(wq_input)

    # Step 2: Constant 7
    v_7 = trace.create_value(7, "UINT32", 32)
    wq_const7 = trace.emit_instruction(OpType.CONSTANT, [], 7, constants=[7])
    ledger.record_quantum(wq_const7)

    # Step 3: Add x + 7
    added_val = (x_val + 7) & 0xFFFFFFFF
    wq_add = trace.emit_instruction(OpType.ADD, [v_x, v_7], added_val)
    ledger.record_quantum(wq_add)

    # Step 4: Constant 3
    v_3 = trace.create_value(3, "UINT32", 32)
    wq_const3 = trace.emit_instruction(OpType.CONSTANT, [], 3, constants=[3])
    ledger.record_quantum(wq_const3)

    # Step 5: Multiply (x + 7) * 3
    mult_val = (added_val * 3) & 0xFFFFFFFF
    wq_mul = trace.emit_instruction(OpType.MUL, [wq_add.output, v_3], mult_val)
    ledger.record_quantum(wq_mul)

    # Output
    wq_out = trace.emit_instruction(OpType.OUTPUT, [wq_mul.output], mult_val)
    ledger.record_quantum(wq_out)

    # Reference computation
    expected = ((x_val + 7) * 3) & 0xFFFFFFFF
    validator.verify_pair(expected, mult_val)

    dag = trace.build_dag()

    return {
        "workload": "Workload 1 — Scalar Arithmetic",
        "input": x_val,
        "result": mult_val,
        "exact": validator.is_exact(),
        "dag_nodes": dag.node_count(),
        "dag_edges": dag.edge_count(),
        "accounting": ledger.compute_set_union_accounting(),
        "alu_operations": ledger.resource_totals.alu
    }


if __name__ == "__main__":
    res = run_scalar_arithmetic(15)
    print("Workload 1 Results:")
    print(f"  Result: {res['result']} (Exact: {res['exact']})")
    print(f"  ALU Operations: {res['alu_operations']}")
    print(f"  DAG nodes: {res['dag_nodes']}, edges: {res['dag_edges']}")
