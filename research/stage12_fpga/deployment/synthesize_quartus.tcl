# ============================================================================
# STAGE 12 STATUS: HARDWARE BLOCKED
# MARKING: NOT HARDWARE VALIDATED
# REASON: No physical FPGA board or vendor EDA toolchain detected on host.
# ============================================================================
# Intel Quartus Prime Synthesis Script
# Target: Terasic DE10-Nano (Cyclone V SE 5CSEBA6U23I7)

load_package flow

project_new stage12_sha256d -overwrite

set_global_assignment -name FAMILY "Cyclone V"
set_global_assignment -name DEVICE 5CSEBA6U23I7
set_global_assignment -name TOP_LEVEL_ENTITY sha256d_parallel_top

set_global_assignment -name VERILOG_FILE ../rtl/reference/sha256_round.v
set_global_assignment -name VERILOG_FILE ../rtl/reference/sha256_message_schedule.v
set_global_assignment -name VERILOG_FILE ../rtl/reference/sha256_core.v
set_global_assignment -name VERILOG_FILE ../rtl/optimized/sha256_block1_specialized.v
set_global_assignment -name VERILOG_FILE ../rtl/optimized/sha256_hash2_specialized.v
set_global_assignment -name VERILOG_FILE ../rtl/optimized/sha256d_bitcoin_specialized_top.v
set_global_assignment -name VERILOG_FILE ../rtl/optimized/carry_save_adder.v
set_global_assignment -name VERILOG_FILE ../rtl/optimized/clock_gating_cell.v
set_global_assignment -name VERILOG_FILE ../rtl/parallel/nonce_generator.v
set_global_assignment -name VERILOG_FILE ../rtl/parallel/target_comparator.v
set_global_assignment -name VERILOG_FILE ../rtl/parallel/result_fifo.v
set_global_assignment -name VERILOG_FILE ../rtl/parallel/sha256d_parallel_top.v
set_global_assignment -name SDC_FILE ../constraints/cyclone_v_de10_nano.sdc

execute_flow -compile
project_close
