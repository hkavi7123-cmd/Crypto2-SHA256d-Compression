"""
Comprehensive unit and integration test suite for Stage 21 (Exact Physical Energy Compression).
Tests hardware audit, Configurations A-D, measurement protocol, ablation, and scaling.
"""

from stage21_energy.hardware_audit import HardwareEnergyAuditor
from stage21_energy.configurations import (
    ConfigurationA_Baseline,
    ConfigurationB_Stage10,
    ConfigurationC_Stage20,
    ConfigurationD_Stage21
)
from stage21_energy.measurement import EnergyMeasurementProtocol
from stage21_energy.ablation import EnergyAblationEngine
from stage21_energy.scaling import EnergyScalingEngine
from stage21_energy.bitcoin_model import BitcoinMiningModel

def test_hardware_energy_audit():
    audit = HardwareEnergyAuditor.audit()
    assert "system_specs" in audit
    assert "interfaces" in audit
    assert audit["classification"] == "Category C — NO VALID ENERGY MEASUREMENT"
    assert audit["can_claim_physical_energy_compression"] is False
    assert "Stage 21 physical energy measurement is blocked" in audit["status_statement"]

def test_configuration_exactness():
    # Test on boundary nonces
    test_nonces = [0, 1, 0xFFFFFFFF, 0x12345678, 2083236893]
    
    res_a = ConfigurationA_Baseline.execute(test_nonces)
    res_b = ConfigurationB_Stage10.execute(test_nonces)
    res_c = ConfigurationC_Stage20.execute(test_nonces)
    res_d = ConfigurationD_Stage21.execute(test_nonces)
    
    assert len(res_a) == len(test_nonces)
    assert res_a == res_b == res_c == res_d, "Exactness failure across Configurations A, B, C, D!"
    
    # Verify exact hash output for Genesis winning nonce 2083236893
    genesis_idx = test_nonces.index(2083236893)
    assert res_d[genesis_idx][1] is True, "Genesis winning nonce must validate True"

def test_measurement_protocol():
    protocol = EnergyMeasurementProtocol()
    idle = protocol.measure_idle_baseline(duration_seconds=0.05)
    assert idle["idle_duration_seconds"] > 0
    assert "idle_cpu_utilization" in idle
    
    test_nonces = [1, 2, 3, 4]
    res = protocol.execute_with_protocol(
        "TestConfig", 3088, 800, ConfigurationD_Stage21.execute, test_nonces
    )
    assert res["n_outputs"] == 4
    assert res["timing_statistics"]["mean_wall_seconds"] > 0
    assert res["cycles_statistics"]["mean_cycles"] >= 0
    assert res["energy_telemetry"]["energy_status"] == "ENERGY MEASUREMENT UNAVAILABLE"

def test_ablation_and_10e9_target():
    # Mock measurement results for 4 configs
    mock_res = lambda ops, b: {
        "physical_accounting": {"operations_per_output": ops, "memory_bytes_per_output": b},
        "cycles_statistics": {"cycles_per_output": ops * 30},
        "energy_telemetry": {
            "estimated_joules_per_output": ops * 1e-6,
            "estimated_outputs_per_joule": 1e6 / ops,
            "energy_status": "ENERGY MEASUREMENT UNAVAILABLE"
        }
    }
    table = EnergyAblationEngine.generate_4way_ablation_table(
        mock_res(3472, 1000),
        mock_res(3088, 800),
        mock_res(3088, 800),
        mock_res(3088, 768)
    )
    assert len(table) == 4
    assert table[0]["ops_per_output"] == 3472
    assert table[1]["ops_per_output"] == 3088
    assert table[3]["ops_per_output"] == 3088
    
    ratios = EnergyAblationEngine.compute_energy_compression_ratios(table)
    assert ratios["target_achieved"] is False
    assert ratios["verdict"] == "TARGET_10E9_NOT_REACHED"
    assert ratios["shortfall_factor"] > 1e8

def test_energy_scaling():
    points = [
        {"N": 1024, "energy_total_joules": 10.24},
        {"N": 4096, "energy_total_joules": 40.96},
        {"N": 16384, "energy_total_joules": 163.84}
    ]
    eval_res = EnergyScalingEngine.evaluate_scaling(points)
    assert abs(eval_res["alpha_energy"] - 1.0) < 1e-4
    assert eval_res["is_sublinear"] is False

def test_bitcoin_mining_model():
    model = BitcoinMiningModel.evaluate(hashrate_mh=50.0, system_power_watts=100.0)
    assert "pc_device" in model
    assert "asic_server" in model
    assert model["verdict"]["can_16gb_pc_replace_servers"] is False
    assert model["asic_server"]["speedup_over_pc"] == 4000000.0
