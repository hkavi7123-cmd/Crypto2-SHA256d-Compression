"""
COMMON HARNESS FOR PACKAGE DECOUPLING ATTACK
Provides uniform physical execution, RAPL metrics parsing, and OS configuration controls.
All power/energy metrics are sourced directly from Intel RAPL hardware counters via miner.exe.
"""

import subprocess
import re
import os
import json
import time

FROZEN_BASELINE = 1.405988e-5   # J/hash
TARGET_100X     = 1.405988e-7   # J/hash

def run_miner_trial(
    count=20000000,
    threads=4,
    affinity="0F00",
    priority="critical",
    kernel_flag="--energy-optimal",
    kernel_name="energy_opt",
    headless=True,
    extra_env=None
):
    """
    Executes miner.exe with specified parameters and parses RAPL physical measurements.
    """
    root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    exe_path = os.path.join(root_dir, "miner.exe")

    cmd = [
        exe_path,
        kernel_flag,
        "--threads", str(threads),
        "--count", str(count),
        "--affinity", str(affinity),
        "--priority", str(priority),
        "--kernel", str(kernel_name)
    ]

    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)

    # Execute with or without headless capture
    t_start = time.perf_counter()
    if headless:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=root_dir,
            env=env,
            check=True
        )
        out = proc.stdout
    else:
        # Direct execution without pipes where possible
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=root_dir,
            env=env,
            check=True
        )
        out = proc.stdout
    wall_elapsed = time.perf_counter() - t_start

    # Regex Parsing
    m_tp = re.search(r"Actual Throughput:\s+([\d\.]+)\s+MH/s", out)
    if not m_tp:
        m_tp = re.search(r"Sustained Speed:\s+([\d\.]+)\s+MH/s", out)
    m_el = re.search(r"Elapsed Time:\s+([\d\.]+)\s+seconds", out)
    m_cy = re.search(r"Cycles per Hash:\s+([\d\.]+)", out)

    m_pkg_e = re.search(r"Package Energy:\s+([\d\.]+)\s+Joules", out)
    m_pkg_pw = re.search(r"Mean Package Power:\s+([\d\.]+)\s+Watts", out)
    m_pkg_jh = re.search(r"Energy per Output:\s+([\d\.eE\-\+]+)\s+J/output", out)
    m_pkg_cp = re.search(r"Compression Ratio:\s+([\d\.]+)x", out)

    m_pp0_e = re.search(r"PP0 Core Energy:\s+([\d\.]+)\s+Joules", out)
    m_pp0_pw = re.search(r"PP0 Core Power:\s+([\d\.]+)\s+Watts", out)
    m_pp0_jh = re.search(r"PP0 Energy/Output:\s+([\d\.eE\-\+]+)\s+J/output", out)
    m_pp0_cp = re.search(r"PP0 Compression:\s+([\d\.]+)x", out)

    m_pp1_e = re.search(r"PP1 iGPU Energy:\s+([\d\.]+)\s+Joules", out)
    m_pp1_pw = re.search(r"PP1 iGPU Power:\s+([\d\.]+)\s+Watts", out)
    m_pp1_jh = re.search(r"PP1 Energy/Output:\s+([\d\.eE\-\+]+)\s+J/output", out)

    m_non_pw = re.search(r"Non-PP0 Uncore Gap:\s+([\d\.]+)\s+Watts", out)
    m_non_jh = re.search(r"Non-PP0 J/output:\s+([\d\.eE\-\+]+)\s+J/output", out)
    m_non_cp = re.search(r"Non-PP0 Compression:\s+([\d\.]+)x", out)

    mhs = float(m_tp.group(1)) if m_tp else 0.0
    elapsed = float(m_el.group(1)) if m_el else wall_elapsed
    cycles = float(m_cy.group(1)) if m_cy else 0.0

    pkg_e = float(m_pkg_e.group(1)) if m_pkg_e else 0.0
    pkg_w = float(m_pkg_pw.group(1)) if m_pkg_pw else 0.0
    pkg_jh = float(m_pkg_jh.group(1)) if m_pkg_jh else 0.0
    pkg_cp = float(m_pkg_cp.group(1)) if m_pkg_cp else 0.0

    pp0_e = float(m_pp0_e.group(1)) if m_pp0_e else 0.0
    pp0_w = float(m_pp0_pw.group(1)) if m_pp0_pw else 0.0
    pp0_jh = float(m_pp0_jh.group(1)) if m_pp0_jh else 0.0
    pp0_cp = float(m_pp0_cp.group(1)) if m_pp0_cp else 0.0

    pp1_e = float(m_pp1_e.group(1)) if m_pp1_e else 0.0
    pp1_w = float(m_pp1_pw.group(1)) if m_pp1_pw else 0.0
    pp1_jh = float(m_pp1_jh.group(1)) if m_pp1_jh else 0.0

    non_pw = float(m_non_pw.group(1)) if m_non_pw else (pkg_w - pp0_w - pp1_w)
    non_jh = float(m_non_jh.group(1)) if m_non_jh else (pkg_jh - pp0_jh - pp1_jh)
    non_cp = float(m_non_cp.group(1)) if m_non_cp else (FROZEN_BASELINE / non_jh if non_jh > 0 else 0.0)

    # Compute hashes per non-PP0 watt: useful SHA-256d work per non-core watt
    hashes_per_nonpp0_watt = (mhs * 1e6) / non_pw if non_pw > 0 else 0.0

    return {
        "count": count,
        "threads": threads,
        "affinity": affinity,
        "priority": priority,
        "elapsed_sec": elapsed,
        "mhs": mhs,
        "cycles_per_hash": cycles,
        "pkg_energy_j": pkg_e,
        "pkg_power_w": pkg_w,
        "pkg_j_per_hash": pkg_jh,
        "pkg_compression": pkg_cp,
        "pp0_energy_j": pp0_e,
        "pp0_power_w": pp0_w,
        "pp0_j_per_hash": pp0_jh,
        "pp0_compression": pp0_cp,
        "pp1_energy_j": pp1_e,
        "pp1_power_w": pp1_w,
        "pp1_j_per_hash": pp1_jh,
        "nonpp0_power_w": non_pw,
        "nonpp0_j_per_hash": non_jh,
        "nonpp0_compression": non_cp,
        "hashes_per_nonpp0_watt": hashes_per_nonpp0_watt,
        "target_100x_achieved": (pkg_jh <= TARGET_100X)
    }

def set_cpu_throttle_max(pct):
    """
    Safely adjusts Windows processor throttle max using powercfg.
    Value must be an integer between 5 and 100.
    """
    pct = max(5, min(100, int(pct)))
    subprocess.run(
        f"powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX {pct}",
        shell=True, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    subprocess.run(
        "powercfg /setactive SCHEME_CURRENT",
        shell=True, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    time.sleep(0.5)

def restore_cpu_throttle_default():
    """Restores default processor throttle (100%)."""
    set_cpu_throttle_max(100)
