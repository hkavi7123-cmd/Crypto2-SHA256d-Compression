import subprocess
import time
import re
import json

ROOT = "d:\\crypto2"
EXE = "d:\\crypto2\\floor_breaker.exe"

def set_throttle(pct):
    cmd1 = f"powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX {pct}"
    cmd2 = "powercfg /setactive SCHEME_CURRENT"
    subprocess.run(cmd1, shell=True, check=True)
    subprocess.run(cmd2, shell=True, check=True)
    time.sleep(1.0)

def restore_throttle():
    set_throttle(100)

def run_bench():
    res = subprocess.run([EXE, "--inventory"], capture_output=True, text=True, cwd=ROOT)
    # Parse Normal Priority active row
    # Example: Active (Normal Priority)       |  16.89 W  |  12.22 W  |   4.67 W  | 1.694824e-07 |  82.96x
    m = re.search(r"Active \(Normal Priority\)\s+\|\s+([\d\.]+)\s+W\s+\|\s+([\d\.]+)\s+W\s+\|\s+([\d\.]+)\s+W\s+\|\s+([\d\.e\+\-]+)\s+\|\s+([\d\.]+)x", res.stdout)
    if m:
        return {
            "pkg_watts": float(m.group(1)),
            "pp0_watts": float(m.group(2)),
            "uncore_watts": float(m.group(3)),
            "j_per_hash": float(m.group(4)),
            "compression": float(m.group(5))
        }
    return None

def main():
    print("=" * 80)
    print("ATTACK B: FREQUENCY / ENERGY-DENSITY SWEEP VIA PROCTHROTTLEMAX")
    print("=" * 80)
    
    levels = [100, 90, 80, 70, 60, 50]
    results = []

    print(f"{'Throttle %':<12} | {'PKG Power':<10} | {'PP0 Power':<10} | {'Uncore Gap':<10} | {'PKG J/hash':<14} | {'Compression':<10}")
    print("-" * 80)

    try:
        for lvl in levels:
            set_throttle(lvl)
            time.sleep(0.5)
            data = run_bench()
            if data:
                data["throttle_pct"] = lvl
                results.append(data)
                print(f"{lvl:<12} | {data['pkg_watts']:>6.2f} W   | {data['pp0_watts']:>6.2f} W   | {data['uncore_watts']:>6.2f} W   | {data['j_per_hash']:.6e} | {data['compression']:>6.2f}x")
    finally:
        restore_throttle()

    with open("results/package_floor_attack/frequency_sweep.json", "w") as f:
        json.dump(results, f, indent=2)

    print("=" * 80)

if __name__ == "__main__":
    main()
