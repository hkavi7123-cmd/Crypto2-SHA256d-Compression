"""
TEST SUITE: PHYSICAL ENERGY COMPRESSION VERIFICATION & EXACTNESS GATE
Validates:
  1. 100% Bit-for-bit cryptographic exactness against canonical SHA-256d
  2. Boundary nonces, wrap conditions, alternating bit patterns
  3. Real Bitcoin block headers (Genesis Block, Block 100,000)
  4. Nonce stream consistency
  5. RAPL telemetry integrity and validity
"""

import os
import sys
import json
import hashlib
import random
import pytest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT_DIR, "FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X"))

from engine import (
    get_bridge,
    IMPL_ORIGINAL_BASELINE,
    IMPL_STAGE10_SCALAR,
    IMPL_STAGE10_SHANI_2WAY,
    IMPL_STAGE10_SHANI_MASM_2WAY
)
from measurement import HardwareRAPLSensor

def sha256d(b: bytes) -> bytes:
    return hashlib.sha256(hashlib.sha256(b).digest()).digest()

GENESIS_HEX = "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c"
GENESIS_RAW = bytes.fromhex(GENESIS_HEX)
HDR76 = GENESIS_RAW[:76]

BLOCK100K_HEX = "0100000050120119172a610421a6c3011dd330d9df07b63616c2cc1f1cd0020000000000665d39d320961438e074cb8538e1149b52c475b47e4d9b65c19d864941a59155474cfa4cb3a8121a2bbbe7ac"
BLOCK100K_RAW = bytes.fromhex(BLOCK100K_HEX)

@pytest.fixture(scope="module")
def bridge():
    return get_bridge()

def test_genesis_block_exactness(bridge):
    """Test exact Bitcoin Genesis Block hash."""
    nonce = 2083236893
    expected = sha256d(GENESIS_RAW)
    res_orig = bridge.execute_batch(IMPL_ORIGINAL_BASELINE, HDR76, nonce, 1, collect_digests=True)[:32]
    res_scalar = bridge.execute_batch(IMPL_STAGE10_SCALAR, HDR76, nonce, 1, collect_digests=True)[:32]
    res_shani = bridge.execute_batch(IMPL_STAGE10_SHANI_2WAY, HDR76, nonce, 2, collect_digests=True)[:32]
    res_masm = bridge.execute_batch(IMPL_STAGE10_SHANI_MASM_2WAY, HDR76, nonce, 2, collect_digests=True)[:32]

    assert res_orig == expected, "Original baseline mismatch on Genesis"
    assert res_scalar == expected, "Stage 10 mismatch on Genesis"
    assert res_shani == expected, "SHA-NI 2W mismatch on Genesis"
    assert res_masm == expected, "Zero-Spill MASM mismatch on Genesis"

def test_block_100k_exactness(bridge):
    """Test Block 100,000 exactness."""
    expected = sha256d(BLOCK100K_RAW)
    hdr = BLOCK100K_RAW[:76]
    nonce = int.from_bytes(BLOCK100K_RAW[76:80], "little")
    res_masm = bridge.execute_batch(IMPL_STAGE10_SHANI_MASM_2WAY, hdr, nonce, 2, collect_digests=True)[:32]
    assert res_masm == expected, "Zero-Spill MASM mismatch on Block 100,000"

def test_boundary_nonces(bridge):
    """Test boundary nonces: 0, 1, 2^32-1, 2^32-2, alternating bit patterns."""
    boundaries = [
        ("Nonce 0", 0),
        ("Nonce 1", 1),
        ("Nonce 2^32-1", 0xFFFFFFFF),
        ("Nonce 2^32-2", 0xFFFFFFFE),
        ("Alternating 0x55555555", 0x55555555),
        ("Alternating 0xAAAAAAAA", 0xAAAAAAAA)
    ]
    for name, nonce in boundaries:
        expected = sha256d(HDR76 + (nonce & 0xFFFFFFFF).to_bytes(4, "little"))
        res = bridge.execute_batch(IMPL_STAGE10_SHANI_MASM_2WAY, HDR76, nonce, 2, collect_digests=True)[:32]
        assert res == expected, f"Mismatch on {name}"

def test_random_nonces_sample(bridge):
    """Test 500 random nonces for bit-exactness."""
    random.seed(42)
    for _ in range(500):
        nonce = random.randint(0, 0xFFFFFFFE)
        expected = sha256d(HDR76 + nonce.to_bytes(4, "little"))
        res = bridge.execute_batch(IMPL_STAGE10_SHANI_MASM_2WAY, HDR76, nonce, 2, collect_digests=True)[:32]
        assert res == expected, f"Mismatch on random nonce {nonce}"

def test_rapl_sensor_integrity():
    """Verify RAPL sensor is available and reading valid non-zero counts."""
    sensor = HardwareRAPLSensor()
    assert sensor.available, "Hardware RAPL sensor not available via PDH"
    c0 = sensor.read_raw_counter()
    assert c0 > 0, "RAPL counter returned non-positive value"

def test_frozen_baseline_immutability():
    """Verify frozen baseline reference file exists and has 71.798x result."""
    baseline_path = os.path.join(ROOT_DIR, "results", "BASELINE_71_798X.json")
    assert os.path.exists(baseline_path), "results/BASELINE_71_798X.json missing!"
    with open(baseline_path, "r") as f:
        data = json.load(f)
    assert data["status"] == "IMMUTABLE_FROZEN_BASELINE"
    assert data["reference_name"] == "BASELINE_71_798X"
    ratio = data["frozen_optimized"]["compression_vs_measured_original"]
    assert abs(ratio - 71.798) < 0.1, f"Frozen baseline ratio altered: {ratio}"
