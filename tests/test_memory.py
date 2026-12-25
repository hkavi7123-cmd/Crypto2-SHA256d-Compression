"""Unit tests for Memory Traffic Ledger."""

import sys
import os
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from entropy.memory import MemoryTrafficLedger, CacheLevel


def test_memory_ledger_operations():
    mem = MemoryTrafficLedger()
    mem.record_store(0x1000, 8, CacheLevel.L1)
    mem.record_load(0x1000, 8, CacheLevel.L1)
    mem.record_load(0x2000, 16, CacheLevel.DRAM)

    assert mem.loads_count == 2
    assert mem.stores_count == 1
    assert mem.bytes_written == 8
    assert mem.bytes_read == 24
    assert mem.total_bytes_transferred() == 32
    assert mem.cache_distribution[CacheLevel.L1.value] == 16
    assert mem.cache_distribution[CacheLevel.DRAM.value] == 16
