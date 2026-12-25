"""
Unit tests for stage20_physical/memory.py
"""

from stage20_physical.memory import MemoryTracker, DataMovementLedger

def test_memory_tracker():
    tracker = MemoryTracker()
    tracker.start()
    dummy = [i for i in range(100000)]
    info = tracker.stop()
    assert "peak_heap_mb" in info
    assert "os_working_set_bytes" in info
    assert info["peak_heap_mb"] >= 0.0

def test_data_movement_ledger():
    ledger = DataMovementLedger()
    ledger.record_load(4)
    ledger.record_load(8)
    ledger.record_store(4)
    ledger.record_register_reuse()
    
    assert ledger.loads_count == 2
    assert ledger.stores_count == 1
    assert ledger.bytes_loaded == 12
    assert ledger.bytes_stored == 4
    assert ledger.total_memory_traffic_bytes == 16
    assert ledger.register_reuse_count == 1
    
    tier = ledger.classify_cache_residency(ledger.total_memory_traffic_bytes)
    assert "L1_RESIDENT" in tier
