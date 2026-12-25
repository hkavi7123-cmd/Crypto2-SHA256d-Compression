// ============================================================================
// STAGE 12 STATUS: HARDWARE BLOCKED
// MARKING: NOT HARDWARE VALIDATED
// REASON: No physical FPGA board or vendor EDA toolchain detected on host.
// ============================================================================
// File: nonce_generator.v
// Description: Autonomous On-Chip Nonce Generator.
// Dispatches nonces across parallel engines without host communication bottleneck.

`timescale 1ns / 1ps

module nonce_generator #(
    parameter ENGINE_ID   = 0,
    parameter NUM_ENGINES = 4
)(
    input  wire        clk,
    input  wire        rst_n,
    input  wire        enable,
    input  wire        load,
    input  wire [31:0] base_nonce,
    input  wire [31:0] max_nonce,
    input  wire        next_nonce_req,
    output reg  [31:0] current_nonce,
    output reg         nonce_valid,
    output reg         range_exhausted
);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            current_nonce   <= 32'd0;
            nonce_valid     <= 1'b0;
            range_exhausted <= 1'b0;
        end else if (load) begin
            // Interleaved stride: engine i begins at base + i
            current_nonce   <= base_nonce + ENGINE_ID;
            nonce_valid     <= 1'b1;
            range_exhausted <= 1'b0;
        end else if (enable && next_nonce_req && !range_exhausted) begin
            if (current_nonce + NUM_ENGINES <= max_nonce &&
                current_nonce + NUM_ENGINES >= current_nonce) begin
                current_nonce <= current_nonce + NUM_ENGINES;
                nonce_valid   <= 1'b1;
            end else begin
                range_exhausted <= 1'b1;
                nonce_valid     <= 1'b0;
            end
        end
    end

endmodule
