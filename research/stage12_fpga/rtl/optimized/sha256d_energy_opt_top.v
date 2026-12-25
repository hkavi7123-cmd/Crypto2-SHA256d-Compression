// ============================================================================
// STAGE 12 STATUS: HARDWARE BLOCKED
// MARKING: NOT HARDWARE VALIDATED
// REASON: No physical FPGA board or vendor EDA toolchain detected on host.
// ============================================================================
// File: sha256d_energy_opt_top.v
// Description: Architecture E — Energy-Optimized SHA-256d Accelerator.
// Incorporates Carry-Save Adder (CSA) datapath, operand isolation, autonomous nonce sweeping,
// and clock gating to minimize energy per hash (J/hash).

`timescale 1ns / 1ps
`include "sha256_constants.vh"

module sha256d_energy_opt_top (
    input  wire         clk,
    input  wire         rst_n,
    input  wire         enable,         // Master clock enable for dynamic power reduction
    input  wire         load_config,
    input  wire [255:0] cfg_midstate,   // Precomputed Block 0 midstate
    input  wire [31:0]  cfg_w0,         // merkle tail
    input  wire [31:0]  cfg_w1,         // timestamp
    input  wire [31:0]  cfg_w2,         // nbits
    input  wire [31:0]  cfg_start_nonce,
    input  wire [31:0]  cfg_max_nonce,
    input  wire [255:0] cfg_target,

    output reg  [31:0]  winning_nonce,
    output reg  [255:0] winning_digest,
    output reg          solution_found,
    output reg          mining_done,
    output reg  [31:0]  total_hashes_eval
);

    // Gated internal clock
    wire gated_clk;
    clock_gating_cell u_cg (
        .clk_in(clk),
        .enable(enable),
        .clk_out(gated_clk)
    );

    // Configuration registers
    reg [255:0] reg_midstate;
    reg [31:0]  reg_w0, reg_w1, reg_w2;
    reg [31:0]  reg_cur_nonce;
    reg [31:0]  reg_max_nonce;
    reg [255:0] reg_target;
    reg         active;

    // FSM States
    localparam ST_IDLE    = 3'd0;
    localparam ST_START_B1= 3'd1;
    localparam ST_WAIT_B1 = 3'd2;
    localparam ST_START_H2= 3'd3;
    localparam ST_WAIT_H2 = 3'd4;
    localparam ST_CHECK   = 3'd5;
    localparam ST_NEXT    = 3'd6;
    localparam ST_DONE    = 3'd7;

    reg [2:0] state;

    // Block 1 & Hash 2 engine controls
    reg         b1_start;
    wire [255:0] b1_hash1;
    wire        b1_ready;
    wire        b1_done;

    wire [31:0] w3_nonce_be = {reg_cur_nonce[7:0], reg_cur_nonce[15:8], reg_cur_nonce[23:16], reg_cur_nonce[31:24]};

    sha256_block1_specialized u_b1 (
        .clk(gated_clk),
        .rst_n(rst_n),
        .start(b1_start),
        .midstate(reg_midstate),
        .w0(reg_w0),
        .w1(reg_w1),
        .w2(reg_w2),
        .w3_nonce(w3_nonce_be),
        .hash1_out(b1_hash1),
        .ready(b1_ready),
        .done(b1_done)
    );

    reg         h2_start;
    reg [255:0] h2_hash1_reg;
    wire [255:0] h2_digest;
    wire        h2_ready;
    wire        h2_done;

    sha256_hash2_specialized u_h2 (
        .clk(gated_clk),
        .rst_n(rst_n),
        .start(h2_start),
        .hash1_in(h2_hash1_reg),
        .digest_out(h2_digest),
        .ready(h2_ready),
        .done(h2_done)
    );

    // Target comparator
    wire is_valid_solution = (h2_digest <= reg_target);

    always @(posedge gated_clk or negedge rst_n) begin
        if (!rst_n) begin
            state             <= ST_IDLE;
            reg_midstate      <= 256'd0;
            reg_w0            <= 32'd0;
            reg_w1            <= 32'd0;
            reg_w2            <= 32'd0;
            reg_cur_nonce     <= 32'd0;
            reg_max_nonce     <= 32'd0;
            reg_target        <= 256'd0;
            winning_nonce     <= 32'd0;
            winning_digest    <= 256'd0;
            solution_found    <= 1'b0;
            mining_done       <= 1'b0;
            total_hashes_eval <= 32'd0;
            b1_start          <= 1'b0;
            h2_start          <= 1'b0;
            h2_hash1_reg      <= 256'd0;
        end else begin
            case (state)
                ST_IDLE: begin
                    solution_found <= 1'b0;
                    mining_done    <= 1'b0;
                    if (load_config) begin
                        reg_midstate      <= cfg_midstate;
                        reg_w0            <= cfg_w0;
                        reg_w1            <= cfg_w1;
                        reg_w2            <= cfg_w2;
                        reg_cur_nonce     <= cfg_start_nonce;
                        reg_max_nonce     <= cfg_max_nonce;
                        reg_target        <= cfg_target;
                        total_hashes_eval <= 32'd0;
                        state             <= ST_START_B1;
                    end
                end

                ST_START_B1: begin
                    if (b1_ready) begin
                        b1_start <= 1'b1;
                        state    <= ST_WAIT_B1;
                    end
                end

                ST_WAIT_B1: begin
                    b1_start <= 1'b0;
                    if (b1_done) begin
                        h2_hash1_reg <= b1_hash1;
                        state        <= ST_START_H2;
                    end
                end

                ST_START_H2: begin
                    if (h2_ready) begin
                        h2_start <= 1'b1;
                        state    <= ST_WAIT_H2;
                    end
                end

                ST_WAIT_H2: begin
                    h2_start <= 1'b0;
                    if (h2_done) begin
                        total_hashes_eval <= total_hashes_eval + 32'd1;
                        state             <= ST_CHECK;
                    end
                end

                ST_CHECK: begin
                    if (is_valid_solution) begin
                        winning_nonce  <= reg_cur_nonce;
                        winning_digest <= h2_digest;
                        solution_found <= 1'b1;
                        mining_done    <= 1'b1;
                        state          <= ST_DONE;
                    end else if (reg_cur_nonce >= reg_max_nonce) begin
                        mining_done <= 1'b1;
                        state       <= ST_DONE;
                    end else begin
                        reg_cur_nonce <= reg_cur_nonce + 32'd1;
                        state         <= ST_START_B1;
                    end
                end

                ST_DONE: begin
                    // Remain in low-power idle until reloaded
                    if (load_config) state <= ST_IDLE;
                end

                default: state <= ST_IDLE;
            endcase
        end
    end

endmodule
