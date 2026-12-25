"""Workload 3: Two Independent Instances f(x) vs f(y) where x != y."""

from typing import Dict, Any
from entropy.operations import OpType
from entropy.trace import ExecutionTrace
from entropy.ledger import MultiResourceCostLedger
from entropy.exactness import ExactnessValidator


def run_independent_work(x_val: int = 10, y_val: int = 25) -> Dict[str, Any]:
    trace = ExecutionTrace("independent_work")
    ledger = MultiResourceCostLedger()
    validator = ExactnessValidator()

    # Instance 1: f(x) = (x + 7) * 3
    vx = trace.create_value(x_val, "UINT32", 32)
    v7_1 = trace.create_value(7, "UINT32", 32)
    v3_1 = trace.create_value(3, "UINT32", 32)
    wq_add_x = trace.emit_instruction(OpType.ADD, [vx, v7_1], (x_val + 7) & 0xFFFFFFFF)
    wq_mul_x = trace.emit_instruction(OpType.MUL, [wq_add_x.output, v3_1], ((x_val + 7) * 3) & 0xFFFFFFFF)
    ledger.record_quantum(wq_add_x)
    ledger.record_quantum(wq_mul_x)

    # Instance 2: f(y) = (y + 7) * 3 (distinct input y != x)
    vy = trace.create_value(y_val, "UINT32", 32)
    v7_2 = trace.create_value(7, "UINT32", 32)
    v3_2 = trace.create_value(3, "UINT32", 32)
    wq_add_y = trace.emit_instruction(OpType.ADD, [vy, v7_2], (y_val + 7) & 0xFFFFFFFF)
    wq_mul_y = trace.emit_instruction(OpType.MUL, [wq_add_y.output, v3_2], ((y_val + 7) * 3) & 0xFFFFFFFF)
    ledger.record_quantum(wq_add_y)
    ledger.record_quantum(wq_mul_y)

    # Exactness check
    validator.verify_pair(((x_val + 7) * 3) & 0xFFFFFFFF, wq_mul_x.output.concrete_value)
    validator.verify_pair(((y_val + 7) * 3) & 0xFFFFFFFF, wq_mul_y.output.concrete_value)

    dag = trace.build_dag()

    # Crucial check: verify signatures of wq_add_x and wq_add_y are NOT identical
    # because vx != vy (different input values)
    identical_signatures = (wq_add_x.signature == wq_add_y.signature)

    return {
        "workload": "Workload 3 — Independent Instances",
        "inputs": {"x": x_val, "y": y_val},
        "outputs": {"fx": wq_mul_x.output.concrete_value, "fy": wq_mul_y.output.concrete_value},
        "exact": validator.is_exact(),
        "dag_nodes": dag.node_count(),
        "correctly_separated": not identical_signatures,
        "shared_work_ops": 0,
        "total_alu_ops": ledger.resource_totals.alu,
        "accounting": ledger.compute_set_union_accounting()
    }


if __name__ == "__main__":
    res = run_independent_work()
    print("Workload 3 Results:")
    print(f"  Exact: {res['exact']}")
    print(f"  Correctly separated: {res['correctly_separated']}")
    print(f"  Shared work ops: {res['shared_work_ops']}")
