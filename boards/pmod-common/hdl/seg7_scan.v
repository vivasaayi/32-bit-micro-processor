// seg7_scan.v - multiplexed 7-segment display scanner with hex decoder.
//
// Purpose : Time-multiplex a DIGITS-digit common-anode/cathode 7-segment
//           display. Each digit's 4-bit hex nibble is decoded internally.
//           Exactly one digit enable is active at a time; between digit
//           switches the display is blanked for one full digit interval
//           (all enables off) to prevent ghosting. Full-display refresh
//           rate is REFRESH_HZ (each digit is lit REFRESH_HZ times per
//           second).
// Used by : axo-002-7seg dual-PMOD display module (see
//           boards/io-modules/README.md catalog).
//
// Parameters:
//   DIGITS     : number of digits                      (default 4)
//   CLK_HZ     : system clock frequency in Hz          (default 25_000_000)
//   REFRESH_HZ : full-display refresh rate in Hz       (default 250)
//
// Ports:
//   clk    in                  system clock
//   rst_n  in                  synchronous active-low reset
//   value  in  [DIGITS*4-1:0]  hex nibbles, digit i = value[i*4 +: 4]
//   dp     in  [DIGITS-1:0]    per-digit decimal point enable
//   blank  in  [DIGITS-1:0]    per-digit blanking (digit stays off)
//   seg_n  out [7:0]           active-low segments, bit0=a .. bit6=g,
//                              bit7=dp
//   dig_n  out [DIGITS-1:0]    active-low digit enables (one-hot low, or
//                              all high during blanking intervals)
//
`timescale 1ns/1ps
module seg7_scan #(
    parameter DIGITS     = 4,
    parameter CLK_HZ     = 25_000_000,
    parameter REFRESH_HZ = 250
) (
    input  wire                 clk,
    input  wire                 rst_n,
    input  wire [DIGITS*4-1:0]  value,
    input  wire [DIGITS-1:0]    dp,
    input  wire [DIGITS-1:0]    blank,
    output reg  [7:0]           seg_n,
    output reg  [DIGITS-1:0]    dig_n
);
    // Each refresh has DIGITS active phases + DIGITS blanking phases.
    localparam integer PHASE_TICKS = CLK_HZ / (REFRESH_HZ * DIGITS * 2);

    reg [31:0] tick;
    reg [7:0]  digit_idx;   // current digit 0..DIGITS-1
    reg        blanking;    // 1 = in the blank interval after a digit

    wire [3:0] nibble = value[digit_idx*4 +: 4];

    // Hex to 7-segment, active-high {g,f,e,d,c,b,a}.
    reg [6:0] seg7;
    always @(*) begin
        case (nibble)
            4'h0: seg7 = 7'h3F;
            4'h1: seg7 = 7'h06;
            4'h2: seg7 = 7'h5B;
            4'h3: seg7 = 7'h4F;
            4'h4: seg7 = 7'h66;
            4'h5: seg7 = 7'h6D;
            4'h6: seg7 = 7'h7D;
            4'h7: seg7 = 7'h07;
            4'h8: seg7 = 7'h7F;
            4'h9: seg7 = 7'h6F;
            4'hA: seg7 = 7'h77;
            4'hB: seg7 = 7'h7C;
            4'hC: seg7 = 7'h39;
            4'hD: seg7 = 7'h5E;
            4'hE: seg7 = 7'h79;
            4'hF: seg7 = 7'h71;
            default: seg7 = 7'h00;
        endcase
    end

    wire digit_on = ~blanking & ~blank[digit_idx];

    always @(posedge clk) begin
        if (!rst_n) begin
            tick      <= 32'd0;
            digit_idx <= DIGITS - 1;    // so the first active phase is digit 0
            blanking  <= 1'b1;          // start blanked
            seg_n     <= 8'hFF;
            dig_n     <= {DIGITS{1'b1}};
        end else begin
            if (tick >= PHASE_TICKS - 1) begin
                tick <= 32'd0;
                if (blanking) begin
                    blanking  <= 1'b0;  // enter next digit's active phase
                    digit_idx <= (digit_idx == DIGITS - 1) ? 8'd0
                                                           : digit_idx + 8'd1;
                end else begin
                    blanking <= 1'b1;   // enter inter-digit blank phase
                end
            end else begin
                tick <= tick + 32'd1;
            end

            // Registered outputs (no combinational glitches off-chip).
            if (digit_on) begin
                seg_n <= ~{dp[digit_idx], seg7};
                dig_n <= ~({{(DIGITS-1){1'b0}}, 1'b1} << digit_idx);
            end else begin
                seg_n <= 8'hFF;
                dig_n <= {DIGITS{1'b1}};
            end
        end
    end
endmodule
