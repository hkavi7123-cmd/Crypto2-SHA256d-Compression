"""
Unit tests for stage20_physical/counters.py
"""

from stage20_physical.counters import (
    get_rdtsc,
    get_processor_info,
    get_os_memory_info,
    ExecutionTimer,
    CounterStatus
)

def test_hardware_rdtsc_execution():
    rdtsc = get_rdtsc()
    c1 = rdtsc.read()
    c2 = rdtsc.read()
    assert isinstance(c1, int)
    assert isinstance(c2, int)
    assert c2 >= c1
    # If x86_64 on Windows, verify hardware status
    if rdtsc.is_available():
        assert c2 > c1 or c2 == c1

def test_processor_info():
    info = get_processor_info()
    assert "processor" in info
    assert "logical_cores" in info
    assert info["logical_cores"] >= 1
    assert info["status"] in (CounterStatus.MEASURED, CounterStatus.UNAVAILABLE)

def test_os_memory_info():
    mem = get_os_memory_info()
    assert "working_set_bytes" in mem
    assert "peak_working_set_bytes" in mem
    assert "page_faults" in mem
    assert mem["status"] in (CounterStatus.MEASURED, CounterStatus.UNAVAILABLE)

def test_execution_timer():
    timer = ExecutionTimer()
    timer.start()
    total = sum(i for i in range(10000))
    timer.stop()
    assert timer.wall_clock_seconds >= 0.0
    assert timer.cpu_seconds >= 0.0
    assert timer.elapsed_cycles >= 0
    assert timer.cycles_status in (CounterStatus.MEASURED, CounterStatus.ESTIMATED)
