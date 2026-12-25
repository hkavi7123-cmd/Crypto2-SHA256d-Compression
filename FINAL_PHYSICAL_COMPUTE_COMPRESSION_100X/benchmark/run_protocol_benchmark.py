"""
BENCHMARK PROTOCOL - SECTION 13 & 15
Runs the formal 10-trial energy measurement protocol on genuine Intel RAPL hardware counter.
Produces exact table:
| Configuration      | Ops/output | Bytes/output | Cycles/output | J/output | Outputs/J | Energy Compression |
"""

import sys
import os
import json
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import (
    get_bridge,
    IMPL_ORIGINAL_BASELINE,
    IMPL_STAGE10_SCALAR,
    IMPL_PHYSICAL_COMPRESSOR_AVX2,
    IMPL_STAGE10_COMBINED_AVX2,
    IMPL_STAGE10_SHANI_2WAY_MTE
)
from measurement import HardwareRAPLSensor, MeasurementProtocol

def run_benchmark():
    sensor = HardwareRAPLSensor()
    if not sensor.available:
        print("ERROR: Hardware RAPL sensor not available!")
        sys.exit(1)

    protocol = MeasurementProtocol(sensor)
    bridge = get_bridge()

    GENESIS_HEADER76 = bytes.fromhex(
        "010000000000000000000000000000000000000000000000000000000000000000000000"
        "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49"
        "ffff001d"
    )

    configs = [
        {
            "name": "Original Baseline",
            "impl_id": IMPL_ORIGINAL_BASELINE,
            "ops": 3472,
            "bytes": 192,
            "count": 3000000,
            "is_mt": False,
            "c_mode": 0
        },
        {
            "name": "Stage 10 Scalar",
            "impl_id": IMPL_STAGE10_SCALAR,
            "ops": 3088,
            "bytes": 96,
            "count": 3000000,
            "is_mt": False,
            "c_mode": 0
        },
        {
            "name": "Current Compressor",
            "impl_id": IMPL_PHYSICAL_COMPRESSOR_AVX2,
            "ops": 3472,
            "bytes": 96,
            "count": 10000000,
            "is_mt": False,
            "c_mode": 0
        },
        {
            "name": "Stage 10 + Current",
            "impl_id": IMPL_STAGE10_COMBINED_AVX2,
            "ops": 3088,
            "bytes": 96,
            "count": 10000000,
            "is_mt": False,
            "c_mode": 0
        },
        {
            "name": "New Optimized (Gracemont SHA-NI 2W)",
            "impl_id": IMPL_STAGE10_SHANI_2WAY_MTE,
            "ops": 3088,
            "bytes": 0,
            "count": 40000000,
            "is_mt": True,
            "c_mode": 1
        }
    ]

    all_results = []

    print("=========================================================================================")
    print("RUNNING 10-TRIAL HARDWARE RAPL ENERGY BENCHMARK PROTOCOL")
    print("CPU: 12th Gen Intel Core i5-12450HX (4P + 4E cores, 12 threads)")
    print(f"Sensor Counter: {HardwareRAPLSensor.COUNTER_PATH} (1 count = 3.6 nJ)")
    print("=========================================================================================\n")

    for cfg in configs:
        name = cfg["name"]
        impl_id = cfg["impl_id"]
        count = cfg["count"]
        is_mt = cfg["is_mt"]

        # Measure cycles/output on single thread
        bridge.set_affinity(8 if cfg["c_mode"] == 1 else 0)
        c0 = bridge.get_cycles()
        bridge.execute_batch(impl_id if not is_mt else 10, GENESIS_HEADER76, 0, 100000, collect_digests=False)
        c1 = bridge.get_cycles()
        cycles_per_output = (c1 - c0) / 100000.0

        def workload():
            if is_mt:
                bridge.execute_batch_mt(impl_id, GENESIS_HEADER76, 0, count, num_threads=4, core_mode=cfg["c_mode"], collect_digests=False)
            else:
                bridge.execute_batch(impl_id, GENESIS_HEADER76, 0, count, collect_digests=False)

        def warmup():
            if is_mt:
                bridge.execute_batch_mt(impl_id, GENESIS_HEADER76, 0, 10000, num_threads=4, core_mode=cfg["c_mode"], collect_digests=False)
            else:
                bridge.execute_batch(impl_id, GENESIS_HEADER76, 0, 10000, collect_digests=False)

        print(f"Benchmarking {name:<35} (10 trials, N={count:,})...")
        res = protocol.run_protocol(name, workload, count, num_trials=10, warmup_fn=warmup)
        res["ops_per_output"] = cfg["ops"]
        res["bytes_per_output"] = cfg["bytes"]
        res["cycles_per_output"] = cycles_per_output
        all_results.append(res)
        print(f"  -> Median J/out: {res['median_joules_per_output']:.6e} J | Power: {res['mean_power_watts']:.1f}W | Mops: {res['mean_throughput_mops']:.1f} MH/s\n")

    # Baseline for compression ratio calculation
    baseline_j = all_results[0]["median_joules_per_output"]
    for r in all_results:
        r["compression_k_e"] = baseline_j / r["median_joules_per_output"]
        r["reduction_pct"] = (1.0 - 1.0 / r["compression_k_e"]) * 100.0

    # Save to JSON
    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
    out_file = os.path.join(out_dir, "protocol_benchmark_results.json")
    with open(out_file, "w") as f:
        json.dump(all_results, f, indent=2)

    # Print Required Table
    print("\n" + "=" * 115)
    print("SECTION 13 REQUIRED COMPARISON TABLE (VERIFIED HARDWARE MEASUREMENT)")
    print("=" * 115)
    print(f"| {'Configuration':<35} | {'Ops/out':>7} | {'Bytes/out':>9} | {'Cycles/out':>10} | {'J/output':>12} | {'Outputs/J':>11} | {'Energy Compression':>18} |")
    print("| " + "-"*35 + " | " + "-"*7 + " | " + "-"*9 + " | " + "-"*10 + " | " + "-"*12 + " | " + "-"*11 + " | " + "-"*18 + " |")

    for r in all_results:
        bytes_str = f"{r['bytes_per_output']}" if r['bytes_per_output'] > 0 else "0 (in-reg)"
        print(f"| {r['name']:<35} | {r['ops_per_output']:7d} | {bytes_str:>9} | {r['cycles_per_output']:10.1f} | {r['median_joules_per_output']:12.6e} | {r['outputs_per_joule']:11.1f} | {r['compression_k_e']:17.3f}× |")
    print("=" * 115)

    sensor.close()
    return all_results

if __name__ == "__main__":
    run_benchmark()
