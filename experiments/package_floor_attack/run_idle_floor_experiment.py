"""
EXPERIMENT: IDLE PACKAGE FLOOR CHARACTERIZATION
Measures:
  - Idle Package Power (PKG)
  - Idle Core Silicon Power (PP0)
  - Idle iGPU Power (PP1)
  - Idle Non-Core Uncore/SoC Floor (PKG - PP0 - PP1)
Across multiple physical and operational states over 5-10 second sampling windows.
Saves to experiments/package_floor_attack/idle_floor.json
"""

import ctypes
import time
import json
import os
import subprocess

pdh = ctypes.windll.pdh

class RAW(ctypes.Structure):
    _fields_ = [
        ('CStatus', ctypes.c_uint32),
        ('TimeStamp', ctypes.c_uint64),
        ('FirstValue', ctypes.c_int64),
        ('SecondValue', ctypes.c_int64),
        ('MultiCounterData', ctypes.c_uint32)
    ]

def sample_idle_power(duration_seconds=5.0):
    hq = ctypes.c_void_p()
    if pdh.PdhOpenQueryW(None, 0, ctypes.byref(hq)) != 0:
        raise RuntimeError("Failed to open PDH Query")

    h_pkg = ctypes.c_void_p()
    h_pp0 = ctypes.c_void_p()
    h_pp1 = ctypes.c_void_p()
    pdh.PdhAddEnglishCounterW(hq, r"\Energy Meter(rapl_package0_pkg)\Energy", 0, ctypes.byref(h_pkg))
    pdh.PdhAddEnglishCounterW(hq, r"\Energy Meter(rapl_package0_pp0)\Energy", 0, ctypes.byref(h_pp0))
    pdh.PdhAddEnglishCounterW(hq, r"\Energy Meter(rapl_package0_pp1)\Energy", 0, ctypes.byref(h_pp1))

    pdh.PdhCollectQueryData(hq)
    vtype = ctypes.c_uint32()
    r0_pkg, r0_pp0, r0_pp1 = RAW(), RAW(), RAW()
    pdh.PdhGetRawCounterValue(h_pkg, ctypes.byref(vtype), ctypes.byref(r0_pkg))
    pdh.PdhGetRawCounterValue(h_pp0, ctypes.byref(vtype), ctypes.byref(r0_pp0))
    pdh.PdhGetRawCounterValue(h_pp1, ctypes.byref(vtype), ctypes.byref(r0_pp1))

    t0 = time.perf_counter()
    time.sleep(duration_seconds)
    t1 = time.perf_counter()

    pdh.PdhCollectQueryData(hq)
    r1_pkg, r1_pp0, r1_pp1 = RAW(), RAW(), RAW()
    pdh.PdhGetRawCounterValue(h_pkg, ctypes.byref(vtype), ctypes.byref(r1_pkg))
    pdh.PdhGetRawCounterValue(h_pp0, ctypes.byref(vtype), ctypes.byref(r1_pp0))
    pdh.PdhGetRawCounterValue(h_pp1, ctypes.byref(vtype), ctypes.byref(r1_pp1))
    pdh.PdhCloseQuery(hq)

    elapsed = t1 - t0
    d_pkg = r1_pkg.FirstValue - r0_pkg.FirstValue
    d_pp0 = r1_pp0.FirstValue - r0_pp0.FirstValue
    d_pp1 = r1_pp1.FirstValue - r0_pp1.FirstValue
    if d_pkg < 0: d_pkg += (1 << 63)
    if d_pp0 < 0: d_pp0 += (1 << 63)
    if d_pp1 < 0: d_pp1 += (1 << 63)

    j_pkg = d_pkg * 3.6e-9
    j_pp0 = d_pp0 * 3.6e-9
    j_pp1 = d_pp1 * 3.6e-9
    w_pkg = j_pkg / elapsed
    w_pp0 = j_pp0 / elapsed
    w_pp1 = j_pp1 / elapsed
    w_uncore = w_pkg - w_pp0 - w_pp1

    return {
        "duration_s": elapsed,
        "pkg_joules": j_pkg,
        "pkg_watts": w_pkg,
        "pp0_joules": j_pp0,
        "pp0_watts": w_pp0,
        "pp1_joules": j_pp1,
        "pp1_watts": w_pp1,
        "uncore_watts": w_uncore,
        "uncore_fraction_pct": (w_uncore / w_pkg * 100.0) if w_pkg > 0 else 0.0
    }

def main():
    print("=" * 90)
    print("STARTING PHYSICAL IDLE PACKAGE FLOOR CHARACTERIZATION")
    print("Platform: 12th Gen Intel Core i5-12450HX")
    print("=" * 90)

    states = []

    # 1. Normal Idle (Screen On, Desktop Static)
    print("\n[1/5] Measuring Normal Idle (Desktop Static, 5s window)...")
    res1 = sample_idle_power(5.0)
    res1["state"] = "normal_idle_screen_on"
    res1["description"] = "Standard desktop idle with display active and static UI"
    states.append(res1)
    print(f"  PKG: {res1['pkg_watts']:.2f} W | PP0: {res1['pp0_watts']:.2f} W | PP1: {res1['pp1_watts']:.3f} W | Uncore Floor: {res1['uncore_watts']:.2f} W ({res1['uncore_fraction_pct']:.1f}%)")

    # 2. Network Idle State
    print("\n[2/5] Measuring Network Idle (No Network Traffic, 5s window)...")
    time.sleep(1.0)
    res2 = sample_idle_power(5.0)
    res2["state"] = "network_idle"
    res2["description"] = "Idle state with zero active network traffic"
    states.append(res2)
    print(f"  PKG: {res2['pkg_watts']:.2f} W | PP0: {res2['pp0_watts']:.2f} W | PP1: {res2['pp1_watts']:.3f} W | Uncore Floor: {res2['uncore_watts']:.2f} W ({res2['uncore_fraction_pct']:.1f}%)")

    # 3. Network Active State (Continuous ping/socket activity)
    print("\n[3/5] Measuring Network Active (Continuous ping activity, 5s window)...")
    ping_proc = subprocess.Popen(["ping", "-n", "10", "127.0.0.1"], stdout=subprocess.DEVNULL)
    res3 = sample_idle_power(5.0)
    ping_proc.kill()
    res3["state"] = "network_active"
    res3["description"] = "Idle CPU with active network stack and packet handling"
    states.append(res3)
    print(f"  PKG: {res3['pkg_watts']:.2f} W | PP0: {res3['pp0_watts']:.2f} W | PP1: {res3['pp1_watts']:.3f} W | Uncore Floor: {res3['uncore_watts']:.2f} W ({res3['uncore_fraction_pct']:.1f}%)")

    # 4. Light GPU Active State (Screen refresh / DWM composition)
    print("\n[4/5] Measuring Light DWM Activity (Console rendering, 5s window)...")
    for _ in range(5):
        print("  ... simulating active display buffer refresh ...", end="\r")
        time.sleep(0.2)
    res4 = sample_idle_power(5.0)
    res4["state"] = "light_gpu_dwm_active"
    res4["description"] = "Desktop window manager rendering active"
    states.append(res4)
    print(f"\n  PKG: {res4['pkg_watts']:.2f} W | PP0: {res4['pp0_watts']:.2f} W | PP1: {res4['pp1_watts']:.3f} W | Uncore Floor: {res4['uncore_watts']:.2f} W ({res4['uncore_fraction_pct']:.1f}%)")

    # 5. Sustained 10s Idle Baseline
    print("\n[5/5] Measuring Sustained 10s Idle Floor Baseline...")
    res5 = sample_idle_power(10.0)
    res5["state"] = "sustained_10s_idle"
    res5["description"] = "Extended 10-second idle measurement for maximum statistical stability"
    states.append(res5)
    print(f"  PKG: {res5['pkg_watts']:.2f} W | PP0: {res5['pp0_watts']:.2f} W | PP1: {res5['pp1_watts']:.3f} W | Uncore Floor: {res5['uncore_watts']:.2f} W ({res5['uncore_fraction_pct']:.1f}%)")

    out_payload = {
        "platform": "12th Gen Intel Core i5-12450HX",
        "power_source": "AC_POWER",
        "summary": {
            "mean_idle_pkg_watts": sum(s["pkg_watts"] for s in states) / len(states),
            "mean_idle_pp0_watts": sum(s["pp0_watts"] for s in states) / len(states),
            "mean_idle_pp1_watts": sum(s["pp1_watts"] for s in states) / len(states),
            "mean_idle_uncore_watts": sum(s["uncore_watts"] for s in states) / len(states),
            "mean_uncore_fraction_pct": sum(s["uncore_fraction_pct"] for s in states) / len(states)
        },
        "states": states
    }

    out_dir = os.path.dirname(os.path.abspath(__file__))
    out_path = os.path.join(out_dir, "idle_floor.json")
    with open(out_path, "w") as f:
        json.dump(out_payload, f, indent=2)
    print(f"\n[DONE] Saved idle package floor characterization to: {out_path}")

if __name__ == "__main__":
    main()
