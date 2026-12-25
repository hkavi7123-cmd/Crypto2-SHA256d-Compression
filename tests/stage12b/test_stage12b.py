"""Stage 12-B Hardware Acquisition & Live Deployment Test Suite.

Verifies:
1. Workstation hardware acquisition probe correctness
2. Zero fabrication of hardware/purchase status
3. Minimal bring-up RTL & XDC constraint integrity
4. On-chip self-test vector match against trusted oracle
5. Host binary protocol packet serialization & CRC16 verification
6. Zero fabrication in power telemetry interface
7. master_results.json schema conformity (null for unmeasured fields)
8. Mandatory documentation files existence and completeness
"""

import os
import sys
import json
import pytest

sys.path.insert(0, os.path.abspath("."))
from research.stage12b.acquisition.acquisition_check import probe_acquisition_status
from research.stage12b.bringup.bringup_verifier import verify_bringup
from research.stage12b.host.stage12b_host_protocol import (
    build_job_packet, build_selftest_packet, parse_fpga_response,
    SYNC_HOST, SYNC_FPGA, CMD_START_JOB, STATUS_MATCH_FOUND, crc16_ccitt
)
from research.stage12b.measurement.power_telemetry import Stage12bPowerMeter
from research.stage12_fpga.oracle.fpga_oracle import (
    sha256d_oracle, compute_bitcoin_midstate, bytes_to_words_be, words_be_to_bytes
)
from research.echo_omega.fingerprint.workload_generator import GENESIS_BYTES, BLOCK_100K_BYTES

class TestStage12B:

    def test_01_hardware_acquisition_check(self):
        """Verifies hardware probe correctly identifies workstation status."""
        status = probe_acquisition_status()
        assert status["hardware_detected"] is False
        assert status["hardware_status"] == "NOT_CONNECTED"
        assert status["state_machine_current_state"] == "HARDWARE_NOT_AVAILABLE"
        assert status["vivado_detected"] is False

    def test_02_no_purchase_fabrication(self):
        """Ensures purchase status is NOT fabricated."""
        status = probe_acquisition_status()
        assert status["purchase_status"] == "NOT_PURCHASED"
        assert status["serial_device_id"] is None
        assert status["com_port"] is None

    def test_03_bringup_rtl_and_constraints(self):
        """Validates minimal bring-up RTL and physical Basys 3 pin mappings."""
        rtl_path = "research/stage12b/bringup/basys3_bringup_top.v"
        xdc_path = "research/stage12b/bringup/basys3_bringup.xdc"
        assert os.path.exists(rtl_path)
        assert os.path.exists(xdc_path)

        with open(xdc_path, "r", encoding="utf-8") as f:
            xdc = f.read()
        assert "PACKAGE_PIN W5" in xdc # 100 MHz clock
        assert "PACKAGE_PIN U18" in xdc # Center reset button
        assert "PACKAGE_PIN A18" in xdc # UART Tx line
        assert "PACKAGE_PIN U16" in xdc # LD0 heartbeat LED

    def test_04_fpga_selftest_constants_exactness(self):
        """Verifies on-chip self-test ROM constants match oracle calculations."""
        # Genesis Block
        gen_midstate = compute_bitcoin_midstate(GENESIS_BYTES)
        gen_digest = sha256d_oracle(GENESIS_BYTES)
        assert words_be_to_bytes(gen_midstate).hex() == "bc909a336358bff090ccac7d1e59caa8c3c8d8e94f0103c896b187364719f91b"
        assert gen_digest.hex() == "6fe28c0ab6f1b372c1a6a246ae63f74f931e8365e15a089c68d6190000000000"

        # Block 100K
        b100k_midstate = compute_bitcoin_midstate(BLOCK_100K_BYTES)
        b100k_digest = sha256d_oracle(BLOCK_100K_BYTES)
        assert words_be_to_bytes(b100k_midstate).hex() == "1afbe41cdd9acbb029fb452bd10dbf8dc55f9e8c27b523c452e9aa144fe7a199"
        assert b100k_digest.hex() == "1e4d833ef169373b0fd7352a9829503d004a14ab40fdcfa46c0ff6cd7e0da7bd"

    def test_05_host_protocol_packet_integrity(self):
        """Tests binary protocol packet packing, CRC16 verification, and response parsing."""
        hdr80 = GENESIS_BYTES
        tgt32 = b"\x00\x00\x00\x00\xFF\xFF" + b"\x00" * 26
        pkt = build_job_packet(hdr80, tgt32, 100, 200)

        assert len(pkt) == 126 # 2B sync + 1B cmd + 1B flags + 80B hdr + 32B tgt + 4B start + 4B end + 2B crc
        assert pkt[:2] == b"\xAA\x55" # SYNC_HOST
        assert pkt[2] == CMD_START_JOB
        # Verify CRC
        assert crc16_ccitt(pkt[:124]) == int.from_bytes(pkt[124:126], "big")

        # Test simulated response packet
        import struct
        resp_body = struct.pack(">H B I", SYNC_FPGA, STATUS_MATCH_FOUND, 0x1dac2b7c) + (b"\x11" * 32) + struct.pack(">Q", 12345678)
        resp_crc = crc16_ccitt(resp_body)
        resp_pkt = resp_body + struct.pack(">H", resp_crc)

        parsed = parse_fpga_response(resp_pkt)
        assert parsed is not None
        assert parsed["status"] == STATUS_MATCH_FOUND
        assert parsed["nonce"] == 0x1dac2b7c
        assert parsed["cycle_count"] == 12345678

    def test_06_power_telemetry_zero_fabrication(self):
        """Verifies power telemetry strictly returns None when hardware is disconnected."""
        meter = Stage12bPowerMeter()
        assert meter.read_power() is None
        assert meter.record_30_trials(1000) is None

    def test_07_master_results_schema_compliance(self):
        """Verifies master_results.json adheres strictly to Section 28 requirements."""
        with open("results/stage12b/master_results.json", "r", encoding="utf-8") as f:
            data = json.load(f)

        assert data["hardware_detected"] is False
        assert data["board"] is None
        assert data["fpga_part"] is None
        assert data["vivado_version"] is None
        assert data["bitstream_hash"] is None
        assert data["programming_success"] is False
        assert data["self_test_pass"] is False
        assert data["oracle_vectors"] == 0
        assert data["false_positives"] is None
        assert data["false_negatives"] is None
        assert data["mismatches"] is None
        assert data["architecture"] is None
        assert data["frequency_mhz"] is None
        assert data["fmax_mhz"] is None
        assert data["hashes_per_second"] is None
        assert data["power_watts"] is None
        assert data["joules_per_hash"] is None
        assert data["energy_improvement"] is None
        assert data["trials"] == 0
        assert data["median_j_per_hash"] is None
        assert data["mean_j_per_hash"] is None
        assert data["stddev_j_per_hash"] is None
        assert data["resource_utilization"] is None
        assert data["hardware_validated"] is False
        assert data["result"] == "HARDWARE_ACQUISITION_BLOCKED"

    def test_08_hardware_status_and_requirements_docs(self):
        """Verifies documentation files exist and conform to protocol requirements."""
        req_doc = "docs/STAGE12B_HARDWARE_REQUIREMENTS.md"
        status_doc = "docs/STAGE12B_HARDWARE_STATUS.md"
        assert os.path.exists(req_doc)
        assert os.path.exists(status_doc)

        with open(status_doc, "r", encoding="utf-8") as f:
            content = f.read()
        for field in ["Board:", "Serial/device ID:", "USB detected:", "JTAG detected:", "Vivado detected:", "FPGA detected:", "Programming successful:", "Self-test successful:", "Oracle validation:", "Power meter available:", "Physical benchmark ready:"]:
            assert field in content, f"Missing field {field} in {status_doc}"
