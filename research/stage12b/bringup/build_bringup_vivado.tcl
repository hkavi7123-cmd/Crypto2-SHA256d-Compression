# ============================================================================
# STAGE 12-B: VIVADO BATCH BUILD SCRIPT FOR BASYS 3 BRING-UP
# ============================================================================

set part_number "xc7a35tcpg236-1"
set top_module  "basys3_bringup_top"
set output_dir  "./build_bringup"

file mkdir $output_dir

read_verilog ./basys3_bringup_top.v
read_xdc     ./basys3_bringup.xdc

synth_design -top $top_module -part $part_number
opt_design
place_design
route_design

write_bitstream -force $output_dir/${top_module}.bit
puts "Bring-up bitstream complete: $output_dir/${top_module}.bit"
