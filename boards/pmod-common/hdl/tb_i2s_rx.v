// ===========================================================================
// tb_i2s_rx.v - self-checking testbench for i2s_rx
// Behavioral ICS-43434-style mic model: shifts 24-bit two's-complement
// samples MSB first on sck falling edges, starting one sck after each ws
// edge (standard I2S offset). Verifies captured left/right words and
// frame_valid over several frames (frame 1 skipped: no ws edge precedes it).
// ===========================================================================
`timescale 1ns/1ps
module tb_i2s_rx;
  localparam integer CLK_HZ    = 25_000_000;
  localparam integer SCK_HZ    = 2_048_000;
  localparam integer DATA_BITS = 24;
  localparam real    TCLK      = 1.0e9 / CLK_HZ;
  localparam integer NFRAMES   = 5;

  reg clk = 0, rst_n = 0;
  reg sd = 0;
  wire sck, ws, frame_valid;
  wire [DATA_BITS-1:0] left, right;

  i2s_rx #(.CLK_HZ(CLK_HZ), .SCK_HZ(SCK_HZ), .DATA_BITS(DATA_BITS)) dut (
    .clk(clk), .rst_n(rst_n), .sd(sd), .sck(sck), .ws(ws),
    .left(left), .right(right), .frame_valid(frame_valid)
  );

  always #(TCLK/2.0) clk = ~clk;

  // test vectors: two's-complement extremes, sign patterns, and midscale
  reg [23:0] lsamp [0:NFRAMES-1];
  reg [23:0] rsamp [0:NFRAMES-1];
  initial begin
    lsamp[0] = 24'h800001; rsamp[0] = 24'h7FFFFE;
    lsamp[1] = 24'hA5C3F0; rsamp[1] = 24'h123456;
    lsamp[2] = 24'hFFFFFF; rsamp[2] = 24'h000001;
    lsamp[3] = 24'h55AA55; rsamp[3] = 24'hCAFE42;
    lsamp[4] = 24'h000000; rsamp[4] = 24'h800000;
  end

  // ---- mic model: drive sd on falling sck edges ---------------------------
  reg        ws_d = 1'bx;
  integer    bitpos = 0;      // slots since last ws edge; 0 = delay slot
  integer    lidx = 0, ridx = 0;
  reg [23:0] cur = 24'h0;
  always @(negedge sck) begin
    #1;  // let ws (updated on the same falling edge) settle
    if (ws !== ws_d) begin
      bitpos = 0;
      if (ws === 1'b0) begin
        cur = lsamp[lidx % NFRAMES]; lidx = lidx + 1;
      end else begin
        cur = rsamp[ridx % NFRAMES]; ridx = ridx + 1;
      end
      sd = 1'b0;                       // delay-bit slot
    end else begin
      bitpos = bitpos + 1;
      if (bitpos >= 1 && bitpos <= 24) sd = cur[24 - bitpos]; // MSB first
      else                             sd = 1'b0;
    end
    ws_d = ws;
  end

  // ---- checker -------------------------------------------------------------
  integer nframe = 0;
  initial begin
    repeat (4) @(posedge clk);
    rst_n <= 1;
    while (nframe < NFRAMES) begin
      @(posedge clk);
      if (frame_valid) begin
        if (nframe >= 1) begin  // frame 0 has no leading ws edge for the mic
          if (left !== lsamp[nframe])
            $fatal(1, "frame %0d left: got %06h want %06h", nframe, left, lsamp[nframe]);
          if (right !== rsamp[nframe])
            $fatal(1, "frame %0d right: got %06h want %06h", nframe, right, rsamp[nframe]);
        end
        nframe = nframe + 1;
      end
    end
    $display("PASS tb_i2s_rx");
    $finish;
  end

  initial begin
    #((NFRAMES + 3) * 64.0 * 1.0e9 / SCK_HZ * 1.5);
    $fatal(1, "timeout");
  end
endmodule
