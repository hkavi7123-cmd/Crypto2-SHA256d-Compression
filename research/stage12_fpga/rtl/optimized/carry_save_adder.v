// ============================================================================
// STAGE 12 STATUS: HARDWARE BLOCKED
// MARKING: NOT HARDWARE VALIDATED
// REASON: No physical FPGA board or vendor EDA toolchain detected on host.
// ============================================================================
// File: carry_save_adder.v
// Description: Energy-Optimized Carry-Save Adders (3:2 and 4:2 Compressors).
// Eliminates ripple-carry propagation and reduces intermediate switching activity.

`timescale 1ns / 1ps

// 32-bit 3:2 Compressor (Full Adder Array)
module csa_3_to_2_32bit (
    input  wire [31:0] x,
    input  wire [31:0] y,
    input  wire [31:0] z,
    output wire [31:0] sum,
    output wire [31:0] carry
);

    assign sum   = x ^ y ^ z;
    // Carry shifted left by 1 for modulo 2^32 arithmetic
    assign carry = {((x[30:0] & y[30:0]) | (y[30:0] & z[30:0]) | (x[30:0] & z[30:0])), 1'b0};

endmodule

// 32-bit 5:2 Compressor using chained 3:2 compressors
// Compresses 5 terms (h, Sigma1, Ch, Kt, Wt) into 2 terms (Sum, Carry) with zero ripple delay
module csa_5_to_2_32bit (
    input  wire [31:0] in0,
    input  wire [31:0] in1,
    input  wire [31:0] in2,
    input  wire [31:0] in3,
    input  wire [31:0] in4,
    output wire [31:0] sum_out,
    output wire [31:0] carry_out
);

    wire [31:0] s1, c1;
    csa_3_to_2_32bit u_csa1 (
        .x(in0), .y(in1), .z(in2),
        .sum(s1), .carry(c1)
    );

    wire [31:0] s2, c2;
    csa_3_to_2_32bit u_csa2 (
        .x(s1), .y(c1), .z(in3),
        .sum(s2), .carry(c2)
    );

    csa_3_to_2_32bit u_csa3 (
        .x(s2), .y(c2), .z(in4),
        .sum(sum_out), .carry(carry_out)
    );

endmodule
