"""
HARDWARE RAPL SENSOR FOR INTEL HYBRID ARCHITECTURE (12th Gen Intel Core i5-12450HX)
Reads package energy via Windows Performance Data Helper (PDH) Energy Meter.
Hardware interface: MSR_PKG_ENERGY_STATUS / rapl_package0_pkg.
"""

import sys
import time
import ctypes
from typing import Tuple, Optional

class HardwareRAPLSensor:
    COUNTER_PATH = "\\Energy Meter(rapl_package0_pkg)\\Energy"
    ENERGY_UNIT_JOULES = 3.6e-9  # 1 count = 1 pico-Watt-hour = 3.6e-9 Joules

    def __init__(self):
        self.available = False
        self.h_query = ctypes.c_void_p()
        self.h_counter = ctypes.c_void_p()
        self._init_pdh()

    def _init_pdh(self):
        if sys.platform != "win32":
            return
        try:
            self.pdh = ctypes.windll.pdh
            status = self.pdh.PdhOpenQueryW(None, 0, ctypes.byref(self.h_query))
            if status != 0:
                return

            status = self.pdh.PdhAddEnglishCounterW(
                self.h_query,
                self.COUNTER_PATH,
                0,
                ctypes.byref(self.h_counter)
            )
            if status == 0:
                self.pdh.PdhCollectQueryData(self.h_query)
                self.available = True
            else:
                self.pdh.PdhCloseQuery(self.h_query)
        except Exception:
            self.available = False

    def read_raw_counter(self) -> int:
        """Reads raw 64-bit integer counter from Intel RAPL MSR via PDH."""
        if not self.available:
            raise RuntimeError("Hardware RAPL sensor not available")

        self.pdh.PdhCollectQueryData(self.h_query)
        val_type = ctypes.c_uint32()

        class PDH_RAW_COUNTER(ctypes.Structure):
            _fields_ = [
                ("CStatus", ctypes.c_uint32),
                ("TimeStamp", ctypes.c_uint64),
                ("FirstValue", ctypes.c_int64),
                ("SecondValue", ctypes.c_int64),
                ("MultiCounterData", ctypes.c_uint32)
            ]

        raw_val = PDH_RAW_COUNTER()
        status = self.pdh.PdhGetRawCounterValue(
            self.h_counter,
            ctypes.byref(val_type),
            ctypes.byref(raw_val)
        )
        if status == 0:
            return raw_val.FirstValue
        return 0

    def measure_window(self, func, *args, **kwargs) -> Tuple[int, int, float, float]:
        """
        Runs func(*args, **kwargs) wrapped by raw counter readings.
        Returns: (raw_before, raw_after, elapsed_seconds, joules_delta)
        """
        raw_before = self.read_raw_counter()
        t_start = time.perf_counter()

        func(*args, **kwargs)

        t_end = time.perf_counter()
        raw_after = self.read_raw_counter()

        elapsed = t_end - t_start
        delta_counts = raw_after - raw_before

        if delta_counts < 0:
            # Counter wraparound handling
            delta_counts += (1 << 64)

        joules = delta_counts * self.ENERGY_UNIT_JOULES
        return raw_before, raw_after, elapsed, joules

    def close(self):
        if self.available and self.h_query:
            try:
                self.pdh.PdhCloseQuery(self.h_query)
            except Exception:
                pass
            self.available = False

    def __del__(self):
        self.close()
