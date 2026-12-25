"""Workloads 4 & 5: Commutativity (x + y vs y + x) and Non-Commutativity (x - y vs y - x)."""

from typing import Dict, Any
from entropy.operations import OpType
from entropy.trace import ExecutionTrace
from entropy.exactness import ExactnessValidator


def run_commutativity_tests(x_val: int = 40, y_val: int = 15) -> Dict[str, Any]:
    trace = ExecutionTrace("commutativity_test")
    validator = ExactnessValidator()

    vx = trace.create_value(x_val, "UINT32", 32)
    vy = trace.create_value(y_val, "UINT32", 32)

    # 1. Commutative test: x + y vs y + x
    wq_add_xy = trace.emit_instruction(OpType.ADD, [vx, vy], (x_val + y_val) & 0xFFFFFFFF)
    wq_add_yx = trace.emit_instruction(OpType.ADD, [vy, vx], (y_val + x_val) & 0xFFFFFFFF)

    # Verify both produce identical semantic signatures due to canonical operand sorting
    add_signatures_match = (wq_add_xy.signature == wq_add_yx.signature)
    validator.verify_pair(wq_add_xy.output.concrete_value, wq_add_yx.output.concrete_value)

    # 2. Non-commutative test: x - y vs y - x
    wq_sub_xy = trace.emit_instruction(OpType.SUB, [vx, vy], (x_val - y_val) & 0xFFFFFFFF)
    wq_sub_yx = trace.emit_instruction(OpType.SUB, [vy, vx], (y_val - x_val) & 0xFFFFFFFF)

    # Verify signatures DO NOT match because SUB is non-commutative
    sub_signatures_distinct = (wq_sub_xy.signature != wq_sub_yx.signature)
    validator.verify_pair((x_val - y_val) & 0xFFFFFFFF, wq_sub_xy.output.concrete_value)
    validator.verify_pair((y_val - x_val) & 0xFFFFFFFF, wq_sub_yx.output.concrete_value)

    return {
        "workload": "Workloads 4 & 5 — Commutativity & Non-Commutativity",
        "inputs": {"x": x_val, "y": y_val},
        "add_xy_sig": wq_add_xy.signature,
        "add_yx_sig": wq_add_yx.signature,
        "add_signatures_match": add_signatures_match,
        "sub_xy_sig": wq_sub_xy.signature,
        "sub_yx_sig": wq_sub_yx.signature,
        "sub_signatures_distinct": sub_signatures_distinct,
        "exact": validator.is_exact(),
        "commutativity_correct": add_signatures_match and sub_signatures_distinct
    }


if __name__ == "__main__":
    res = run_commutativity_tests()
    print("Commutativity Test Results:")
    print(f"  Add signatures match (commutative): {res['add_signatures_match']}")
    print(f"  Sub signatures distinct (non-commutative): {res['sub_signatures_distinct']}")
    print(f"  Exact: {res['exact']}")
