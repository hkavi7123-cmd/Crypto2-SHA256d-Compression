// ============================================================================
// STAGE 12 STATUS: HARDWARE BLOCKED
// MARKING: NOT HARDWARE VALIDATED
// REASON: No physical FPGA board or vendor EDA toolchain detected on host.
// ============================================================================
// File: sha256d_reference_top.v
// Description: Architecture A — Reference FPGA SHA-256d Accelerator Top Module.
// Performs exact double-SHA256 evaluation across 3 sequential block compressions.

`timescale 1ns / 1ps
`include "sha256_constants.vh"

module sha256d_reference_top (
    input  wire         clk,
    input  wire         rst_n,
    input  wire         start,
    input  wire [639:0] header_80,  // 80-byte header
    input  wire [255:0] target,     // 256-bit PoW target
    output reg  [255:0] digest_out, // 256-bit double-SHA256 digest
    output reg          match_found,// 1 if digest_out <= target
    output reg          ready,
    output reg          done
);

    // Initial constant vector
    wire [255:0] h_init_vec = {
        `SHA256_H0_INIT, `SHA256_H1_INIT, `SHA256_H2_INIT, `SHA256_H3_INIT,
        `SHA256_H4_INIT, `SHA256_H5_INIT, `SHA256_H6_INIT, `SHA256_H7_INIT
    };

    localparam S_IDLE       = 3'd0;
    localparam S_BLOCK0     = 3'd1;
    localparam S_WAIT0      = 3'd2;
    localparam S_BLOCK1     = 3'd3;
    localparam S_WAIT1      = 3'd4;
    localparam S_HASH2      = 3'd5;
    localparam S_WAIT2      = 3'd6;
    localparam S_COMPARE    = 3'd7;

    reg [2:0] state;

    reg [255:0] midstate;
    reg [255:0] hash1_out;

    // Core control signals
    reg         core_start;
    reg [255:0] core_h_in;
    reg [511:0] core_block_in;
    wire [255:0] core_h_out;
    wire        core_ready;
    wire        core_done;

    sha256_core u_sha256_core (
        .clk(clk),
        .rst_n(rst_n),
        .start(core_start),
        .h_in(core_h_in),
        .block_in(core_block_in),
        .h_out(core_h_out),
        .ready(core_ready),
        .done(core_done)
    );

    // Format Block 0 (bytes 0..63 = 512 bits)
    wire [511:0] block0_data = header_80[639:128];

    // Format Block 1 (bytes 64..79 = 128 bits + padding 384 bits = 512 bits)
    // 0x80 byte, then 320 bits of 0, then 64-bit length 640 (0x0000000000000280)
    wire [511:0] block1_data = {
        header_80[127:0],
        32'h80000000,
        320'd0,
        64'h0000000000000280
    };

    // Format Hash 2 Block (256-bit Hash 1 + 256-bit padding = 512 bits)
    // 0x80 byte, then 192 bits of 0, then 64-bit length 256 (0x0000000000000100)
    wire [511:0] hash2_data = {
        hash1_out,
        32'h80000000,
        192'd0,
        64'h0000000000000100
    };

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state       <= S_IDLE;
            ready       <= 1'b1;
            done        <= 1'b0;
            match_found <= 1'b0;
            core_start  <= 1'b0;
            core_h_in   <= 256'd0;
            core_block_in <= 512'd0;
            midstate    <= 256'd0;
            hash1_out   <= 256'd0;
            digest_out  <= 256'd0;
        end else begin
            case (state)
                S_IDLE: begin
                    done        <= 1'b0;
                    ready       <= 1'b1;
                    match_found <= 1'b0;
                    if (start) begin
                        ready      <= 1'b0;
                        core_h_in  <= h_init_vec;
                        core_block_in <= block0_data;
                        core_start <= 1'b1;
                        state      <= S_BLOCK0;
                    end
                end

                S_BLOCK0: begin
                    core_start <= 1'b0;
                    state      <= S_WAIT0;
                end

                S_WAIT0: begin
                    if (core_done) begin
                        midstate   <= core_h_out;
                        core_h_in  <= core_h_out;
                        core_block_in <= block1_data;
                        core_start <= 1'b1;
                        state      <= S_BLOCK1;
                    end
                end

                S_BLOCK1: begin
                    core_start <= 1'b0;
                    state      <= S_WAIT1;
                end

                S_WAIT1: begin
                    if (core_done) begin
                        hash1_out  <= core_h_out;
                        core_h_in  <= h_init_vec;
                        core_block_in <= {
                            core_h_out,
                            32'h80000000,
                            192'd0,
                            64'h0000000000000100
                        };
                        core_start <= 1'b1;
                        state      <= S_HASH2;
                    end
                end

                S_HASH2: begin
                    core_start <= 1'b0;
                    state      <= S_WAIT2;
                end

                S_WAIT2: begin
                    if (core_done) begin
                        digest_out <= core_h_out;
                        state      <= S_COMPARE;
                    end
                end

                S_COMPARE: begin
                    // Bitcoin target comparison: digest (interpreted little-endian) <= target
                    // Note: for matching big-endian word order, compare directly or reversed
                    match_found <= (digest_out <= target);
                    done        <= 1'b1;
                    ready       <= 1'b1;
                    state       <= S_IDLE;
                end
            endcase
        end
    end

endmodule
