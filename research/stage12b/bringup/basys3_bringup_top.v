// ============================================================================
// STAGE 12-B: MINIMAL FPGA BRING-UP TARGET
// BOARD: Digilent Basys 3 (AMD/Xilinx Artix-7 XC7A35T-1CPG236C)
// PURPOSE: Validates PC -> USB -> JTAG -> FPGA Bitstream -> Clocks -> I/O -> UART
// ============================================================================

`timescale 1ns / 1ps

module basys3_bringup_top (
    input  wire        clk,        // 100 MHz onboard oscillator (Pin W5)
    input  wire        btnC,       // Center push-button reset (Pin U18, Active High)
    output wire [15:0] led,        // 16 onboard LEDs (Pin U16 .. L1)
    output reg         uart_txd    // UART Tx to PC FTDI USB-UART Bridge (Pin A18)
);

    // 1. Clock Divider & Heartbeat Blinker
    // 100 MHz = 100,000,000 cycles per second.
    // 27-bit counter toggles MSB ~every 0.67s for clean visual blink.
    reg [26:0] heartbeat_cnt;
    always @(posedge clk or posedge btnC) begin
        if (btnC) begin
            heartbeat_cnt <= 27'd0;
        end else begin
            heartbeat_cnt <= heartbeat_cnt + 27'd1;
        end
    end

    // LD0 pulses as heartbeat; LD1..LD15 show higher counter bits
    assign led[0]    = heartbeat_cnt[25];
    assign led[15:1] = heartbeat_cnt[26:12];

    // 2. UART Transmitter (115,200 Baud @ 100 MHz Clock)
    // Clock divider: 100,000,000 / 115,200 = 868 cycles per bit
    localparam BAUD_DIV = 868;

    localparam MSG_LEN = 54;
    reg [7:0] banner_msg [0:MSG_LEN-1];
    initial begin
        banner_msg[0]  = "\r"; banner_msg[1]  = "\n";
        banner_msg[2]  = "["; banner_msg[3]  = "Q"; banner_msg[4]  = "U"; banner_msg[5]  = "A";
        banner_msg[6]  = "N"; banner_msg[7]  = "T"; banner_msg[8]  = "U"; banner_msg[9]  = "M";
        banner_msg[10] = "-"; banner_msg[11] = "W"; banner_msg[12] = "O"; banner_msg[13] = "R";
        banner_msg[14] = "K"; banner_msg[15] = "]"; banner_msg[16] = " "; banner_msg[17] = "B";
        banner_msg[18] = "A"; banner_msg[19] = "S"; banner_msg[20] = "Y"; banner_msg[21] = "S";
        banner_msg[22] = "3"; banner_msg[23] = " "; banner_msg[24] = "A"; banner_msg[25] = "R";
        banner_msg[26] = "T"; banner_msg[27] = "I"; banner_msg[28] = "X"; banner_msg[29] = "-";
        banner_msg[30] = "7"; banner_msg[31] = " "; banner_msg[32] = "O"; banner_msg[33] = "N";
        banner_msg[34] = "L"; banner_msg[35] = "I"; banner_msg[36] = "N"; banner_msg[37] = "E";
        banner_msg[38] = "."; banner_msg[39] = " "; banner_msg[40] = "B"; banner_msg[41] = "R";
        banner_msg[42] = "I"; banner_msg[43] = "N"; banner_msg[44] = "G"; banner_msg[45] = "U";
        banner_msg[46] = "P"; banner_msg[47] = " "; banner_msg[48] = "O"; banner_msg[49] = "K";
        banner_msg[50] = "."; banner_msg[51] = "\r"; banner_msg[52] = "\n"; banner_msg[53] = "\0";
    end

    reg [9:0]  baud_cnt;
    reg [3:0]  bit_idx;
    reg [5:0]  msg_idx;
    reg [9:0]  tx_shift;
    reg [1:0]  uart_state;

    localparam U_IDLE  = 2'd0;
    localparam U_START = 2'd1;
    localparam U_SEND  = 2'd2;
    localparam U_WAIT  = 2'd3;

    // Retransmit banner every ~1.34 seconds
    wire trigger_tx = (heartbeat_cnt == 27'h3FFFFFF);

    always @(posedge clk or posedge btnC) begin
        if (btnC) begin
            uart_state <= U_IDLE;
            uart_txd   <= 1'b1;
            baud_cnt   <= 10'd0;
            bit_idx    <= 4'd0;
            msg_idx    <= 6'd0;
            tx_shift   <= 10'h3FF;
        end else begin
            case (uart_state)
                U_IDLE: begin
                    uart_txd <= 1'b1;
                    if (trigger_tx) begin
                        msg_idx    <= 6'd0;
                        uart_state <= U_START;
                    end
                end

                U_START: begin
                    if (banner_msg[msg_idx] != 8'd0) begin
                        // 1 start bit (0) + 8 data bits + 1 stop bit (1)
                        tx_shift   <= {1'b1, banner_msg[msg_idx], 1'b0};
                        bit_idx    <= 4'd0;
                        baud_cnt   <= 10'd0;
                        uart_state <= U_SEND;
                    end else begin
                        uart_state <= U_IDLE;
                    end
                end

                U_SEND: begin
                    uart_txd <= tx_shift[0];
                    if (baud_cnt < BAUD_DIV - 1) begin
                        baud_cnt <= baud_cnt + 10'd1;
                    end else begin
                        baud_cnt <= 10'd0;
                        tx_shift <= {1'b1, tx_shift[9:1]};
                        if (bit_idx < 4'd9) begin
                            bit_idx <= bit_idx + 4'd1;
                        end else begin
                            msg_idx    <= msg_idx + 6'd1;
                            uart_state <= U_START;
                        end
                    end
                end

                default: uart_state <= U_IDLE;
            endcase
        end
    end

endmodule
