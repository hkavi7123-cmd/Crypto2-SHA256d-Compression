// ============================================================================
// STAGE 12 STATUS: HARDWARE BLOCKED
// MARKING: NOT HARDWARE VALIDATED
// REASON: No physical FPGA board or vendor EDA toolchain detected on host.
// ============================================================================
// File: sha256d_parallel_top.v
// Description: Architecture D — Scalable Parallel SHA-256d Multi-Engine Accelerator.
// Supports N parallel engines with autonomous on-chip nonce dispatch and result FIFO.

`timescale 1ns / 1ps

module sha256d_parallel_top #(
    parameter NUM_ENGINES = 4
)(
    input  wire         clk,
    input  wire         rst_n,
    input  wire         config_load,
    input  wire [255:0] cfg_midstate,
    input  wire [31:0]  cfg_w0,
    input  wire [31:0]  cfg_w1,
    input  wire [31:0]  cfg_w2,
    input  wire [31:0]  cfg_base_nonce,
    input  wire [31:0]  cfg_max_nonce,
    input  wire [255:0] cfg_target,
    input  wire         start_mining,
    input  wire         stop_mining,

    // Status and FIFO read interface
    input  wire         fifo_rd_en,
    output wire [287:0] fifo_rd_data, // {nonce[31:0], digest[255:0]}
    output wire         fifo_empty,
    output wire         mining_active,
    output reg  [63:0]  hashes_completed
);

    reg active;
    assign mining_active = active;

    // Latch configuration
    reg [255:0] reg_midstate;
    reg [31:0]  reg_w0, reg_w1, reg_w2;
    reg [31:0]  reg_base_nonce, reg_max_nonce;
    reg [255:0] reg_target;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            reg_midstate   <= 256'd0;
            reg_w0         <= 32'd0;
            reg_w1         <= 32'd0;
            reg_w2         <= 32'd0;
            reg_base_nonce <= 32'd0;
            reg_max_nonce  <= 32'd0;
            reg_target     <= 256'd0;
            active         <= 1'b0;
        end else begin
            if (config_load) begin
                reg_midstate   <= cfg_midstate;
                reg_w0         <= cfg_w0;
                reg_w1         <= cfg_w1;
                reg_w2         <= cfg_w2;
                reg_base_nonce <= cfg_base_nonce;
                reg_max_nonce  <= cfg_max_nonce;
                reg_target     <= cfg_target;
            end
            if (start_mining) active <= 1'b1;
            if (stop_mining)  active <= 1'b0;
        end
    end

    // Engine wires
    wire [31:0]  eng_nonce [0:NUM_ENGINES-1];
    wire         eng_valid [0:NUM_ENGINES-1];
    wire         eng_exhausted [0:NUM_ENGINES-1];
    wire         eng_ready [0:NUM_ENGINES-1];
    wire         eng_done [0:NUM_ENGINES-1];
    wire [255:0] eng_digest [0:NUM_ENGINES-1];
    wire         eng_match [0:NUM_ENGINES-1];
    reg  [31:0]  eng_cur_nonce [0:NUM_ENGINES-1];

    // FIFO Write arbitration
    reg          fifo_wr_en;
    reg  [287:0] fifo_wr_data;
    wire         fifo_full;

    result_fifo #(
        .DATA_WIDTH(288),
        .FIFO_DEPTH(16)
    ) u_result_fifo (
        .clk(clk),
        .rst_n(rst_n),
        .wr_en(fifo_wr_en),
        .wr_data(fifo_wr_data),
        .rd_en(fifo_rd_en),
        .rd_data(fifo_rd_data),
        .empty(fifo_empty),
        .full(fifo_full),
        .count()
    );

    // Generate N engines and N autonomous nonce generators
    genvar e;
    generate
        for (e = 0; e < NUM_ENGINES; e = e + 1) begin : gen_engines
            wire next_req = active && eng_ready[e];

            nonce_generator #(
                .ENGINE_ID(e),
                .NUM_ENGINES(NUM_ENGINES)
            ) u_nonce_gen (
                .clk(clk),
                .rst_n(rst_n),
                .enable(active),
                .load(config_load),
                .base_nonce(reg_base_nonce),
                .max_nonce(reg_max_nonce),
                .next_nonce_req(next_req),
                .current_nonce(eng_nonce[e]),
                .nonce_valid(eng_valid[e]),
                .range_exhausted(eng_exhausted[e])
            );

            wire [31:0] w3_nonce_be = {eng_nonce[e][7:0], eng_nonce[e][15:8], eng_nonce[e][23:16], eng_nonce[e][31:24]};

            sha256d_bitcoin_specialized_top u_engine (
                .clk(clk),
                .rst_n(rst_n),
                .start(next_req && eng_valid[e]),
                .midstate(reg_midstate),
                .w0(reg_w0),
                .w1(reg_w1),
                .w2(reg_w2),
                .w3_nonce(w3_nonce_be),
                .target(reg_target),
                .digest_out(eng_digest[e]),
                .match_found(eng_match[e]),
                .ready(eng_ready[e]),
                .done(eng_done[e])
            );
        end
    endgenerate

    // Match detection & Hash counter accumulation
    integer k;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            hashes_completed <= 64'd0;
            fifo_wr_en       <= 1'b0;
            fifo_wr_data     <= 288'd0;
            for (k = 0; k < NUM_ENGINES; k = k + 1) eng_cur_nonce[k] <= 32'd0;
        end else begin
            fifo_wr_en <= 1'b0;

            for (k = 0; k < NUM_ENGINES; k = k + 1) begin
                if (eng_ready[k] && active) begin
                    eng_cur_nonce[k] <= eng_nonce[k];
                end

                if (eng_done[k]) begin
                    hashes_completed <= hashes_completed + 64'd1;
                    if (eng_match[k] && !fifo_full) begin
                        fifo_wr_en   <= 1'b1;
                        fifo_wr_data <= {eng_cur_nonce[k], eng_digest[k]};
                    end
                end
            end
        end
    end

endmodule
