// ============================================================================
// STAGE 12 STATUS: HARDWARE BLOCKED
// MARKING: NOT HARDWARE VALIDATED
// REASON: No physical FPGA board or vendor EDA toolchain detected on host.
// ============================================================================
// File: result_fifo.v
// Description: Synchronous Result FIFO for buffering valid PoW solutions ({nonce, digest}).

`timescale 1ns / 1ps

module result_fifo #(
    parameter DATA_WIDTH = 288, // 32-bit nonce + 256-bit digest
    parameter FIFO_DEPTH = 16
)(
    input  wire                  clk,
    input  wire                  rst_n,
    input  wire                  wr_en,
    input  wire [DATA_WIDTH-1:0] wr_data,
    input  wire                  rd_en,
    output wire [DATA_WIDTH-1:0] rd_data,
    output wire                  empty,
    output wire                  full,
    output reg  [4:0]            count
);

    reg [DATA_WIDTH-1:0] mem [0:FIFO_DEPTH-1];
    reg [3:0] wr_ptr;
    reg [3:0] rd_ptr;

    assign empty   = (count == 5'd0);
    assign full    = (count == FIFO_DEPTH);
    assign rd_data = mem[rd_ptr];

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            wr_ptr <= 4'd0;
            rd_ptr <= 4'd0;
            count  <= 5'd0;
        end else begin
            case ({wr_en && !full, rd_en && !empty})
                2'b10: begin // Write only
                    mem[wr_ptr] <= wr_data;
                    wr_ptr      <= (wr_ptr + 1) % FIFO_DEPTH;
                    count       <= count + 1;
                end
                2'b01: begin // Read only
                    rd_ptr <= (rd_ptr + 1) % FIFO_DEPTH;
                    count  <= count - 1;
                end
                2'b11: begin // Simultaneous read and write
                    mem[wr_ptr] <= wr_data;
                    wr_ptr      <= (wr_ptr + 1) % FIFO_DEPTH;
                    rd_ptr      <= (rd_ptr + 1) % FIFO_DEPTH;
                end
                default: ;
            endcase
        end
    end

endmodule
