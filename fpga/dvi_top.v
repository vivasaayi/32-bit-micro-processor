// DVI/HDMI video subsystem top: text-mode pixel source -> 3x TMDS encode ->
// ECP5 serializer -> gpdi pins. SYNTH/HARDWARE ONLY (pulls in hdmi_out's ECP5
// ODDRX1F). The pieces upstream of the serializer are all sim-verified.
//
// Clocking: clk_pix (25 MHz for 640x480@60) and clk_5x (125 MHz) come from an
// EHXPLLL on the board top (kept external here so this stays generic). DVI puts
// the hsync/vsync control on the blue channel; green/red send null control
// during blanking.
//
// Sync polarity note: video_timing emits ACTIVE-HIGH sync; VESA 640x480 is
// negative, so real hardware feeds ~hsync/~vsync into the control bits (done
// below). Swap if a monitor prefers positive sync.

`default_nettype none

module dvi_top #(
    parameter TEXT_FILE = "textbuf.hex",
    parameter FONT_FILE = "fontrom.hex"
) (
    input  wire       clk_pix,
    input  wire       clk_5x,
    input  wire       rst_n,
    output wire [3:0] gpdi_dp,
    output wire [3:0] gpdi_dn
);
    wire       de, hsync, vsync;
    wire [7:0] red, green, blue;

    text_video #(.TEXT_FILE(TEXT_FILE), .FONT_FILE(FONT_FILE)) pixels (
        .clk(clk_pix), .rst_n(rst_n),
        .de(de), .hsync(hsync), .vsync(vsync), .frame_start(),
        .red(red), .green(green), .blue(blue)
    );

    wire [9:0] tmds_blue, tmds_green, tmds_red;

    // Blue channel carries the sync control during blanking (VESA negative).
    tmds_encoder enc_b (.clk(clk_pix), .rst_n(rst_n), .d(blue),
                        .c({~vsync, ~hsync}), .de(de), .tmds(tmds_blue));
    tmds_encoder enc_g (.clk(clk_pix), .rst_n(rst_n), .d(green),
                        .c(2'b00), .de(de), .tmds(tmds_green));
    tmds_encoder enc_r (.clk(clk_pix), .rst_n(rst_n), .d(red),
                        .c(2'b00), .de(de), .tmds(tmds_red));

    hdmi_out ser (
        .clk_pix(clk_pix), .clk_5x(clk_5x), .rst_n(rst_n),
        .tmds_blue(tmds_blue), .tmds_green(tmds_green), .tmds_red(tmds_red),
        .gpdi_dp(gpdi_dp), .gpdi_dn(gpdi_dn)
    );
endmodule

`default_nettype wire
