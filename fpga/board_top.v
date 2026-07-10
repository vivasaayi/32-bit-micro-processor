// AruviX board top — the COMPLETE bitstream for rev-A (and, meanwhile, a ULX3S).
//
// This is the RTL <-> PCB contract: its port list is exactly the set of FPGA
// signals the board must wire (plus fixed-function JTAG/sysCONFIG pins). It
// instantiates:
//   pll_video   25 MHz osc -> 25 MHz pixel/SoC clock + 125 MHz TMDS shift clock
//   aruvix_soc  the standalone computer (CPU, RAM, UART, timer, SPI, VRAM, PS/2)
//   3x tmds_encoder + hdmi_out -> DVI video on the gpdi pairs
//
// The firmware (AruviOS) and the font are baked into block RAM at synthesis via
// the FIRMWARE / FONT_FILE parameters, so a flashed board boots standalone into
// the AruviOS shell: UART console on the FTDI, HDMI text screen, PS/2 keyboard.
//
// SYNTH/HW ONLY (EHXPLLL + ODDRX1F): everything beneath it is sim-verified by
// the fpga/tb_* suite; this file is verified by nextpnr timing + hardware.

`default_nettype none

module board_top #(
    parameter FIRMWARE  = "aruvios.hex",
    parameter FONT_FILE = "fontrom.hex"
) (
    input  wire       clk_25mhz,    // 25 MHz oscillator
    input  wire       rst_n_btn,    // active-low reset button

    output wire [7:0] led,

    // FTDI channel B = the AruviOS serial console
    output wire       ftdi_rxd,     // FPGA TX -> FTDI RXD (host receives)
    input  wire       ftdi_txd,     // FTDI TXD -> FPGA RX (host transmits)

    // microSD in SPI mode
    output wire       sd_clk,       // SPI SCLK
    output wire       sd_cmd,       // SPI MOSI
    input  wire       sd_d0,        // SPI MISO
    output wire       sd_d3,        // SPI CS_n

    // PS/2 keyboard (on rev-A: a USB-A socket wired PS/2-style, 3.3 V pullups)
    input  wire       ps2_clk,
    input  wire       ps2_dat,

    // DVI/HDMI TMDS pairs: {clock, red, green, blue}
    output wire [3:0] gpdi_dp,
    output wire [3:0] gpdi_dn
);
    // ---- clocks: everything derives from one PLL so the 5:1 gearbox holds
    wire clk_pix, clk_5x, pll_locked;
    pll_video pll (
        .clk_in(clk_25mhz),
        .clk_5x(clk_5x),
        .clk_pix(clk_pix),
        .locked(pll_locked)
    );

    // Hold the SoC in reset until the PLL locks (the SoC adds its own POR).
    wire rst_n_in = rst_n_btn & pll_locked;

    // ---- the computer
    wire        vid_de, vid_hsync, vid_vsync;
    wire [7:0]  vid_red, vid_green, vid_blue;

    aruvix_soc #(
        .CLK_HZ   (25_000_000),
        .BAUD     (115200),
        .FIRMWARE (FIRMWARE),
        .FONT_FILE(FONT_FILE)
    ) soc (
        .clk        (clk_pix),
        .rst_n_btn  (rst_n_in),
        .uart_rx_pin(ftdi_txd),
        .ps2_clk_pin(ps2_clk),
        .ps2_dat_pin(ps2_dat),
        .led        (led),
        .uart_tx_pin(ftdi_rxd),
        .spi_sclk   (sd_clk),
        .spi_mosi   (sd_cmd),
        .spi_miso   (sd_d0),
        .spi_cs_n   (sd_d3),
        .vid_de     (vid_de),
        .vid_hsync  (vid_hsync),
        .vid_vsync  (vid_vsync),
        .vid_red    (vid_red),
        .vid_green  (vid_green),
        .vid_blue   (vid_blue)
    );

    // ---- DVI encode + serialize. Blue carries the syncs (VESA negative).
    wire [9:0] tmds_blue, tmds_green, tmds_red;

    tmds_encoder enc_b (.clk(clk_pix), .rst_n(rst_n_in), .d(vid_blue),
                        .c({~vid_vsync, ~vid_hsync}), .de(vid_de), .tmds(tmds_blue));
    tmds_encoder enc_g (.clk(clk_pix), .rst_n(rst_n_in), .d(vid_green),
                        .c(2'b00), .de(vid_de), .tmds(tmds_green));
    tmds_encoder enc_r (.clk(clk_pix), .rst_n(rst_n_in), .d(vid_red),
                        .c(2'b00), .de(vid_de), .tmds(tmds_red));

    hdmi_out ser (
        .clk_pix(clk_pix), .clk_5x(clk_5x), .rst_n(rst_n_in),
        .tmds_blue(tmds_blue), .tmds_green(tmds_green), .tmds_red(tmds_red),
        .gpdi_dp(gpdi_dp), .gpdi_dn(gpdi_dn)
    );
endmodule

`default_nettype wire
