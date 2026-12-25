// ============================================================================
// STAGE 12 STATUS: HARDWARE BLOCKED
// MARKING: NOT HARDWARE VALIDATED
// REASON: No physical FPGA board or vendor EDA toolchain detected on host.
// ============================================================================
// File: sha256d_pipelined_top.v
// Description: Architecture C — Macro-Pipelined SHA-256d Datapath.
// Overlaps Block 1 evaluation of candidate (N+1) with Hash 2 evaluation of candidate N.
// Yields steady-state throughput of 1 hash every 64 clock cycles.

`timescale 1ns / 1ps

module sha256d_pipelined_top (
    input  wire         clk,
    input  wire         rst_n,
    input  wire         pipe_valid_in, // Valid new candidate
    input  wire [255:0] midstate,      // Precomputed midstate
    input  wire [31:0]  w0,
    input  wire [31:0]  w1,
    input  wire [31:0]  w2,
    input  wire [31:0]  w3_nonce,      // Nonce candidate for pipe input
    input  wire [255:0] target,        // PoW target
    output reg  [31:0]  nonce_out,     // Nonce corresponding to digest_out
    output reg  [255:0] digest_out,    // Double-SHA256 digest
    output reg          match_found,   // 1 if digest_out <= target
    output reg          pipe_valid_out // Valid completed hash
);

    // Stage 1: Block 1 engine
    reg         b1_start;
    reg  [31:0] b1_nonce_reg;
    wire [255:0] b1_hash1_out;
    wire        b1_ready;
    wire        b1_done;

    sha256_block1_specialized u_stage1_block1 (
        .clk(clk),
        .rst_n(rst_n),
        .start(b1_start),
        .midstate(midstate),
        .w0(w0),
        .w1(w1),
        .w2(w2),
        .w3_nonce(b1_nonce_reg),
        .hash1_out(b1_hash1_out),
        .ready(b1_ready),
        .done(b1_done)
    );

    // Inter-stage pipeline FIFO / register
    reg         pipe_reg_valid;
    reg [31:0]  pipe_reg_nonce;
    reg [255:0] pipe_reg_hash1;

    // Stage 2: Hash 2 engine
    reg         h2_start;
    reg  [31:0] h2_nonce_reg;
    reg [255:0] h2_hash1_in;
    wire [255:0] h2_digest_out;
    wire        h2_ready;
    wire        h2_done;

    sha256_hash2_specialized u_stage2_hash2 (
        .clk(clk),
        .rst_n(rst_n),
        .start(h2_start),
        .hash1_in(h2_hash1_in),
        .digest_out(h2_digest_out),
        .ready(h2_ready),
        .done(h2_done)
    );

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            b1_start       <= 1'b0;
            b1_nonce_reg   <= 32'd0;
            pipe_reg_valid <= 1'b0;
            pipe_reg_nonce <= 32'd0;
            pipe_reg_hash1 <= 256'd0;
            h2_start       <= 1'b0;
            h2_nonce_reg   <= 32'd0;
            h2_hash1_in    <= 256'd0;
            nonce_out      <= 32'd0;
            digest_out     <= 256'd0;
            match_found    <= 1'b0;
            pipe_valid_out <= 1'b0;
        end else begin
            // Default pulse clears
            pipe_valid_out <= 1'b0;
            b1_start       <= 1'b0;
            h2_start       <= 1'b0;

            // Stage 1 ingestion
            if (pipe_valid_in && b1_ready) begin
                b1_nonce_reg <= w3_nonce;
                b1_start     <= 1'b1;
            end

            // Transfer Stage 1 -> Inter-stage register
            if (b1_done) begin
                pipe_reg_valid <= 1'b1;
                pipe_reg_nonce <= b1_nonce_reg;
                pipe_reg_hash1 <= b1_hash1_out;
            end

            // Transfer Inter-stage register -> Stage 2
            if (pipe_reg_valid && h2_ready) begin
                h2_hash1_in    <= pipe_reg_hash1;
                h2_nonce_reg   <= pipe_reg_nonce;
                h2_start       <= 1'b1;
                pipe_reg_valid <= 1'b0;
            end

            // Stage 2 completion
            if (h2_done) begin
                nonce_out      <= h2_nonce_reg;
                digest_out     <= h2_digest_out;
                match_found    <= (h2_digest_out <= target);
                pipe_valid_out <= 1'b1;
            end
        end
    end

endmodule
