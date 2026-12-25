import physical_compute_compressor as pcc
from physical_compute_compressor.native_bridge import get_native_bridge
import time

sensor = pcc.HardwareEnergySensor()
bridge = get_native_bridge()
hdr76 = bytes.fromhex('0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c')[:76]

configs = [
    (0, 'Original Baseline (1T Scalar)          ', 2000000),
    (1, 'Stage 10 (1T Scalar)                   ', 2000000),
    (4, 'Stage 10 + Compressor (1-Way SHA-NI)   ', 2000000),
    (6, 'Stage 10 + Compressor (4-Way SHA-NI)   ', 4000000),
    (7, 'Stage 10 + Compressor MT-8 (All Cores) ', 10000000),
    (8, 'Stage 10 + Compressor MT-4 (P-Cores)   ', 10000000),
    (9, 'Stage 10 + Compressor MT-4 (E-Cores)   ', 10000000)
]

header_str = f"{'Configuration':<38} | {'Time':>6} | {'MH/s':>7} | {'Cycles':>7} | {'Power':>6} | {'J/output':>12} | {'Outputs/J':>11} | {'Comp Ratio':>10}"
print(header_str)
print('-' * len(header_str))

baseline_j_out = 0.0

for impl_id, name, N in configs:
    # Warmup
    bridge.execute_batch(impl_id, hdr76, 0, min(N, 10000), collect_digests=False)
    time.sleep(0.05)
    
    raw0 = sensor._read_raw_energy()
    c0 = bridge.get_hardware_cycles()
    t0 = time.perf_counter()
    
    bridge.execute_batch(impl_id, hdr76, 0, N, collect_digests=False)
    
    t1 = time.perf_counter()
    c1 = bridge.get_hardware_cycles()
    raw1 = sensor._read_raw_energy()
    
    elapsed = t1 - t0
    d_cycles = c1 - c0
    d_raw = raw1 - raw0
    joules = d_raw * 3.6e-9
    w = joules / elapsed
    j_out = joules / N
    outputs_per_j = N / max(1e-12, joules)
    mops = (N / elapsed) / 1e6
    c_per_hash = d_cycles / N
    
    if impl_id == 0:
        baseline_j_out = j_out
        comp = 1.0
    else:
        comp = baseline_j_out / max(1e-15, j_out)
        
    print(f"{name} | {elapsed:5.3f}s | {mops:6.1f} | {c_per_hash:7.1f} | {w:5.1f}W | {j_out:12.6e} | {outputs_per_j:11.1f} | {comp:9.3f}x")

sensor.close()
