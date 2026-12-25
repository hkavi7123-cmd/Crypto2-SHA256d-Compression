"""
Unit tests for stage20_physical/energy.py
"""

from stage20_physical.energy import (
    EnergyInterfaceProbe,
    PhysicalEnergyTracker,
    compute_energy_metrics
)
from stage20_physical.counters import CounterStatus

def test_energy_interface_probe():
    probe = EnergyInterfaceProbe.probe_all()
    assert "hardware_energy_available" in probe
    assert "energy_status" in probe
    assert "intel_rapl" in probe
    assert "amd_energy" in probe
    assert "battery" in probe
    # On Windows user-mode without kernel driver, verify clear status
    if not probe["hardware_energy_available"]:
        assert probe["energy_status"] == CounterStatus.UNAVAILABLE.value
        assert "ENERGY MEASUREMENT UNAVAILABLE" in probe["message"]

def test_physical_energy_tracker():
    tracker = PhysicalEnergyTracker()
    reading = tracker.read_energy(cpu_seconds=0.05, wall_seconds=0.06)
    assert "status" in reading
    if not tracker.has_hardware:
        assert reading["status"] == CounterStatus.UNAVAILABLE.value
        assert reading["measured_joules"] is None
        assert reading["estimated_model_joules"] > 0.0

def test_compute_energy_metrics():
    metrics = compute_energy_metrics(
        n_outputs=1000,
        runtime_seconds=0.01,
        cpu_seconds=0.01,
        power_watts=100.0,
        measured_joules=None
    )
    assert metrics["n_outputs"] == 1000
    assert metrics["outputs_per_second"] == 100000.0
    assert metrics["joules_per_output"] == 0.001
    assert metrics["energy_status"] == CounterStatus.ESTIMATED.value
    assert metrics["is_measured"] is False
