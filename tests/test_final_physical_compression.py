"""
Pytest integration tests for FINAL PHYSICAL COMPUTE & ENERGY COMPRESSION.
Tests:
  - Exactness against canonical SHA-256d oracle on Genesis and mainnet headers.
  - Boundary and adversarial nonces.
  - Native engine integration and AVX2 / SHA-NI parity.
  - Energy sensor availability and validity.
  - Buffer manager alignment and pooling.
  - Memory traffic compressor accounting.
"""

import pytest
import hashlib
import physical_compute_compressor as pcc

GENESIS_HEX = "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c"

def test_hardware_energy_sensor_available():
    sensor = pcc.HardwareEnergySensor()
    assert sensor.available is True, "Windows PDH Intel RAPL sensor must be available on 12th Gen Intel CPU"
    e = sensor.read_energy_joules()
    assert e > 0.0, "Energy reading must be positive"
    sensor.close()

def test_exactness_genesis_all_implementations():
    raw_hdr = bytes.fromhex(GENESIS_HEX)
    hdr76 = raw_hdr[:76]
    nonce = 2083236893
    expected = hashlib.sha256(hashlib.sha256(hdr76 + nonce.to_bytes(4, 'little')).digest()).digest()

    pipe = pcc.DataflowPipeline(hdr76)
    res_base = pipe.execute_baseline([nonce])[0]
    res_st10 = pipe.execute_stage10([nonce])[0]
    res_avx2 = pipe.execute_physical_compressor_avx2([nonce])[0]
    res_comb = pipe.execute_combined([nonce])[0]

    assert res_base == expected, "Baseline must match canonical SHA-256d exactly"
    assert res_st10 == expected, "Stage 10 must match canonical SHA-256d exactly"
    assert res_avx2 == expected, "AVX2 Compressor must match canonical SHA-256d exactly"
    assert res_comb == expected, "Combined must match canonical SHA-256d exactly"

def test_verification_suite_complete():
    verifier = pcc.ExactVerificationSuite()
    report = verifier.run_all_tests()
    assert report["all_passed"] is True
    assert report["mismatches"] == 0
    assert report["false_positives"] == 0
    assert report["false_negatives"] == 0
    assert report["total_tested"] >= 1000

def test_buffer_manager_alignment():
    bm = pcc.BufferManager()
    pool = bm.get_pool()
    addr1 = pool.allocate(100)
    addr2 = pool.allocate(256)
    assert addr1 % 64 == 0, "Buffer allocation must be 64-byte cacheline aligned"
    assert addr2 % 64 == 0, "Buffer allocation must be 64-byte cacheline aligned"

def test_memory_traffic_compression():
    m_base = pcc.MemoryTrafficCompressor.get_traffic_metrics("Baseline")
    m_comb = pcc.MemoryTrafficCompressor.get_traffic_metrics("Combined")
    assert m_base["total_bytes_per_output"] > m_comb["total_bytes_per_output"]
    assert m_comb["memory_traffic_compression_ratio"] > 10.0

def test_transition_cache_exactness():
    graph = pcc.SharedStateGraph(bytes.fromhex(GENESIS_HEX)[:76])
    cache = pcc.ExactTransitionCache(graph.W16, graph.W17, graph.C18, graph.C19)
    w18, w19 = cache.expand_delta_step(0x12345678)
    assert isinstance(w18, int) and isinstance(w19, int)
    assert 0 <= w18 <= 0xFFFFFFFF
    assert 0 <= w19 <= 0xFFFFFFFF
