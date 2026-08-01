// ===========================================================================
// spi_master.v - SPI master byte engine, modes 0-3, back-to-back capable
//
// Purpose:   Shared SPI byte engine for the AruviX PMOD module lines
//            (flash/sensor/display module tops).
// Consumers: any pmod-* top needing SPI.
//
// NOTE: cs_n is NOT owned by this core. The caller drives chip select(s)
// around one or more byte transfers; this engine only clocks bytes. This
// keeps multi-byte, multi-slave and dummy-byte framing in the module top.
//
// Parameters:
//   CLK_DIV  sclk half-period in clk cycles; sclk = clk / (2*CLK_DIV)
//   CPOL     sclk idle level (0 or 1)
//   CPHA     0: sample on leading edge; 1: sample on trailing edge
//
// Ports:
//   clk      in         system clock
//   rst_n    in         synchronous active-low reset
//   wr_data  in  [7:0]  byte to transmit, MSB first
//   valid    in         wr_data valid (valid/ready handshake)
//   ready    out        byte accepted when valid & ready; hold valid high
//                       across bytes for gapless back-to-back sclk
//   rd_data  out [7:0]  byte received during the last transfer
//   rd_valid out        1-clk pulse when rd_data updates
//   sclk     out        SPI clock, idles at CPOL
//   mosi     out        master out
//   miso     in         master in (source-synchronous to sclk; sampled raw,
//                       no synchronizer, as it is timed by our own sclk)
// ===========================================================================
`timescale 1ns/1ps
module spi_master #(
  parameter integer CLK_DIV = 4,
  parameter integer CPOL    = 0,
  parameter integer CPHA    = 0
) (
  input  wire       clk,
  input  wire       rst_n,
  input  wire [7:0] wr_data,
  input  wire       valid,
  output wire       ready,
  output reg  [7:0] rd_data,
  output reg        rd_valid,
  output reg        sclk,
  output wire       mosi,
  input  wire       miso
);
  reg               busy;
  reg  [31:0]       presc;
  reg  [3:0]        edge_cnt;   // 0..15 sclk toggles per byte
  reg  [7:0]        txsh, rxsh;

  assign mosi = txsh[7];

  wire tick     = busy && (presc == CLK_DIV - 1);
  wire last_edg = tick && (edge_cnt == 4'd15);
  assign ready  = !busy || last_edg;   // reload window for gapless bytes

  // even toggles (0,2,..) are leading edges; odd are trailing edges
  wire leading  = ~edge_cnt[0];
  wire sample_now = (CPHA == 0) ? leading : ~leading;

  always @(posedge clk) begin
    if (!rst_n) begin
      busy <= 1'b0; presc <= 32'd0; edge_cnt <= 4'd0;
      txsh <= 8'hFF; rxsh <= 8'h00;
      rd_data <= 8'h00; rd_valid <= 1'b0;
      sclk <= (CPOL != 0);
    end else begin
      rd_valid <= 1'b0;
      if (!busy) begin
        presc <= 32'd0;
        sclk  <= (CPOL != 0);
        if (valid) begin
          busy <= 1'b1; edge_cnt <= 4'd0; txsh <= wr_data;
        end
      end else begin
        presc <= tick ? 32'd0 : presc + 32'd1;
        if (tick) begin
          sclk <= ~sclk;
          if (sample_now)
            rxsh <= {rxsh[6:0], miso};
          else if (edge_cnt != 4'd0)     // change edge: advance tx bit
            txsh <= {txsh[6:0], 1'b0};
          if (edge_cnt == 4'd15) begin
            // byte complete (16th toggle returns sclk to CPOL)
            rd_data  <= sample_now ? {rxsh[6:0], miso} : rxsh;
            rd_valid <= 1'b1;
            if (valid) begin             // gapless reload
              edge_cnt <= 4'd0;
              txsh     <= wr_data;
            end else begin
              busy <= 1'b0;
            end
          end else begin
            edge_cnt <= edge_cnt + 4'd1;
          end
        end
      end
    end
  end
endmodule
