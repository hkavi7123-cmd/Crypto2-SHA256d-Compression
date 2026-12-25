"""
Physical Compute Compressor: Native Bridge
Provides fast ctypes interface to compressor_native.dll.
"""

import os
import sys
import ctypes
from typing import Optional, List, Tuple

class NativeCompressorBridge:
    """Wrapper around compiled MSVC AVX2/SHA-NI native engine."""

    def __init__(self):
        self.dll = None
        self._load_dll()

    def _load_dll(self):
        curr_dir = os.path.dirname(os.path.abspath(__file__))
        dll_path = os.path.join(curr_dir, "native", "compressor_native.dll")
        if os.path.exists(dll_path):
            try:
                self.dll = ctypes.CDLL(dll_path)
                self.dll.get_hardware_cycles.restype = ctypes.c_uint64
                self.dll.set_cpu_affinity.argtypes = [ctypes.c_int]
                self.dll.execute_batch.argtypes = [
                    ctypes.c_int,
                    ctypes.c_char_p,
                    ctypes.c_uint32,
                    ctypes.c_uint32,
                    ctypes.c_void_p
                ]
                self.dll.execute_batch_multithreaded.argtypes = [
                    ctypes.c_int,
                    ctypes.c_char_p,
                    ctypes.c_uint32,
                    ctypes.c_uint32,
                    ctypes.c_int,
                    ctypes.c_int,
                    ctypes.c_void_p
                ]
            except Exception as e:
                self.dll = None

    def is_loaded(self) -> bool:
        return self.dll is not None

    def get_hardware_cycles(self) -> int:
        if self.dll:
            return self.dll.get_hardware_cycles()
        return 0

    def set_affinity(self, core_id: int):
        if self.dll:
            self.dll.set_cpu_affinity(core_id)

    def execute_batch(
        self,
        impl_type: int,
        header76: bytes,
        start_nonce: int,
        count: int,
        collect_digests: bool = False
    ) -> Optional[bytes]:
        """
        Executes batch of computations.
        impl_type:
            0 = Original Baseline (3472 ops)
            1 = Stage 10 Scalar (3088 ops)
            2 = Stage 20 Physical (3088 ops)
            3 = Physical Compressor (AVX2 8-Way Fused)
            4 = Physical Compressor (SHA-NI Hardware)
            5 = Combined (Stage 10 + AVX2)
            6 = Combined (Stage 10 + SHA-NI)
        """
        if not self.dll:
            raise RuntimeError("Native DLL not loaded")

        if collect_digests:
            buf = (ctypes.c_uint8 * (32 * count))()
            self.dll.execute_batch(impl_type, header76, start_nonce, count, ctypes.byref(buf))
            return bytes(buf)
        else:
            self.dll.execute_batch(impl_type, header76, start_nonce, count, None)
            return None

    def execute_batch_mt(
        self,
        impl_type: int,
        header76: bytes,
        start_nonce: int,
        count: int,
        num_threads: int = 4,
        core_mode: int = 1,
        collect_digests: bool = False
    ) -> Optional[bytes]:
        """
        Executes multi-threaded batch.
        core_mode: 0=P-cores, 1=E-cores, 2=All Cores, 3=All Threads
        """
        if not self.dll:
            raise RuntimeError("Native DLL not loaded")
        if collect_digests:
            buf = (ctypes.c_uint8 * (32 * count))()
            self.dll.execute_batch_multithreaded(impl_type, header76, start_nonce, count, num_threads, core_mode, ctypes.byref(buf))
            return bytes(buf)
        else:
            self.dll.execute_batch_multithreaded(impl_type, header76, start_nonce, count, num_threads, core_mode, None)
            return None

_bridge = None

def get_native_bridge() -> NativeCompressorBridge:
    global _bridge
    if _bridge is None:
        _bridge = NativeCompressorBridge()
    return _bridge
