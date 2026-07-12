// ===========================================================================
// uart_rx.v - UART receiver, 8N1, 16x oversampled center sampling
//
// Purpose:   Shared serial RX core for the AruviX PMOD module lines.
// Consumers: any pmod-* top needing a UART input.
//
// Parameters:
//   CLK_HZ  system clock frequency in Hz         (default 25_000_000)
//   BAUD    baud rate                            (default 115200)
//
// Ports:
//   clk        in         system clock
//   rst_n      in         synchronous active-low reset
//   rxd        in         serial input (asynchronous; 2-FF synchronized)
//   data       out [7:0]  received byte
//   valid      out        1-clk pulse: data is a good frame
//   frame_err  out        1-clk pulse: stop bit was low (data not valid)
//
// A 16x oversample tick is generated with a fractional accumulator
// (acc += 16*BAUD, tick when acc >= CLK_HZ); the accumulator is re-phased on
// each detected start edge, and every bit is sampled at its center (8/16),
// which tolerates several percent of baud mismatch over a 10-bit frame.
// ===========================================================================
`timescale 1ns/1ps
module uart_rx #(
  parameter integer CLK_HZ = 25_000_000,
  parameter integer BAUD   = 115200
) (
  input  wire       clk,
  input  wire       rst_n,
  input  wire       rxd,
  output reg  [7:0] data,
  output reg        valid,
  output reg        frame_err
);
  localparam integer ACCW = 32;
  localparam [2:0] S_IDLE  = 3'd0,
                   S_START = 3'd1,
                   S_DATA  = 3'd2,
                   S_STOP  = 3'd3,
                   S_WAIT  = 3'd4;   // wait for line high after bad frame

  // 2-FF synchronizer on the async serial input
  reg [1:0] sync;
  wire rx = sync[1];
  always @(posedge clk) begin
    if (!rst_n) sync <= 2'b11;
    else        sync <= {sync[0], rxd};
  end

  // 16x oversample tick
  reg  [ACCW-1:0] acc;
  wire [ACCW-1:0] acc_next = acc + (BAUD * 16);
  wire os_tick = (acc_next >= CLK_HZ);

  reg [2:0] st;
  reg [3:0] oscnt;   // oversample ticks within current bit
  reg [2:0] bitcnt;
  reg [7:0] sh;

  always @(posedge clk) begin
    if (!rst_n) begin
      st <= S_IDLE; acc <= {ACCW{1'b0}}; oscnt <= 4'd0; bitcnt <= 3'd0;
      sh <= 8'h00; data <= 8'h00; valid <= 1'b0; frame_err <= 1'b0;
    end else begin
      valid     <= 1'b0;
      frame_err <= 1'b0;
      if (st == S_IDLE) begin
        acc   <= {ACCW{1'b0}};        // re-phase oversampler to the edge
        oscnt <= 4'd0;
        if (rx == 1'b0) st <= S_START;
      end else begin
        acc <= os_tick ? (acc_next - CLK_HZ) : acc_next;
        if (os_tick) begin
          case (st)
            S_START: begin
              if (oscnt == 4'd7) begin          // start-bit center
                oscnt <= 4'd0;
                if (rx == 1'b0) begin
                  st <= S_DATA; bitcnt <= 3'd0;
                end else begin
                  st <= S_IDLE;                 // glitch, abort
                end
              end else begin
                oscnt <= oscnt + 4'd1;
              end
            end
            S_DATA: begin
              if (oscnt == 4'd15) begin         // data-bit center
                oscnt <= 4'd0;
                sh    <= {rx, sh[7:1]};         // LSB first
                if (bitcnt == 3'd7) st <= S_STOP;
                else                bitcnt <= bitcnt + 3'd1;
              end else begin
                oscnt <= oscnt + 4'd1;
              end
            end
            S_STOP: begin
              if (oscnt == 4'd15) begin         // stop-bit center
                oscnt <= 4'd0;
                if (rx == 1'b1) begin
                  data  <= sh;
                  valid <= 1'b1;
                  st    <= S_IDLE;
                end else begin
                  frame_err <= 1'b1;
                  st        <= S_WAIT;
                end
              end else begin
                oscnt <= oscnt + 4'd1;
              end
            end
            default: begin                      // S_WAIT
              if (rx == 1'b1) st <= S_IDLE;
            end
          endcase
        end else if (st == S_WAIT && rx == 1'b1) begin
          st <= S_IDLE;
        end
      end
    end
  end
endmodule
