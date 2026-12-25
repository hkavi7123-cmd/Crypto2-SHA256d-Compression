"""Stage 29: Hardware RAPL Energy Telemetry Interface.

Interfaces with the native C harness to measure real package and PP0 energy on host CPU:
- Package Energy (J)
- PP0 Core Silicon Energy (J)
- Uncore Platform Energy (J)
- Package Power & Core Power (Watts)
- Energy per Hash (J/hash)
- Whole-Package ECF vs Frozen Baseline (1.405988e-5 J/hash)
"""

import sys
import os
import subprocess
import json
from typing import Dict, Any, Optional

ROOT_DIR = os.path.abspath(".")
HARNESS_EXE = os.path.join(ROOT_DIR, "research", "stage27_100x", "stage27_harness.exe")


def run_rapl_stage29_measurement(
    count: int = 15000000,
    threads: int = 4,
    affinity: str = "0F00",
    priority: str = "critical",
    out_json: Optional[str] = None
) -> Dict[str, Any]:
    """Executes a real physical trial using hardware RAPL MSR telemetry."""
    tmp_json = out_json or os.path.join(ROOT_DIR, "results", "stage29_predicate_compression", "_rapl_tmp.json")
    cmd = [
        HARNESS_EXE,
        "--kernel", "variant_b",
        "--threads", str(threads),
        "--affinity", affinity,
        "--count", str(count),
        "--priority", priority,
        "--json", tmp_json,
        "--quiet"
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    with open(tmp_json, "r") as f:
        data = json.load(f)
    if out_json is None and os.path.exists(tmp_json):
        try:
            os.remove(tmp_json)
        except OSError:
            pass
    return data
