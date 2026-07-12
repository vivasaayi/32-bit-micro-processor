// pwm_gen.v - generic glitch-free PWM generator.
//
// Purpose : Standard up-counter/compare PWM. `duty` (and `period`) are
//           latched only at the start of each period, so writes from a bus
//           or control core never glitch the output mid-period.
//           duty >= period gives an always-high output; duty == 0 gives
//           always-low.
// Used by : axo-001-led-bar brightness, axo-009-buzzer tone gating,
//           axa-001-dc-motor drive, axa-008-lowside driver (see
//           boards/io-modules/README.md and boards/actuator-modules/
//           README.md catalogs).
//
// Parameters:
//   WIDTH : counter/compare width in bits (default 16)
//
// Ports:
//   clk          in              system clock
//   rst_n        in              synchronous active-low reset
//   period       in  [WIDTH-1:0] period in clk ticks (values < 1 treated
//                                as 1)
//   duty         in  [WIDTH-1:0] high time in clk ticks, applied at next
//                                period start
//   pwm          out             PWM output
//   period_start out             1-clk pulse on the first tick of each
//                                period
//
`timescale 1ns/1ps
module pwm_gen #(
    parameter WIDTH = 16
) (
    input  wire             clk,
    input  wire             rst_n,
    input  wire [WIDTH-1:0] period,
    input  wire [WIDTH-1:0] duty,
    output wire             pwm,
    output reg              period_start
);
    reg [WIDTH-1:0] cnt;
    reg [WIDTH-1:0] period_q;   // latched at period start
    reg [WIDTH-1:0] duty_q;     // latched at period start

    wire [WIDTH-1:0] period_eff = (period == {WIDTH{1'b0}}) ?
                                  {{(WIDTH-1){1'b0}}, 1'b1} : period;

    always @(posedge clk) begin
        if (!rst_n) begin
            cnt          <= {WIDTH{1'b0}};
            period_q     <= {WIDTH{1'b1}};
            duty_q       <= {WIDTH{1'b0}};
            period_start <= 1'b0;
        end else begin
            if (cnt >= period_q - {{(WIDTH-1){1'b0}}, 1'b1}) begin
                cnt          <= {WIDTH{1'b0}};
                period_q     <= period_eff;   // glitch-free update point
                duty_q       <= duty;
                period_start <= 1'b1;
            end else begin
                cnt          <= cnt + {{(WIDTH-1){1'b0}}, 1'b1};
                period_start <= 1'b0;
            end
        end
    end

    assign pwm = (cnt < duty_q);
endmodule
