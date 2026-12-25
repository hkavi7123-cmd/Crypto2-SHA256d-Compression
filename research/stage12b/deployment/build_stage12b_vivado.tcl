# ============================================================================
# STAGE 12-B: VIVADO BATCH SYNTHESIS & BITSTREAM SCRIPT
# TARGET: Digilent Basys 3 (AMD/Xilinx Artix-7 XC7A35T-1CPG236C)
# ============================================================================

set part_number "xc7a35tcpg236-1"
set top_module  "sha256d_parallel_top"
set output_dir  "./build_stage12b"

file mkdir $output_dir

# Read Stage 12 RTL sources
read_verilog -include ../../stage12_fpga/rtl/reference ../../stage12_fpga/rtl/reference/sha256_constants.vh
read_verilog ../../stage12_fpga/rtl/reference/sha256_round.v
read_verilog ../../stage12_fpga/rtl/reference/sha256_message_schedule.v
read_verilog ../../stage12_fpga/rtl/reference/sha256_core.v
read_verilog ../../stage12_fpga/rtl/optimized/sha256_block1_specialized.v
read_verilog ../../stage12_fpga/rtl/optimized/sha256_hash2_specialized.v
read_verilog ../../stage12_fpga/rtl/optimized/sha256d_bitcoin_specialized_top.v
read_verilog ../../stage12_fpga/rtl/optimized/carry_save_adder.v
read_verilog ../../stage12_fpga/rtl/optimized/clock_gating_cell.v
read_verilog ../../stage12_fpga/rtl/parallel/nonce_generator.v
read_verilog ../../stage12_fpga/rtl/parallel/target_comparator.v
read_verilog ../../stage12_fpga/rtl/parallel/result_fifo.v
read_verilog ../../stage12_fpga/rtl/parallel/sha256d_parallel_top.v

# Read Physical Constraints
read_xdc ../../stage12_fpga/constraints/artix7_basys3.xdc

# Run Synthesis
synth_design -top $top_module -part $part_number -flatten_hierarchy rebuilt
write_checkpoint -force $output_dir/post_synth.dcp
report_utilization -file $output_dir/post_synth_util.rpt
report_timing_summary -file $output_dir/post_synth_timing.rpt

# Implementation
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
puts "Stage 12-B Bitstream Complete: $output_dir/${top_module}.bit"
