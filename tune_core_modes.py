import physical_compute_compressor as pcc
from physical_compute_compressor.native_bridge import get_native_bridge
import time

sensor = pcc.HardwareEnergySensor()
bridge = get_native_bridge()
hdr76 = bytes.fromhex('0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c')[:76]

# Baseline measurement (1T scalar, 2M)
bridge.execute_batch(0, hdr76, 0, 10000, collect_digests=False)
raw0 = sensor._read_raw_energy()
bridge.execute_batch(0, hdr76, 0, 2000000, collect_digests=False)
raw1 = sensor._read_raw_energy()
baseline_j_out = ((raw1 - raw0) * 3.6e-9) / 2000000
print(f"Baseline measured: {baseline_j_out:.6e} J/output\n")

experiments = [
    ("4-Way SHA-NI 1T (P-Core 0)", 6, 4000000, 1, 0),
    ("2-Way SHA-NI 1T (P-Core 0)", 10, 4000000, 1, 0),
    ("4-Way SHA-NI 1T (E-Core 8)", 6, 4000000, 1, 1),
    ("2-Way SHA-NI 1T (E-Core 8)", 10, 4000000, 1, 1),
    ("4-Way SHA-NI MT-4 (4 E-Cores)", 9, 12000000, 4, 1),
    ("2-Way SHA-NI MT-4 (4 E-Cores)", 11, 12000000, 4, 1),
    ("4-Way SHA-NI MT-4 (4 P-Cores)", 8, 12000000, 4, 0),
    ("4-Way SHA-NI MT-8 (All 8 Cores)", 7, 16000000, 8, 2),
    ("2-Way SHA-NI MT-8 (All 8 Cores)", 12, 16000000, 8, 2),
]

print(f"{'Experiment':<34} | {'Time':>6} | {'MH/s':>7} | {'Power':>6} | {'J/output':>12} | {'Outputs/J':>11} | {'Compression':>11}")
print("-" * 105)

for name, impl_id, N, n_threads, c_mode in experiments:
    if n_threads == 1:
        core_id = 0 if c_mode == 0 else 8
        bridge.set_affinity(core_id)
    # Warmup
    bridge.execute_batch(impl_id, hdr76, 0, 10000, collect_digests=False)
    time.sleep(0.05)
    
    raw_start = sensor._read_raw_energy()
    t_start = time.perf_counter()
    
    bridge.execute_batch(impl_id, hdr76, 0, N, collect_digests=False)
    
    t_end = time.perf_counter()
    raw_end = sensor._read_raw_energy()
    
    elapsed = t_end - t_start
    joules = (raw_end - raw_start) * 3.6e-9
    w = joules / elapsed
    j_out = joules / N
    outputs_per_j = N / joules
    comp = baseline_j_out / j_out
    mops = (N / elapsed) / 1e6
    
    print(f"{name:<34} | {elapsed:5.3f}s | {mops:6.1f} | {w:5.1f}W | {j_out:12.6e} | {outputs_per_j:11.1f} | {comp:10.3f}x")

sensor.close()
