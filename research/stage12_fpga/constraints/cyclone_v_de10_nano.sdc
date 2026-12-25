# ============================================================================
# STAGE 12 STATUS: HARDWARE BLOCKED
# MARKING: NOT HARDWARE VALIDATED
# REASON: No physical FPGA board or vendor EDA toolchain detected on host.
# ============================================================================
# Target Board: Terasic DE10-Nano
# FPGA Device:  Intel Cyclone V SE 5CSEBA6U23I7

# 50 MHz base clock on FPGA pin V11
create_clock -name "clk_50m" -period 20.000 [get_ports {clk}]

# Deriving PLL clocks if applicable
derive_pll_clocks
derive_clock_uncertainty
