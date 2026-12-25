"""MiningJob data structure for Bitcoin block header template management and serialization.

Supports parsing and constructing standard 80-byte Bitcoin block headers:
- version (uint32, 4 bytes, little-endian)
- prev_block_hash (bytes32, 32 bytes, internal byte-order)
- merkle_root (bytes32, 32 bytes, internal byte-order)
- nTime (uint32, 4 bytes, little-endian)
- nBits (uint32, 4 bytes, little-endian)
- nonce (uint32, 4 bytes, little-endian)

Also supports extraNonce updates for modifying the merkle root during mining candidate generation.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Any, Optional


def hex_to_internal_bytes(hex_str: str) -> bytes:
    """Converts RPC display hex string (big-endian display) to 32-byte internal byte order."""
    b = bytes.fromhex(hex_str.strip())
    if len(b) != 32:
        raise ValueError(f"Expected 32 bytes hex string, got {len(b)} bytes.")
    return b[::-1]


def internal_bytes_to_hex(b: bytes) -> str:
    """Converts 32-byte internal byte order to RPC display hex string (big-endian display)."""
    if len(b) != 32:
        raise ValueError(f"Expected 32 bytes, got {len(b)} bytes.")
    return b[::-1].hex()


@dataclass
class MiningJob:
    """Represents a Bitcoin mining job template."""

    job_id: str
    version: int
    prev_block_hash: bytes  # 32 bytes internal byte order
    merkle_root: bytes      # 32 bytes internal byte order
    nTime: int
    nBits: int
    nonce_start: int = 0
    nonce_end: int = 0xFFFFFFFF
    extra_nonce1: str = ""
    extra_nonce2: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MiningJob:
        """Constructs a MiningJob from a dict of hex strings or integers."""
        job_id = str(data.get("job_id", "job_0"))
        version = int(data["version"])
        
        prev_hash_raw = data["prev_block_hash"]
        if isinstance(prev_hash_raw, str):
            prev_hash = hex_to_internal_bytes(prev_hash_raw) if len(prev_hash_raw) == 64 else bytes.fromhex(prev_hash_raw)
        else:
            prev_hash = bytes(prev_hash_raw)
            
        merkle_raw = data["merkle_root"]
        if isinstance(merkle_raw, str):
            merkle = hex_to_internal_bytes(merkle_raw) if len(merkle_raw) == 64 else bytes.fromhex(merkle_raw)
        else:
            merkle = bytes(merkle_raw)

        nTime = int(data["nTime"])
        nBits = int(data["nBits"]) if isinstance(data["nBits"], int) else int(data["nBits"], 16)
        nonce_start = int(data.get("nonce_start", 0))
        nonce_end = int(data.get("nonce_end", 0xFFFFFFFF))
        extra_nonce1 = str(data.get("extra_nonce1", ""))
        extra_nonce2 = str(data.get("extra_nonce2", ""))

        return cls(
            job_id=job_id,
            version=version,
            prev_block_hash=prev_hash,
            merkle_root=merkle,
            nTime=nTime,
            nBits=nBits,
            nonce_start=nonce_start,
            nonce_end=nonce_end,
            extra_nonce1=extra_nonce1,
            extra_nonce2=extra_nonce2,
        )

    def update_merkle_root(self, new_merkle_root: bytes) -> None:
        """Updates the merkle root (e.g. after extraNonce increment)."""
        if len(new_merkle_root) != 32:
            raise ValueError(f"Merkle root must be 32 bytes, got {len(new_merkle_root)}")
        self.merkle_root = new_merkle_root

    def serialize_header(self, nonce: int) -> bytes:
        """Serializes the block header to exact 80 bytes for a given 32-bit nonce."""
        header = (
            struct.pack("<I", self.version)
            + self.prev_block_hash
            + self.merkle_root
            + struct.pack("<I", self.nTime)
            + struct.pack("<I", self.nBits)
            + struct.pack("<I", nonce & 0xFFFFFFFF)
        )
        assert len(header) == 80, f"Header size must be exactly 80 bytes, got {len(header)}"
        return header
