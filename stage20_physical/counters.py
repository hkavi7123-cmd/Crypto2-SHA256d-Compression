"""
Stage 20: Hardware Counters and Low-Level Telemetry
Provides direct access to CPU execution cycles (x86_64 RDTSC),
process CPU time, wall-clock timing, and system memory state.
"""

import sys
import os
import platform
import time
import ctypes
from enum import Enum
from typing import Dict, Any, Optional

class CounterStatus(str, Enum):
    MEASURED = "MEASURED"
    ESTIMATED = "ESTIMATED"
    UNAVAILABLE = "UNAVAILABLE"

class HardwareRDTSC:
    """Direct hardware cycle counter using x86_64 RDTSC machine code."""
    
    def __init__(self):
        self._available = False
        self._func = None
        self._alloc_addr = None
        self._init_rdtsc()

    def _init_rdtsc(self):
        if platform.machine().lower() not in ("amd64", "x86_64"):
            return
        if sys.platform != "win32":
            return
        
        try:
            kernel32 = ctypes.windll.kernel32
            kernel32.VirtualAlloc.restype = ctypes.c_void_p
            kernel32.VirtualAlloc.argtypes = [
                ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_uint32
            ]
            kernel32.VirtualFree.argtypes = [
                ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32
            ]

            # x86_64 machine code:
            # 0F 31             rdtsc (EDX:EAX)
            # 48 C1 E2 20       shl rdx, 32
            # 48 09 D0          or rax, rdx
            # C3                ret
            code = bytes([0x0F, 0x31, 0x48, 0xC1, 0xE2, 0x20, 0x48, 0x09, 0xD0, 0xC3])
            PAGE_EXECUTE_READWRITE = 0x40
            MEM_COMMIT = 0x1000
            MEM_RESERVE = 0x2000

            addr = kernel32.VirtualAlloc(0, len(code), MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE)
            if addr:
                ctypes.memmove(addr, code, len(code))
                self._func = ctypes.CFUNCTYPE(ctypes.c_uint64)(addr)
                self._alloc_addr = addr
                # Verify execution
                c1 = self._func()
                c2 = self._func()
                if c2 >= c1:
                    self._available = True
        except Exception:
            self._available = False

    def is_available(self) -> bool:
        return self._available

    def read(self) -> int:
        if self._available and self._func:
            return int(self._func())
        return int(time.perf_counter_ns())

    def close(self):
        if self._alloc_addr:
            try:
                ctypes.windll.kernel32.VirtualFree(self._alloc_addr, 0, 0x8000)
            except Exception:
                pass
            self._alloc_addr = None
            self._func = None
            self._available = False

    def __del__(self):
        self.close()

# Global hardware rdtsc singleton
_RDTSC_INSTANCE: Optional[HardwareRDTSC] = None

def get_rdtsc() -> HardwareRDTSC:
    global _RDTSC_INSTANCE
    if _RDTSC_INSTANCE is None:
        _RDTSC_INSTANCE = HardwareRDTSC()
    return _RDTSC_INSTANCE

def get_processor_info() -> Dict[str, Any]:
    """Retrieve processor frequency and nominal clock info from Windows powrprof."""
    info = {
        "processor": platform.processor(),
        "logical_cores": os.cpu_count() or 1,
        "max_mhz": None,
        "current_mhz": None,
        "status": CounterStatus.UNAVAILABLE
    }
    
    if sys.platform == "win32":
        try:
            from ctypes import wintypes
            class PROCESSOR_POWER_INFORMATION(ctypes.Structure):
                _fields_ = [
                    ('Number', wintypes.ULONG),
                    ('MaxMhz', wintypes.ULONG),
                    ('CurrentMhz', wintypes.ULONG),
                    ('MhzLimit', wintypes.ULONG),
                    ('MaxIdleState', wintypes.ULONG),
                    ('CurrentIdleState', wintypes.ULONG),
                ]
            cores = info["logical_cores"]
            buf = (PROCESSOR_POWER_INFORMATION * cores)()
            status = ctypes.windll.powrprof.CallNtPowerInformation(11, None, 0, ctypes.byref(buf), ctypes.sizeof(buf))
            if status == 0 and cores > 0:
                info["max_mhz"] = int(buf[0].MaxMhz)
                info["current_mhz"] = int(buf[0].CurrentMhz)
                info["status"] = CounterStatus.MEASURED
        except Exception:
            pass
            
    return info

def get_os_memory_info() -> Dict[str, Any]:
    """Retrieve process working set and page fault count via psapi."""
    info = {
        "working_set_bytes": 0,
        "peak_working_set_bytes": 0,
        "page_faults": 0,
        "status": CounterStatus.UNAVAILABLE
    }
    
    if sys.platform == "win32":
        try:
            from ctypes import wintypes
            class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
                _fields_ = [
                    ('cb', wintypes.DWORD),
                    ('PageFaultCount', wintypes.DWORD),
                    ('PeakWorkingSetSize', ctypes.c_size_t),
                    ('WorkingSetSize', ctypes.c_size_t),
                    ('QuotaPeakPagedPoolUsage', ctypes.c_size_t),
                    ('QuotaPagedPoolUsage', ctypes.c_size_t),
                    ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t),
                    ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                    ('PagefileUsage', ctypes.c_size_t),
                    ('PeakPagefileUsage', ctypes.c_size_t),
                ]
            pmc = PROCESS_MEMORY_COUNTERS()
            pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
            h_proc = ctypes.windll.kernel32.GetCurrentProcess()
            if ctypes.windll.psapi.GetProcessMemoryInfo(h_proc, ctypes.byref(pmc), pmc.cb):
                info["working_set_bytes"] = int(pmc.WorkingSetSize)
                info["peak_working_set_bytes"] = int(pmc.PeakWorkingSetSize)
                info["page_faults"] = int(pmc.PageFaultCount)
                info["status"] = CounterStatus.MEASURED
        except Exception:
            pass
            
    return info

class ExecutionTimer:
    """Context manager and tracker for physical execution timing and cycles."""
    
    def __init__(self):
        self.rdtsc = get_rdtsc()
        self.start_wall_ns: int = 0
        self.stop_wall_ns: int = 0
        self.start_cpu_ns: int = 0
        self.stop_cpu_ns: int = 0
        self.start_cycles: int = 0
        self.stop_cycles: int = 0

    def start(self):
        self.start_wall_ns = time.perf_counter_ns()
        self.start_cpu_ns = time.process_time_ns()
        self.start_cycles = self.rdtsc.read()

    def stop(self):
        self.stop_cycles = self.rdtsc.read()
        self.stop_cpu_ns = time.process_time_ns()
        self.stop_wall_ns = time.perf_counter_ns()

    @property
    def wall_clock_seconds(self) -> float:
        return (self.stop_wall_ns - self.start_wall_ns) / 1e9

    @property
    def cpu_seconds(self) -> float:
        return (self.stop_cpu_ns - self.start_cpu_ns) / 1e9

    @property
    def elapsed_cycles(self) -> int:
        diff = self.stop_cycles - self.start_cycles
        return max(0, diff)

    @property
    def cycles_status(self) -> CounterStatus:
        return CounterStatus.MEASURED if self.rdtsc.is_available() else CounterStatus.ESTIMATED
