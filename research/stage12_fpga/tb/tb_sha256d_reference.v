// ============================================================================
// STAGE 12 STATUS: HARDWARE BLOCKED
// MARKING: NOT HARDWARE VALIDATED
// REASON: No physical FPGA board or vendor EDA toolchain detected on host.
// ============================================================================
// File: tb_sha256d_reference.v
// Description: Testbench for Architecture A Reference SHA-256d Top Module.
// Validates against Genesis block vector.

`timescale 1ns / 1ps

module tb_sha256d_reference;

    reg clk;
    reg rst_n;
    reg start;
    reg [639:0] header_80;
    reg [255:0] target;

    wire [255:0] digest_out;
    wire match_found;
    wire ready;
    wire done;

    sha256d_reference_top uut (
        .clk(clk),
        .rst_n(rst_n),
        .start(start),
        .header_80(header_80),
        .target(target),
        .digest_out(digest_out),
        .match_found(match_found),
        .ready(ready),
        .done(done)
    );

    // Clock generator: 100 MHz (10ns period)
    initial clk = 0;
    always #5 clk = ~clk;

    // Expected Genesis block double-SHA256 digest (internal big-endian words):
    // 6fe28c0ab6f1b372c1a6a246ae63f74f931e8365e15a089c68d6190000000000
    localparam [255:0] EXP_GENESIS_DIGEST = 256'h6fe28c0ab6f1b372c1a6a246ae63f74f931e8365e15a089c68d6190000000000;

    initial begin
        rst_n = 0;
        start = 0;
        header_80 = 640'd0;
        target = 256'hffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff;

        #20;
        rst_n = 1;
        #20;

        // Bitcoin Genesis Block Header (80 bytes in big-endian bit ordering)
        // 010000000000000000000000000000000000000000000000000000000000000000000000
        // 3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c
        header_80 = {
            32'h01000000, 256'h0000000000000000000000000000000000000000000000000000000000000000,
            256'h3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a,
            32'h29ab5f49, 32'hffff001d, 32'h1dac2b7c
        };

        $display("[TB] Starting Architecture A reference double-SHA256 evaluation...");
        start = 1;
        #10;
        start = 0;

        wait(done);
        #10;

        $display("[TB] Evaluation finished.");
        $display("[TB] Digest computed: %h", digest_out);
        $display("[TB] Digest expected: %h", EXP_GENESIS_DIGEST);

        if (digest_out == EXP_GENESIS_DIGEST) begin
            $display("[TB] SUCCESS: Bit-for-bit match on Genesis block vector!");
        end else begin
            $display("[TB] ERROR: Digest mismatch!");
        end

        $finish;
    end

endmodule
