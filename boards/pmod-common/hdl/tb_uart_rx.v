// ===========================================================================
// tb_uart_rx.v - self-checking testbench for uart_rx
// Drives 8N1 waveforms at nominal baud, at +2% baud (must still be received),
// and with a broken stop bit (must pulse frame_err, not valid).
// ===========================================================================
`timescale 1ns/1ps
module tb_uart_rx;
  localparam integer CLK_HZ = 25_000_000;
  localparam integer BAUD   = 115200;
  localparam real    TCLK   = 1.0e9 / CLK_HZ;
  localparam real    TBIT   = 1.0e9 / BAUD;

  reg        clk = 0;
  reg        rst_n = 0;
  reg        rxd = 1;
  wire [7:0] data;
  wire       valid;
  wire       frame_err;

  uart_rx #(.CLK_HZ(CLK_HZ), .BAUD(BAUD)) dut (
    .clk(clk), .rst_n(rst_n), .rxd(rxd),
    .data(data), .valid(valid), .frame_err(frame_err)
  );

  always #(TCLK/2.0) clk = ~clk;

  // ---- monitors -----------------------------------------------------------
  integer   got_cnt = 0, err_cnt = 0;
  reg [7:0] got_data = 8'h00;
  always @(posedge clk) begin
    if (valid) begin
      got_data <= data;
      got_cnt  <= got_cnt + 1;
    end
    if (frame_err) err_cnt <= err_cnt + 1;
  end

  // ---- waveform generator --------------------------------------------------
  task send_frame(input [7:0] b, input real bit_ns, input stop_bit);
    integer i;
    begin
      rxd = 0;                 // start
      #(bit_ns);
      for (i = 0; i < 8; i = i + 1) begin
        rxd = b[i];
        #(bit_ns);
      end
      rxd = stop_bit;          // stop
      #(bit_ns);
      rxd = 1;
      #(bit_ns * 2);           // idle gap
    end
  endtask

  task expect_byte(input [7:0] b, input integer cnt);
    begin
      if (got_cnt !== cnt)  $fatal(1, "expected %0d received bytes, got %0d", cnt, got_cnt);
      if (got_data !== b)   $fatal(1, "data mismatch: got %02h want %02h", got_data, b);
    end
  endtask

  initial begin
    repeat (4) @(posedge clk);
    rst_n <= 1;
    #(TBIT * 2);

    // 1) nominal baud
    send_frame(8'hC4, TBIT, 1'b1);
    expect_byte(8'hC4, 1);
    send_frame(8'h00, TBIT, 1'b1);
    expect_byte(8'h00, 2);
    send_frame(8'hFF, TBIT, 1'b1);
    expect_byte(8'hFF, 3);

    // 2) transmitter 2% fast (bit time 2% shorter) - must still receive
    send_frame(8'h5A, TBIT / 1.02, 1'b1);
    expect_byte(8'h5A, 4);

    // 3) broken stop bit -> frame_err, no valid
    send_frame(8'h37, TBIT, 1'b0);
    #(TBIT * 2);
    if (err_cnt !== 1)  $fatal(1, "expected 1 frame_err, got %0d", err_cnt);
    if (got_cnt !== 4)  $fatal(1, "valid asserted on broken frame");

    // 4) receiver recovers after the error
    send_frame(8'hA1, TBIT, 1'b1);
    expect_byte(8'hA1, 5);
    if (err_cnt !== 1)  $fatal(1, "unexpected extra frame_err");

    $display("PASS tb_uart_rx");
    $finish;
  end

  initial begin
    #(TBIT * 12 * 12);
    $fatal(1, "timeout");
  end
endmodule
