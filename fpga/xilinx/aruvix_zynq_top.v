// AruviX SoC top for PYNQ-Z1/Z2 (Zynq xc7z020clg400-1) — first Xilinx bring-up.
//
// Minimal, PL-only target: the vendor-neutral aruvix_soc (CPU + RAM + UART +
// GPIO/LEDs + timer + SPI + text-VRAM + PS/2) clocked at 25 MHz from the board's
// 125 MHz PL clock via MMCM. LEDs -> the 4 board LEDs; UART TX -> a PMOD pin (the
// Zynq's USB-UART goes to the PS, not the PL, so we bring the AruviOS console out
// on a PMOD for a USB-serial dongle). HDMI/keyboard/SD are deferred (they need
// the ECP5-primitive swaps and more pins); this proves the SoC on Xilinx silicon.
//
// Firmware is baked into BRAM via the FIRMWARE parameter (set by the TCL build).

`default_nettype none

module aruvix_zynq_top #(
    parameter FIRMWARE  = "firmware.hex",
    parameter FONT_FILE = ""            // no video on this minimal target
) (
    input  wire       clk_125,     // PL 125 MHz oscillator (H16)
    input  wire       btn_reset,    // BTN0 — active HIGH (PYNQ buttons idle low)
    output wire [3:0] led,          // LD0..LD3
    output wire       uart_tx,      // -> PMOD pin (USB-serial dongle)
    input  wire       uart_rx       // <- PMOD pin (idle high; tie in XDC pullup)
);
    wire clk_25, locked;
    clkgen_25 clkgen (.clk_125(clk_125), .clk_25(clk_25), .locked(locked));

    // Hold reset until the MMCM locks; BTN0 is a user reset (active high).
    wire rst_n = locked & ~btn_reset;

    wire [7:0] led8;
    // unused SoC I/O on this minimal target
    wire       vid_de, vid_hsync, vid_vsync;
    wire [7:0] vid_red, vid_green, vid_blue;
    wire       spi_sclk, spi_mosi, spi_cs_n;

    aruvix_soc #(
        .CLK_HZ   (25_000_000),
        .BAUD     (115200),
        .FIRMWARE (FIRMWARE),
        .FONT_FILE(FONT_FILE)
    ) soc (
        .clk        (clk_25),
        .rst_n_btn  (rst_n),
        .uart_rx_pin(uart_rx),
        .ps2_clk_pin(1'b1),
        .ps2_dat_pin(1'b1),
        .led        (led8),
        .uart_tx_pin(uart_tx),
        .spi_sclk   (spi_sclk),
        .spi_mosi   (spi_mosi),
        .spi_miso   (1'b1),
        .spi_cs_n   (spi_cs_n),
        .vid_de     (vid_de),
        .vid_hsync  (vid_hsync),
        .vid_vsync  (vid_vsync),
        .vid_red    (vid_red),
        .vid_green  (vid_green),
        .vid_blue   (vid_blue)
    );

    assign led = led8[3:0];   // low nibble -> the 4 board LEDs
endmodule

`default_nettype wire
