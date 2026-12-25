"""
Physical Compute Compressor: Buffer Manager
Pre-allocates cache-line aligned (64-byte) memory pools to eliminate dynamic
heap allocations, minimize memory fragmentation, and avoid false sharing.
"""

import ctypes
from typing import Optional

class AlignedBufferPool:
    """Manages 64-byte aligned working buffers for batched execution."""

    def __init__(self, capacity_bytes: int = 64 * 1024 * 1024): # 64 MB default pool
        self.capacity = capacity_bytes
        self.raw_buf = (ctypes.c_uint8 * (capacity_bytes + 64))()
        raw_addr = ctypes.addressof(self.raw_buf)
        offset = (64 - (raw_addr % 64)) % 64
        self.aligned_addr = raw_addr + offset
        self.offset = 0

    def reset(self):
        self.offset = 0

    def allocate(self, size_bytes: int) -> int:
        """Returns aligned memory address within the pool."""
        # Align size to 64 bytes
        aligned_size = (size_bytes + 63) & ~63
        if self.offset + aligned_size > self.capacity:
            self.reset()
        addr = self.aligned_addr + self.offset
        self.offset += aligned_size
        return addr

class BufferManager:
    """Singleton buffer manager for zero-allocation execution paths."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(BufferManager, cls).__new__(cls)
            cls._instance.pool = AlignedBufferPool()
        return cls._instance

    def get_pool(self) -> AlignedBufferPool:
        return self.pool
