import subprocess
import re
import json
import time
import os

ROOT_DIR = "d:\\crypto2"
MINER_EXE = os.path.join(ROOT_DIR, "miner.exe")

KERNELS = [
    ("energy_opt", "Existing 2-Way (kernel_energy_opt)"),
    ("4way_a", "Candidate A (Pure 4-Way)"),
    ("4way_b", "Candidate B (Unrolled 4-Way Dual-Pair)")
]

CONFIGS = [
    {"cores": 1, "threads": 1, "affinity": "0100", "count": 40000000},
    {"cores": 2, "threads": 2, "affinity": "0300", "count": 40000000},
    {"cores": 3, "threads": 3, "affinity": "0700", "count": 60000000},
    {"cores": 4, "threads": 4, "affinity": "0F00", "count": 80000000},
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

def run_test(kernel, cfg):
    cmd = [
        MINER_EXE,
        "--energy-optimal",
        "--kernel", kernel,
        "--threads", str(cfg["threads"]),
        "--affinity", cfg["affinity"],
        "--count", str(cfg["count"])
    ]
    print(f"Running: {' '.join(cmd)} ... ", end="", flush=True)
    time.sleep(1.0) # Settle system before run
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT_DIR)
    if res.returncode != 0:
        print(f"FAILED (code {res.returncode})")
        print(res.stderr)
        return None
    data = parse_miner_output(res.stdout)
    print(f"Done: {data['mhs']:.2f} MH/s, PKG {data['watts_pkg']:.2f} W, PKG J/hash {data['j_per_hash_pkg']:.4e} ({data['compression_pkg']:.2f}x)")
    return data

def main():
    print("=" * 80)
    print("PHYSICAL THROUGHPUT & ENERGY SWEEP (1, 2, 3, 4 E-CORES)")
    print("=" * 80)
    
    results = []
    
    for cfg in CONFIGS:
        print(f"\n>>> CONFIG: {cfg['cores']} E-Core(s) [Affinity 0x{cfg['affinity']}, Batch {cfg['count']} hashes] <<<")
        for k_id, k_label in KERNELS:
            data = run_test(k_id, cfg)
            if data:
                entry = {
                    "kernel_id": k_id,
                    "kernel_label": k_label,
                    "e_cores": cfg["cores"],
                    "threads": cfg["threads"],
                    "affinity_hex": cfg["affinity"],
                    "hashes": cfg["count"],
                    "elapsed_s": data["elapsed"],
                    "mhs": data["mhs"],
                    "cycles_per_hash": data["cycles_per_hash"],
                    "pkg_joules": data["joules_pkg"],
                    "pkg_watts": data["watts_pkg"],
                    "pkg_j_per_hash": data["j_per_hash_pkg"],
                    "pkg_compression": data["compression_pkg"],
                    "pp0_joules": data["joules_pp0"],
                    "pp0_watts": data["watts_pp0"],
                    "pp0_j_per_hash": data["j_per_hash_pp0"],
                    "pp0_compression": data["compression_pp0"],
                    "pp1_joules": data["joules_pp1"],
                    "pp1_watts": data["watts_pp1"],
                    "pp1_j_per_hash": data["j_per_hash_pp1"],
                    "nonpp0_watts": data["watts_nonpp0"],
                    "nonpp0_j_per_hash": data["j_per_hash_nonpp0"],
                    "nonpp0_compression": data["compression_nonpp0"],
                }
                results.append(entry)

    # Save to throughput_matrix.json
    out_dir = os.path.join(ROOT_DIR, "experiments", "four_way_sha_attack")
    os.makedirs(out_dir, exist_ok=True)
    
    throughput_file = os.path.join(out_dir, "throughput_matrix.json")
    with open(throughput_file, "w") as f:
        json.dump({"physical_sweep_results": results}, f, indent=2)
    print(f"\nSaved throughput matrix to: {throughput_file}")

    # Build energy matrix table
    energy_file = os.path.join(out_dir, "energy_matrix.json")
    with open(energy_file, "w") as f:
        json.dump({"energy_sweep_results": results}, f, indent=2)
    print(f"Saved energy matrix to: {energy_file}")

if __name__ == "__main__":
    main()
