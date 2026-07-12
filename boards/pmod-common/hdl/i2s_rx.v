// ===========================================================================
// i2s_rx.v - I2S receiver / host clock generator for PMOD mic modules
//
// Purpose:   Captures stereo I2S data from MEMS microphones (axs-028/axs-029,
//            ICS-43434 class parts, Type 7 pin map). This core GENERATES the
//            bit clock and word select: 64 sck per frame (32 per slot),
//            ws low = left slot (I2S convention), data MSB first with the
//            standard one-sck delay after each ws edge.
// Consumers: pmod mic module tops.
//
// Parameters:
//   CLK_HZ     system clock frequency in Hz      (default 25_000_000)
//   SCK_HZ     target bit-clock frequency        (default 2_048_000)
//              actual sck = CLK_HZ / (2*floor(CLK_HZ/(2*SCK_HZ)))
//   DATA_BITS  captured word width, MSB first    (default 24)
//
// Ports:
//   clk          in                 system clock
//   rst_n        in                 synchronous active-low reset
//   sd           in                 serial data (asynchronous; 2-FF synced -
//                                   requires CLK_HZ/(2*SCK_HZ) >= 3)
//   sck          out                generated bit clock
//   ws           out                generated word select (low = left)
//   left         out [DATA_BITS-1:0] last captured left sample
//   right        out [DATA_BITS-1:0] last captured right sample
//   frame_valid  out                1-clk pulse when both slots captured
//
// ws toggles on falling sck edges; sd is sampled on rising edges. Bit 0 of
// each slot (first rising edge after a ws edge) is the I2S delay bit and is
// skipped; bits 1..DATA_BITS carry the sample, remaining slot bits ignored.
// ===========================================================================
`timescale 1ns/1ps
module i2s_rx #(
  parameter integer CLK_HZ    = 25_000_000,
  parameter integer SCK_HZ    = 2_048_000,
  parameter integer DATA_BITS = 24
) (
  input  wire                  clk,
  input  wire                  rst_n,
  input  wire                  sd,
  output reg                   sck,
  output reg                   ws,
  output reg  [DATA_BITS-1:0]  left,
  output reg  [DATA_BITS-1:0]  right,
  output reg                   frame_valid
);
  localparam integer DIV = CLK_HZ / (2 * SCK_HZ);

  // 2-FF synchronizer on sd
  reg [1:0] sync;
  wire sd_s = sync[1];

  reg [31:0]           presc;
  reg [5:0]            fcnt;   // falling-edge count within frame, 0..63
  reg [DATA_BITS-1:0]  sh;

  wire tick = (presc == DIV - 1);
  wire [5:0] fcnt_next = fcnt + 6'd1;   // wraps 63 -> 0
  wire [5:0] pos = {1'b0, fcnt[4:0]};   // rising-edge bit index in slot

  always @(posedge clk) begin
    if (!rst_n) begin
      sync <= 2'b00; presc <= 32'd0; sck <= 1'b0; ws <= 1'b0;
      fcnt <= 6'd0; sh <= {DATA_BITS{1'b0}};
      left <= {DATA_BITS{1'b0}}; right <= {DATA_BITS{1'b0}};
      frame_valid <= 1'b0;
    end else begin
      sync <= {sync[0], sd};
      frame_valid <= 1'b0;
      presc <= tick ? 32'd0 : presc + 32'd1;
      if (tick) begin
        sck <= ~sck;
        if (sck) begin
          // falling edge: advance frame position, update ws
          fcnt <= fcnt_next;
          ws   <= fcnt_next[5];
        end else begin
          // rising edge: capture (pos 0 is the I2S delay bit, skipped)
          if (pos >= 1 && pos <= DATA_BITS) begin
            sh <= {sh[DATA_BITS-2:0], sd_s};
            if (pos == DATA_BITS) begin
              if (!fcnt[5]) begin
                left <= {sh[DATA_BITS-2:0], sd_s};
              end else begin
                right       <= {sh[DATA_BITS-2:0], sd_s};
                frame_valid <= 1'b1;
              end
            end
          end
        end
      end
    end
  end
endmodule
