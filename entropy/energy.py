"""Dual-mode energy model for ENTROPY-IR."""

from typing import Dict, Any, Optional
from entropy.resources import ResourceVector
from entropy.memory import MemoryTrafficLedger, CacheLevel


# Reference energy coefficients in picojoules (pJ) based on 7nm FinFET reference architecture
DEFAULT_REFERENCE_ENERGY_PJ = {
    "ALU_INT32_ADD_SHIFT": 0.05,
    "ALU_INT32_MUL": 0.20,
    "ALU_FLOAT64_FMA": 1.00,
    "SRAM_L1_READ_32BIT": 5.00,
    "SRAM_L2_READ_32BIT": 25.00,
    "SRAM_L3_READ_32BIT": 100.00,
    "DRAM_ACCESS_32BIT": 640.00,
    "ROUTING_HOP_32BIT": 0.10
}


class EnergyModel:
    """Manages physical and reference energy accounting.
    Mode A: Hardware Measured (strictly NOT_MEASURED if physical sensor unavailable).
    Mode B: Reference Model with explicit configurable coefficients.
    """
    def __init__(self, custom_coefficients_pj: Optional[Dict[str, float]] = None):
        self.coefficients = {**DEFAULT_REFERENCE_ENERGY_PJ, **(custom_coefficients_pj or {})}

    def compute_reference_energy(
        self,
        resources: ResourceVector,
        memory: MemoryTrafficLedger
    ) -> Dict[str, Any]:
        """Calculates energy strictly under Mode B (Reference Model)."""
        # Compute ALU energy (assuming 32-bit integer arithmetic default)
        e_alu_pj = resources.alu * self.coefficients["ALU_INT32_ADD_SHIFT"]
        
        # Compute Memory energy from cache distribution
        e_l1_pj = (memory.cache_distribution.get(CacheLevel.L1.value, 0) / 4) * self.coefficients["SRAM_L1_READ_32BIT"]
        e_l2_pj = (memory.cache_distribution.get(CacheLevel.L2.value, 0) / 4) * self.coefficients["SRAM_L2_READ_32BIT"]
        e_l3_pj = (memory.cache_distribution.get(CacheLevel.L3.value, 0) / 4) * self.coefficients["SRAM_L3_READ_32BIT"]
        e_dram_pj = (memory.cache_distribution.get(CacheLevel.DRAM.value, 0) / 4) * self.coefficients["DRAM_ACCESS_32BIT"]
        
        # Overhead operations (Lookup, Verification, Construction)
        e_overhead_pj = (
            resources.lookup * self.coefficients["SRAM_L1_READ_32BIT"] +
            resources.construction * self.coefficients["ALU_INT32_ADD_SHIFT"] +
            resources.verification * self.coefficients["ALU_INT32_ADD_SHIFT"]
        )

        total_pj = e_alu_pj + e_l1_pj + e_l2_pj + e_l3_pj + e_dram_pj + e_overhead_pj
        total_joules = total_pj * 1e-12

        return {
            "mode": "Mode B — Reference Model",
            "reference_model": True,
            "measured_physical_energy": "NOT_MEASURED",
            "alu_energy_pj": e_alu_pj,
            "sram_l1_pj": e_l1_pj,
            "sram_l2_pj": e_l2_pj,
            "sram_l3_pj": e_l3_pj,
            "dram_pj": e_dram_pj,
            "overhead_pj": e_overhead_pj,
            "total_reference_energy_pj": total_pj,
            "total_reference_energy_joules": total_joules
        }

    def get_hardware_measured_energy(self) -> Dict[str, Any]:
        """Mode A: Strictly returns NOT_MEASURED when hardware power rails are not instrumented."""
        return {
            "mode": "Mode A — Hardware Measured",
            "reference_model": False,
            "status": "NOT_MEASURED",
            "measured_joules": None,
            "rationale": "No physical RAPL or hardware energy counter instrumented in execution environment."
        }
