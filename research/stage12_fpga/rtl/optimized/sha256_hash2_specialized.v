// ============================================================================
// STAGE 12 STATUS: HARDWARE BLOCKED
// MARKING: NOT HARDWARE VALIDATED
// REASON: No physical FPGA board or vendor EDA toolchain detected on host.
// ============================================================================
// File: sha256_hash2_specialized.v
// Description: Bitcoin-specialized Hash 2 SHA-256 compression engine.
// Takes 256-bit Hash 1 output and applies fixed padding (W_8=0x80000000, W_9..W_14=0, W_15=0x100).

`timescale 1ns / 1ps
`include "sha256_constants.vh"

module sha256_hash2_specialized (
    input  wire         clk,
    input  wire         rst_n,
    input  wire         start,
    input  wire [255:0] hash1_in,    // 256-bit Hash 1 input
    output reg  [255:0] digest_out,  // 256-bit final double-SHA256 digest
    output reg          ready,
    output reg          done
);

    localparam S_IDLE       = 2'd0;
    localparam S_ROUNDS     = 2'd1;
    localparam S_ACCUMULATE = 2'd2;
    localparam S_DONE       = 2'd3;

    reg [1:0] state;
    reg [5:0] round_cnt;

    // Working state registers
    reg [31:0] a_reg, b_reg, c_reg, d_reg;
    reg [31:0] e_reg, f_reg, g_reg, h_reg;

    // 16-word sliding window for message schedule
    reg [31:0] w_mem [0:15];
    integer i;

    function [31:0] sig0;
        input [31:0] x;
        begin
            sig0 = {x[6:0], x[31:7]} ^ {x[17:0], x[31:18]} ^ (x >> 3);
        end
    endfunction

    function [31:0] sig1;
        input [31:0] x;
        begin
            sig1 = {x[16:0], x[31:17]} ^ {x[18:0], x[31:19]} ^ (x >> 10);
        end
    endfunction

    wire [31:0] next_w = w_mem[0] + sig0(w_mem[1]) + w_mem[9] + sig1(w_mem[14]);

    // Round logic
    wire [31:0] k_t = get_sha256_k(round_cnt);
    wire [31:0] w_t = w_mem[0];
    wire [31:0] a_next, b_next, c_next, d_next;
    wire [31:0] e_next, f_next, g_next, h_next;

    sha256_round u_round (
        .a(a_reg), .b(b_reg), .c(c_reg), .d(d_reg),
        .e(e_reg), .f(f_reg), .g(g_reg), .h(h_reg),
        .w_t(w_t), .k_t(k_t),
        .a_next(a_next), .b_next(b_next), .c_next(c_next), .d_next(d_next),
        .e_next(e_next), .f_next(f_next), .g_next(g_next), .h_next(h_next)
    );

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state      <= S_IDLE;
            round_cnt  <= 6'd0;
            ready      <= 1'b1;
            done       <= 1'b0;
            digest_out <= 256'd0;
            for (i = 0; i < 16; i = i + 1) w_mem[i] <= 32'd0;
            a_reg <= 32'd0; b_reg <= 32'd0; c_reg <= 32'd0; d_reg <= 32'd0;
            e_reg <= 32'd0; f_reg <= 32'd0; g_reg <= 32'd0; h_reg <= 32'd0;
        end else begin
            case (state)
                S_IDLE: begin
                    done  <= 1'b0;
                    ready <= 1'b1;
                    if (start) begin
                        ready <= 1'b0;
                        // Load initial H constants
                        a_reg <= `SHA256_H0_INIT;
                        b_reg <= `SHA256_H1_INIT;
                        c_reg <= `SHA256_H2_INIT;
                        d_reg <= `SHA256_H3_INIT;
                        e_reg <= `SHA256_H4_INIT;
                        f_reg <= `SHA256_H5_INIT;
                        g_reg <= `SHA256_H6_INIT;
                        h_reg <= `SHA256_H7_INIT;

                        // Load Hash 1 words W_0 .. W_7
                        w_mem[0]  <= hash1_in[255:224];
                        w_mem[1]  <= hash1_in[223:192];
                        w_mem[2]  <= hash1_in[191:160];
                        w_mem[3]  <= hash1_in[159:128];
                        w_mem[4]  <= hash1_in[127:96];
                        w_mem[5]  <= hash1_in[95:64];
                        w_mem[6]  <= hash1_in[63:32];
                        w_mem[7]  <= hash1_in[31:0];

                        // Specialized fixed padding for Hash 2
                        w_mem[8]  <= 32'h80000000;
                        w_mem[9]  <= 32'h00000000;
                        w_mem[10] <= 32'h00000000;
                        w_mem[11] <= 32'h00000000;
                        w_mem[12] <= 32'h00000000;
                        w_mem[13] <= 32'h00000000;
                        w_mem[14] <= 32'h00000000;
                        w_mem[15] <= 32'h00000100;

                        round_cnt <= 6'd0;
                        state     <= S_ROUNDS;
                    end
                end

                S_ROUNDS: begin
                    a_reg <= a_next;
                    b_reg <= b_next;
                    c_reg <= c_next;
                    d_reg <= d_next;
                    e_reg <= e_next;
                    f_reg <= f_next;
                    g_reg <= g_next;
                    h_reg <= h_next;

                    if (round_cnt < 6'd63) begin
                        for (i = 0; i < 15; i = i + 1) w_mem[i] <= w_mem[i+1];
                        w_mem[15] <= next_w;
                        round_cnt <= round_cnt + 6'd1;
                    end else begin
                        state <= S_ACCUMULATE;
                    end
                end

                S_ACCUMULATE: begin
                    digest_out <= {
                        `SHA256_H0_INIT + a_reg,
                        `SHA256_H1_INIT + b_reg,
                        `SHA256_H2_INIT + c_reg,
                        `SHA256_H3_INIT + d_reg,
                        `SHA256_H4_INIT + e_reg,
                        `SHA256_H5_INIT + f_reg,
                        `SHA256_H6_INIT + g_reg,
                        `SHA256_H7_INIT + h_reg
                    };
                    done  <= 1'b1;
                    state <= S_DONE;
                end

                S_DONE: begin
                    done  <= 1'b0;
                    ready <= 1'b1;
                    state <= S_IDLE;
                end
            endcase
        end
    end

endmodule
