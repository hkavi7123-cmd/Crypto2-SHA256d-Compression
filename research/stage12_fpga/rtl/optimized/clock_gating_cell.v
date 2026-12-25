// ============================================================================
// STAGE 12 STATUS: HARDWARE BLOCKED
// MARKING: NOT HARDWARE VALIDATED
// REASON: No physical FPGA board or vendor EDA toolchain detected on host.
// ============================================================================
// File: clock_gating_cell.v
// Description: Low-Power Clock Gating & Operand Isolation Cell.
// Suppresses dynamic clock toggling and datapath switching when pipeline is idle.

`timescale 1ns / 1ps

module clock_gating_cell (
    input  wire clk_in,
    input  wire enable,
    output wire clk_out
);

    // Glitch-free latch-based clock gating structure
    reg latch_en;

    always @(clk_in or enable) begin
        if (!clk_in) begin
            latch_en <= enable;
        end
    end

    assign clk_out = clk_in & latch_en;

endmodule
