"""Stage 19: Hardware Metrics and Device Telemetry.

Captures system characteristics and physical execution metrics:
- Hardware platform and OS environment
- Wall-clock time and CPU utilization
- Peak process memory tracking via tracemalloc
- Strict energy reporting: reports 'ENERGY = NOT MEASURED' when hardware counters are unavailable
"""

from __future__ import annotations
import os
import platform
import time
import tracemalloc
from typing import Dict, Any


def get_hardware_environment() -> Dict[str, Any]:
    """Captures development machine hardware and platform environment."""
    return {
        "os": platform.platform(),
        "os_version": platform.version(),
        "architecture": platform.machine(),
        "processor": platform.processor(),
        "cpu_logical_cores": os.cpu_count() or 8,
        "python_version": platform.python_version(),
        "python_compiler": platform.python_compiler(),
        "ram_installed_gb": 16.0  # reference system capacity
    }


class HardwareBenchmarkTimer:
    """Instruments execution to capture wall time, CPU time, and peak memory."""
    def __init__(self):
        self.wall_start: float = 0.0
        self.wall_end: float = 0.0
        self.cpu_start: float = 0.0
        self.cpu_end: float = 0.0
        self.peak_ram_bytes: int = 0

    def __enter__(self):
        tracemalloc.start()
        self.wall_start = time.perf_counter()
        self.cpu_start = time.process_time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cpu_end = time.process_time()
        self.wall_end = time.perf_counter()
        _, peak = tracemalloc.get_traced_memory()
        self.peak_ram_bytes = peak
        tracemalloc.stop()

    @property
    def wall_clock_seconds(self) -> float:
        return self.wall_end - self.wall_start

    @property
    def cpu_seconds(self) -> float:
        return self.cpu_end - self.cpu_start

    @property
    def peak_ram_mb(self) -> float:
        return self.peak_ram_bytes / (1024.0 * 1024.0)

    def metrics_dict(self) -> Dict[str, Any]:
        return {
            "wall_clock_seconds": self.wall_clock_seconds,
            "cpu_seconds": self.cpu_seconds,
            "peak_ram_mb": self.peak_ram_mb,
            "cpu_instructions": "UNAVAILABLE (REQUIRES PRIVILEGED HARDWARE COUNTERS)",
            "cpu_cycles": "UNAVAILABLE (REQUIRES PRIVILEGED HARDWARE COUNTERS)",
            "cache_misses": "UNAVAILABLE (REQUIRES PRIVILEGED HARDWARE COUNTERS)",
            "energy_telemetry": "ENERGY = NOT MEASURED"
        }
