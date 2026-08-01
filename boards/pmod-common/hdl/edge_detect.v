// edge_detect.v - rising/falling/toggle pulse generator for a clean signal.
//
// Purpose : Emit 1-clk pulses on the rising edge, falling edge, and any
//           toggle of a signal that is already clean and synchronous to
//           `clk` (e.g. the `level` output of debounce.v, or an internal
//           status flag). No synchronizer inside: the input is by contract
//           already in the clk domain.
// Used by : axs-001-buttons, axs-003-pir, axs-022-ir-reflective,
//           axs-026-sound-trigger and any core needing event pulses - see
//           boards/sensor-modules/README.md catalog.
//
// Parameters: none.
//
// Ports:
//   clk     in   system clock
//   rst_n   in   synchronous active-low reset
//   sig     in   clean, clk-synchronous input signal
//   rise    out  1-clk pulse when sig goes 0->1
//   fall    out  1-clk pulse when sig goes 1->0
//   toggle  out  1-clk pulse on any change of sig
//
`timescale 1ns/1ps
module edge_detect (
    input  wire clk,
    input  wire rst_n,
    input  wire sig,
    output wire rise,
    output wire fall,
    output wire toggle
);
    reg prev;

    always @(posedge clk) begin
        if (!rst_n)
            prev <= 1'b0;
        else
            prev <= sig;
    end

    assign rise   =  sig & ~prev;
    assign fall   = ~sig &  prev;
    assign toggle =  sig ^  prev;
endmodule
