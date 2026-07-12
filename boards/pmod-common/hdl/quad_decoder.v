// quad_decoder.v - 4x quadrature (incremental encoder) decoder with
//                  glitch filter.
//
// Purpose : Decode an A/B quadrature pair into a signed position counter,
//           direction flag and step pulse. Full 4x decode: every valid
//           Gray-code transition of {a,b} is one count. Each synchronized
//           input state must be stable for GLITCH_TICKS clocks before it is
//           accepted (runt/glitch rejection); invalid double-step
//           transitions (both lines changing at once) are ignored and do
//           not corrupt the position.
// Used by : axs-005-encoder (sensor-modules catalog), axa-003-encoder
//           motor feedback (actuator-modules catalog).
//
// Parameters:
//   GLITCH_TICKS : clocks a new {a,b} state must persist   (default 4)
//   WIDTH        : position counter width in bits          (default 16)
//
// Ports:
//   clk       in                system clock
//   rst_n     in                synchronous active-low reset
//   a, b      in                asynchronous quadrature inputs (2-FF
//                               synchronized here)
//   position  out [WIDTH-1:0]   signed accumulated count (wraps)
//   dir       out               direction of the last accepted step
//                               (1 = counting up / CW)
//   step      out               1-clk pulse per accepted count
//
`timescale 1ns/1ps
module quad_decoder #(
    parameter GLITCH_TICKS = 4,
    parameter WIDTH        = 16
) (
    input  wire                    clk,
    input  wire                    rst_n,
    input  wire                    a,
    input  wire                    b,
    output reg signed [WIDTH-1:0]  position,
    output reg                     dir,
    output reg                     step
);
    // 2-FF synchronizers.
    reg a_s0, a_s1, b_s0, b_s1;
    always @(posedge clk) begin
        if (!rst_n) begin
            a_s0 <= 1'b0; a_s1 <= 1'b0;
            b_s0 <= 1'b0; b_s1 <= 1'b0;
        end else begin
            a_s0 <= a; a_s1 <= a_s0;
            b_s0 <= b; b_s1 <= b_s0;
        end
    end

    wire [1:0] raw = {a_s1, b_s1};

    // Glitch filter: `raw` must hold a new value GLITCH_TICKS clocks in a
    // row before it becomes the filtered state `filt`.
    reg [1:0]  filt;
    reg [1:0]  cand;
    reg [15:0] stable_cnt;

    // Valid single-step Gray transitions on {a,b}; CW = 00->10->11->01->00.
    wire       up   = (filt == 2'b00 && raw == 2'b10) ||
                      (filt == 2'b10 && raw == 2'b11) ||
                      (filt == 2'b11 && raw == 2'b01) ||
                      (filt == 2'b01 && raw == 2'b00);
    wire       down = (filt == 2'b00 && raw == 2'b01) ||
                      (filt == 2'b01 && raw == 2'b11) ||
                      (filt == 2'b11 && raw == 2'b10) ||
                      (filt == 2'b10 && raw == 2'b00);

    always @(posedge clk) begin
        if (!rst_n) begin
            filt       <= 2'b00;
            cand       <= 2'b00;
            stable_cnt <= 16'd0;
            position   <= {WIDTH{1'b0}};
            dir        <= 1'b0;
            step       <= 1'b0;
        end else begin
            step <= 1'b0;
            if (raw == filt) begin
                cand       <= filt;
                stable_cnt <= 16'd0;
            end else if (raw != cand) begin
                cand       <= raw;              // new candidate: restart
                stable_cnt <= 16'd1;
            end else if (stable_cnt >= GLITCH_TICKS[15:0]) begin
                filt       <= raw;              // accepted state change
                stable_cnt <= 16'd0;
                if (up) begin
                    position <= position + {{(WIDTH-1){1'b0}}, 1'b1};
                    dir      <= 1'b1;
                    step     <= 1'b1;
                end else if (down) begin
                    position <= position - {{(WIDTH-1){1'b0}}, 1'b1};
                    dir      <= 1'b0;
                    step     <= 1'b1;
                end
                // else: invalid double transition - state tracked, no count
            end else begin
                stable_cnt <= stable_cnt + 16'd1;
            end
        end
    end
endmodule
