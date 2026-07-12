// ===========================================================================
// tb_onewire_master.v - self-checking testbench for onewire_master
// Behavioral DS18B20-ish slave: answers presence, stores every written byte
// in a data register, and command byte 0xBE makes it transmit that register
// on the following read slots. The TB also measures the master's low times
// (reset, write-0, write-1/read) against Maxim standard-speed tolerances,
// and checks that a reset with no device present returns presence = 0.
// ===========================================================================
`timescale 1ns/1ps
module tb_onewire_master;
  localparam integer CLK_HZ = 25_000_000;
  localparam real    TCLK   = 1.0e9 / CLK_HZ;

  localparam [2:0] C_RESET = 3'd0, C_WBIT = 3'd1, C_RBIT = 3'd2,
                   C_WBYTE = 3'd3, C_RBYTE = 3'd4;

  reg        clk = 0, rst_n = 0;
  reg  [2:0] cmd = 0;
  reg  [7:0] wr_byte = 0;
  reg        valid = 0;
  wire       ready, presence, rd_valid;
  wire [7:0] rd_byte;
  wire       dq_i;
  wire       m_oe;

  onewire_master #(.CLK_HZ(CLK_HZ)) dut (
    .clk(clk), .rst_n(rst_n), .cmd(cmd), .wr_byte(wr_byte),
    .valid(valid), .ready(ready), .presence(presence),
    .rd_byte(rd_byte), .rd_valid(rd_valid), .dq_i(dq_i), .dq_oe(m_oe)
  );

  always #(TCLK/2.0) clk = ~clk;

  // ---- open-drain bus with pull-up ----------------------------------------
  reg s_oe = 0;
  wire dq_bus = (m_oe | s_oe) ? 1'b0 : 1'b1;
  assign dq_i = dq_bus;

  // ---- low-time monitor -----------------------------------------------------
  time tfall = 0;
  real last_low_us = 0.0;
  always @(negedge dq_bus) tfall = $time;
  always @(posedge dq_bus) last_low_us = ($time - tfall) / 1000.0;

  // ---- behavioral 1-Wire slave ----------------------------------------------
  reg        device_present = 0;
  reg        sending = 0;
  reg  [7:0] txsh = 0, rxsh = 0, datreg = 0;
  integer    txleft = 0, rxcnt = 0;
  reg        b;
  time       t0;
  real       tlow_us;

  initial begin
    forever begin
      @(negedge dq_bus);
      if (sending && txleft > 0) begin
        b = txsh[0]; txsh = txsh >> 1; txleft = txleft - 1;
        if (txleft == 0) sending = 0;
        if (!b) begin
          s_oe = 1; #25_000; s_oe = 0;   // hold data low well past sample
        end
        @(posedge dq_bus);
      end else begin
        t0 = $time;
        @(posedge dq_bus);
        tlow_us = ($time - t0) / 1000.0;
        if (tlow_us >= 430.0) begin                 // reset pulse
          rxcnt = 0; rxsh = 0; sending = 0;
          if (device_present) begin
            #30_000; s_oe = 1; #120_000; s_oe = 0;  // presence pulse
          end
        end else begin                              // write slot (LSB first)
          b = (tlow_us < 15.0);
          rxsh = {b, rxsh[7:1]};
          rxcnt = rxcnt + 1;
          if (rxcnt == 8) begin
            rxcnt = 0;
            if (rxsh == 8'hBE) begin                // "read register" command
              sending = 1; txsh = datreg; txleft = 8;
            end else begin
              datreg = rxsh;
            end
          end
        end
      end
    end
  end

  // ---- rd_valid capture -------------------------------------------------------
  reg [7:0] got = 0;
  integer   got_cnt = 0;
  always @(posedge clk) if (rd_valid) begin
    got = rd_byte; got_cnt = got_cnt + 1;
  end

  // ---- command driver -----------------------------------------------------------
  task do_cmd(input [2:0] c, input [7:0] wb);
    begin
      @(posedge clk);
      cmd <= c; wr_byte <= wb; valid <= 1;
      @(posedge clk);            // accepted here (ready is high in idle)
      valid <= 0;
      @(posedge clk);
      while (ready !== 1'b1) @(posedge clk);
    end
  endtask

  task check_low(input real lo, input real hi, input [127:0] what);
    begin
      if (last_low_us < lo || last_low_us > hi)
        $fatal(1, "%0s low time %f us outside [%f, %f]",
               what, last_low_us, lo, hi);
    end
  endtask

  initial begin
    repeat (4) @(posedge clk);
    rst_n <= 1;
    @(posedge clk);

    // 1) reset with no device -> presence must be 0
    device_present = 0;
    do_cmd(C_RESET, 8'h00);
    if (presence !== 1'b0) $fatal(1, "presence asserted with no device");
    check_low(478.0, 483.0, "reset");

    // 2) reset with device -> presence = 1
    device_present = 1;
    do_cmd(C_RESET, 8'h00);
    if (presence !== 1'b1) $fatal(1, "presence not detected");

    // 3) bit ops with timing checks
    do_cmd(C_WBIT, 8'h01);
    check_low(5.0, 9.0, "write-1");
    do_cmd(C_WBIT, 8'h00);
    check_low(58.0, 63.0, "write-0");
    do_cmd(C_RBIT, 8'h00);
    check_low(5.0, 9.0, "read-slot");
    if (got !== 8'h01) $fatal(1, "READ_BIT on idle bus: got %02h want 01", got);

    // 4) realign slave byte framing, then byte echo through the slave register
    do_cmd(C_RESET, 8'h00);
    if (presence !== 1'b1) $fatal(1, "presence lost");
    do_cmd(C_WBYTE, 8'h77);
    if (datreg !== 8'h77) $fatal(1, "slave stored %02h, want 77", datreg);
    do_cmd(C_WBYTE, 8'hBE);
    do_cmd(C_RBYTE, 8'h00);
    if (got !== 8'h77) $fatal(1, "READ_BYTE got %02h want 77", got);

    // 5) second value round-trip
    do_cmd(C_WBYTE, 8'hC9);
    do_cmd(C_WBYTE, 8'hBE);
    do_cmd(C_RBYTE, 8'h00);
    if (got !== 8'hC9) $fatal(1, "READ_BYTE got %02h want C9", got);

    $display("PASS tb_onewire_master");
    $finish;
  end

  initial begin
    #15_000_000;   // 15 ms
    $fatal(1, "timeout");
  end
endmodule
