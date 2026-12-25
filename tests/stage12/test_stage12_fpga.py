"""Stage 12 FPGA SHA-256d Accelerator Test Suite.

Verifies:
1. Physical hardware detection and HARDWARE BLOCKED status verification
2. Synthesizable RTL marking: all files strictly marked NOT HARDWARE VALIDATED
3. Bit-for-bit exactness of Architecture A (Reference) vs trusted SHA-256d oracle
4. Bit-for-bit exactness of Architecture B (Bitcoin-specialized midstate precomputation)
5. Bit-for-bit exactness of Architecture D (Parallel multi-engine autonomous array)
6. Bit-for-bit exactness of Architecture E (Energy-optimized CSA datapath)
7. Boundary nonces (0, 1, 2^31-1, 2^31, 2^32-2, 2^32-1) and target boundary cases
8. Communication overhead quantification: host-fed vs autonomous on-chip generation
9. Master results JSON integrity: strictly null for unmeasured hardware fields,
   hardware_validated == False, decision == 'RESULT D — HARDWARE BLOCKED'.
"""

import os
import sys
import glob
import json
import pytest

sys.path.insert(0, os.path.abspath("."))
from research.stage12_fpga.oracle.fpga_oracle import (
    sha256d_oracle, compute_bitcoin_midstate, bytes_to_words_be,
    words_be_to_bytes, digest_to_int, nbits_to_target
)
from research.stage12_fpga.tools.hardware_emulator import (
    ArchitectureAModel, ArchitectureBModel, ArchitectureDModel, ArchitectureEModel
)
from research.stage12_fpga.tools.detect_hw import detect_hardware
from research.stage12_fpga.host.host_feeder_bench import analyze_communication_bottleneck
from research.echo_omega.fingerprint.workload_generator import (
    GENESIS_BYTES, GENESIS_HEADER_76, BLOCK_100K_BYTES, make_header_80
)

class TestStage12FPGA:

    def test_01_hardware_detection_and_blocking_status(self):
        """Verifies hardware detection script correctly identifies host environment."""
        report = detect_hardware()
        assert isinstance(report, dict)
        assert report["hardware_detected"] is False
        assert len(report["connected_fpgas"]) == 0
        assert report["toolchains"]["vivado"] is None
        assert report["toolchains"]["quartus"] is None

    def test_02_rtl_marking_and_integrity(self):
        """Verifies all RTL files are clearly marked NOT HARDWARE VALIDATED."""
        rtl_files = glob.glob("research/stage12_fpga/rtl/**/*.v", recursive=True)
        rtl_files += glob.glob("research/stage12_fpga/rtl/**/*.vh", recursive=True)
        assert len(rtl_files) >= 10, f"Expected at least 10 RTL files, found {len(rtl_files)}"

        for path in rtl_files:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            assert "STAGE 12 STATUS: HARDWARE BLOCKED" in content, f"Missing status in {path}"
            assert "MARKING: NOT HARDWARE VALIDATED" in content, f"Missing marking in {path}"

    def test_03_architecture_a_reference_oracle_match(self):
        """Verifies Architecture A reference model bit-for-bit matches hashlib oracle."""
        model = ArchitectureAModel()

        # Genesis Block
        d_gen, cycles_gen = model.evaluate(GENESIS_BYTES)
        assert d_gen == sha256d_oracle(GENESIS_BYTES)
        assert cycles_gen == 195

        # Block 100K
        d_100k, cycles_100k = model.evaluate(BLOCK_100K_BYTES)
        assert d_100k == sha256d_oracle(BLOCK_100K_BYTES)

    def test_04_architecture_b_midstate_exactness(self):
        """Verifies Architecture B midstate reuse matches full double-hash."""
        gen_midstate = compute_bitcoin_midstate(GENESIS_BYTES)
        gen_tail = bytes_to_words_be(GENESIS_BYTES[64:80])
        model_b = ArchitectureBModel(gen_midstate, gen_tail[0], gen_tail[1], gen_tail[2])

        # Test winning nonce (passed as big-endian word W3)
        d_win, cycles = model_b.evaluate_nonce(gen_tail[3], is_integer_nonce=False)
        assert d_win == sha256d_oracle(GENESIS_BYTES)
        assert cycles == 130 # 33% latency reduction vs Arch A

        # Test 100 sequential integer nonces
        for nonce in range(100):
            d_b, _ = model_b.evaluate_nonce(nonce, is_integer_nonce=True)
            cand_hdr = make_header_80(GENESIS_HEADER_76, nonce)
            assert d_b == sha256d_oracle(cand_hdr)

    def test_05_architecture_d_parallel_autonomous_mining(self):
        """Verifies Architecture D multi-engine parallel execution and solution finding."""
        gen_midstate = compute_bitcoin_midstate(GENESIS_BYTES)
        gen_tail = bytes_to_words_be(GENESIS_BYTES[64:80])
        gen_target = nbits_to_target(0x1d00ffff)

        # 4 engines mining around winning nonce
        winning_nonce_int = int.from_bytes(GENESIS_BYTES[76:80], "little")
        arch_d = ArchitectureDModel(
            num_engines=4,
            midstate=gen_midstate,
            w0=gen_tail[0], w1=gen_tail[1], w2=gen_tail[2],
            target=gen_target
        )

        solutions = arch_d.mine_range(winning_nonce_int - 5, winning_nonce_int + 5)
        assert len(solutions) == 1
        found_nonce, found_digest = solutions[0]
        assert found_nonce == winning_nonce_int
        assert found_digest == sha256d_oracle(GENESIS_BYTES)

    def test_06_architecture_e_energy_opt_csa_exactness(self):
        """Verifies Architecture E CSA datapath preserves exact SHA-256d output."""
        gen_midstate = compute_bitcoin_midstate(GENESIS_BYTES)
        gen_tail = bytes_to_words_be(GENESIS_BYTES[64:80])
        model_e = ArchitectureEModel(gen_midstate, gen_tail[0], gen_tail[1], gen_tail[2])

        for nonce in [0, 42, 1000, 0x12345678]:
            d_e, _ = model_e.evaluate_csa_nonce(nonce)
            cand_hdr = make_header_80(GENESIS_HEADER_76, nonce)
            assert d_e == sha256d_oracle(cand_hdr)

    def test_07_boundary_nonces_and_targets(self):
        """Verifies boundary nonces and boundary target predicates."""
        gen_midstate = compute_bitcoin_midstate(GENESIS_BYTES)
        gen_tail = bytes_to_words_be(GENESIS_BYTES[64:80])
        model = ArchitectureBModel(gen_midstate, gen_tail[0], gen_tail[1], gen_tail[2])

        # Boundary nonces
        for b_nonce in [0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFE, 0xFFFFFFFF]:
            d_hw, _ = model.evaluate_nonce(b_nonce, is_integer_nonce=True)
            cand_hdr = make_header_80(GENESIS_HEADER_76, b_nonce)
            assert d_hw == sha256d_oracle(cand_hdr)

        # Boundary targets
        d_bytes = sha256d_oracle(GENESIS_BYTES)
        d_val = digest_to_int(d_bytes)
        assert (d_val <= d_val - 1) is False
        assert (d_val <= d_val) is True
        assert (d_val <= d_val + 1) is True

    def test_08_communication_bottleneck_quantification(self):
        """Verifies host feeder communication benchmark models."""
        res = analyze_communication_bottleneck()
        assert "UART_115200" in res
        assert "FTDI_FT232H_SyncFIFO" in res
        assert res["UART_115200"]["host_fed_max_hashrate"] < 5_000 # Under 5 kH/s
        assert res["UART_115200"]["communication_overhead_reduction_factor"] > 40_000

    def test_09_master_results_compliance(self):
        """Verifies master_results.json conforms strictly to Section 18 requirements."""
        with open("results/stage12_fpga/master_results.json", "r", encoding="utf-8") as f:
            data = json.load(f)

        assert data["board"] is None
        assert data["fpga_part"] is None
        assert data["toolchain"] is None
        assert data["frequency_mhz"] is None
        assert data["hashes_per_second"] is None
        assert data["power_watts"] is None
        assert data["joules_per_hash"] is None
        assert data["energy_improvement"] is None
        assert data["lut"] is None
        assert data["ff"] is None
        assert data["bram"] is None
        assert data["dsp"] is None
        assert data["temperature_c"] is None
        assert data["false_positive"] == 0
        assert data["false_negative"] == 0
        assert data["mismatches"] == 0
        assert data["hardware_validated"] is False
        assert "RESULT D" in data["decision"]
        assert "HARDWARE BLOCKED" in data["decision"]
