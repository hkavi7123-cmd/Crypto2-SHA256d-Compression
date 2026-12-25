"""Stage 12-B Hardware Acquisition & Workstation Inspection Script.

Probes:
1. Physical FPGA hardware (Digilent Basys 3, Artix-7, FTDI chips)
2. USB-JTAG and USB-UART interfaces
3. Active COM ports
4. AMD/Xilinx Vivado toolchains and installation paths
5. Cable drivers and Digilent Adept runtime

Outputs acquisition state machine status:
HARDWARE_NOT_AVAILABLE | HARDWARE_ACQUIRED | USB_CONNECTED | DEVICE_DETECTED | ...
"""

import os
import sys
import json
import subprocess
from typing import Dict, Any

def run_cmd(cmd: str) -> str:
    try:
        res = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
        return res.stdout.strip()
    except Exception:
        return ""

def probe_acquisition_status() -> Dict[str, Any]:
    status = {
        "board_target": "Digilent Basys 3 (AMD/Xilinx Artix-7 XC7A35T-1CPG236C)",
        "hardware_detected": False,
        "hardware_status": "NOT_CONNECTED",
        "purchase_status": "NOT_PURCHASED",
        "serial_device_id": None,
        "com_port": None,
        "jtag_detected": False,
        "vivado_detected": False,
        "vivado_version": None,
        "vivado_path": None,
        "fpga_detected": False,
        "programming_successful": False,
        "self_test_successful": False,
        "oracle_validation": False,
        "power_meter_available": False,
        "physical_benchmark_ready": False,
        "state_machine_current_state": "HARDWARE_NOT_AVAILABLE",
        "state_machine_next_required_action": "ACQUIRE_DIGILENT_BASYS3_AND_MICRO_USB_CABLE",
        "devices": []
    }

    # 1. Check COM ports
    try:
        import serial.tools.list_ports as lp
        ports = lp.comports()
        for p in ports:
            status["devices"].append({
                "type": "COM",
                "device": p.device,
                "description": p.description,
                "hwid": p.hwid
            })
            if any(k in p.description.lower() for k in ["ftdi", "digilent", "usb serial", "uart", "xilinx"]):
                status["com_port"] = p.device
    except Exception:
        pass

    # 2. Check PnP USB & JTAG devices
    ps_cmd = "Get-PnpDevice -PresentOnly | Select-Object FriendlyName, InstanceId, Class, Status | ConvertTo-Json -Depth 2"
    try:
        res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True, timeout=10)
        if res.returncode == 0 and res.stdout.strip():
            raw_devices = json.loads(res.stdout)
            if isinstance(raw_devices, dict):
                raw_devices = [raw_devices]
            
            keywords = ["xilinx", "digilent", "basys", "artix", "ftdi", "ft2232", "usb-jtag", "adept"]
            for d in raw_devices:
                name = str(d.get("FriendlyName") or "").lower()
                inst = str(d.get("InstanceId") or "").lower()
                if any(k in name or k in inst for k in keywords):
                    status["devices"].append(d)
                    status["hardware_detected"] = True
                    status["hardware_status"] = "DETECTED"
                    status["serial_device_id"] = d.get("InstanceId")
                    if "jtag" in name or "digilent" in name or "ft2232" in name or "ft2232" in inst:
                        status["jtag_detected"] = True
    except Exception:
        pass

    # 3. Check Vivado
    vivado_where = run_cmd("where vivado")
    if vivado_where and "Could not find" not in vivado_where:
        status["vivado_detected"] = True
        status["vivado_path"] = vivado_where.splitlines()[0]
        # Query version
        ver_out = run_cmd("vivado -version")
        if "Vivado" in ver_out:
            status["vivado_version"] = ver_out.splitlines()[0]
    else:
        # Check standard installation directories
        possible_dirs = [
            r"C:\Xilinx\Vivado", r"D:\Xilinx\Vivado",
            r"C:\Xilinx\Vivado_Lab", r"D:\Xilinx\Vivado_Lab",
            r"C:\tools\Xilinx\Vivado"
        ]
        for p in possible_dirs:
            if os.path.exists(p):
                status["vivado_detected"] = True
                status["vivado_path"] = p
                break

    # Determine State Machine State
    if not status["hardware_detected"]:
        status["state_machine_current_state"] = "HARDWARE_NOT_AVAILABLE"
        status["state_machine_next_required_action"] = "ACQUIRE_DIGILENT_BASYS3_AND_MICRO_USB_CABLE"
    elif status["hardware_detected"] and not status["jtag_detected"]:
        status["state_machine_current_state"] = "USB_CONNECTED"
        status["state_machine_next_required_action"] = "INSTALL_DIGILENT_ADEPT_CABLE_DRIVERS"
    elif status["jtag_detected"] and not status["vivado_detected"]:
        status["state_machine_current_state"] = "JTAG_DETECTED"
        status["state_machine_next_required_action"] = "INSTALL_AMD_VIVADO_STANDARD_EDITION"
    elif status["jtag_detected"] and status["vivado_detected"]:
        status["state_machine_current_state"] = "VIVADO_DETECTED"
        status["state_machine_next_required_action"] = "CONNECT_AND_OPEN_VIVADO_HARDWARE_MANAGER"

    return status

if __name__ == "__main__":
    report = probe_acquisition_status()
    print(json.dumps(report, indent=2))
    os.makedirs("results/stage12b/acquisition", exist_ok=True)
    with open("results/stage12b/acquisition/acquisition_report.json", "w") as f:
        json.dump(report, f, indent=2)
