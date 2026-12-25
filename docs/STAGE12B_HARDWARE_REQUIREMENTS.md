# STAGE 12-B — PHYSICAL FPGA HARDWARE REQUIREMENTS

**PROJECT:** QUANTUM-WORK / Strict Bitcoin Mining Work Compression  
**STAGE:** 12-B — FPGA Hardware Acquisition + Live Deployment  
**STATUS:** `HARDWARE_NOT_AVAILABLE`  
**ACTION:** Required physical procurement and workstation configuration  

---

## 1. REQUIRED PHYSICAL HARDWARE

To perform live hardware synthesis, programming, execution, and physical power measurement for Stage 12-B, the following physical items are strictly required:

| Item | Component Description | Purpose / Specifications |
|---|---|---|
| **1 × FPGA Development Board** | **Digilent Basys 3** | AMD/Xilinx Artix-7 `XC7A35T-1CPG236C`<br>• 33,280 Logic Cells (5,200 slices)<br>• 20,800 LUTs, 41,600 Flip-Flops<br>• 90 DSP48E1 slices, 1,800 Kbits BRAM<br>• Onboard FTDI FT2232HQ (USB-JTAG + USB-UART bridge)<br>• 100 MHz oscillator connected to Pin W5<br>• Digilent Part Number: 410-183 |
| **1 × USB Cable** | **Micro-USB to USB-A (or USB-C) Data Cable** | High-speed USB 2.0 shielded cable with full 4-wire connectivity (VBUS, D-, D+, GND). Power-only charging cables will NOT work. |
| **1 × Workstation Driver Package** | **Digilent Adept System Runtime & Cable Drivers** | Windows 10/11 x64 drivers for FTDI FT2232 USB-JTAG bridge and virtual COM port (VCP). |
| **1 × Vendor Toolchain** | **AMD Vivado ML Standard (WebPACK)** | Free WebPACK edition (Vivado 2023.2 or 2024.1). No paid license required for device `xc7a35tcpg236-1`. |

---

## 2. RECOMMENDED PHYSICAL MEASUREMENT EQUIPMENT

In strict adherence to the QUANTUM-WORK Zero-Fabrication rule:
> **Vivado Power Estimator (XPE) and Vivado `report_power` software numbers do NOT qualify as physical energy measurements.**

The physical benchmark requires actual electrical current and voltage measurement on the board's supply rail:

### Primary Measurement Method (In-Line USB Power Analyzer):
* **Recommended Device:** AVHzY CT-3, Power-Z KT002/KM003C, or RD Tech UM25C / TC66.
* **Accuracy:** Calibrated 16-bit ADC, $\pm 0.1\%$ voltage/current accuracy, resolution $\le 0.1\text{ mW}$.
* **Sampling Rate:** Continuous hardware logging at $\ge 10\text{ Hz}$ over USB/Bluetooth to logging PC.
* **Placement:** Inserted in-line between the host PC USB port and the Digilent Basys 3 Micro-USB power input.

### Secondary Measurement Method (Dedicated Core Shunt):
* **Recommended Sensor:** Texas Instruments INA226 high-side bi-directional current/power monitor connected across the $V_{\text{CCINT}}$ (1.0V core rail) shunt resistor on the Basys 3.
* **Telemetry Bus:** I2C read out via host microcontroller / FTDI interface.

---

## 3. ABSOLUTE PROCUREMENT INTEGRITY RULE

The repository protocol strictly forbids claiming hardware presence before physical confirmation:
* The status must remain `HARDWARE_NOT_AVAILABLE` until Windows PnP detects the Digilent FTDI device `VID_0403&PID_6010` (or `VID_0403&PID_6014`).
* No simulated benchmark or mock power trace will be accepted as Stage 12-B progress.

---

## 4. IMMEDIATE NEXT STEPS FOR WORKSTATION OPERATOR

1. **Procure** the Digilent Basys 3 development board and data cable.
2. **Install** AMD Vivado ML 2023.2 or 2024.1 with 7-series device support selected.
3. **Connect** the Basys 3 board to the workstation via Micro-USB with Power Switch (SW16) ON.
4. **Re-run** `python research/stage12b/acquisition/acquisition_check.py` to advance state machine from `HARDWARE_NOT_AVAILABLE` to `USB_CONNECTED` / `DEVICE_DETECTED`.
