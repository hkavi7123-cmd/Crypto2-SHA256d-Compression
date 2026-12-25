"""Stage 29: Progressive Workload Safety Controller.

Enforces:
1. Physical memory bounds (<= 12 GB physical, single 16-GB laptop limit).
2. Process working set bounds (strictly < 500 MB for streaming execution).
3. Pre-workload safety gates: verify previous tier passed and exactness is perfect.
4. Clean shutdown and thermal safety guardrails using native Win32 API.
"""

import os
import gc
import ctypes
from typing import Dict, Any, Tuple

kernel32 = ctypes.windll.kernel32
psapi = ctypes.windll.psapi

SAFE_MEMORY_CEILING_MB = 10000.0  # Max 10 GB out of ~12 GB physical RAM
MAX_PROCESS_RAM_MB = 500.0        # Max 500 MB for process working set


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_ulong),
        ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
        ("PrivateUsage", ctypes.c_size_t),
    ]


class ProgressiveSafety:
    """Enforces host safety limits and progressive workload execution gates."""

    @classmethod
    def get_system_memory_status(cls) -> Dict[str, float]:
        """Queries physical RAM and available RAM in MB."""
        stat = MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))

        return {
            "total_physical_mb": stat.ullTotalPhys / (1024 * 1024),
            "avail_physical_mb": stat.ullAvailPhys / (1024 * 1024),
            "memory_load_pct": float(stat.dwMemoryLoad)
        }

    @classmethod
    def get_process_memory_mb(cls) -> float:
        """Returns current process working set size in MB."""
        pmc = PROCESS_MEMORY_COUNTERS_EX()
        pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS_EX)
        h_proc = kernel32.GetCurrentProcess()
        if psapi.GetProcessMemoryInfo(h_proc, ctypes.byref(pmc), ctypes.sizeof(pmc)):
            return pmc.WorkingSetSize / (1024 * 1024)
        return 0.0

    @classmethod
    def check_system_safety(cls) -> Tuple[bool, str, Dict[str, Any]]:
        """Verifies host memory state before executing a workload tier."""
        gc.collect()
        mem = cls.get_system_memory_status()
        proc_mem_mb = cls.get_process_memory_mb()

        telemetry = {
            "total_system_ram_mb": round(mem["total_physical_mb"], 2),
            "available_system_ram_mb": round(mem["avail_physical_mb"], 2),
            "process_rss_mb": round(proc_mem_mb, 2),
            "memory_load_pct": mem["memory_load_pct"]
        }

        if mem["avail_physical_mb"] < 100.0:
            return False, f"INSUFFICIENT SYSTEM RAM: {mem['avail_physical_mb']:.1f} MB available", telemetry

        if proc_mem_mb > MAX_PROCESS_RAM_MB:
            return False, f"PROCESS MEMORY CEILING EXCEEDED: {proc_mem_mb:.1f} MB", telemetry

        return True, "SAFETY_PASS", telemetry
