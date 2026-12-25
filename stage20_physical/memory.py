"""
Stage 20: Memory Architecture and Data Movement Accounting
Models and tracks physical memory traffic, working set sizes,
cache residency tiers, and register-to-memory spill ratios.
"""

import sys
import tracemalloc
from typing import Dict, Any, Tuple
from stage20_physical.counters import get_os_memory_info

# Physical CPU Cache Hierarchy for Intel Core i7-12700H
L1_CACHE_BYTES = 32 * 1024         # 32 KB L1 Data per core
L2_CACHE_BYTES = 1280 * 1024       # 1.25 MB L2 per core
L3_LLC_BYTES = 24 * 1024 * 1024    # 24 MB Shared L3 Cache

class MemoryTracker:
    """Tracks physical memory allocations and OS working set."""

    def __init__(self):
        self._tracemalloc_active = False
        self._start_ws = 0
        self._start_peak_ws = 0
        self._start_faults = 0

    def start(self):
        if not tracemalloc.is_tracing():
            tracemalloc.start()
            self._tracemalloc_active = True
        else:
            self._tracemalloc_active = False
            
        tracemalloc.reset_peak()
        os_info = get_os_memory_info()
        self._start_ws = os_info["working_set_bytes"]
        self._start_peak_ws = os_info["peak_working_set_bytes"]
        self._start_faults = os_info["page_faults"]

    def stop(self) -> Dict[str, Any]:
        current_heap, peak_heap = tracemalloc.get_traced_memory()
        if self._tracemalloc_active:
            tracemalloc.stop()

        os_info = get_os_memory_info()
        ws = os_info["working_set_bytes"]
        peak_ws = max(os_info["peak_working_set_bytes"], self._start_peak_ws)
        faults = max(0, os_info["page_faults"] - self._start_faults)

        return {
            "traced_heap_current_bytes": current_heap,
            "traced_heap_peak_bytes": peak_heap,
            "peak_heap_mb": peak_heap / (1024 * 1024),
            "os_working_set_bytes": ws,
            "os_peak_working_set_bytes": peak_ws,
            "page_faults_during_run": faults
        }

class DataMovementLedger:
    """
    Explicit physical data movement ledger.
    Measures bytes transferred across memory/register boundaries.
    """

    def __init__(self):
        self.loads_count: int = 0
        self.stores_count: int = 0
        self.bytes_loaded: int = 0
        self.bytes_stored: int = 0
        self.register_reuse_count: int = 0

    def record_load(self, bytes_count: int = 4):
        self.loads_count += 1
        self.bytes_loaded += bytes_count

    def record_store(self, bytes_count: int = 4):
        self.stores_count += 1
        self.bytes_stored += bytes_count

    def record_register_reuse(self):
        self.register_reuse_count += 1

    @property
    def total_memory_traffic_bytes(self) -> int:
        return self.bytes_loaded + self.bytes_stored

    def classify_cache_residency(self, working_set_bytes: int) -> str:
        """Determines physical cache residency tier."""
        if working_set_bytes <= L1_CACHE_BYTES:
            return "L1_RESIDENT (LOWEST ENERGY)"
        elif working_set_bytes <= L2_CACHE_BYTES:
            return "L2_RESIDENT (MODERATE ENERGY)"
        elif working_set_bytes <= L3_LLC_BYTES:
            return "LLC_RESIDENT (HIGHER ENERGY)"
        else:
            return "DRAM_BOUND (MAXIMUM DATA MOVEMENT ENERGY)"

    def summary(self) -> Dict[str, Any]:
        total_traffic = self.total_memory_traffic_bytes
        total_accesses = self.loads_count + self.stores_count
        reg_ratio = (
            self.register_reuse_count / max(1, self.register_reuse_count + total_accesses)
        )
        return {
            "loads_count": self.loads_count,
            "stores_count": self.stores_count,
            "total_accesses": total_accesses,
            "bytes_loaded": self.bytes_loaded,
            "bytes_stored": self.bytes_stored,
            "total_memory_traffic_bytes": total_traffic,
            "register_reuse_count": self.register_reuse_count,
            "register_reuse_ratio": reg_ratio,
            "cache_residency_tier": self.classify_cache_residency(total_traffic)
        }
