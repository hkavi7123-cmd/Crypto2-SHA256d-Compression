"""Bitcoin Block Header Parsing and Serialization.

Provides data structure and serialization methods for standard 80-byte Bitcoin block headers.

Structure of 80-byte Bitcoin Block Header:
  - Version: 4 bytes (int32 / uint32 little-endian)
  - Previous Block Hash: 32 bytes (little-endian byte order)
  - Merkle Root: 32 bytes (little-endian byte order)
  - Timestamp: 4 bytes (uint32 little-endian)
  - nBits: 4 bytes (uint32 compact target representation little-endian)
  - Nonce: 4 bytes (uint32 little-endian)
"""

from __future__ import annotations

import struct
from typing import Any


class BitcoinBlockHeader:
    """Represents a standard 80-byte Bitcoin Block Header."""

    def __init__(
        self,
        version: int,
        prev_block_hash: bytes,
        merkle_root: bytes,
        timestamp: int,
        nbits: int,
        nonce: int,
    ) -> None:
        if len(prev_block_hash) != 32:
            raise ValueError(f"prev_block_hash must be 32 bytes, got {len(prev_block_hash)}")
        if len(merkle_root) != 32:
            raise ValueError(f"merkle_root must be 32 bytes, got {len(merkle_root)}")
        if not (0 <= version <= 0xFFFFFFFF):
            raise ValueError(f"version out of 32-bit range: {version}")
        if not (0 <= timestamp <= 0xFFFFFFFF):
            raise ValueError(f"timestamp out of 32-bit range: {timestamp}")
        if not (0 <= nbits <= 0xFFFFFFFF):
            raise ValueError(f"nbits out of 32-bit range: {nbits}")
        if not (0 <= nonce <= 0xFFFFFFFF):
            raise ValueError(f"nonce out of 32-bit range: {nonce}")

        self.version = version
        self.prev_block_hash = prev_block_hash  # 32 bytes
        self.merkle_root = merkle_root  # 32 bytes
        self.timestamp = timestamp
        self.nbits = nbits
        self.nonce = nonce

    def to_bytes(self) -> bytes:
        """Serializes the block header into standard 80-byte binary format."""
        header76 = struct.pack(
            "<I32s32sII",
            self.version,
            self.prev_block_hash,
            self.merkle_root,
            self.timestamp,
            self.nbits,
        )
        return header76 + struct.pack("<I", self.nonce)

    @property
    def header76(self) -> bytes:
        """Returns the 76-byte header prefix (excluding nonce)."""
        return struct.pack(
            "<I32s32sII",
            self.version,
            self.prev_block_hash,
            self.merkle_root,
            self.timestamp,
            self.nbits,
        )

    @classmethod
    def from_bytes(cls, data: bytes) -> BitcoinBlockHeader:
        """Parses an 80-byte binary Bitcoin block header."""
        if len(data) != 80:
            raise ValueError(f"Bitcoin block header must be 80 bytes, got {len(data)}")

        version, prev_hash, merkle, ts, nbits, nonce = struct.unpack("<I32s32sIII", data)
        return cls(
            version=version,
            prev_block_hash=prev_hash,
            merkle_root=merkle,
            timestamp=ts,
            nbits=nbits,
            nonce=nonce,
        )

    @classmethod
    def from_hex(cls, hex_str: str) -> BitcoinBlockHeader:
        """Parses an 80-byte hex-encoded Bitcoin block header string."""
        raw_bytes = bytes.fromhex(hex_str.strip())
        return cls.from_bytes(raw_bytes)

    def to_hex(self) -> str:
        """Returns hex string representation of the 80-byte header."""
        return self.to_bytes().hex()

    def to_dict(self) -> dict[str, Any]:
        """Returns a dictionary representation of the header."""
        return {
            "version": self.version,
            "prev_block_hash": self.prev_block_hash.hex(),
            "prev_block_hash_display": self.prev_block_hash[::-1].hex(),
            "merkle_root": self.merkle_root.hex(),
            "merkle_root_display": self.merkle_root[::-1].hex(),
            "timestamp": self.timestamp,
            "nbits": hex(self.nbits),
            "nonce": self.nonce,
            "header80_hex": self.to_hex(),
        }
