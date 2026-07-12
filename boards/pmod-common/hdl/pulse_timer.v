// pulse_timer.v - ultrasonic ranger trigger/echo pulse-width timer.
//
// Purpose : Drive an HC-SR04-style ultrasonic module: on `start`, emit a
//           TRIG_US trigger pulse, then wait for the echo line to rise and
//           fall, reporting the echo high time in clk ticks. If the whole
//           measurement exceeds TIMEOUT_MS the cycle aborts with the
//           `timeout` flag set.
// Used by : axs-021-ultrasonic (see boards/sensor-modules/README.md
//           catalog); reusable for any trigger/pulse-width sensor.
//
// Parameters:
//   CLK_HZ     : system clock frequency in Hz           (default 25_000_000)
//   TRIG_US    : trigger pulse width in microseconds    (default 10)
//   TIMEOUT_MS : abort limit in milliseconds            (default 30)
//
// Ports:
//   clk         in         system clock
//   rst_n       in         synchronous active-low reset
//   start       in         1-clk pulse: begin a measurement (ignored if busy)
//   trig        out        trigger output to the sensor
//   echo        in         asynchronous echo input (2-FF synchronized here)
//   busy        out        high while a measurement is in progress
//   done        out        1-clk pulse at end of cycle (success or timeout)
//   width_ticks out [31:0] echo high time in clk ticks (valid when done,
//                          !timeout)
//   timeout     out        sticky flag: last cycle timed out (cleared on
//                          next start)
//
`timescale 1ns/1ps
module pulse_timer #(
    parameter CLK_HZ     = 25_000_000,
    parameter TRIG_US    = 10,
    parameter TIMEOUT_MS = 30
) (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        start,
    output reg         trig,
    input  wire        echo,
    output wire        busy,
    output reg         done,
    output reg  [31:0] width_ticks,
    output reg         timeout
);
    localparam integer TRIG_TICKS    = (CLK_HZ / 1_000_000) * TRIG_US;
    localparam integer TIMEOUT_TICKS = (CLK_HZ / 1_000) * TIMEOUT_MS;

    localparam [1:0] S_IDLE = 2'd0,
                     S_TRIG = 2'd1,
                     S_WAIT = 2'd2,   // waiting for echo rising edge
                     S_HIGH = 2'd3;   // measuring echo high time

    reg [1:0]  state;
    reg [31:0] cnt;      // multi-purpose: trig width / echo width counter
    reg [31:0] guard;    // timeout counter (whole measurement)

    // 2-FF synchronizer for the asynchronous echo input.
    reg echo_s0, echo_s1;
    always @(posedge clk) begin
        if (!rst_n) begin
            echo_s0 <= 1'b0;
            echo_s1 <= 1'b0;
        end else begin
            echo_s0 <= echo;
            echo_s1 <= echo_s0;
        end
    end

    assign busy = (state != S_IDLE);

    always @(posedge clk) begin
        if (!rst_n) begin
            state       <= S_IDLE;
            trig        <= 1'b0;
            done        <= 1'b0;
            timeout     <= 1'b0;
            width_ticks <= 32'd0;
            cnt         <= 32'd0;
            guard       <= 32'd0;
        end else begin
            done <= 1'b0;
            case (state)
                S_IDLE: begin
                    trig <= 1'b0;
                    if (start) begin
                        state   <= S_TRIG;
                        trig    <= 1'b1;
                        timeout <= 1'b0;
                        cnt     <= 32'd0;
                        guard   <= 32'd0;
                    end
                end
                S_TRIG: begin
                    guard <= guard + 32'd1;
                    if (cnt >= TRIG_TICKS - 1) begin
                        trig  <= 1'b0;
                        state <= S_WAIT;
                        cnt   <= 32'd0;
                    end else begin
                        cnt <= cnt + 32'd1;
                    end
                end
                S_WAIT: begin
                    guard <= guard + 32'd1;
                    if (echo_s1) begin
                        state <= S_HIGH;
                        cnt   <= 32'd1;          // this cycle echo is high
                    end else if (guard >= TIMEOUT_TICKS - 1) begin
                        state   <= S_IDLE;
                        timeout <= 1'b1;
                        done    <= 1'b1;
                    end
                end
                S_HIGH: begin
                    guard <= guard + 32'd1;
                    if (!echo_s1) begin
                        state       <= S_IDLE;
                        width_ticks <= cnt;
                        done        <= 1'b1;
                    end else if (guard >= TIMEOUT_TICKS - 1) begin
                        state   <= S_IDLE;
                        timeout <= 1'b1;
                        done    <= 1'b1;
                    end else begin
                        cnt <= cnt + 32'd1;
                    end
                end
                default: state <= S_IDLE;
            endcase
        end
    end
endmodule
