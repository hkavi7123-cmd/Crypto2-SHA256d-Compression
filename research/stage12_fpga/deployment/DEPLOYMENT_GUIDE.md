# STAGE 12 FPGA ACCELERATOR: HARDWARE DEPLOYMENT GUIDE

**STAGE 12 STATUS: HARDWARE BLOCKED**  
**MARKING: NOT HARDWARE VALIDATED**  
*(Synthesizable RTL and toolchain automation ready for physical deployment upon hardware connection)*

---

## 1. HARDWARE SPECIFICATION REQUIREMENTS

To transition Stage 12 from **HARDWARE BLOCKED** to **PHYSICAL EXECUTION**, the host workstation requires:

### Target Board Options:
1. **Primary Recommendation (Cost/Power Efficiency):**  
   - **Digilent Basys 3** or **Digilent Cmod A7-35T**
   - FPGA Part: Xilinx Artix-7 `XC7A35T-1CPG236C`
   - Logic: 33,280 Logic Cells, 20,800 LUTs, 41,600 FFs, 90 DSP slices, 1,800 Kb Block RAM
   - Expected Parallelism: 4–8 specialized Bitcoin SHA-256d engines.
2. **High-Parallelism Target:**  
   - **Digilent Arty A7-100T**
   - FPGA Part: Xilinx Artix-7 `XC7A100TCSG324-1`
   - Logic: 101,440 Logic Cells, 63,400 LUTs, 126,800 FFs, 240 DSP slices, 4,860 Kb Block RAM
   - Expected Parallelism: 16–32 specialized Bitcoin SHA-256d engines.
3. **Intel/Altera Alternative:**  
   - **Terasic DE10-Nano**
   - FPGA Part: Intel Cyclone V SE `5CSEBA6U23I7` (SoC with dual-core ARM Cortex-A9 + FPGA fabric)
   - Logic: 110K LEs, 41,500 ALMs, 5,570 Kbit M10K memory.

---

## 2. REQUIRED CABLING & CONNECTIVITY

1. **JTAG / Programming & UART Communication:**
   - Standard USB-A to Micro-USB (or USB-C) high-speed shielded data cable (e.g. 28 AWG / 24 AWG power).
   - Onboard FTDI FT2232HQ / FT232R converts USB to simultaneous JTAG programming and 921,600 baud serial UART.
2. **Power Supply & Telemetry Tap:**
   - Dedicated 5V / 2.5A external DC barrel jack power supply (to prevent host USB current limiting when running multi-engine arrays).

---

## 3. REQUIRED VENDOR TOOLCHAINS

1. **Xilinx/AMD Ecosystem:**
   - AMD Vivado ML Standard Edition (free WebPACK license supports XC7A35T and XC7A100T).
   - Version: Vivado 2023.2 or 2024.1.
   - Command-line tool: `vivado -mode batch -source synthesize_vivado.tcl`.
2. **Intel/Altera Ecosystem:**
   - Intel Quartus Prime Lite Edition 23.1.
   - Command-line tool: `quartus_sh -t synthesize_quartus.tcl`.
3. **Open-Source Toolchains (Optional):**
   - Yosys + nextpnr + Project X-Ray (for 7-series) or `openFPGALoader` for direct bitstream upload.

---

## 4. PHYSICAL POWER MEASUREMENT METHODOLOGY

Per strict scientific rules of QUANTUM-WORK, vendor software estimation tools (e.g. Vivado Report Power / XPE) **do not qualify** as measured physical energy.

### Mandated Physical Telemetry Setup:
1. **External In-Line USB / DC Power Analyzer:**
   - In-line precision hardware meter: AVHzY CT-3, Power-Z KT002, or RD Tech UM25C.
   - Sampling Rate: $\ge 10\text{ Hz}$ with continuous PC logging over BLE/USB.
   - Measured Parameters: $V_{in}$ (V), $I_{in}$ (A), Instantaneous Power $P$ (W).
2. **Dedicated Core Rail Current Shunt:**
   - Current shunt resistor on the $V_{CCINT}$ (1.0V core logic rail).
   - TI INA226 high-precision bi-directional current/power monitor IC (16-bit ADC, $0.1\%$ gain error).
3. **Strict Boundary Accounting:**
   - **Accelerator-Only:** Physical power measured at FPGA DC input ($P_{\text{board}} \cdot t / N_{\text{hashes}}$).
   - **Host + Accelerator (System Total):** Wall-plug power or package power + FPGA power.

---

## 5. EXACT NEXT DEPLOYMENT STEPS

Once physical hardware is connected:
1. Run `python research/stage12_fpga/tools/detect_hw.py` to confirm FPGA device and JTAG/UART port detection.
2. Execute Vivado batch synthesis:
   ```cmd
   cd research/stage12_fpga/deployment
   vivado -mode batch -source synthesize_vivado.tcl
   ```
3. Upload bitstream:
   ```cmd
   python program_fpga.py build_vivado/sha256d_parallel_top.bit
   ```
4. Run self-test and hardware validation against the trusted oracle:
   ```cmd
   python research/stage12_fpga/host/host_feeder_bench.py
   ```
5. Initiate physical 30-trial benchmark sweep and record telemetry into `master_results.json`.
