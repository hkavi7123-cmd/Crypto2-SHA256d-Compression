"""
Physical Compute Compressor: Unified Execution Engine
Top-level orchestrator coordinating dataflow fusion, register residency,
memory-traffic compression, exact transition reuse, and real Intel RAPL telemetry.
"""

from typing import List, Dict, Any, Tuple, Optional
from physical_compute_compressor.native_bridge import get_native_bridge
from physical_compute_compressor.instrumentation import PhysicalExecutionLedger
from physical_compute_compressor.energy_measurement import EnergyMeasurementProtocol, HardwareEnergySensor
from physical_compute_compressor.state_reuse import SharedStateGraph
from physical_compute_compressor.transition_cache import ExactTransitionCache
from physical_compute_compressor.buffer_manager import BufferManager
from physical_compute_compressor.memory_reuse import MemoryTrafficCompressor
from physical_compute_compressor.dataflow import DataflowPipeline
from physical_compute_compressor.scheduler import EnergyAwareScheduler
from physical_compute_compressor.batch_executor import BatchedPhysicalExecutor
from physical_compute_compressor.verification import ExactVerificationSuite
from physical_compute_compressor.benchmark import PhysicalCompressorBenchmark

class PhysicalComputeCompressorEngine:
    """Production Physical Compute & Energy Compression Engine."""

    def __init__(self, header76: bytes):
        assert len(header76) == 76, "Header prefix must be 76 bytes"
        self.header76 = header76
        self.bridge = get_native_bridge()
        self.sensor = HardwareEnergySensor()
        self.protocol = EnergyMeasurementProtocol()
        self.shared_state = SharedStateGraph(header76)
        self.transition_cache = ExactTransitionCache(
            self.shared_state.W16,
            self.shared_state.W17,
            self.shared_state.C18,
            self.shared_state.C19
        )
        self.buffer_mgr = BufferManager()
        self.scheduler = EnergyAwareScheduler()
        self.dataflow = DataflowPipeline(header76)
        self.batch_executor = BatchedPhysicalExecutor(header76)

    def execute_exact(
        self,
        start_nonce: int,
        count: int,
        use_hardware_acceleration: bool = True
    ) -> List[bytes]:
        """
        Executes N exact computations with compressed physical work and energy,
        guaranteeing 100% exact bit-for-bit output equivalence.
        """
        nonces = list(range(start_nonce, start_nonce + count))
        if use_hardware_acceleration:
            return self.dataflow.execute_combined(nonces)
        else:
            return self.dataflow.execute_stage10(nonces)

    def run_benchmark(self, batch_size: int = 2000000, trials: int = 10) -> Dict[str, Any]:
        """Runs the standard 10-trial physical measurement protocol."""
        bench = PhysicalCompressorBenchmark(batch_size=batch_size, trials=trials)
        return bench.run_full_suite()

    def run_verification(self) -> Dict[str, Any]:
        """Runs the complete verification test battery."""
        suite = ExactVerificationSuite()
        return suite.run_all_tests()
