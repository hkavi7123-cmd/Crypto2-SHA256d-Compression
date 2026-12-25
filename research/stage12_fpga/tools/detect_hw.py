import os
import sys
import subprocess
import json

def detect_hardware():
    results = {
        "connected_fpgas": [],
        "usb_devices": [],
        "com_ports": [],
        "jtag_devices": [],
        "toolchains": {},
        "hardware_detected": False
    }

    # 1. Check Toolchains
    tool_names = [
        "vivado", "quartus", "quartus_sh", "vitis", "ghdl", 
        "iverilog", "vvp", "yosys", "openocd", "dfu-util", 
        "openFPGALoader", "nextpnr-ice40", "nextpnr-ecp5", "libero"
    ]
    for tool in tool_names:
        try:
            res = subprocess.run(["where", tool], capture_output=True, text=True, timeout=5)
            if res.returncode == 0 and res.stdout.strip():
                results["toolchains"][tool] = res.stdout.strip().splitlines()[0]
            else:
                results["toolchains"][tool] = None
        except Exception:
            results["toolchains"][tool] = None

    # 2. Check COM Ports
    try:
        import serial.tools.list_ports as lp
        ports = lp.comports()
        for p in ports:
            results["com_ports"].append({
                "device": p.device,
                "description": p.description,
                "hwid": p.hwid
            })
    except Exception:
        pass

    # 3. Check Windows PnP Devices
    try:
        ps_cmd = 'Get-PnpDevice -PresentOnly | Select-Object FriendlyName, InstanceId, Class, Status | ConvertTo-Json -Depth 2'
        res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True, timeout=15)
        if res.returncode == 0 and res.stdout.strip():
            raw_devices = json.loads(res.stdout)
            if isinstance(raw_devices, dict):
                raw_devices = [raw_devices]
            
            fpga_keywords = ["xilinx", "digilent", "altera", "intel fpga", "ftdi", "ft2232", "jtag", "artix", "spartan", "cyclone", "ecp5"]
            for dev in raw_devices:
                name = str(dev.get("FriendlyName") or "").lower()
                inst = str(dev.get("InstanceId") or "").lower()
                if any(k in name or k in inst for k in fpga_keywords):
                    results["connected_fpgas"].append(dev)
    except Exception:
        pass

    results["hardware_detected"] = len(results["connected_fpgas"]) > 0
    return results

def full_scan():
    report = detect_hardware()
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    full_scan()
