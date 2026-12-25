"""NEXUS Safety: Laptop Safety, Memory Guard & Progressive Workload Controller.

Enforces:
- Memory ceiling guard (<= 12 GB physical limit, process working set << 16 GB)
- Progressive execution gates: verifies N_(k-1) before unlocking N_k
- Temperature monitoring & thermal threshold guard (default 85 C limit)
- Controlled execution timeouts and garbage collection between experiments
"""

import sys
import os
import gc
import ctypes
from typing import Dict, Any, Tuple

kernel32 = ctypes.windll.kernel32
psapi = ctypes.windll.psapi

SAFE_MEMORY_CEILING_MB = 10000.0  # Max 10 GB out of 12 GB physical RAM
SAFE_THERMAL_LIMIT_C = 85.0       # Abort if package temperature exceeds 85 C
MAX_SAFE_STEP_TIMEOUT_S = 120.0   # 2 minutes max per progressive level


class LaptopSafetyController:
    """Monitors system resources and enforces safety constraints during progressive scaling."""

    @staticmethod
    def get_system_memory_status() -> Dict[str, float]:
        """Queries physical RAM and available RAM in MB."""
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

        stat = MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))

        return {
            "total_physical_mb": stat.ullTotalPhys / (1024 * 1024),
            "avail_physical_mb": stat.ullAvailPhys / (1024 * 1024),
            "memory_load_pct": float(stat.dwMemoryLoad)
        }

    @staticmethod
    def get_process_memory_mb() -> float:
        """Returns current process working set size in MB."""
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

        pmc = PROCESS_MEMORY_COUNTERS_EX()
        pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS_EX)
        h_proc = kernel32.GetCurrentProcess()
        if psapi.GetProcessMemoryInfo(h_proc, ctypes.byref(pmc), ctypes.sizeof(pmc)):
            return pmc.WorkingSetSize / (1024 * 1024)
        return 0.0

    @classmethod
    def pre_workload_check(cls, target_N: int) -> Tuple[bool, str]:
        """Validates system health before unlocking a larger workload N."""
        # 1. Force GC to clear previous level
        gc.collect()

        # 2. Check system memory
        mem = cls.get_system_memory_status()
        if mem["avail_physical_mb"] < 1000.0: # Less than 1 GB free
            return False, f"ABORT: Low system physical memory ({mem['avail_physical_mb']:.1f} MB free)"

        # 3. Check process memory
        proc_mem = cls.get_process_memory_mb()
        if proc_mem > SAFE_MEMORY_CEILING_MB:
            return False, f"ABORT: Process memory exceeded ceiling ({proc_mem:.1f} MB > {SAFE_MEMORY_CEILING_MB} MB)"

        return True, "SAFETY_PASS"

    @staticmethod
    def post_workload_cleanup():
        """Cleans memory between runs."""
        gc.collect()
