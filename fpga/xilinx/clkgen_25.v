// Clock generator for the AruviX SoC on Xilinx 7-series (Zynq) — the
// portability counterpart of fpga/pll_video.v's ECP5 EHXPLLL.
//
// PYNQ-Z1/Z2 give a 125 MHz PL clock; the SoC wants 25 MHz (its core runs at
// clk/8 ~= 3.125 MHz, matched to the single-cycle RV32M divide's timing). This
// uses MMCME2_BASE (the 7-series MMCM) to make 25 MHz from 125 MHz — the exact
// same job the EHXPLLL does on the ECP5, different primitive. VCO = 125 * 8 =
// 1000 MHz (in the 600-1200 MHz range), /40 -> 25 MHz.
//
// Vivado/hardware only (UNISIM primitive; not iverilog-simulable — like EHXPLLL).

`default_nettype none

module clkgen_25 (
    input  wire clk_125,
    output wire clk_25,
    output wire locked
);
    wire clk_fb, clk_25_unbuf;

    MMCME2_BASE #(
        .CLKIN1_PERIOD   (8.0),      // 125 MHz
        .CLKFBOUT_MULT_F (8.0),      // VCO = 125 * 8 = 1000 MHz
        .DIVCLK_DIVIDE   (1),
        .CLKOUT0_DIVIDE_F(40.0),     // 1000 / 40 = 25 MHz
        .CLKOUT0_DUTY_CYCLE(0.5)
    ) mmcm (
        .CLKIN1  (clk_125),
        .CLKFBIN (clk_fb),
        .CLKFBOUT(clk_fb),
        .CLKOUT0 (clk_25_unbuf),
        .LOCKED  (locked),
        .RST     (1'b0),
        .PWRDWN  (1'b0),
        .CLKOUT0B(), .CLKOUT1(), .CLKOUT1B(), .CLKOUT2(), .CLKOUT2B(),
        .CLKOUT3(), .CLKOUT3B(), .CLKOUT4(), .CLKOUT5(), .CLKOUT6(),
        .CLKFBOUTB()
    );

    // Global clock buffer — the 25 MHz must go on a clock network.
    BUFG bufg_25 (.I(clk_25_unbuf), .O(clk_25));
endmodule

`default_nettype wire
