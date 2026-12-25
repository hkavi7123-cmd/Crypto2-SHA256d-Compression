# ============================================================================
# STAGE 12 STATUS: HARDWARE BLOCKED
# MARKING: NOT HARDWARE VALIDATED
# REASON: No physical FPGA board or vendor EDA toolchain detected on host.
# ============================================================================
# Target Board: Digilent Arty A7-100T
# FPGA Device:  Xilinx Artix-7 XC7A100TCSG324-1

# 100 MHz Clock oscillator
set_property -dict { PACKAGE_PIN E3    IOSTANDARD LVCMOS33 } [get_ports { clk }];
create_clock -add -name sys_clk_pin -period 10.00 -waveform {0 5} [get_ports { clk }];

# Reset button (Active low CPU RESET button on board)
set_property -dict { PACKAGE_PIN C2    IOSTANDARD LVCMOS33 } [get_ports { rst_n }];

# Status LEDs (LD4, LD5)
set_property -dict { PACKAGE_PIN H5    IOSTANDARD LVCMOS33 } [get_ports { mining_active }];
set_property -dict { PACKAGE_PIN J5    IOSTANDARD LVCMOS33 } [get_ports { fifo_empty }];

# Configuration
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]
