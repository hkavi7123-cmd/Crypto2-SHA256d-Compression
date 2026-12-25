import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X"))
from engine import (
    get_bridge,
    IMPL_STAGE10_SHANI_2WAY,
    IMPL_STAGE10_SHANI_2WAY_MTE,
    IMPL_STAGE10_SHANI_MASM_2WAY,
    IMPL_STAGE10_SHANI_MASM_2WAY_MTE,
    IMPL_STAGE10_SHANI_MASM_2WAY_MT8
)
from measurement import HardwareRAPLSensor

GENESIS_HEX = "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c"
GENESIS_RAW = bytes.fromhex(GENESIS_HEX)
HDR76 = GENESIS_RAW[:76]

FROZEN_BASELINE_J = 1.405988e-5
TARGET_100X_J = 1.405988e-7

def run_test(sensor, bridge, impl, N, threads=4, core_mode=1, desc=""):
    # Warmup
    if threads > 1:
        bridge.execute_batch_mt(impl, HDR76, 0, 10000, num_threads=threads, core_mode=core_mode)
    else:
        bridge.execute_batch(impl, HDR76, 0, 10000)

    # Measurement
    r_before = sensor.read_raw_counter()
    c_before = bridge.get_cycles()
    t_start = time.perf_counter()

    if threads > 1:
        bridge.execute_batch_mt(impl, HDR76, 0, N, num_threads=threads, core_mode=core_mode)
    else:
        bridge.execute_batch(impl, HDR76, 0, N)

    t_end = time.perf_counter()
    c_after = bridge.get_cycles()
    r_after = sensor.read_raw_counter()

    elapsed = t_end - t_start
    delta_counts = r_after - r_before
    if delta_counts < 0:
        delta_counts += (1 << 64)
    joules = delta_counts * sensor.ENERGY_UNIT_JOULES
    j_per_out = joules / N
    ratio = FROZEN_BASELINE_J / j_per_out
    mhs = N / elapsed / 1e6
    watts = joules / elapsed
    cyc_per_hash = (c_after - c_before) / N

    print(f"[{desc:35s}] N={N:11,d} | {elapsed:6.3f}s | {mhs:6.1f} MH/s | {watts:5.1f} W | {j_per_out:11.4e} J/out | {ratio:6.2f}x | {cyc_per_hash:5.1f} cyc")
    return {
        "desc": desc,
        "N": N,
        "elapsed": elapsed,
        "mhs": mhs,
        "watts": watts,
        "joules": joules,
        "j_per_out": j_per_out,
        "ratio": ratio
    }

def main():
    sensor = HardwareRAPLSensor()
    bridge = get_bridge()

    print("=" * 105)
    print(f"RAPL ENERGY EXPLORATION: Target <= {TARGET_100X_J:.4e} J/output (100x+)")
    print(f"Frozen Baseline: {FROZEN_BASELINE_J:.6e} J/output")
    print("=" * 105)

    # Test 1: Compare C 2-way vs MASM 2-way across different N on 4 E-cores
    for N in [10000000, 20000000, 40000000, 80000000, 120000000]:
        run_test(sensor, bridge, IMPL_STAGE10_SHANI_2WAY_MTE, N, 4, 1, f"C 4xE (N={N//1000000}M)")
        run_test(sensor, bridge, IMPL_STAGE10_SHANI_MASM_2WAY_MTE, N, 4, 1, f"MASM 4xE (N={N//1000000}M)")
        time.sleep(0.5)

    # Test 2: Core configurations with N=40M
    print("\n--- CORE CONFIGURATIONS (N=40M) ---")
    bridge.set_affinity(8)
    run_test(sensor, bridge, IMPL_STAGE10_SHANI_MASM_2WAY, 20000000, 1, 1, "Single E-core (Core 8)")
    run_test(sensor, bridge, IMPL_STAGE10_SHANI_MASM_2WAY_MTE, 40000000, 2, 1, "2 E-cores (Cluster)")
    run_test(sensor, bridge, IMPL_STAGE10_SHANI_MASM_2WAY_MTE, 40000000, 4, 1, "4 E-cores (Cluster)")
    bridge.set_affinity(0)
    run_test(sensor, bridge, IMPL_STAGE10_SHANI_MASM_2WAY, 20000000, 1, 0, "Single P-core (Core 0)")
    run_test(sensor, bridge, IMPL_STAGE10_SHANI_MASM_2WAY_MT8, 40000000, 4, 0, "4 P-cores")
    run_test(sensor, bridge, IMPL_STAGE10_SHANI_MASM_2WAY_MT8, 80000000, 8, 2, "8 Cores (4P + 4E)")

if __name__ == "__main__":
    main()
