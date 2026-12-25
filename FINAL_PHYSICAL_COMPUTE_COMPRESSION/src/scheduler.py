"""
Physical Compute Compressor: Energy-Aware Scheduler
Manages thread count, work partitioning, and CPU core affinity.
Evaluates Performance Cores (P-Cores) vs Efficient Cores (E-Cores) for energy efficiency.
"""

from typing import Dict, Any, List, Tuple
from physical_compute_compressor.native_bridge import get_native_bridge

class EnergyAwareScheduler:
    """Schedules workloads across heterogeneous CPU cores for optimal Joules/output."""

    # 12th Gen Intel Core i5-12450HX topology:
    # 4 P-Cores (Golden Cove): hyperthreaded => Cores 0, 1, 2, 3 (Threads 0..7)
    # 4 E-Cores (Gracemont): single-threaded => Cores 4, 5, 6, 7 (Threads 8..11)
    P_CORE_IDS = [0, 1, 2, 3]
    E_CORE_IDS = [8, 9, 10, 11]

    def __init__(self):
        self.bridge = get_native_bridge()

    def pin_to_p_core(self, core_index: int = 0):
        """Pins execution thread to a Golden Cove Performance Core."""
        target = self.P_CORE_IDS[core_index % len(self.P_CORE_IDS)]
        self.bridge.set_affinity(target)

    def pin_to_e_core(self, core_index: int = 0):
        """Pins execution thread to a Gracemont Efficient Core."""
        target = self.E_CORE_IDS[core_index % len(self.E_CORE_IDS)]
        self.bridge.set_affinity(target)

    def partition_batch(self, total_count: int, num_workers: int) -> List[Tuple[int, int]]:
        """Partitions a large batch into balanced contiguous subranges."""
        chunk_size = total_count // num_workers
        remainder = total_count % num_workers
        partitions = []
        offset = 0
        for i in range(num_workers):
            count = chunk_size + (1 if i < remainder else 0)
            partitions.append((offset, count))
            offset += count
        return partitions
