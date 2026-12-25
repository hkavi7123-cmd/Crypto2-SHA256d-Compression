"""Stage 26 — Attack 4: E-core Frequency & Power Sweet Spot Sweep.

Sweeps PROCTHROTTLEMAX processor state settings (100%, 95%, 90%, 85%, 80%, 70%)
on 4 Gracemont E-cores (0x0F00) using the winning Variant B kernel to measure whether
frequency down-clocking improves or degrades whole-package J/hash.

Guarantees 100% restoration of PROCTHROTTLEMAX to 100% upon completion or error.
"""

import os
import sys
import subprocess
import json
import time

def set_procthrottlemax(percent: int):
    # Set AC index
    subprocess.run(
        ["powercfg", "/setacvalueindex", "SCHEME_CURRENT", "SUB_PROCESSOR", "PROCTHROTTLEMAX", str(percent)],
        check=True, capture_output=True
    )
    # Apply active scheme
    subprocess.run(
        ["powercfg", "/setactive", "SCHEME_CURRENT"],
        check=True, capture_output=True
    )
    time.sleep(0.2)

def run_frequency_sweet_spot():
    root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    exe_path = os.path.join(root_dir, "research", "stage26_100x", "stage26_harness.exe")
    temp_json = os.path.join(root_dir, "results", "stage26_100x", "temp_freq_sweep.json")
    out_json = os.path.join(root_dir, "results", "stage26_100x", "attack4_frequency_sweet_spot.json")

    sweep_percentages = [100, 95, 90, 85, 80, 70]
    results = {}

    print("=" * 80)
    print("STAGE 26 ATTACK 4: E-CORE FREQUENCY / POWER SWEET SPOT SWEEP")
    print("=" * 80)

    try:
        for pct in sweep_percentages:
            print(f"\n[Throttle {pct}%] Setting PROCTHROTTLEMAX = {pct}%...")
            set_procthrottlemax(pct)
            time.sleep(0.5)

            # Benchmark Variant B with 15,000,000 hashes
            cmd = [
                exe_path,
                "--kernel", "variant_b",
                "--threads", "4",
                "--affinity", "0F00",
                "--count", "15000000",
                "--json", temp_json
            ]
            subprocess.run(cmd, capture_output=True, text=True)

            if os.path.exists(temp_json):
                with open(temp_json, "r") as f:
                    data = json.load(f)

                results[f"throttle_{pct}_pct"] = {
                    "throttle_percent": pct,
                    "turbo_enabled": (pct == 100),
                    "throughput_mhs": data["throughput_mhs"],
                    "package_power_watts": data["package_power_watts"],
                    "pp0_power_watts": data["pp0_power_watts"],
                    "uncore_power_watts": data["uncore_power_watts"],
                    "j_per_hash_pkg": data["j_per_hash_pkg"],
                    "j_per_hash_pp0": data["j_per_hash_pp0"],
                    "ecf_pkg": data["ecf_pkg"],
                    "ecf_pp0": data["ecf_pp0"],
                    "temperature_c": data["temperature_c"],
                    "peak_working_set_mb": data["peak_working_set_mb"]
                }
                print(f"  -> {data['throughput_mhs']:.2f} MH/s | PKG {data['package_power_watts']:.2f} W (PP0: {data['pp0_power_watts']:.2f} W, Uncore: {data['uncore_power_watts']:.2f} W) | J/hash: {data['j_per_hash_pkg']:.6e} ({data['ecf_pkg']:.2f}x ECF)")

    finally:
        print("\nRestoring PROCTHROTTLEMAX to 100%...")
        set_procthrottlemax(100)
        if os.path.exists(temp_json):
            os.remove(temp_json)

    # Determine sweet spot
    best_key = min(results.keys(), key=lambda k: results[k]["j_per_hash_pkg"])
    best_opt = results[best_key]

    summary = {
        "experiment": "Attack 4: E-Core Frequency / Power Sweet Spot Sweep",
        "hardware": "12th Gen Intel Core i5-12450HX (4 Gracemont E-cores)",
        "kernel": "Variant B (Pipelined Dual-Lane MASM)",
        "operating_points": results,
        "sweet_spot": {
            "setting": best_key,
            "throttle_percent": best_opt["throttle_percent"],
            "throughput_mhs": best_opt["throughput_mhs"],
            "package_power_watts": best_opt["package_power_watts"],
            "pp0_power_watts": best_opt["pp0_power_watts"],
            "uncore_power_watts": best_opt["uncore_power_watts"],
            "j_per_hash_pkg": best_opt["j_per_hash_pkg"],
            "ecf_pkg": best_opt["ecf_pkg"]
        },
        "analysis": (
            f"The minimum whole-package J/hash occurs at {best_opt['throttle_percent']}% processor state "
            f"({best_opt['j_per_hash_pkg']:.6e} J/hash, {best_opt['ecf_pkg']:.2f}x ECF). "
            "Although lowering throttle reduces core PP0 power, static uncore power remains locked at ~8.5-9.0 W, "
            "so any severe drop in hashrate causes uncore energy overhead per hash to increase."
        )
    }

    with open(out_json, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nSweet Spot Sweep complete. Results saved to {out_json}")
    print(f"Optimal Operating Point: {best_key} ({best_opt['ecf_pkg']:.2f}x ECF, {best_opt['j_per_hash_pkg']:.6e} J/hash)")

if __name__ == "__main__":
    run_frequency_sweet_spot()
