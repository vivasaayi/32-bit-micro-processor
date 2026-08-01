// ===========================================================================
// tb_spi_master.v - self-checking testbench for spi_master
// Four DUT instances cover SPI modes 0-3, each against a behavioral slave
// (8-bit shift register that echoes the previously received byte). Three
// bytes are sent back-to-back per mode; expected reads are the slave INIT
// byte followed by the first two written bytes. Byte spacing is also checked
// to prove there is no sclk gap between back-to-back bytes.
// ===========================================================================
`timescale 1ns/1ps

// ---- behavioral SPI slave: shift register echoing the last byte ----------
module tb_spi_slave_beh #(
  parameter CPOL = 0,
  parameter CPHA = 0,
  parameter [7:0] INIT = 8'hA5
) (
  input  wire sclk,
  input  wire mosi,
  output wire miso
);
  // sample edge is rising for modes 0 and 3, falling for modes 1 and 2
  localparam SAMP_RISE = (CPHA == 0) ? (CPOL == 0) : (CPOL != 0);

  reg [7:0] tx = INIT;
  reg [7:0] rx = 8'h00;
  reg [7:0] last = INIT;
  reg       pend = (CPHA != 0);  // CPHA=1: first change edge presents INIT
  integer   cnt = 0;
  reg       prev = 1'bx;

  assign miso = tx[7];

  always @(sclk) begin
    if (prev !== 1'bx) begin
      if ((sclk === 1'b1) == (SAMP_RISE != 0)) begin  // sample edge
        rx  = {rx[6:0], mosi};
        cnt = cnt + 1;
        if (cnt == 8) begin
          last = rx;
          pend = 1'b1;
          cnt  = 0;
        end
      end else begin                                   // change edge
        if (pend) begin
          tx   = last;
          pend = 1'b0;
        end else begin
          tx = {tx[6:0], 1'b0};
        end
      end
    end
    prev = sclk;
  end
endmodule

// ---- one mode under test ---------------------------------------------------
module tb_spi_mode #(
  parameter CPOL = 0,
  parameter CPHA = 0,
  parameter integer CLK_DIV = 4
) (
  input  wire clk,
  input  wire rst_n,
  output reg  done,
  output reg  ok
);
  localparam [7:0] INIT = 8'hA5;
  localparam integer NB = 3;

  reg  [7:0] wr_data;
  reg        valid;
  wire       ready;
  wire [7:0] rd_data;
  wire       rd_valid, sclk, mosi, miso;

  spi_master #(.CLK_DIV(CLK_DIV), .CPOL(CPOL), .CPHA(CPHA)) dut (
    .clk(clk), .rst_n(rst_n), .wr_data(wr_data), .valid(valid),
    .ready(ready), .rd_data(rd_data), .rd_valid(rd_valid),
    .sclk(sclk), .mosi(mosi), .miso(miso)
  );

  tb_spi_slave_beh #(.CPOL(CPOL), .CPHA(CPHA), .INIT(INIT)) slave (
    .sclk(sclk), .mosi(mosi), .miso(miso)
  );

  reg [7:0] wb [0:NB-1];
  reg [7:0] exp [0:NB-1];
  integer   nsent, nrecv;
  integer   last_t, delta;

  initial begin
    wb[0] = 8'h3C; wb[1] = 8'h96; wb[2] = 8'hE1;
    exp[0] = INIT; exp[1] = wb[0]; exp[2] = wb[1];
    done = 0; ok = 1; valid = 0; nsent = 0; nrecv = 0; last_t = -1;
    @(posedge rst_n);
    @(posedge clk);
    wr_data <= wb[0];
    valid   <= 1;
    while (nrecv < NB) begin
      @(posedge clk);
      if (valid && ready) begin
        nsent = nsent + 1;
        if (nsent < NB) wr_data <= wb[nsent];
        else            valid   <= 0;
      end
      if (rd_valid) begin
        if (rd_data !== exp[nrecv]) begin
          $display("FAIL mode(%0d,%0d) byte %0d: got %02h want %02h",
                   CPOL, CPHA, nrecv, rd_data, exp[nrecv]);
          ok = 0;
        end
        // back-to-back bytes must complete exactly 16*CLK_DIV clks apart
        delta = $time - last_t;
        if (last_t >= 0 && delta != 16 * CLK_DIV * 40) begin
          $display("FAIL mode(%0d,%0d): sclk gap between bytes (%0d ns)",
                   CPOL, CPHA, delta);
          ok = 0;
        end
        last_t = $time;
        nrecv  = nrecv + 1;
      end
    end
    // sclk must idle at CPOL
    repeat (4 * CLK_DIV) @(posedge clk);
    if (sclk !== (CPOL != 0)) begin
      $display("FAIL mode(%0d,%0d): sclk not idle at CPOL", CPOL, CPHA);
      ok = 0;
    end
    done = 1;
  end
endmodule

// ---- top ------------------------------------------------------------------
module tb_spi_master;
  localparam real TCLK = 40.0;  // 25 MHz

  reg clk = 0;
  reg rst_n = 0;
  always #(TCLK/2.0) clk = ~clk;

  wire [3:0] done, ok;
  tb_spi_mode #(.CPOL(0), .CPHA(0)) m00 (.clk(clk), .rst_n(rst_n), .done(done[0]), .ok(ok[0]));
  tb_spi_mode #(.CPOL(0), .CPHA(1)) m01 (.clk(clk), .rst_n(rst_n), .done(done[1]), .ok(ok[1]));
  tb_spi_mode #(.CPOL(1), .CPHA(0)) m10 (.clk(clk), .rst_n(rst_n), .done(done[2]), .ok(ok[2]));
  tb_spi_mode #(.CPOL(1), .CPHA(1)) m11 (.clk(clk), .rst_n(rst_n), .done(done[3]), .ok(ok[3]));

  initial begin
    repeat (4) @(posedge clk);
    rst_n <= 1;
    wait (done == 4'hF);
    if (ok !== 4'hF) $fatal(1, "one or more SPI modes failed: ok=%b", ok);
    $display("PASS tb_spi_master");
    $finish;
  end

  initial begin
    #1_000_000;
    $fatal(1, "timeout");
  end
endmodule
