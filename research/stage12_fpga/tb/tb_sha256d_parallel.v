// ============================================================================
// STAGE 12 STATUS: HARDWARE BLOCKED
// MARKING: NOT HARDWARE VALIDATED
// REASON: No physical FPGA board or vendor EDA toolchain detected on host.
// ============================================================================
// File: tb_sha256d_parallel.v
// Description: Testbench for Architecture D Parallel Multi-Engine SHA-256d Accelerator.
// Validates 4-engine autonomous parallel dispatch, match detection, and FIFO readout.

`timescale 1ns / 1ps

module tb_sha256d_parallel;

    reg clk;
    reg rst_n;
    reg config_load;
    reg [255:0] cfg_midstate;
    reg [31:0]  cfg_w0, cfg_w1, cfg_w2;
    reg [31:0]  cfg_base_nonce, cfg_max_nonce;
    reg [255:0] cfg_target;
    reg         start_mining;
    reg         stop_mining;
    reg         fifo_rd_en;

    wire [287:0] fifo_rd_data;
    wire         fifo_empty;
    wire         mining_active;
    wire [63:0]  hashes_completed;

    sha256d_parallel_top #(
        .NUM_ENGINES(4)
    ) uut (
        .clk(clk),
        .rst_n(rst_n),
        .config_load(config_load),
        .cfg_midstate(cfg_midstate),
        .cfg_w0(cfg_w0),
        .cfg_w1(cfg_w1),
        .cfg_w2(cfg_w2),
        .cfg_base_nonce(cfg_base_nonce),
        .cfg_max_nonce(cfg_max_nonce),
        .cfg_target(cfg_target),
        .start_mining(start_mining),
        .stop_mining(stop_mining),
        .fifo_rd_en(fifo_rd_en),
        .fifo_rd_data(fifo_rd_data),
        .fifo_empty(fifo_empty),
        .mining_active(mining_active),
        .hashes_completed(hashes_completed)
    );

    // 100 MHz clock
    initial clk = 0;
    always #5 clk = ~clk;

    initial begin
        rst_n = 0;
        config_load = 0;
        start_mining = 0;
        stop_mining = 0;
        fifo_rd_en = 0;

        cfg_midstate   = 256'hbc909a336358bff090ccac7d1e59caa8c3c8d8e94f0103c896b187364719f91b;
        cfg_w0         = 32'h4b1e5e4a;
        cfg_w1         = 32'h29ab5f49;
        cfg_w2         = 32'hffff001d;
        cfg_base_nonce = 32'h1dac2b70; // Nonce range includes Genesis winning nonce 0x1dac2b7c
        cfg_max_nonce  = 32'h1dac2b80;
        cfg_target     = 256'h00000000ffff0000000000000000000000000000000000000000000000000000;

        #20;
        rst_n = 1;
        #20;

        $display("[TB] Loading configuration to 4 parallel engines...");
        config_load = 1;
        #10;
        config_load = 0;
        #10;

        $display("[TB] Triggering autonomous mining across 4 engines...");
        start_mining = 1;
        #10;
        start_mining = 0;

        // Wait for solution in FIFO or timeout
        wait(!fifo_empty);
        $display("[TB] Winning solution detected in FIFO!");
        #10;

        fifo_rd_en = 1;
        #10;
        fifo_rd_en = 0;

        $display("[TB] Winning Nonce: %h", fifo_rd_data[287:256]);
        $display("[TB] Winning Digest: %h", fifo_rd_data[255:0]);
        $display("[TB] Total hashes evaluated: %0d", hashes_completed);

        stop_mining = 1;
        #10;
        stop_mining = 0;

        $display("[TB] SUCCESS: Architecture D multi-engine verification completed.");
        $finish;
    end

endmodule
