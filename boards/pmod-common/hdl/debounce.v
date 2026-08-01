// debounce.v - counter-based switch/contact debouncer with edge pulses.
//
// Purpose : Clean a noisy mechanical contact input. The debounced `level`
//           output changes only after the (synchronized) input has been
//           stable for SETTLE_US microseconds. 1-clk `rise`/`fall` pulses
//           accompany each accepted level change.
// Used by : axs-001-buttons, axs-002-hall-reed, axs-004-vibration,
//           axs-026-sound-trigger, axs-039-flow (pulse inputs) - see
//           boards/sensor-modules/README.md catalog.
//
// Parameters:
//   CLK_HZ    : system clock frequency in Hz            (default 25_000_000)
//   SETTLE_US : required stable time in microseconds    (default 5000)
//
// Ports:
//   clk       in   system clock
//   rst_n     in   synchronous active-low reset
//   noisy_in  in   asynchronous noisy contact input (2-FF synchronized here)
//   level     out  debounced level
//   rise      out  1-clk pulse on accepted 0->1 change
//   fall      out  1-clk pulse on accepted 1->0 change
//
`timescale 1ns/1ps
module debounce #(
    parameter CLK_HZ    = 25_000_000,
    parameter SETTLE_US = 5000
) (
    input  wire clk,
    input  wire rst_n,
    input  wire noisy_in,
    output reg  level,
    output reg  rise,
    output reg  fall
);
    // Ticks the input must stay stable before the level is accepted.
    localparam integer SETTLE_TICKS = (CLK_HZ / 1_000_000) * SETTLE_US;

    // 2-FF synchronizer for the asynchronous input.
    reg sync0, sync1;
    always @(posedge clk) begin
        if (!rst_n) begin
            sync0 <= 1'b0;
            sync1 <= 1'b0;
        end else begin
            sync0 <= noisy_in;
            sync1 <= sync0;
        end
    end

    reg [31:0] cnt;

    always @(posedge clk) begin
        if (!rst_n) begin
            level <= 1'b0;
            rise  <= 1'b0;
            fall  <= 1'b0;
            cnt   <= 32'd0;
        end else begin
            rise <= 1'b0;
            fall <= 1'b0;
            if (sync1 == level) begin
                cnt <= 32'd0;                    // input agrees: restart timer
            end else if (cnt >= SETTLE_TICKS - 1) begin
                level <= sync1;                  // stable long enough: accept
                rise  <=  sync1;
                fall  <= ~sync1;
                cnt   <= 32'd0;
            end else begin
                cnt <= cnt + 32'd1;
            end
        end
    end
endmodule
