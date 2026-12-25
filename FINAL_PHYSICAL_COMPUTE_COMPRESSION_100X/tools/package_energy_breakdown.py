"""
PACKAGE ENERGY BREAKDOWN TOOL
Profiles steady-state package power allocation during cryptographic hashing:
  (a) Cores actively hashing (PP0 domain)
  (b) Idle cores / C-state residency
  (c) Uncore / Ring / Memory Controller / System Agent (PKG - PP0)
  (d) Platform activity: Context switches, interrupts, temperatures, throttle flags.
"""

import os
import sys
import time
import json
import ctypes
from typing import Dict, Any

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine.bridge import EngineBridge, IMPL_STAGE10_SHANI_MASM_2WAY_MTE
from measurement.rapl_sensor import HardwareRAPLSensor

def profile_package_breakdown(duration_sec: float = 5.0) -> Dict[str, Any]:
    bridge = EngineBridge()
    rapl = HardwareRAPLSensor()

    pdh = ctypes.windll.pdh
    h_query = ctypes.c_void_p()
    pdh.PdhOpenQueryW(None, 0, ctypes.byref(h_query))

    counter_defs = {
        'pkg_energy': r'\Energy Meter(rapl_package0_pkg)\Energy',
        'pp0_energy': r'\Energy Meter(rapl_package0_pp0)\Energy',
        'pp1_energy': r'\Energy Meter(rapl_package0_pp1)\Energy',
        'dram_energy': r'\Energy Meter(rapl_package0_dram)\Energy',
        'ctx_switches': r'\System\Context Switches/sec',
        'interrupts': r'\Processor Information(_Total)\Interrupts/sec',
        'freq_total': r'\Processor Information(_Total)\Actual Frequency',
        'c1_time': r'\Processor Information(_Total)\% C1 Time',
        'c2_time': r'\Processor Information(_Total)\% C2 Time',
        'c3_time': r'\Processor Information(_Total)\% C3 Time',
        'idle_time': r'\Processor Information(_Total)\% Idle Time',
        'temp': r'\Thermal Zone Information(\_TZ.TZ00)\Temperature',
        'throttle': r'\Thermal Zone Information(\_TZ.TZ00)\Throttle Reasons',
        'disk_bytes': r'\PhysicalDisk(_Total)\Disk Bytes/sec',
    }

    h_counters = {}
    for name, path in counter_defs.items():
        hc = ctypes.c_void_p()
        if pdh.PdhAddEnglishCounterW(h_query, path, 0, ctypes.byref(hc)) == 0:
            h_counters[name] = hc

    class PDH_FMT_COUNTERVALUE(ctypes.Structure):
        _fields_ = [('CStatus', ctypes.c_uint32), ('doubleValue', ctypes.c_double)]

    class PDH_RAW_COUNTER(ctypes.Structure):
        _fields_ = [
            ("CStatus", ctypes.c_uint32),
            ("TimeStamp", ctypes.c_uint64),
            ("FirstValue", ctypes.c_int64),
            ("SecondValue", ctypes.c_int64),
            ("MultiCounterData", ctypes.c_uint32)
        ]

    def read_raw(c_name: str) -> int:
        if c_name not in h_counters:
            return 0
        raw = PDH_RAW_COUNTER()
        val_type = ctypes.c_uint32()
        if pdh.PdhGetRawCounterValue(h_counters[c_name], ctypes.byref(val_type), ctypes.byref(raw)) == 0:
            return raw.FirstValue
        return 0

    def read_fmt(c_name: str) -> float:
        if c_name not in h_counters:
            return -1.0
        fmt = PDH_FMT_COUNTERVALUE()
        if pdh.PdhGetFormattedCounterValue(h_counters[c_name], 0x00000200, None, ctypes.byref(fmt)) == 0:
            return fmt.doubleValue
        return -1.0

    # Collect baseline idle snapshot
    pdh.PdhCollectQueryData(h_query)
    time.sleep(1.0)
    pdh.PdhCollectQueryData(h_query)

    idle_pkg_start = read_raw('pkg_energy')
    idle_pp0_start = read_raw('pp0_energy')
    time.sleep(1.0)
    pdh.PdhCollectQueryData(h_query)
    idle_pkg_end = read_raw('pkg_energy')
    idle_pp0_end = read_raw('pp0_energy')

    idle_pkg_w = (idle_pkg_end - idle_pkg_start) * 3.6e-9
    idle_pp0_w = (idle_pp0_end - idle_pp0_start) * 3.6e-9
    idle_uncore_w = max(0.0, idle_pkg_w - idle_pp0_w)
    idle_ctx = read_fmt('ctx_switches')
    idle_c3 = read_fmt('c3_time')
    idle_temp = read_fmt('temp')
    if idle_temp > 200: idle_temp -= 273.15

    # Run Active Hashing Workload
    hdr = b'\x01' + b'\x00'*67 + b'\x29\x00\x00\x00' + b'\xab\x00\x00\x00'
    count = int(duration_sec * 100_000_000) # ~100 MH/s * duration

    # Warmup
    bridge.execute_batch(IMPL_STAGE10_SHANI_MASM_2WAY_MTE, hdr, 0, 10_000_000)

    pdh.PdhCollectQueryData(h_query)
    t0 = time.perf_counter()
    active_pkg_start = read_raw('pkg_energy')
    active_pp0_start = read_raw('pp0_energy')
    active_pp1_start = read_raw('pp1_energy')

    bridge.execute_batch(IMPL_STAGE10_SHANI_MASM_2WAY_MTE, hdr, 0, count)

    t1 = time.perf_counter()
    pdh.PdhCollectQueryData(h_query)
    active_pkg_end = read_raw('pkg_energy')
    active_pp0_end = read_raw('pp0_energy')
    active_pp1_end = read_raw('pp1_energy')

    elapsed = t1 - t0
    mhs = (count / elapsed) / 1e6

    d_pkg = active_pkg_end - active_pkg_start
    if d_pkg < 0: d_pkg += (1 << 63)
    d_pp0 = active_pp0_end - active_pp0_start
    if d_pp0 < 0: d_pp0 += (1 << 63)
    d_pp1 = active_pp1_end - active_pp1_start
    if d_pp1 < 0: d_pp1 += (1 << 63)

    active_pkg_j = d_pkg * 3.6e-9
    active_pp0_j = d_pp0 * 3.6e-9
    active_uncore_j = max(0.0, active_pkg_j - active_pp0_j)

    active_pkg_w = active_pkg_j / elapsed
    active_pp0_w = active_pp0_j / elapsed
    active_uncore_w = active_uncore_j / elapsed

    active_ctx = read_fmt('ctx_switches')
    active_int = read_fmt('interrupts')
    active_freq = read_fmt('freq_total')
    active_c1 = read_fmt('c1_time')
    active_c2 = read_fmt('c2_time')
    active_c3 = read_fmt('c3_time')
    active_idle = read_fmt('idle_time')
    active_temp = read_fmt('temp')
    if active_temp > 200: active_temp -= 273.15
    active_throttle = read_fmt('throttle')
    active_disk = read_fmt('disk_bytes')

    pdh.PdhCloseQuery(h_query)

    res = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "steady_state_duration_s": elapsed,
        "throughput_mhs": mhs,
        "total_hashes": count,
        "idle_state": {
            "package_power_w": idle_pkg_w,
            "core_pp0_power_w": idle_pp0_w,
            "uncore_power_w": idle_uncore_w,
            "c3_residency_pct": idle_c3,
            "temperature_c": idle_temp,
            "context_switches_per_sec": idle_ctx
        },
        "active_steady_state": {
            "package_power_w": active_pkg_w,
            "core_pp0_power_w": active_pp0_w,
            "uncore_power_w": active_uncore_w,
            "core_power_fraction_pct": (active_pp0_w / active_pkg_w * 100.0) if active_pkg_w > 0 else 0.0,
            "uncore_power_fraction_pct": (active_uncore_w / active_pkg_w * 100.0) if active_pkg_w > 0 else 0.0,
            "joules_per_hash": active_pkg_j / count,
            "effective_freq_mhz": active_freq,
            "c1_residency_pct": active_c1,
            "c2_residency_pct": active_c2,
            "c3_residency_pct": active_c3,
            "idle_pct": active_idle,
            "temperature_c": active_temp,
            "throttle_flags": active_throttle,
            "context_switches_per_sec": active_ctx,
            "interrupts_per_sec": active_int,
            "disk_bytes_per_sec": active_disk,
            "gpu_power_status": "UNAVAILABLE (Integrated Intel Iris Xe GT power included in PP1/Uncore)",
            "dram_power_status": "UNAVAILABLE (Motherboard does not route DRAM RAPL MSR)",
            "instructions_retired_status": "UNAVAILABLE without ring-0 perfmon driver on Windows"
        }
    }
    return res

if __name__ == "__main__":
    data = profile_package_breakdown(duration_sec=3.0)
    print(json.dumps(data, indent=2))
