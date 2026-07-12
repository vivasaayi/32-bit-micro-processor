// ===========================================================================
// uart_tx.v - UART transmitter, 8N1, handshake input
//
// Purpose:   Shared serial TX core for the AruviX PMOD module lines
//            (console/bridge/GPS module tops).
// Consumers: any pmod-* top needing a UART output.
//
// Parameters:
//   CLK_HZ  system clock frequency in Hz         (default 25_000_000)
//   BAUD    baud rate                            (default 115200)
//
// Ports:
//   clk    in          system clock
//   rst_n  in          synchronous active-low reset
//   data   in  [7:0]   byte to transmit
//   valid  in          data is valid (valid/ready handshake)
//   ready  out         core accepts a byte this cycle when valid & ready
//   txd    out         serial output, idles high
//
// Baud timing uses a fractional accumulator (acc += BAUD, tick when
// acc >= CLK_HZ) so the long-run bit rate is exact for any CLK_HZ/BAUD.
// Frame: start(0), 8 data bits LSB first, stop(1).
// ===========================================================================
`timescale 1ns/1ps
module uart_tx #(
  parameter integer CLK_HZ = 25_000_000,
  parameter integer BAUD   = 115200
) (
  input  wire       clk,
  input  wire       rst_n,
  input  wire [7:0] data,
  input  wire       valid,
  output wire       ready,
  output reg        txd
);
  localparam integer ACCW = 32;

  reg [ACCW-1:0] acc;
  reg [9:0]      sh;     // {stop, data[7:0]} shifted out after the start bit
  reg [3:0]      nbits;  // bit periods remaining (10 = start..stop)

  wire busy = (nbits != 4'd0);
  assign ready = ~busy;

  wire [ACCW-1:0] acc_next = acc + BAUD[ACCW-1:0];
  wire tick = (acc_next >= CLK_HZ);

  always @(posedge clk) begin
    if (!rst_n) begin
      txd   <= 1'b1;
      acc   <= {ACCW{1'b0}};
      sh    <= 10'h3FF;
      nbits <= 4'd0;
    end else if (!busy) begin
      acc <= {ACCW{1'b0}};
      if (valid) begin
        txd   <= 1'b0;               // start bit begins immediately
        sh    <= {1'b1, 1'b1, data}; // {pad, stop, data}: data LSB first, then stop
        nbits <= 4'd10;
      end else begin
        txd <= 1'b1;
      end
    end else begin
      acc <= tick ? (acc_next - CLK_HZ) : acc_next;
      if (tick) begin
        txd   <= sh[0];
        sh    <= {1'b1, sh[9:1]};
        nbits <= nbits - 4'd1;
      end
    end
  end
endmodule
