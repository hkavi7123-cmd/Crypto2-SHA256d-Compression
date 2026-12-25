// ============================================================================
// STAGE 12 STATUS: HARDWARE BLOCKED
// MARKING: NOT HARDWARE VALIDATED
// REASON: No physical FPGA board or vendor EDA toolchain detected on host.
// ============================================================================
// File: target_comparator.v
// Description: Autonomous 256-bit PoW Target Comparator.
// Evaluates whether the generated double-SHA256 digest satisfies PoW difficulty.

`timescale 1ns / 1ps

module target_comparator (
    input  wire [255:0] digest_in,  // 256-bit digest
    input  wire [255:0] target_in,  // 256-bit target limit
    output wire         is_match    // 1 if digest <= target
);

    // Standard unsigned 256-bit comparison
    assign is_match = (digest_in <= target_in);

endmodule
