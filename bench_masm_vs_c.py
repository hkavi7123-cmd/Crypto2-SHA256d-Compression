import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X"))
from engine import (
    get_bridge,
    IMPL_STAGE10_SHANI_2WAY,
    IMPL_STAGE10_SHANI_2WAY_MTE,
    IMPL_STAGE10_SHANI_MASM_2WAY,
    IMPL_STAGE10_SHANI_MASM_2WAY_MTE
)

GENESIS_HEX = "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c"
GENESIS_RAW = bytes.fromhex(GENESIS_HEX)
HDR76 = GENESIS_RAW[:76]

def main():
    bridge = get_bridge()
    N = 10000000

    print("=" * 70)
    print("BENCHMARK: PREVIOUS C (WITH SPILLS) VS PURE ZERO-SPILL MASM")
    print(f"Batch size: {N:,} nonces")
    print("=" * 70)

    # Pin to Core 8 (E-core) for 1-core tests
    bridge.set_affinity(8)

    # 1 Core Tests
    print("\n--- 1 E-CORE ---")
    bridge.execute_batch(IMPL_STAGE10_SHANI_2WAY, HDR76, 0, 10000)
    t0 = time.perf_counter()
    c0 = bridge.get_cycles()
    bridge.execute_batch(IMPL_STAGE10_SHANI_2WAY, HDR76, 0, N)
    c1 = bridge.get_cycles()
    t1 = time.perf_counter()
    mhs_c1 = N / (t1 - t0) / 1e6
    cyc_c1 = (c1 - c0) / N
    print(f"Previous C 2-way: {mhs_c1:.2f} MH/s | {cyc_c1:.1f} cyc/hash | {t1-t0:.3f} s")

    bridge.execute_batch(IMPL_STAGE10_SHANI_MASM_2WAY, HDR76, 0, 10000)
    t0 = time.perf_counter()
    c0 = bridge.get_cycles()
    bridge.execute_batch(IMPL_STAGE10_SHANI_MASM_2WAY, HDR76, 0, N)
    c1 = bridge.get_cycles()
    t1 = time.perf_counter()
    mhs_m1 = N / (t1 - t0) / 1e6
    cyc_m1 = (c1 - c0) / N
    print(f"Zero-Spill MASM:  {mhs_m1:.2f} MH/s | {cyc_m1:.1f} cyc/hash | {t1-t0:.3f} s")

    # 4 E-Cores Tests
    print("\n--- 4 E-CORES (PARALLEL) ---")
    bridge.execute_batch_mt(IMPL_STAGE10_SHANI_2WAY_MTE, HDR76, 0, 10000, num_threads=4, core_mode=1)
    t0 = time.perf_counter()
    bridge.execute_batch_mt(IMPL_STAGE10_SHANI_2WAY_MTE, HDR76, 0, N, num_threads=4, core_mode=1)
    t1 = time.perf_counter()
    mhs_c4 = N / (t1 - t0) / 1e6
    print(f"Previous C 4xE:   {mhs_c4:.2f} MH/s | {t1-t0:.3f} s")

    bridge.execute_batch_mt(IMPL_STAGE10_SHANI_MASM_2WAY_MTE, HDR76, 0, 10000, num_threads=4, core_mode=1)
    t0 = time.perf_counter()
    bridge.execute_batch_mt(IMPL_STAGE10_SHANI_MASM_2WAY_MTE, HDR76, 0, N, num_threads=4, core_mode=1)
    t1 = time.perf_counter()
    mhs_m4 = N / (t1 - t0) / 1e6
    print(f"Zero-Spill 4xE:   {mhs_m4:.2f} MH/s | {t1-t0:.3f} s")

if __name__ == "__main__":
    main()
