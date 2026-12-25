"""Negative Control: Independent Pseudo-Random Operations.

Verifies that the ENTROPY-IR accounting engine does not manufacture false compression
on unstructured, independent computational tasks.
"""

from typing import Dict, Any, List
import random
from entropy.operations import OpType
from entropy.trace import ExecutionTrace
from entropy.ledger import MultiResourceCostLedger
from entropy.exactness import ExactnessValidator
from entropy.metrics import compute_compression_metrics


def run_negative_control(num_candidates: int = 20, ops_per_candidate: int = 5) -> Dict[str, Any]:
    rng = random.Random(0x4e454741)  # "NEGA"
    ledger = MultiResourceCostLedger()
    validator = ExactnessValidator()

    # Generate independent pseudo-random operations for each candidate
    candidate_traces: List[ExecutionTrace] = []
    total_ops = 0

    for c_idx in range(num_candidates):
        trace = ExecutionTrace(f"cand_{c_idx}")
        # Distinct seed input per candidate
        seed_val = rng.randint(0, 0xFFFFFFFF)
        cur_v = trace.create_value(seed_val, "UINT32", 32)
        
        for step in range(ops_per_candidate):
            const_val = rng.randint(0, 0xFFFFFFFF)
            v_const = trace.create_value(const_val, "UINT32", 32)
            op = rng.choice([OpType.ADD, OpType.XOR, OpType.SUB])
            
            # Execute step
            if op == OpType.ADD:
                out_val = (cur_v.concrete_value + const_val) & 0xFFFFFFFF
            elif op == OpType.XOR:
                out_val = (cur_v.concrete_value ^ const_val) & 0xFFFFFFFF
            else:
                out_val = (cur_v.concrete_value - const_val) & 0xFFFFFFFF
                
            wq = trace.emit_instruction(op, [cur_v, v_const], out_val)
            ledger.record_quantum(wq)
            cur_v = wq.output
            total_ops += 1
            
        candidate_traces.append(trace)

    accounting = ledger.compute_set_union_accounting()

    w_independent = float(num_candidates * ops_per_candidate)
    w_shared = float(accounting["overlap_count"])
    w_residual = float(accounting["genuinely_new_count"])
    
    metrics = compute_compression_metrics(
        w_independent=w_independent,
        w_shared=w_shared,
        w_residual=w_residual,
        w_construction=0.0,
        w_lookup=0.0,
        w_verification=0.0,
        exact=True
    )

    return {
        "experiment": "Negative Control — Independent Random Workload",
        "num_candidates": num_candidates,
        "ops_per_candidate": ops_per_candidate,
        "total_independent_work": w_independent,
        "shared_work": w_shared,
        "residual_work": w_residual,
        "overlap_count": accounting["overlap_count"],
        "genuinely_new_count": accounting["genuinely_new_count"],
        "ccr": metrics["ccr"],
        "classification": metrics["classification"],
        "no_false_compression": (accounting["overlap_count"] == 0 and metrics["ccr"] == 1.0)
    }


if __name__ == "__main__":
    res = run_negative_control()
    print("Negative Control Results:")
    print(f"  Total independent work: {res['total_independent_work']}")
    print(f"  Shared work detected: {res['shared_work']}")
    print(f"  CCR: {res['ccr']:.4f}")
    print(f"  Classification: {res['classification']}")
    print(f"  No false compression: {res['no_false_compression']}")
