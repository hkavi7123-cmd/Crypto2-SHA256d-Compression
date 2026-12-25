"""Host-Fed Nonce Mode vs Autonomous Nonce Generation Benchmark Model.

Quantifies the theoretical and protocol-level communication throughput limits
for host-fed nonces vs autonomous on-chip hardware nonce generation.
"""

from typing import Dict, Any

def analyze_communication_bottleneck() -> Dict[str, Any]:
    """Calculates throughput ceilings and bandwidth consumption across communication interfaces."""
    interfaces = {
        "UART_115200": {"baud": 115200, "bytes_per_sec": 115200 / 10},
        "UART_921600": {"baud": 921600, "bytes_per_sec": 921600 / 10},
        "FTDI_FT232H_SyncFIFO": {"baud": 0, "bytes_per_sec": 40.0 * 1024 * 1024}, # 40 MB/s
        "PCIe_Gen2_x1": {"baud": 0, "bytes_per_sec": 400.0 * 1024 * 1024} # 400 MB/s
    }

    results = {}
    bytes_per_nonce_host_fed = 4 # 32-bit nonce
    bytes_autonomous_setup = 85 # 85-byte single packet for full range (e.g. 2^32 nonces)

    for name, iface in interfaces.items():
        bw = iface["bytes_per_sec"]
        max_host_fed_hashrate = bw / bytes_per_nonce_host_fed
        results[name] = {
            "bandwidth_bytes_sec": bw,
            "host_fed_max_hashrate": max_host_fed_hashrate,
            "host_fed_1M_hashes_transfer_time_sec": (1_000_000 * bytes_per_nonce_host_fed) / bw,
            "autonomous_1M_hashes_transfer_time_sec": bytes_autonomous_setup / bw,
            "communication_overhead_reduction_factor": (1_000_000 * bytes_per_nonce_host_fed) / bytes_autonomous_setup
        }

    return results

if __name__ == "__main__":
    import json
    res = analyze_communication_bottleneck()
    print(json.dumps(res, indent=2))
