"""Stage 12-B Minimal Binary Host Communication Protocol.

Standardized Protocol Specification:
1. Host Command Packet (126 bytes):
   - 2B Sync: 0xAA55
   - 1B Command:
     * 0x01 = CMD_START_JOB
     * 0x02 = CMD_TRIGGER_SELFTEST
     * 0x03 = CMD_QUERY_STATUS
     * 0x04 = CMD_ABORT
   - 1B Flags / Engine Mask
   - 80B Bitcoin Header (80 bytes)
   - 32B PoW Target (32 bytes big-endian)
   - 4B Start Nonce (32-bit unsigned)
   - 4B End Nonce (32-bit unsigned)

2. FPGA Response Packet (49 bytes):
   - 2B Sync: 0x55AA
   - 1B Status Code:
     * 0x00 = STATUS_IDLE
     * 0x01 = STATUS_MATCH_FOUND
     * 0x02 = STATUS_RANGE_EXHAUSTED
     * 0x03 = STATUS_SELFTEST_PASS
     * 0xEE = STATUS_ERROR / MISMATCH
   - 4B Winning Nonce (32-bit integer)
   - 32B 256-bit Digest (32 bytes)
   - 8B 64-bit Hardware Cycle Counter
   - 2B CRC16 Checksum
"""

import struct
from typing import Tuple, Optional, Dict, Any

SYNC_HOST = 0xAA55
SYNC_FPGA = 0x55AA

CMD_START_JOB       = 0x01
CMD_TRIGGER_SELFTEST= 0x02
CMD_QUERY_STATUS    = 0x03
CMD_ABORT           = 0x04

STATUS_IDLE            = 0x00
STATUS_MATCH_FOUND     = 0x01
STATUS_RANGE_EXHAUSTED = 0x02
STATUS_SELFTEST_PASS   = 0x03
STATUS_ERROR           = 0xEE

def crc16_ccitt(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc = (crc >> 8) | ((crc & 0xFF) << 8)
        crc ^= b
        crc ^= (crc & 0xFF) >> 4
        crc ^= ((crc << 8) << 4) & 0xFFFF
        crc ^= ((crc & 0xFF) << 5) | ((crc & 0xFF) >> 3)
    return crc & 0xFFFF

def build_job_packet(header_80: bytes, target_256: bytes, start_nonce: int, end_nonce: int) -> bytes:
    assert len(header_80) == 80
    assert len(target_256) == 32
    body = struct.pack(">HB B", SYNC_HOST, CMD_START_JOB, 0x00) + header_80 + target_256 + struct.pack(">II", start_nonce, end_nonce)
    crc = crc16_ccitt(body)
    return body + struct.pack(">H", crc)

def build_selftest_packet() -> bytes:
    dummy_hdr = b"\x00" * 80
    dummy_tgt = b"\xFF" * 32
    body = struct.pack(">HB B", SYNC_HOST, CMD_TRIGGER_SELFTEST, 0x00) + dummy_hdr + dummy_tgt + struct.pack(">II", 0, 0)
    crc = crc16_ccitt(body)
    return body + struct.pack(">H", crc)

def parse_fpga_response(pkt: bytes) -> Optional[Dict[str, Any]]:
    if len(pkt) < 49:
        return None
    sync, status, nonce = struct.unpack(">H B I", pkt[:7])
    if sync != SYNC_FPGA:
        return None
    digest = pkt[7:39]
    cycle_count = struct.unpack(">Q", pkt[39:47])[0]
    crc_rcvd = struct.unpack(">H", pkt[47:49])[0]
    crc_calc = crc16_ccitt(pkt[:47])
    if crc_rcvd != crc_calc:
        return None

    return {
        "status": status,
        "nonce": nonce,
        "digest": digest,
        "cycle_count": cycle_count
    }
