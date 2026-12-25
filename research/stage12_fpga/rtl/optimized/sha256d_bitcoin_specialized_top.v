// ============================================================================
// STAGE 12 STATUS: HARDWARE BLOCKED
// MARKING: NOT HARDWARE VALIDATED
// REASON: No physical FPGA board or vendor EDA toolchain detected on host.
// ============================================================================
// File: sha256d_bitcoin_specialized_top.v
// Description: Architecture B — Bitcoin-Specialized SHA-256d Top Module.
// Connects Block 1 and Hash 2 specialized engines with precomputed midstate.

`timescale 1ns / 1ps

module sha256d_bitcoin_specialized_top (
    input  wire         clk,
    input  wire         rst_n,
    input  wire         start,
    input  wire [255:0] midstate,   // Precomputed H^(1)_0 from Block 0
    input  wire [31:0]  w0,         // merkle tail
    input  wire [31:0]  w1,         // timestamp
    input  wire [31:0]  w2,         // nbits
    input  wire [31:0]  w3_nonce,   // Nonce candidate
    input  wire [255:0] target,     // 256-bit PoW target
    output reg  [255:0] digest_out, // 256-bit double-SHA256 digest
    output reg          match_found,// 1 if digest_out <= target
    output reg          ready,
    output reg          done
);

    localparam S_IDLE    = 2'd0;
    localparam S_BLOCK1  = 2'd1;
    localparam S_HASH2   = 2'd2;
    localparam S_COMPARE = 2'd3;

    reg [1:0] state;

    reg         b1_start;
    wire [255:0] b1_hash1_out;
    wire        b1_ready;
    wire        b1_done;

    sha256_block1_specialized u_block1 (
        .clk(clk),
        .rst_n(rst_n),
        .start(b1_start),
        .midstate(midstate),
        .w0(w0),
        .w1(w1),
        .w2(w2),
        .w3_nonce(w3_nonce),
        .hash1_out(b1_hash1_out),
        .ready(b1_ready),
        .done(b1_done)
    );

    reg         h2_start;
    reg [255:0] h2_hash1_in;
    wire [255:0] h2_digest_out;
    wire        h2_ready;
    wire        h2_done;

    sha256_hash2_specialized u_hash2 (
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
            state       <= S_IDLE;
            ready       <= 1'b1;
            done        <= 1'b0;
            match_found <= 1'b0;
            b1_start    <= 1'b0;
            h2_start    <= 1'b0;
            h2_hash1_in <= 256'd0;
            digest_out  <= 256'd0;
        end else begin
            case (state)
                S_IDLE: begin
                    done        <= 1'b0;
                    ready       <= 1'b1;
                    match_found <= 1'b0;
                    if (start) begin
                        ready    <= 1'b0;
                        b1_start <= 1'b1;
                        state    <= S_BLOCK1;
                    end
                end

                S_BLOCK1: begin
                    b1_start <= 1'b0;
                    if (b1_done) begin
                        h2_hash1_in <= b1_hash1_out;
                        h2_start    <= 1'b1;
                        state       <= S_HASH2;
                    end
                end

                S_HASH2: begin
                    h2_start <= 1'b0;
                    if (h2_done) begin
                        digest_out  <= h2_digest_out;
                        match_found <= (h2_digest_out <= target);
                        done        <= 1'b1;
                        ready       <= 1'b1;
                        state       <= S_IDLE;
                    end
                end

                default: state <= S_IDLE;
            endcase
        end
    end

endmodule
