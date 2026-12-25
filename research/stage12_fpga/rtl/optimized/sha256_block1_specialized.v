// ============================================================================
// STAGE 12 STATUS: HARDWARE BLOCKED
// MARKING: NOT HARDWARE VALIDATED
// REASON: No physical FPGA board or vendor EDA toolchain detected on host.
// ============================================================================
// File: sha256_block1_specialized.v
// Description: Bitcoin-specialized Block 1 SHA-256 compression engine.
// Exploits precomputed midstate and fixed padding (W_4=0x80000000, W_5..W_14=0, W_15=0x280).

`timescale 1ns / 1ps
`include "sha256_constants.vh"

module sha256_block1_specialized (
    input  wire         clk,
    input  wire         rst_n,
    input  wire         start,
    input  wire [255:0] midstate,   // Precomputed H^(1)_0 from Block 0
    input  wire [31:0]  w0,         // merkle tail
    input  wire [31:0]  w1,         // timestamp
    input  wire [31:0]  w2,         // nbits
    input  wire [31:0]  w3_nonce,   // Nonce candidate
    output reg  [255:0] hash1_out,  // 256-bit Hash 1 digest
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

    // Saved midstate for final accumulation
    reg [31:0] m0, m1, m2, m3, m4, m5, m6, m7;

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
            state     <= S_IDLE;
            round_cnt <= 6'd0;
            ready     <= 1'b1;
            done      <= 1'b0;
            hash1_out <= 256'd0;
            for (i = 0; i < 16; i = i + 1) w_mem[i] <= 32'd0;
            a_reg <= 32'd0; b_reg <= 32'd0; c_reg <= 32'd0; d_reg <= 32'd0;
            e_reg <= 32'd0; f_reg <= 32'd0; g_reg <= 32'd0; h_reg <= 32'd0;
            m0 <= 32'd0; m1 <= 32'd0; m2 <= 32'd0; m3 <= 32'd0;
            m4 <= 32'd0; m5 <= 32'd0; m6 <= 32'd0; m7 <= 32'd0;
        end else begin
            case (state)
                S_IDLE: begin
                    done  <= 1'b0;
                    ready <= 1'b1;
                    if (start) begin
                        ready <= 1'b0;
                        // Unpack precomputed midstate
                        m0 <= midstate[255:224];
                        m1 <= midstate[223:192];
                        m2 <= midstate[191:160];
                        m3 <= midstate[159:128];
                        m4 <= midstate[127:96];
                        m5 <= midstate[95:64];
                        m6 <= midstate[63:32];
                        m7 <= midstate[31:0];

                        a_reg <= midstate[255:224];
                        b_reg <= midstate[223:192];
                        c_reg <= midstate[191:160];
                        d_reg <= midstate[159:128];
                        e_reg <= midstate[127:96];
                        f_reg <= midstate[95:64];
                        g_reg <= midstate[63:32];
                        h_reg <= midstate[31:0];

                        // Load specialized Block 1 words
                        w_mem[0]  <= w0;
                        w_mem[1]  <= w1;
                        w_mem[2]  <= w2;
                        w_mem[3]  <= w3_nonce;
                        w_mem[4]  <= 32'h80000000;
                        w_mem[5]  <= 32'h00000000;
                        w_mem[6]  <= 32'h00000000;
                        w_mem[7]  <= 32'h00000000;
                        w_mem[8]  <= 32'h00000000;
                        w_mem[9]  <= 32'h00000000;
                        w_mem[10] <= 32'h00000000;
                        w_mem[11] <= 32'h00000000;
                        w_mem[12] <= 32'h00000000;
                        w_mem[13] <= 32'h00000000;
                        w_mem[14] <= 32'h00000000;
                        w_mem[15] <= 32'h00000280;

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
                    hash1_out <= {
                        m0 + a_reg,
                        m1 + b_reg,
                        m2 + c_reg,
                        m3 + d_reg,
                        m4 + e_reg,
                        m5 + f_reg,
                        m6 + g_reg,
                        m7 + h_reg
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
