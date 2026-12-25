// ============================================================================
// STAGE 12 STATUS: HARDWARE BLOCKED
// MARKING: NOT HARDWARE VALIDATED
// REASON: No physical FPGA board or vendor EDA toolchain detected on host.
// ============================================================================
// File: sha256_core.v
// Description: Iterative SHA-256 single-block compression core (64 rounds).

`timescale 1ns / 1ps
`include "sha256_constants.vh"

module sha256_core (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        start,
    input  wire [255:0] h_in,      // 8x32-bit initial state (H0..H7)
    input  wire [511:0] block_in,  // 512-bit message block
    output reg  [255:0] h_out,     // 8x32-bit output digest
    output reg         ready,
    output reg         done
);

    localparam STATE_IDLE       = 3'd0;
    localparam STATE_LOAD       = 3'd1;
    localparam STATE_ROUNDS     = 3'd2;
    localparam STATE_ACCUMULATE = 3'd3;
    localparam STATE_DONE       = 3'd4;

    reg [2:0] state;
    reg [5:0] round_cnt;

    // Working state registers
    reg [31:0] a_reg, b_reg, c_reg, d_reg;
    reg [31:0] e_reg, f_reg, g_reg, h_reg;

    // Saved initial H registers for accumulation
    reg [31:0] h0_save, h1_save, h2_save, h3_save;
    reg [31:0] h4_save, h5_save, h6_save, h7_save;

    // Message schedule instance
    reg  msg_load;
    wire [31:0] w_t;
    sha256_message_schedule u_msg_sched (
        .clk(clk),
        .rst_n(rst_n),
        .load(msg_load),
        .block_in(block_in),
        .round_idx(round_cnt),
        .w_t(w_t)
    );

    // K lookup
    wire [31:0] k_t = get_sha256_k(round_cnt);

    // Round logic instance
    wire [31:0] a_next, b_next, c_next, d_next;
    wire [31:0] e_next, f_next, g_next, h_next;
    sha256_round u_round (
        .a(a_reg), .b(b_reg), .c(c_reg), .d(d_reg),
        .e(e_reg), .f(f_reg), .g(g_reg), .h(h_reg),
        .w_t(w_t),
        .k_t(k_t),
        .a_next(a_next), .b_next(b_next), .c_next(c_next), .d_next(d_next),
        .e_next(e_next), .f_next(f_next), .g_next(g_next), .h_next(h_next)
    );

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state     <= STATE_IDLE;
            round_cnt <= 6'd0;
            ready     <= 1'b1;
            done      <= 1'b0;
            msg_load  <= 1'b0;
            h_out     <= 256'd0;
            a_reg <= 32'd0; b_reg <= 32'd0; c_reg <= 32'd0; d_reg <= 32'd0;
            e_reg <= 32'd0; f_reg <= 32'd0; g_reg <= 32'd0; h_reg <= 32'd0;
            h0_save <= 32'd0; h1_save <= 32'd0; h2_save <= 32'd0; h3_save <= 32'd0;
            h4_save <= 32'd0; h5_save <= 32'd0; h6_save <= 32'd0; h7_save <= 32'd0;
        end else begin
            case (state)
                STATE_IDLE: begin
                    done  <= 1'b0;
                    ready <= 1'b1;
                    if (start) begin
                        ready <= 1'b0;
                        // Unpack h_in
                        h0_save <= h_in[255:224];
                        h1_save <= h_in[223:192];
                        h2_save <= h_in[191:160];
                        h3_save <= h_in[159:128];
                        h4_save <= h_in[127:96];
                        h5_save <= h_in[95:64];
                        h6_save <= h_in[63:32];
                        h7_save <= h_in[31:0];

                        a_reg <= h_in[255:224];
                        b_reg <= h_in[223:192];
                        c_reg <= h_in[191:160];
                        d_reg <= h_in[159:128];
                        e_reg <= h_in[127:96];
                        f_reg <= h_in[95:64];
                        g_reg <= h_in[63:32];
                        h_reg <= h_in[31:0];

                        msg_load  <= 1'b1;
                        round_cnt <= 6'd0;
                        state     <= STATE_LOAD;
                    end
                end

                STATE_LOAD: begin
                    msg_load <= 1'b0;
                    state    <= STATE_ROUNDS;
                end

                STATE_ROUNDS: begin
                    a_reg <= a_next;
                    b_reg <= b_next;
                    c_reg <= c_next;
                    d_reg <= d_next;
                    e_reg <= e_next;
                    f_reg <= f_next;
                    g_reg <= g_next;
                    h_reg <= h_next;

                    if (round_cnt == 6'd63) begin
                        state <= STATE_ACCUMULATE;
                    end else begin
                        round_cnt <= round_cnt + 6'd1;
                    end
                end

                STATE_ACCUMULATE: begin
                    h_out <= {
                        h0_save + a_reg,
                        h1_save + b_reg,
                        h2_save + c_reg,
                        h3_save + d_reg,
                        h4_save + e_reg,
                        h5_save + f_reg,
                        h6_save + g_reg,
                        h7_save + h_reg
                    };
                    done  <= 1'b1;
                    state <= STATE_DONE;
                end

                STATE_DONE: begin
                    done  <= 1'b0;
                    ready <= 1'b1;
                    state <= STATE_IDLE;
                end
            endcase
        end
    end

endmodule
