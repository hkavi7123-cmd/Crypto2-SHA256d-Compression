// ============================================================================
// STAGE 12 STATUS: HARDWARE BLOCKED
// MARKING: NOT HARDWARE VALIDATED
// REASON: No physical FPGA board or vendor EDA toolchain detected on host.
// ============================================================================
// File: sha256_message_schedule.v
// Description: SHA-256 Message Schedule Expansion (W_0 .. W_63) using a 16-word sliding window.

`timescale 1ns / 1ps

module sha256_message_schedule (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        load,
    input  wire [511:0] block_in,
    input  wire [5:0]  round_idx,
    output wire [31:0] w_t
);

    reg [31:0] w_mem [0:15];
    integer i;

    // Small sigma functions
    // sig0(x) = ROTR(x, 7) ^ ROTR(x, 18) ^ SHR(x, 3)
    function [31:0] sig0;
        input [31:0] x;
        begin
            sig0 = {x[6:0], x[31:7]} ^ {x[17:0], x[31:18]} ^ (x >> 3);
        end
    endfunction

    // sig1(x) = ROTR(x, 17) ^ ROTR(x, 19) ^ SHR(x, 10)
    function [31:0] sig1;
        input [31:0] x;
        begin
            sig1 = {x[16:0], x[31:17]} ^ {x[18:0], x[31:19]} ^ (x >> 10);
        end
    endfunction

    wire [31:0] next_w = w_mem[0] + sig0(w_mem[1]) + w_mem[9] + sig1(w_mem[14]);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            for (i = 0; i < 16; i = i + 1) begin
                w_mem[i] <= 32'h0;
            end
        end else if (load) begin
            // Load 512-bit block as 16 big-endian words
            w_mem[0]  <= block_in[511:480];
            w_mem[1]  <= block_in[479:448];
            w_mem[2]  <= block_in[447:416];
            w_mem[3]  <= block_in[415:384];
            w_mem[4]  <= block_in[383:352];
            w_mem[5]  <= block_in[351:320];
            w_mem[6]  <= block_in[319:288];
            w_mem[7]  <= block_in[287:256];
            w_mem[8]  <= block_in[255:224];
            w_mem[9]  <= block_in[223:192];
            w_mem[10] <= block_in[191:160];
            w_mem[11] <= block_in[159:128];
            w_mem[12] <= block_in[127:96];
            w_mem[13] <= block_in[95:64];
            w_mem[14] <= block_in[63:32];
            w_mem[15] <= block_in[31:0];
        end else if (round_idx < 6'd63) begin
            // Shift window forward by 1 word each round
            for (i = 0; i < 15; i = i + 1) begin
                w_mem[i] <= w_mem[i+1];
            end
            w_mem[15] <= next_w;
        end
    end

    // The current word W_t is always at the head of the sliding window w_mem[0]
    assign w_t = w_mem[0];

endmodule
