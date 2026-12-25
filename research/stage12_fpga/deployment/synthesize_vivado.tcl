# ============================================================================
# STAGE 12 STATUS: HARDWARE BLOCKED
# MARKING: NOT HARDWARE VALIDATED
# REASON: No physical FPGA board or vendor EDA toolchain detected on host.
# ============================================================================
# Vivado Non-Project Mode Synthesis and Bitstream Generation Script
# Target: Digilent Basys 3 (xc7a35tcpg236-1) or Arty A7-100T (xc7a100tcsg324-1)

set part_number "xc7a35tcpg236-1"
set top_module  "sha256d_parallel_top"
set output_dir  "./build_vivado"

file mkdir $output_dir

# Read Verilog Source Files
read_verilog -include ../rtl/reference ../rtl/reference/sha256_constants.vh
read_verilog ../rtl/reference/sha256_round.v
read_verilog ../rtl/reference/sha256_message_schedule.v
read_verilog ../rtl/reference/sha256_core.v
read_verilog ../rtl/optimized/sha256_block1_specialized.v
read_verilog ../rtl/optimized/sha256_hash2_specialized.v
read_verilog ../rtl/optimized/sha256d_bitcoin_specialized_top.v
read_verilog ../rtl/optimized/carry_save_adder.v
read_verilog ../rtl/optimized/clock_gating_cell.v
read_verilog ../rtl/parallel/nonce_generator.v
read_verilog ../rtl/parallel/target_comparator.v
read_verilog ../rtl/parallel/result_fifo.v
read_verilog ../rtl/parallel/sha256d_parallel_top.v

# Read Timing and Physical Constraints
read_xdc ../constraints/artix7_basys3.xdc

# Run Synthesis
synth_design -top $top_module -part $part_number -flatten_hierarchy rebuilt
write_checkpoint -force $output_dir/post_synth.dcp
report_timing_summary -file $output_dir/post_synth_timing.rpt
report_utilization -file $output_dir/post_synth_util.rpt

# Run Logic Optimization, Placement, and Routing
opt_design
place_design
phys_opt_design
route_design

write_checkpoint -force $output_dir/post_route.dcp
report_timing_summary -file $output_dir/post_route_timing.rpt
report_utilization -file $output_dir/post_route_util.rpt
report_power -file $output_dir/post_route_power.rpt

# Generate Bitstream
write_bitstream -force $output_dir/${top_module}.bit
puts "Bitstream generation complete: $output_dir/${top_module}.bit"
