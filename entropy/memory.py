"""Explicit memory traffic and cache hierarchy ledger."""

from enum import Enum
from typing import Dict, List, Any, Optional


class CacheLevel(str, Enum):
    REGISTER = "REGISTER"
    L1 = "L1"
    L2 = "L2"
    L3 = "L3"
    DRAM = "DRAM"
    NOT_MEASURED = "NOT_MEASURED"


class MemoryEvent:
    __slots__ = ('is_write', 'address', 'size_bytes', 'cache_level', 'op_id')

    def __init__(
        self,
        is_write: bool,
        address: int,
        size_bytes: int,
        cache_level: CacheLevel = CacheLevel.NOT_MEASURED,
        op_id: Optional[str] = None
    ):
        self.is_write = is_write
        self.address = address
        self.size_bytes = size_bytes
        self.cache_level = cache_level
        self.op_id = op_id

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": "STORE" if self.is_write else "LOAD",
            "address": f"0x{self.address:08x}",
            "size_bytes": self.size_bytes,
            "cache_level": self.cache_level.value,
            "op_id": self.op_id
        }


class MemoryTrafficLedger:
    """Tracks explicit loads, stores, byte volumes, and cache hierarchy distribution."""
    def __init__(self):
        self.loads_count = 0
        self.stores_count = 0
        self.bytes_read = 0
        self.bytes_written = 0
        self.events: List[MemoryEvent] = []
        self.cache_distribution: Dict[str, int] = {lvl.value: 0 for lvl in CacheLevel}

    def record_load(
        self,
        address: int,
        size_bytes: int = 4,
        cache_level: CacheLevel = CacheLevel.NOT_MEASURED,
        op_id: Optional[str] = None
    ) -> None:
        self.loads_count += 1
        self.bytes_read += size_bytes
        self.cache_distribution[cache_level.value] += size_bytes
        self.events.append(MemoryEvent(False, address, size_bytes, cache_level, op_id))

    def record_store(
        self,
        address: int,
        size_bytes: int = 4,
        cache_level: CacheLevel = CacheLevel.NOT_MEASURED,
        op_id: Optional[str] = None
    ) -> None:
        self.stores_count += 1
        self.bytes_written += size_bytes
        self.cache_distribution[cache_level.value] += size_bytes
        self.events.append(MemoryEvent(True, address, size_bytes, cache_level, op_id))

    def total_bytes_transferred(self) -> int:
        return self.bytes_read + self.bytes_written

    def total_memory_ops(self) -> int:
        return self.loads_count + self.stores_count

    def to_dict(self) -> Dict[str, Any]:
        return {
            "loads_count": self.loads_count,
            "stores_count": self.stores_count,
            "bytes_read": self.bytes_read,
            "bytes_written": self.bytes_written,
            "total_bytes": self.total_bytes_transferred(),
            "total_memory_ops": self.total_memory_ops(),
            "cache_distribution_bytes": self.cache_distribution,
            "events_count": len(self.events)
        }
