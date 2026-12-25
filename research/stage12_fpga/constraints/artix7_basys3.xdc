# ============================================================================
# STAGE 12 STATUS: HARDWARE BLOCKED
# MARKING: NOT HARDWARE VALIDATED
# REASON: No physical FPGA board or vendor EDA toolchain detected on host.
# ============================================================================
# Target Board: Digilent Basys 3
# FPGA Device:  Xilinx Artix-7 XC7A35T-1CPG236C

# Clock signal (100 MHz oscillator on board)
set_property PACKAGE_PIN W5 [get_ports clk]
set_property IOSTANDARD LVCMOS33 [get_ports clk]
create_clock -add -name sys_clk_pin -period 10.00 -waveform {0 5} [get_ports clk]

# Reset button (Center push button - active high in hardware, invert for rst_n)
set_property PACKAGE_PIN U18 [get_ports rst_n]
set_property IOSTANDARD LVCMOS33 [get_ports rst_n]

# Status LEDs
set_property PACKAGE_PIN U16 [get_ports mining_active]
set_property IOSTANDARD LVCMOS33 [get_ports mining_active]

set_property PACKAGE_PIN E19 [get_ports fifo_empty]
set_property IOSTANDARD LVCMOS33 [get_ports fifo_empty]

# USB-UART Interface
# Rx/Tx pins connected to FT2232 USB-UART bridge
# set_property PACKAGE_PIN B18 [get_ports uart_rx]
# set_property IOSTANDARD LVCMOS33 [get_ports uart_rx]
# set_property PACKAGE_PIN A18 [get_ports uart_tx]
# set_property IOSTANDARD LVCMOS33 [get_ports uart_tx]

# Configuration Bank Voltage Select
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]
