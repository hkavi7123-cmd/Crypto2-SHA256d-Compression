// ============================================================================
// STAGE 12 STATUS: HARDWARE BLOCKED
// MARKING: NOT HARDWARE VALIDATED
// REASON: No physical FPGA board or vendor EDA toolchain detected on host.
// ============================================================================
// File: tb_sha256d_specialized.v
// Description: Testbench for Architecture B Bitcoin-Specialized SHA-256d Top Module.
// Validates Block 1 + Hash 2 execution using precomputed Genesis Block midstate.

`timescale 1ns / 1ps

module tb_sha256d_specialized;

    reg clk;
    reg rst_n;
    reg start;
    reg [255:0] midstate;
    reg [31:0]  w0;
    reg [31:0]  w1;
    reg [31:0]  w2;
    reg [31:0]  w3_nonce;
    reg [255:0] target;

    wire [255:0] digest_out;
    wire match_found;
    wire ready;
    wire done;

    sha256d_bitcoin_specialized_top uut (
        .clk(clk),
        .rst_n(rst_n),
        .start(start),
        .midstate(midstate),
        .w0(w0),
        .w1(w1),
        .w2(w2),
        .w3_nonce(w3_nonce),
        .target(target),
        .digest_out(digest_out),
        .match_found(match_found),
        .ready(ready),
        .done(done)
    );

    // 100 MHz clock
    initial clk = 0;
    always #5 clk = ~clk;

    // Expected Genesis block double-SHA256 digest
    localparam [255:0] EXP_GENESIS_DIGEST = 256'h6fe28c0ab6f1b372c1a6a246ae63f74f931e8365e15a089c68d6190000000000;

    initial begin
        rst_n = 0;
        start = 0;
        // Genesis block precomputed midstate (Block 0):
        // Hash of version (0x01000000) + prev_block (all zeros) + first 28 bytes of merkle root
        midstate = 256'hbc909a336358bff090ccac7d1e59caa8c3c8d8e94f0103c896b187364719f91b;

        // Block 1 words for Genesis block:
        w0 = 32'h4b1e5e4a; // merkle root tail (bytes 28..31)
        w1 = 32'h29ab5f49; // timestamp
        w2 = 32'hffff001d; // nbits
        w3_nonce = 32'h1dac2b7c; // Genesis block winning nonce
        target = 256'h00000000ffff0000000000000000000000000000000000000000000000000000;

        #20;
        rst_n = 1;
        #20;

        $display("[TB] Starting Architecture B specialized double-SHA256 evaluation...");
        start = 1;
        #10;
        start = 0;

        wait(done);
        #10;

        $display("[TB] Specialized evaluation finished.");
        $display("[TB] Digest computed: %h", digest_out);
        $display("[TB] Digest expected: %h", EXP_GENESIS_DIGEST);
        $display("[TB] Match found: %b", match_found);

        if (digest_out == EXP_GENESIS_DIGEST) begin
            $display("[TB] SUCCESS: Architecture B bit-for-bit exactness confirmed!");
        end else begin
            $display("[TB] ERROR: Digest mismatch!");
        end

        $finish;
    end

endmodule
