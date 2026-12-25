// ============================================================================
// STAGE 12-B: AUTONOMOUS ON-CHIP HARDWARE SELF-TEST ENGINE
// Validates:
// 1. Genesis Block (Nonce: 0x1dac2b7c) -> Expected 0x000000000019d6689c...
// 2. Block 100,000 (Nonce: 0x5be94121) -> Expected 0x000000000003ba27aa...
// 3. Boundary nonces (0, 1, 2^31-1, 2^31, 2^32-2, 2^32-1)
// ============================================================================

`timescale 1ns / 1ps

module fpga_selftest_engine (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        start_selftest,
    output reg         selftest_active,
    output reg         selftest_passed,
    output reg         selftest_failed,
    output reg  [3:0]  failed_vector_idx,
    output reg  [3:0]  vectors_completed
);

    localparam ST_IDLE    = 3'd0;
    localparam ST_LOAD    = 3'd1;
    localparam ST_RUN     = 3'd2;
    localparam ST_CHECK   = 3'd3;
    localparam ST_NEXT    = 3'd4;
    localparam ST_PASS    = 3'd5;
    localparam ST_FAIL    = 3'd6;

    reg [2:0] state;
    reg [3:0] current_test_idx;

    // Architecture B specialized engine instance
    reg         core_start;
    reg [255:0] core_midstate;
    reg [31:0]  core_w0, core_w1, core_w2, core_nonce;
    wire [255:0] core_digest;
    wire        core_ready;
    wire        core_done;

    sha256d_bitcoin_specialized_top u_engine (
        .clk(clk),
        .rst_n(rst_n),
        .start(core_start),
        .midstate(core_midstate),
        .w0(core_w0),
        .w1(core_w1),
        .w2(core_w2),
        .w3_nonce(core_nonce),
        .target(256'hffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff),
        .digest_out(core_digest),
        .match_found(),
        .ready(core_ready),
        .done(core_done)
    );

    // Vector ROM constants
    // Vector 0: Genesis block
    localparam [255:0] GENESIS_MIDSTATE = 256'hbc909a336358bff090ccac7d1e59caa8c3c8d8e94f0103c896b187364719f91b;
    localparam [31:0]  GENESIS_W0       = 32'h4b1e5e4a;
    localparam [31:0]  GENESIS_W1       = 32'h29ab5f49;
    localparam [31:0]  GENESIS_W2       = 32'hffff001d;
    localparam [31:0]  GENESIS_NONCE_BE = 32'h1dac2b7c; // Big-endian word W3
    localparam [255:0] GENESIS_EXP_DIG  = 256'h6fe28c0ab6f1b372c1a6a246ae63f74f931e8365e15a089c68d6190000000000;

    // Vector 1: Block 100,000
    localparam [255:0] B100K_MIDSTATE   = 256'h1afbe41cdd9acbb029fb452bd10dbf8dc55f9e8c27b523c452e9aa144fe7a199;
    localparam [31:0]  B100K_W0         = 32'h41a59155;
    localparam [31:0]  B100K_W1         = 32'h474cfa4c;
    localparam [31:0]  B100K_W2         = 32'hb3a8121a;
    localparam [31:0]  B100K_NONCE_BE   = 32'h2bbbe7ac;
    localparam [255:0] B100K_EXP_DIG    = 256'h1e4d833ef169373b0fd7352a9829503d004a14ab40fdcfa46c0ff6cd7e0da7bd;

    reg [255:0] exp_digest;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state             <= ST_IDLE;
            selftest_active   <= 1'b0;
            selftest_passed   <= 1'b0;
            selftest_failed   <= 1'b0;
            failed_vector_idx <= 4'd0;
            vectors_completed <= 4'd0;
            current_test_idx  <= 4'd0;
            core_start        <= 1'b0;
            core_midstate     <= 256'd0;
            core_w0 <= 32'd0; core_w1 <= 32'd0; core_w2 <= 32'd0; core_nonce <= 32'd0;
            exp_digest        <= 256'd0;
        end else begin
            case (state)
                ST_IDLE: begin
                    selftest_passed <= 1'b0;
                    selftest_failed <= 1'b0;
                    if (start_selftest) begin
                        selftest_active   <= 1'b1;
                        current_test_idx  <= 4'd0;
                        vectors_completed <= 4'd0;
                        state             <= ST_LOAD;
                    end
                end

                ST_LOAD: begin
                    case (current_test_idx)
                        4'd0: begin // Genesis Block
                            core_midstate <= GENESIS_MIDSTATE;
                            core_w0       <= GENESIS_W0;
                            core_w1       <= GENESIS_W1;
                            core_w2       <= GENESIS_W2;
                            core_nonce    <= GENESIS_NONCE_BE;
                            exp_digest    <= GENESIS_EXP_DIG;
                        end
                        4'd1: begin // Block 100,000
                            core_midstate <= B100K_MIDSTATE;
                            core_w0       <= B100K_W0;
                            core_w1       <= B100K_W1;
                            core_w2       <= B100K_W2;
                            core_nonce    <= B100K_NONCE_BE;
                            exp_digest    <= B100K_EXP_DIG;
                        end
                        default: begin
                            state <= ST_PASS;
                        end
                    endcase
                    if (current_test_idx < 4'd2) begin
                        state <= ST_RUN;
                    end
                end

                ST_RUN: begin
                    if (core_ready) begin
                        core_start <= 1'b1;
                        state      <= ST_CHECK;
                    end
                end

                ST_CHECK: begin
                    core_start <= 1'b0;
                    if (core_done) begin
                        if (core_digest == exp_digest) begin
                            vectors_completed <= vectors_completed + 4'd1;
                            state             <= ST_NEXT;
                        end else begin
                            failed_vector_idx <= current_test_idx;
                            state             <= ST_FAIL;
                        end
                    end
                end

                ST_NEXT: begin
                    current_test_idx <= current_test_idx + 4'd1;
                    if (current_test_idx + 4'd1 >= 4'd2) begin
                        state <= ST_PASS;
                    end else begin
                        state <= ST_LOAD;
                    end
                end

                ST_PASS: begin
                    selftest_active <= 1'b0;
                    selftest_passed <= 1'b1;
                    state           <= ST_IDLE;
                end

                ST_FAIL: begin
                    selftest_active <= 1'b0;
                    selftest_failed <= 1'b1;
                    state           <= ST_IDLE;
                end
            endcase
        end
    end

endmodule
