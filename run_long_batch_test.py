import subprocess
import re
import json
import time
import os

ROOT_DIR = "d:\\crypto2"
MINER_EXE = os.path.join(ROOT_DIR, "miner.exe")

KERNELS = [
    ("energy_opt", "Validated 2-Way Baseline (kernel_energy_opt)"),
    ("4way_b", "Candidate B (Unrolled 4-Way Dual-Pair)")
]

BATCH_SIZES = [
    128000000,
    256000000,
    512000000
]

def parse_miner_output(output):
    data = {}
    patterns = {
        "mhs": r"Actual Throughput:\s+([\d\.]+)\s+MH/s",
        "elapsed": r"Elapsed Time:\s+([\d\.]+)\s+seconds",
        "cycles_per_hash": r"Cycles per Hash:\s+([\d\.]+)",
        "joules_pkg": r"Package Energy:\s+([\d\.]+)\s+Joules",
        "watts_pkg": r"Mean Package Power:\s+([\d\.]+)\s+Watts",
        "j_per_hash_pkg": r"Energy per Output:\s+([\d\.eE\-\+]+)\s+J/output",
        "compression_pkg": r"Compression Ratio:\s+([\d\.]+)x",
        "joules_pp0": r"PP0 Core Energy:\s+([\d\.]+)\s+Joules",
        "watts_pp0": r"PP0 Core Power:\s+([\d\.]+)\s+Watts",
        "j_per_hash_pp0": r"PP0 Energy/Output:\s+([\d\.eE\-\+]+)\s+J/output",
        "compression_pp0": r"PP0 Compression:\s+([\d\.]+)x",
        "joules_pp1": r"PP1 iGPU Energy:\s+([\d\.]+)\s+Joules",
        "watts_pp1": r"PP1 iGPU Power:\s+([\d\.]+)\s+Watts",
        "j_per_hash_pp1": r"PP1 Energy/Output:\s+([\d\.eE\-\+]+)\s+J/output",
        "watts_nonpp0": r"Non-PP0 Uncore Gap:\s+([\d\.]+)\s+Watts",
        "j_per_hash_nonpp0": r"Non-PP0 J/output:\s+([\d\.eE\-\+]+)\s+J/output",
        "compression_nonpp0": r"Non-PP0 Compression:\s+([\d\.]+)x",
    }
    for k, pat in patterns.items():
        m = re.search(pat, output)
        if m:
            data[k] = float(m.group(1))
        else:
            data[k] = 0.0
    return data

def run_test(kernel, batch_size):
    cmd = [
        MINER_EXE,
        "--energy-optimal",
        "--kernel", kernel,
        "--threads", "4",
        "--affinity", "0F00",
        "--count", str(batch_size)
    ]
    print(f"Executing: {' '.join(cmd)} ... ", end="", flush=True)
    time.sleep(2.0) # Settle thermal / power before run
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT_DIR)
    if res.returncode != 0:
        print(f"FAILED (code {res.returncode})")
        print(res.stderr)
        return None
    data = parse_miner_output(res.stdout)
    print(f"Done in {data['elapsed']:.2f}s: {data['mhs']:.2f} MH/s, PKG {data['watts_pkg']:.2f} W, PP0 {data['watts_pp0']:.2f} W, NonPP0 {data['watts_nonpp0']:.2f} W, PKG J/hash {data['j_per_hash_pkg']:.4e} ({data['compression_pkg']:.2f}x)")
    return data

def main():
    print("=" * 80)
    print("LONG-BATCH SUSTAINED TEST (N = 128M, 256M, 512M)")
    print("=" * 80)
    
    long_batch_entries = []
    
    for batch_size in BATCH_SIZES:
        n_millions = batch_size // 1000000
        print(f"\n>>> Workload Scale: N = {n_millions}M hashes <<<")
        for k_id, k_label in KERNELS:
            data = run_test(k_id, batch_size)
            if data:
                entry = {
                    "kernel_id": k_id,
                    "kernel_label": k_label,
                    "hashes": batch_size,
                    "elapsed_s": data["elapsed"],
                    "throughput_mhs": data["mhs"],
                    "cycles_per_hash": data["cycles_per_hash"],
                    "pkg_joules": data["joules_pkg"],
                    "pkg_power_watts": data["watts_pkg"],
                    "pkg_j_per_hash": data["j_per_hash_pkg"],
                    "pkg_compression": data["compression_pkg"],
                    "pp0_joules": data["joules_pp0"],
                    "pp0_power_watts": data["watts_pp0"],
                    "pp0_j_per_hash": data["j_per_hash_pp0"],
                    "pp0_compression": data["compression_pp0"],
                    "pp1_joules": data["joules_pp1"],
                    "pp1_power_watts": data["watts_pp1"],
                    "pp1_j_per_hash": data["j_per_hash_pp1"],
                    "nonpp0_power_watts": data["watts_nonpp0"],
                    "nonpp0_j_per_hash": data["j_per_hash_nonpp0"],
                    "nonpp0_compression": data["compression_nonpp0"]
                }
                long_batch_entries.append(entry)

    out_file = os.path.join(ROOT_DIR, "experiments", "four_way_sha_attack", "long_batch_results.json")
    with open(out_file, "w") as f:
        json.dump({"long_batch_experiments": long_batch_entries}, f, indent=2)
    print(f"\nSaved long-batch results to: {out_file}")

if __name__ == "__main__":
    main()
