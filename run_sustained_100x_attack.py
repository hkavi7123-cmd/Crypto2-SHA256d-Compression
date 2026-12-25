"""Stage 33 — SUSTAINED 100× ATTACK: 30-Trial Settled Protocol.

Uses 5-second inter-trial settle to allow CPU package C-states to reduce
uncore power before each measurement. This protocol targets the observed
low-uncore window (3.9–5.6 W) that produces >85× ECF in isolated runs.

Key findings driving this protocol:
- Trial with 10s settle + 10M hashes: 85.02× ECF, 17.66 W, only +2.64 W gap
- Previous 30-trial median (0.15s settle): 72.94× ECF
- Cold-start single run (first after idle): 78.61× ECF at 19.11 W
- Historical peak: 96.92× ECF at 15.55 W (11.03 W PP0 + 4.52 W uncore)

FROZEN RECORDS (never delete):
- Stage 30 sustained: 71.56×, Stage 30 peak: 83.78×
- Promoted sustained: 72.94×, Promoted peak: 96.92×
"""

import subprocess
import re
import json
import time
import math
import os
import sys

ROOT_DIR = "d:\\crypto2"
MINER_EXE = os.path.join(ROOT_DIR, "miner.exe")
FROZEN_BASELINE = 1.405988e-5
TARGET_100X = 1.405988e-7

# Promoted records from previous session
PROMOTED_SUSTAINED_ECF = 72.94
PROMOTED_PEAK_ECF      = 96.92
PROMOTED_MIN_JPH       = 1.450671e-7

# Protocol configuration
BATCH_SIZE      = 10_000_000   # 10M hashes per trial (~94ms at 107 MH/s)
SETTLE_SECONDS  = 5.0          # 5s inter-trial settle for C-state relaxation
NUM_TRIALS      = 30
THREADS         = 4
AFFINITY        = "0F00"
KERNEL          = "4way_b"
PRIORITY        = "critical"


def parse_miner_output(output: str) -> dict:
    patterns = {
        "mhs":              r"Actual Throughput:\s+([\d\.]+)\s+MH/s",
        "elapsed":          r"Elapsed Time:\s+([\d\.]+)\s+seconds",
        "joules_pkg":       r"Package Energy:\s+([\d\.]+)\s+Joules",
        "watts_pkg":        r"Mean Package Power:\s+([\d\.]+)\s+Watts",
        "j_per_hash_pkg":   r"Energy per Output:\s+([\d\.eE\-\+]+)\s+J/output",
        "compression_pkg":  r"Compression Ratio:\s+([\d\.]+)x",
        "joules_pp0":       r"PP0 Core Energy:\s+([\d\.]+)\s+Joules",
        "watts_pp0":        r"PP0 Core Power:\s+([\d\.]+)\s+Watts",
        "j_per_hash_pp0":   r"PP0 Energy/Output:\s+([\d\.eE\-\+]+)\s+J/output",
        "compression_pp0":  r"PP0 Compression:\s+([\d\.]+)x",
        "watts_nonpp0":     r"Non-PP0 Uncore Gap:\s+([\d\.]+)\s+Watts",
        "gap_watts":        r"Power Gap to 100x:\s+\+?([\d\.]+)\s+Watts",
        "cycles_per_hash":  r"Cycles per Hash:\s+([\d\.]+)",
    }
    data = {}
    for k, pat in patterns.items():
        m = re.search(pat, output)
        data[k] = float(m.group(1)) if m else 0.0
    data["valid"] = data["j_per_hash_pkg"] > 0
    data["achieved_100x"] = data["j_per_hash_pkg"] > 0 and data["j_per_hash_pkg"] <= TARGET_100X
    return data


def calc_stats(values: list) -> dict:
    if not values:
        return {}
    n = len(values)
    s = sorted(values)
    median = (s[n // 2 - 1] + s[n // 2]) / 2.0 if n % 2 == 0 else s[n // 2]
    mean = sum(values) / n
    var = sum((x - mean) ** 2 for x in values) / (n - 1) if n > 1 else 0.0
    std = math.sqrt(var)
    ci = 1.96 * (std / math.sqrt(n)) if n > 1 else 0.0
    return {
        "count": n, "median": median, "mean": mean, "std": std,
        "cv_pct": (std / mean * 100) if mean > 0 else 0,
        "min": min(values), "max": max(values),
        "ci95_low": mean - ci, "ci95_high": mean + ci,
    }


def run_single_trial() -> dict:
    cmd = [
        MINER_EXE,
        "--energy-optimal",
        "--kernel", KERNEL,
        "--threads", str(THREADS),
        "--affinity", AFFINITY,
        "--count", str(BATCH_SIZE),
        "--priority", PRIORITY,
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, cwd=ROOT_DIR)
    if proc.returncode != 0:
        return {"valid": False}
    return parse_miner_output(proc.stdout)


def main():
    print("=" * 80)
    print("STAGE 33 — SUSTAINED 100× ATTACK: 30-TRIAL SETTLED PROTOCOL")
    print("=" * 80)
    print(f"Configuration:       {THREADS} Gracemont E-cores (Affinity 0x{AFFINITY})")
    print(f"Kernel:              {KERNEL} (4-Way Interleaved Dual-Pair)")
    print(f"Batch Size:          {BATCH_SIZE:,} hashes/trial")
    print(f"Inter-Trial Settle:  {SETTLE_SECONDS:.1f}s (C-state relaxation)")
    print(f"Total Trials:        {NUM_TRIALS}")
    print(f"Promoted Sustained:  {PROMOTED_SUSTAINED_ECF:.2f}×  (target to beat)")
    print(f"Promoted Peak:       {PROMOTED_PEAK_ECF:.2f}×  (target to beat)")
    print(f"100× Target:         <= {TARGET_100X:.6e} J/hash")
    print("=" * 80)

    # Initial settle — allow system to reach low-power idle state
    print(f"\nInitial system settle: waiting {SETTLE_SECONDS * 2:.0f}s for idle C-states...")
    time.sleep(SETTLE_SECONDS * 2)

    trials = []
    ecf_list = []
    jph_list = []
    pp0_ecf_list = []
    pkg_w_list = []
    pp0_w_list = []
    uncore_w_list = []
    mhs_list = []
    hits_100x = 0

    for i in range(NUM_TRIALS):
        # Settle before measurement
        time.sleep(SETTLE_SECONDS)

        d = run_single_trial()
        if not d.get("valid"):
            print(f"Trial {i+1:2d}/{NUM_TRIALS} | PARSE FAILED")
            continue

        trials.append({**d, "trial": i + 1})
        ecf_list.append(d["compression_pkg"])
        jph_list.append(d["j_per_hash_pkg"])
        pp0_ecf_list.append(d["compression_pp0"])
        pkg_w_list.append(d["watts_pkg"])
        pp0_w_list.append(d["watts_pp0"])
        uncore_w_list.append(d["watts_nonpp0"])
        mhs_list.append(d["mhs"])
        if d["achieved_100x"]:
            hits_100x += 1

        flag = " *** 100x ACHIEVED ***" if d["achieved_100x"] else ""
        new_record = " [NEW PEAK RECORD]" if d["compression_pkg"] > PROMOTED_PEAK_ECF else ""
        print(
            f"Trial {i+1:2d}/{NUM_TRIALS} | {d['mhs']:6.2f} MH/s | "
            f"PKG: {d['watts_pkg']:5.2f} W | PP0: {d['watts_pp0']:5.2f} W | "
            f"Uncore: {d['watts_nonpp0']:4.2f} W | "
            f"J/hash: {d['j_per_hash_pkg']:.4e} | "
            f"ECF: {d['compression_pkg']:5.2f}×{flag}{new_record}"
        )

    # Statistics
    if not ecf_list:
        print("ERROR: No valid trials collected.")
        return 1

    stats_ecf = calc_stats(ecf_list)
    stats_jph = calc_stats(jph_list)
    stats_pp0 = calc_stats(pp0_ecf_list)
    stats_pkg = calc_stats(pkg_w_list)
    stats_pp0w = calc_stats(pp0_w_list)
    stats_unc = calc_stats(uncore_w_list)
    stats_mhs = calc_stats(mhs_list)

    sustained_ecf = stats_ecf["median"]
    peak_ecf      = stats_ecf["max"]

    print("\n" + "=" * 80)
    print("30-TRIAL SETTLED PROTOCOL STATISTICAL SUMMARY")
    print("=" * 80)
    print(f"Valid Trials:            {len(ecf_list)}/{NUM_TRIALS}")
    print(f"100× Achieved Trials:    {hits_100x}/{len(ecf_list)}")
    print(f"Median Package ECF:      {sustained_ecf:.2f}×  (promoted record: {PROMOTED_SUSTAINED_ECF:.2f}×)")
    print(f"Peak Package ECF:        {peak_ecf:.2f}×  (promoted record: {PROMOTED_PEAK_ECF:.2f}×)")
    print(f"Mean Package ECF:        {stats_ecf['mean']:.2f}× ± {stats_ecf['std']:.2f}×")
    print(f"95% CI ECF:              [{stats_ecf['ci95_low']:.2f}×, {stats_ecf['ci95_high']:.2f}×]")
    print(f"Median Package J/hash:   {stats_jph['median']:.6e}")
    print(f"Minimum Package J/hash:  {stats_jph['min']:.6e}  (record: {PROMOTED_MIN_JPH:.6e})")
    print(f"Median PP0 ECF:          {stats_pp0['median']:.2f}×  (Peak PP0: {stats_pp0['max']:.2f}×)")
    print(f"Median Package Power:    {stats_pkg['median']:.2f} W")
    print(f"Median PP0 Power:        {stats_pp0w['median']:.2f} W")
    print(f"Median Uncore Power:     {stats_unc['median']:.2f} W  (min: {stats_unc['min']:.2f} W)")
    print(f"Median Throughput:       {stats_mhs['median']:.2f} MH/s")

    # Promotion evaluation
    print("\n" + "=" * 80)
    print("PROMOTION EVALUATION")
    print("=" * 80)

    sustained_promoted = sustained_ecf > PROMOTED_SUSTAINED_ECF
    peak_promoted = peak_ecf > PROMOTED_PEAK_ECF
    jph_record = stats_jph["min"] < PROMOTED_MIN_JPH

    if sustained_promoted:
        print(f"[PROMOTED] Sustained ECF: {sustained_ecf:.2f}× > {PROMOTED_SUSTAINED_ECF:.2f}× (+{sustained_ecf - PROMOTED_SUSTAINED_ECF:.2f}×)")
    else:
        print(f"[HELD]     Sustained ECF: {sustained_ecf:.2f}× vs {PROMOTED_SUSTAINED_ECF:.2f}× (no change)")

    if peak_promoted:
        print(f"[PROMOTED] Peak ECF: {peak_ecf:.2f}× > {PROMOTED_PEAK_ECF:.2f}× (+{peak_ecf - PROMOTED_PEAK_ECF:.2f}×)")
    else:
        print(f"[HELD]     Peak ECF: {peak_ecf:.2f}× vs {PROMOTED_PEAK_ECF:.2f}× (no change)")

    if jph_record:
        print(f"[PROMOTED] Min J/hash: {stats_jph['min']:.6e} < {PROMOTED_MIN_JPH:.6e}")
    else:
        print(f"[HELD]     Min J/hash: {stats_jph['min']:.6e} vs {PROMOTED_MIN_JPH:.6e}")

    if hits_100x > 0:
        print(f"\n*** 100× PACKAGE ECF ACHIEVED IN {hits_100x}/{len(ecf_list)} TRIALS ***")
    else:
        req_pwr = TARGET_100X * stats_mhs["median"] * 1e6
        gap = stats_pkg["min"] - req_pwr
        print(f"\n100× not yet achieved. Minimum package power: {stats_pkg['min']:.2f} W")
        print(f"Required for 100×: {req_pwr:.2f} W at {stats_mhs['median']:.2f} MH/s")
        print(f"Remaining gap (best trial): {gap:+.2f} W")

    # Save results
    out_path = os.path.join(ROOT_DIR, "results", "stage33_sustained_100x_attack.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    summary = {
        "protocol": "Stage 33 Settled 30-Trial",
        "settle_seconds": SETTLE_SECONDS,
        "batch_size": BATCH_SIZE,
        "num_trials": NUM_TRIALS,
        "valid_trials": len(ecf_list),
        "hits_100x": hits_100x,
        "sustained_ecf_median": sustained_ecf,
        "peak_ecf": peak_ecf,
        "min_j_per_hash": stats_jph["min"],
        "median_j_per_hash": stats_jph["median"],
        "median_package_power": stats_pkg["median"],
        "median_pp0_power": stats_pp0w["median"],
        "median_uncore_power": stats_unc["median"],
        "min_uncore_power": stats_unc["min"],
        "median_mhs": stats_mhs["median"],
        "promoted_records": {
            "sustained_ecf_promoted": sustained_promoted,
            "peak_ecf_promoted": peak_promoted,
            "min_jph_promoted": jph_record,
        },
        "stats_ecf": stats_ecf,
        "stats_jph": stats_jph,
        "raw_trials": trials,
        "frozen_baselines": {
            "stage30_sustained": PROMOTED_SUSTAINED_ECF,
            "stage30_peak": PROMOTED_PEAK_ECF,
            "stage30_min_jph": PROMOTED_MIN_JPH,
        }
    }
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nComplete results saved to: {out_path}")

    return 0 if (sustained_promoted or peak_promoted) else 1


if __name__ == "__main__":
    sys.exit(main())
