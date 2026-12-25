"""Workload 6: Explicit Memory Workload (LOAD/STORE tracking)."""

from typing import Dict, Any
from entropy.operations import OpType
from entropy.trace import ExecutionTrace
from entropy.ledger import MultiResourceCostLedger
from entropy.memory import MemoryTrafficLedger, CacheLevel
from entropy.resources import ResourceType, ResourceVector
from entropy.exactness import ExactnessValidator


def run_memory_workload() -> Dict[str, Any]:
    trace = ExecutionTrace("memory_workload")
    cost_ledger = MultiResourceCostLedger()
    mem_ledger = MemoryTrafficLedger()
    validator = ExactnessValidator()

    # Simulated memory buffer
    memory_array = [0] * 16

    # 1. STORE operation: write value 0xDEADBEEF to address 0x1000
    store_val = 0xDEADBEEF
    addr = 0x1000
    memory_array[0] = store_val

    v_val = trace.create_value(store_val, "UINT32", 32)
    v_addr = trace.create_value(addr, "UINT32", 32)

    wq_store = trace.emit_instruction(
        OpType.STORE,
        [v_addr, v_val],
        output_concrete=0,
        resource=ResourceType.MEMORY,
        memory_effect={"type": "STORE", "addr": addr, "bytes": 4}
    )
    cost_ledger.record_quantum(wq_store, ResourceVector(memory=1.0))
    mem_ledger.record_store(addr, size_bytes=4, cache_level=CacheLevel.L1, op_id=wq_store.wq_id)

    # 2. LOAD operation: read from address 0x1000
    loaded_val = memory_array[0]
    wq_load = trace.emit_instruction(
        OpType.LOAD,
        [v_addr],
        output_concrete=loaded_val,
        resource=ResourceType.MEMORY,
        memory_effect={"type": "LOAD", "addr": addr, "bytes": 4}
    )
    cost_ledger.record_quantum(wq_load, ResourceVector(memory=1.0))
    mem_ledger.record_load(addr, size_bytes=4, cache_level=CacheLevel.L1, op_id=wq_load.wq_id)

    # Verify loaded value matches stored value
    validator.verify_pair(store_val, loaded_val)

    dag = trace.build_dag()
    dag.add_memory_dependency(wq_store.wq_id, wq_load.wq_id)

    return {
        "workload": "Workload 6 — Memory Operations",
        "stored_value": f"0x{store_val:08x}",
        "loaded_value": f"0x{loaded_val:08x}",
        "exact": validator.is_exact(),
        "memory_ledger": mem_ledger.to_dict(),
        "cost_ledger": cost_ledger.compute_set_union_accounting(),
        "dag_nodes": dag.node_count(),
        "dag_memory_edges": len(dag.memory_edges)
    }


if __name__ == "__main__":
    res = run_memory_workload()
    print("Memory Workload Results:")
    print(f"  Exact: {res['exact']}")
    print(f"  Loads: {res['memory_ledger']['loads_count']}, Stores: {res['memory_ledger']['stores_count']}")
    print(f"  Total memory bytes: {res['memory_ledger']['total_bytes']}")
