// ============================================================================
// STAGE 12 STATUS: HARDWARE BLOCKED
// MARKING: NOT HARDWARE VALIDATED
// REASON: No physical FPGA board or vendor EDA toolchain detected on host.
// ============================================================================
// File: sha256_round.v
// Description: NIST FIPS 180-4 SHA-256 Single Round Combinational Logic.

`timescale 1ns / 1ps

module sha256_round (
    input  wire [31:0] a,
    input  wire [31:0] b,
    input  wire [31:0] c,
    input  wire [31:0] d,
    input  wire [31:0] e,
    input  wire [31:0] f,
    input  wire [31:0] g,
    input  wire [31:0] h,
    input  wire [31:0] w_t,
    input  wire [31:0] k_t,
    output wire [31:0] a_next,
    output wire [31:0] b_next,
    output wire [31:0] c_next,
    output wire [31:0] d_next,
    output wire [31:0] e_next,
    output wire [31:0] f_next,
    output wire [31:0] g_next,
    output wire [31:0] h_next
);

    // Ch(e, f, g) = (e & f) ^ (~e & g)
    wire [31:0] ch_out = (e & f) ^ (~e & g);

    // Maj(a, b, c) = (a & b) ^ (a & c) ^ (b & c)
    wire [31:0] maj_out = (a & b) ^ (a & c) ^ (b & c);

    // Sigma0(a) = ROTR(a, 2) ^ ROTR(a, 13) ^ ROTR(a, 22)
    wire [31:0] sigma0_out = {a[1:0], a[31:2]} ^ {a[12:0], a[31:13]} ^ {a[21:0], a[31:22]};

    // Sigma1(e) = ROTR(e, 6) ^ ROTR(e, 11) ^ ROTR(e, 25)
    wire [31:0] sigma1_out = {e[5:0], e[31:6]} ^ {e[10:0], e[31:11]} ^ {e[24:0], e[31:25]};

    // T1 = h + Sigma1(e) + Ch(e, f, g) + k_t + w_t
    wire [31:0] t1 = h + sigma1_out + ch_out + k_t + w_t;

    // T2 = Sigma0(a) + Maj(a, b, c)
    wire [31:0] t2 = sigma0_out + maj_out;

    // Output assignments
    assign a_next = t1 + t2;
    assign b_next = a;
    assign c_next = b;
    assign d_next = c;
    assign e_next = d + t1;
    assign f_next = e;
    assign g_next = f;
    assign h_next = g;

endmodule
