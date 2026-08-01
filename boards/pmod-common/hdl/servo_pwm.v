// servo_pwm.v - 50 Hz hobby-servo PWM generator.
//
// Purpose : Generate a standard RC-servo control signal: 20 ms frame,
//           pulse width 1.0 ms..2.0 ms mapped linearly from the 8-bit
//           `pos` input (0 -> 1.0 ms, 255 -> 2.0 ms). The position is
//           latched at each frame start, so pulse widths are glitch-free.
//           Note: with the linear 0..255 -> 0..1 ms map, pos=128 gives
//           1.0 ms + 128/255 ms = 1.50196 ms (the exact midpoint 1.5 ms is
//           not representable on this scale).
// Used by : axa-005-servo-bank (see boards/actuator-modules/README.md
//           catalog).
//
// Parameters:
//   CLK_HZ : system clock frequency in Hz (default 25_000_000)
//
// Ports:
//   clk    in        system clock
//   rst_n  in        synchronous active-low reset
//   pos    in  [7:0] servo position, 0..255 -> 1.0..2.0 ms
//   pwm    out       servo pulse output
//
`timescale 1ns/1ps
module servo_pwm #(
    parameter CLK_HZ = 25_000_000
) (
    input  wire       clk,
    input  wire       rst_n,
    input  wire [7:0] pos,
    output wire       pwm
);
    localparam integer FRAME_TICKS = CLK_HZ / 50;         // 20 ms
    localparam integer MIN_TICKS   = CLK_HZ / 1000;       // 1.0 ms
    localparam integer RANGE_TICKS = CLK_HZ / 1000;       // +1.0 ms span

    reg [31:0] cnt;
    reg [31:0] width_q;   // latched pulse width for the current frame

    // pos * RANGE / 255, rounded to nearest tick. RANGE_TICKS fits easily
    // in 24 bits for any sane CLK_HZ, so the product fits in 32 bits.
    wire [31:0] scaled  = (pos * RANGE_TICKS + 32'd127) / 32'd255;
    wire [31:0] width_c = MIN_TICKS + scaled;

    always @(posedge clk) begin
        if (!rst_n) begin
            cnt     <= 32'd0;
            width_q <= MIN_TICKS;
        end else if (cnt >= FRAME_TICKS - 1) begin
            cnt     <= 32'd0;
            width_q <= width_c;      // latch position at frame start
        end else begin
            cnt <= cnt + 32'd1;
        end
    end

    assign pwm = (cnt < width_q);
endmodule
