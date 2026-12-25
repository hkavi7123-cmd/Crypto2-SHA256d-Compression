"""Stage 12-B Hardware Bring-Up Verification Utility.

Listens on the Basys 3 USB-UART virtual COM port to detect the hardware banner:
"[QUANTUM-WORK] BASYS 3 ARTIX-7 ONLINE. BRINGUP OK."
"""

import os
import sys
import time
import json
from typing import Optional, Dict, Any

def verify_bringup(com_port: Optional[str] = None, baudrate: int = 115200, timeout_sec: float = 3.0) -> Dict[str, Any]:
    evidence = {
        "verified": False,
        "banner_received": False,
        "raw_response": None,
        "com_port": com_port,
        "timestamp": time.time(),
        "status": "HARDWARE_NOT_CONNECTED"
    }

    if not com_port:
        # Check available ports
        try:
            import serial.tools.list_ports as lp
            ports = [p.device for p in lp.comports()]
            if ports:
                com_port = ports[0]
                evidence["com_port"] = com_port
        except Exception:
            pass

    if not com_port:
        os.makedirs("results/stage12b/bringup", exist_ok=True)
        with open("results/stage12b/bringup/bringup_evidence.json", "w") as f:
            json.dump(evidence, f, indent=2)
        return evidence

    try:
        import serial
        ser = serial.Serial(com_port, baudrate, timeout=timeout_sec)
        start = time.time()
        buf = b""
        while time.time() - start < timeout_sec:
            line = ser.readline()
            if line:
                buf += line
                if b"QUANTUM-WORK" in buf and b"BRINGUP OK" in buf:
                    evidence["verified"] = True
                    evidence["banner_received"] = True
                    evidence["raw_response"] = buf.decode(errors="replace")
                    evidence["status"] = "BRINGUP_PASSED"
                    break
        ser.close()
    except Exception as e:
        evidence["status"] = f"PORT_ERROR: {str(e)}"

    os.makedirs("results/stage12b/bringup", exist_ok=True)
    with open("results/stage12b/bringup/bringup_evidence.json", "w") as f:
        json.dump(evidence, f, indent=2)

    return evidence

if __name__ == "__main__":
    port = sys.argv[1] if len(sys.argv) > 1 else None
    res = verify_bringup(port)
    print(json.dumps(res, indent=2))
