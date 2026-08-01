// ===========================================================================
// tb_i2c_master.v - self-checking testbench for i2c_master
// Behavioral I2C slave at address 0x50 with a register pointer and 4
// registers; it stretches SCL for 30 us on every byte ACK phase. The test
// writes [addr, ptr, d0, d1], does a repeated-START read-back with ACK then
// NAK, verifies the data, and checks that addressing a missing device
// (NAK on the address byte) sets ack_error.
// ===========================================================================
`timescale 1ns/1ps

// ---- behavioral I2C slave --------------------------------------------------
module tb_i2c_slave_beh #(
  parameter [6:0]   ADDR       = 7'h50,
  parameter integer STRETCH_NS = 30_000
) (
  input  wire scl,
  input  wire sda,
  output reg  scl_oe,   // 1 = drive SCL low (stretch)
  output reg  sda_oe    // 1 = drive SDA low
);
  reg [7:0] mem [0:3];
  reg [1:0] ptr;
  reg       go;
  reg [7:0] b;
  reg       rw, mack;

  initial begin
    scl_oe = 0; sda_oe = 0; go = 0; ptr = 0;
    mem[0] = 8'h00; mem[1] = 8'h00; mem[2] = 8'h00; mem[3] = 8'h00;
  end

  // START / STOP detection resets the engine
  always @(negedge sda) if (scl === 1'b1) begin go = 1; disable engine; end
  always @(posedge sda) if (scl === 1'b1) begin go = 0; disable engine; end

  task recv_byte(output [7:0] d);
    integer k;
    begin
      d = 0;
      for (k = 0; k < 8; k = k + 1) begin
        @(posedge scl);
        d = {d[6:0], sda};
      end
    end
  endtask

  // ACK a received byte, stretching SCL for STRETCH_NS first
  task ack_byte;
    begin
      @(negedge scl);
      scl_oe = 1;                    // clock stretch
      sda_oe = 1;                    // prepare ACK
      #STRETCH_NS;
      scl_oe = 0;
      @(posedge scl);
      @(negedge scl);
      sda_oe = 0;
    end
  endtask

  // transmit a byte, then stretch and sample the master's ACK/NAK
  task send_byte(input [7:0] d, output macked_nak);
    integer k;
    begin
      for (k = 7; k >= 0; k = k - 1) begin
        sda_oe = ~d[k];
        @(negedge scl);
      end
      sda_oe = 0;                    // release for master ACK bit
      scl_oe = 1;                    // stretch on the ACK phase too
      #STRETCH_NS;
      scl_oe = 0;
      @(posedge scl);
      macked_nak = sda;              // 1 = NAK (last byte)
      @(negedge scl);
    end
  endtask

  initial forever begin : engine
    scl_oe = 0; sda_oe = 0;
    wait (go); go = 0;
    recv_byte(b);
    if (b[7:1] == ADDR) begin
      rw = b[0];
      ack_byte;
      if (!rw) begin
        recv_byte(b); ack_byte; ptr = b[1:0];        // first byte: pointer
        forever begin
          recv_byte(b); ack_byte;                    // then data bytes
          mem[ptr] = b; ptr = ptr + 1;
        end
      end else begin
        forever begin
          send_byte(mem[ptr], mack); ptr = ptr + 1;
          if (mack) forever @(posedge scl);          // NAKed: go passive
        end
      end
    end else begin
      forever @(posedge scl);                        // not us: no ACK
    end
  end
endmodule

// ---- top --------------------------------------------------------------------
module tb_i2c_master;
  localparam integer CLK_HZ = 25_000_000;
  localparam integer SCL_HZ = 100_000;
  localparam real    TCLK   = 1.0e9 / CLK_HZ;

  localparam [1:0] C_START = 2'd0, C_WRITE = 2'd1, C_READ = 2'd2, C_STOP = 2'd3;

  reg        clk = 0, rst_n = 0;
  reg  [1:0] cmd = 0;
  reg  [7:0] wr_byte = 0;
  reg        send_ack = 0, valid = 0;
  wire       ready, rd_valid, ack_error;
  wire [7:0] rd_byte;
  wire       m_scl_oe, m_sda_oe, scl_o, sda_o;
  wire       s_scl_oe, s_sda_oe;

  // open-drain bus with pull-ups
  wire scl_bus = (m_scl_oe | s_scl_oe) ? 1'b0 : 1'b1;
  wire sda_bus = (m_sda_oe | s_sda_oe) ? 1'b0 : 1'b1;

  i2c_master #(.CLK_HZ(CLK_HZ), .SCL_HZ(SCL_HZ)) dut (
    .clk(clk), .rst_n(rst_n), .cmd(cmd), .wr_byte(wr_byte),
    .send_ack(send_ack), .valid(valid), .ready(ready),
    .rd_byte(rd_byte), .rd_valid(rd_valid), .ack_error(ack_error),
    .scl_i(scl_bus), .scl_o(scl_o), .scl_oe(m_scl_oe),
    .sda_i(sda_bus), .sda_o(sda_o), .sda_oe(m_sda_oe)
  );

  tb_i2c_slave_beh #(.ADDR(7'h50), .STRETCH_NS(30_000)) slave (
    .scl(scl_bus), .sda(sda_bus), .scl_oe(s_scl_oe), .sda_oe(s_sda_oe)
  );

  always #(TCLK/2.0) clk = ~clk;

  reg [7:0] got = 0;
  always @(posedge clk) if (rd_valid) got = rd_byte;

  task do_cmd(input [1:0] c, input [7:0] wb, input sa);
    begin
      @(posedge clk);
      cmd <= c; wr_byte <= wb; send_ack <= sa; valid <= 1;
      @(posedge clk);
      valid <= 0;
      @(posedge clk);
      while (ready !== 1'b1) @(posedge clk);
    end
  endtask

  initial begin
    repeat (4) @(posedge clk);
    rst_n <= 1;
    @(posedge clk);

    // ---- write [ptr=2, 0x5A, 0xC3] to device 0x50 -------------------------
    do_cmd(C_START, 8'h00, 0);
    do_cmd(C_WRITE, 8'hA0, 0);                       // 0x50 << 1 | W
    if (ack_error !== 1'b0) $fatal(1, "address 0x50 (W) was NAKed");
    do_cmd(C_WRITE, 8'h02, 0);                       // pointer = 2
    if (ack_error !== 1'b0) $fatal(1, "pointer byte NAKed");
    do_cmd(C_WRITE, 8'h5A, 0);
    do_cmd(C_WRITE, 8'hC3, 0);
    if (ack_error !== 1'b0) $fatal(1, "data byte NAKed");

    // ---- repeated START: rewind the register pointer -----------------------
    do_cmd(C_START, 8'h00, 0);                       // repeated START
    do_cmd(C_WRITE, 8'hA0, 0);
    do_cmd(C_WRITE, 8'h02, 0);                       // pointer back to 2

    // ---- repeated START, read back with ACK then NAK -----------------------
    do_cmd(C_START, 8'h00, 0);                       // repeated START #2
    do_cmd(C_WRITE, 8'hA1, 0);                       // 0x50 << 1 | R
    if (ack_error !== 1'b0) $fatal(1, "address 0x50 (R) was NAKed");
    do_cmd(C_READ, 8'h00, 1);                        // ACK: more to come
    if (got !== 8'h5A) $fatal(1, "read 0: got %02h want 5A", got);
    do_cmd(C_READ, 8'h00, 0);                        // NAK: last byte
    if (got !== 8'hC3) $fatal(1, "read 1: got %02h want C3", got);
    do_cmd(C_STOP, 8'h00, 0);

    if (slave.mem[2] !== 8'h5A || slave.mem[3] !== 8'hC3)
      $fatal(1, "slave registers wrong: %02h %02h", slave.mem[2], slave.mem[3]);

    // ---- wrong address must NAK and set ack_error --------------------------
    do_cmd(C_START, 8'h00, 0);
    do_cmd(C_WRITE, 8'h42, 0);                       // address 0x21: nobody home
    if (ack_error !== 1'b1) $fatal(1, "ack_error not set on wrong address");
    do_cmd(C_STOP, 8'h00, 0);

    // bus must be released
    #10_000;
    if (scl_bus !== 1'b1 || sda_bus !== 1'b1) $fatal(1, "bus not released after STOP");

    $display("PASS tb_i2c_master");
    $finish;
  end

  initial begin
    #10_000_000;   // 10 ms
    $fatal(1, "timeout");
  end
endmodule
