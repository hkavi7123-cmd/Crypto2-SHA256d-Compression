"""Host Controller Interface for Stage 12 FPGA SHA-256d Accelerator.

Implements two communication modes:
1. Host-Fed Nonce Mode: Host streams individual nonces (or small batches) to the FPGA.
   Bounded by communication bandwidth (e.g. 115200 baud UART or USB 2.0 High-Speed).
2. Autonomous Nonce Mode: Host sends single 80-byte header, target, and nonce range [start, max].
   The FPGA generates nonces internally, fully eliminating bus latency and host CPU overhead.
"""

import time
import struct
from typing import Optional, Tuple, Dict, Any, List

class FPGAHostController:
    def __init__(self, port: Optional[str] = None, baudrate: int = 115200):
        self.port = port
        self.baudrate = baudrate
        self.serial_conn = None
        self.is_connected = False

    def connect(self) -> bool:
        if self.port is None:
            return False
        try:
            import serial
            self.serial_conn = serial.Serial(self.port, self.baudrate, timeout=1.0)
            self.is_connected = True
            return True
        except Exception:
            self.is_connected = False
            return False

    def disconnect(self):
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
        self.is_connected = False

    def send_autonomous_job(
        self,
        midstate: List[int],
        w0: int,
        w1: int,
        w2: int,
        start_nonce: int,
        max_nonce: int,
        target_words: List[int]
    ) -> bytes:
        """Packs a single autonomous job descriptor (84 bytes payload)."""
        # Format:
        # CMD_AUTONOMOUS (1 byte: 0x01)
        # Midstate: 8 x 32-bit (32 bytes)
        # W0, W1, W2: 3 x 32-bit (12 bytes)
        # Start Nonce, Max Nonce: 2 x 32-bit (8 bytes)
        # Target: 8 x 32-bit (32 bytes)
        # Total = 85 bytes
        payload = struct.pack(
            ">B8I3I2I8I",
            0x01,
            *midstate,
            w0, w1, w2,
            start_nonce, max_nonce,
            *target_words
        )
        return payload

    def send_host_fed_batch(self, nonces: List[int]) -> bytes:
        """Packs a batch of nonces in host-fed mode.
        Each nonce requires 4 bytes header overhead."""
        payload = bytearray([0x02]) # CMD_HOST_FED
        payload.extend(struct.pack(f">{len(nonces)}I", *nonces))
        return bytes(payload)
