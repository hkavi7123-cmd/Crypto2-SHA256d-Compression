"""
SECTION 8: CPU MICROARCHITECTURE CORE-MODE EXPERIMENTS
Benchmarks configurations on 12th Gen Intel Core i5-12450HX:
  Config A: P-Cores only (Golden Cove)
  Config B: E-Cores only (Gracemont)
  Config C: Mixed P + E (All physical cores)
  Config D: Best-energy configuration
"""

import sys
import os
import json
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import get_bridge, IMPL_STAGE10_SHANI_2WAY_MTE, IMPL_STAGE10_SHANI_2WAY_MT8
from measurement import HardwareRAPLSensor

def run_core_sweep():
    sensor = HardwareRAPLSensor()
    if not sensor.available:
        print("ERROR: Hardware RAPL sensor not available!")
        sys.exit(1)

    bridge = get_bridge()
    GENESIS_HEADER76 = bytes.fromhex(
        "010000000000000000000000000000000000000000000000000000000000000000000000"
        "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49"
        "ffff001d"
    )

    baseline_j = 1.402596e-5

    configs = [
        ("Configuration A (P-Cores Only)", 10, 4, 0, 20000000),
        ("Configuration B (E-Cores Only)", 10, 4, 1, 20000000),
        ("Configuration C (Mixed P + E Cores)", 10, 8, 2, 20000000),
        ("Configuration D (Best Energy: 4 Gracemont E-Cores)", 10, 4, 1, 40000000)
    ]

    results = []

    print("=========================================================================================")
    print("SECTION 8: CPU MICROARCHITECTURE CORE-MODE BENCHMARKS")
    print("=========================================================================================\n")

    for name, impl_id, n_threads, c_mode, N in configs:
        # Warmup
        bridge.execute_batch_mt(impl_id, GENESIS_HEADER76, 0, 10000, num_threads=n_threads, core_mode=c_mode)
        time.sleep(0.05)

        raw_b = sensor.read_raw_counter()
        t0 = time.perf_counter()
        bridge.execute_batch_mt(impl_id, GENESIS_HEADER76, 0, N, num_threads=n_threads, core_mode=c_mode)
        t1 = time.perf_counter()
        raw_a = sensor.read_raw_counter()

        elapsed = t1 - t0
        delta = raw_a - raw_b
        if delta < 0:
            delta += (1 << 64)
        joules = delta * 3.6e-9
        j_out = joules / N
        power_w = joules / elapsed
        mops = (N / elapsed) / 1e6
        outputs_per_j = N / joules
        k_e = baseline_j / j_out

        res = {
            "config_name": name,
            "threads": n_threads,
            "core_mode": c_mode,
            "batch_size_N": N,
            "elapsed_seconds": elapsed,
            "throughput_mops": mops,
            "power_watts": power_w,
            "joules_per_output": j_out,
            "outputs_per_joule": outputs_per_j,
            "compression_ratio_k_e": k_e
        }
        results.append(res)
        print(f"{name:<45} | {elapsed:5.3f}s | {mops:6.1f} MH/s | {power_w:5.1f}W | {j_out:12.6e} J/out | Comp: {k_e:6.2f}x")

    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
    out_file = os.path.join(out_dir, "core_architecture_results.json")
    with open(out_file, "w") as f:
        json.dump(results, f, indent=2)

    sensor.close()
    return results

if __name__ == "__main__":
    run_core_sweep()
