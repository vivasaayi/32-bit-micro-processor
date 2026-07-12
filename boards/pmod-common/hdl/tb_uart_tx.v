// ===========================================================================
// tb_uart_tx.v - self-checking testbench for uart_tx
// Decodes txd with a behavioral 8N1 receiver sampling at exact bit centers,
// including back-to-back bytes with valid held high.
// ===========================================================================
`timescale 1ns/1ps
module tb_uart_tx;
  localparam integer CLK_HZ = 25_000_000;
  localparam integer BAUD   = 115200;
  localparam real    TCLK   = 1.0e9 / CLK_HZ;
  localparam real    TBIT   = 1.0e9 / BAUD;
  localparam integer NBYTES = 5;

  reg        clk = 0;
  reg        rst_n = 0;
  reg  [7:0] data;
  reg        valid = 0;
  wire       ready;
  wire       txd;

  uart_tx #(.CLK_HZ(CLK_HZ), .BAUD(BAUD)) dut (
    .clk(clk), .rst_n(rst_n), .data(data), .valid(valid),
    .ready(ready), .txd(txd)
  );

  always #(TCLK/2.0) clk = ~clk;

  reg [7:0] payload [0:NBYTES-1];
  integer   nsent;

  // ---- driver: hold valid high for back-to-back transmission -------------
  initial begin
    payload[0] = 8'h55; payload[1] = 8'h00; payload[2] = 8'hFF;
    payload[3] = 8'hA3; payload[4] = 8'h1E;
    nsent = 0;
    repeat (4) @(posedge clk);
    rst_n <= 1;
    @(posedge clk);
    data  <= payload[0];
    valid <= 1;
    while (nsent < NBYTES) begin
      @(posedge clk);
      if (valid && ready) begin
        nsent = nsent + 1;
        if (nsent < NBYTES) data <= payload[nsent];
        else                valid <= 0;
      end
    end
  end

  // ---- behavioral receiver: sample at exact bit centers -------------------
  integer   nrecv;
  integer   i;
  reg [7:0] rx;
  initial begin
    nrecv = 0;
    @(posedge rst_n);
    while (nrecv < NBYTES) begin
      @(negedge txd);                       // start-bit edge
      #(TBIT * 0.5);
      if (txd !== 1'b0) $fatal(1, "start bit not low");
      for (i = 0; i < 8; i = i + 1) begin
        #(TBIT);
        rx[i] = txd;
      end
      #(TBIT);                              // stop-bit center
      if (txd !== 1'b1) $fatal(1, "stop bit not high (byte %0d)", nrecv);
      if (rx !== payload[nrecv])
        $fatal(1, "byte %0d: got %02h want %02h", nrecv, rx, payload[nrecv]);
      nrecv = nrecv + 1;
    end
    // line must return to idle
    #(TBIT * 2);
    if (txd !== 1'b1) $fatal(1, "txd not idle high after last byte");
    $display("PASS tb_uart_tx");
    $finish;
  end

  initial begin
    #(TBIT * 12 * (NBYTES + 4));
    $fatal(1, "timeout");
  end
endmodule
