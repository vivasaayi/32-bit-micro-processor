// DVI/HDMI output serializer for the ECP5 (ULX3S `gpdi` pins) — SYNTH/HARDWARE
// ONLY. It instantiates the ECP5 `ODDRX1F` DDR output primitive, which plain
// iverilog can't simulate; the encoder + timing that FEED it are sim-verified
// (fpga/tb_tmds.v, fpga/tb_video_timing.v, fpga/tb_text_video.v).
//
// Gearbox: each channel's 10-bit TMDS symbol is shifted out 2 bits per `clk_5x`
// cycle (DDR: D0 on the rising edge, D1 on the falling), so 5 cycles emit all 10
// bits — hence clk_5x = 5 x pixel clock (both from the same PLL, phase-aligned).
// The fourth "channel" carries the TMDS bit-clock (a 10-bit 11111_00000 pattern).
// Each pin is driven differentially (dp and an inverted dn) for the gpdi pair.

`default_nettype none

module hdmi_out (
    input  wire       clk_pix,   // pixel clock (unused directly; kept for clarity)
    input  wire       clk_5x,    // 5x pixel clock (DDR shift clock)
    input  wire       rst_n,
    input  wire [9:0] tmds_blue, // channel 0 (also carries hsync/vsync control)
    input  wire [9:0] tmds_green,// channel 1
    input  wire [9:0] tmds_red,  // channel 2
    output wire [3:0] gpdi_dp,   // {clock, red, green, blue}
    output wire [3:0] gpdi_dn
);
    // 5-phase gearbox counter (one full symbol per 5 clk_5x cycles).
    reg [2:0] phase;
    always @(posedge clk_5x or negedge rst_n)
        if (!rst_n) phase <= 3'd0;
        else        phase <= (phase == 3'd4) ? 3'd0 : (phase + 3'd1);

    wire [9:0] sym [0:3];
    assign sym[0] = tmds_blue;
    assign sym[1] = tmds_green;
    assign sym[2] = tmds_red;
    assign sym[3] = 10'b1111100000;   // TMDS bit clock (bit0 sent first)

    genvar ch;
    generate
        for (ch = 0; ch < 4; ch = ch + 1) begin : channel
            reg [9:0] sh;
            always @(posedge clk_5x or negedge rst_n) begin
                if (!rst_n)            sh <= 10'd0;
                else if (phase == 3'd0) sh <= sym[ch];         // load a fresh symbol
                else                    sh <= {2'b00, sh[9:2]}; // shift out 2 bits/cycle
            end

            // DDR out: sh[0] on the rising edge, sh[1] on the falling edge.
            ODDRX1F oddr_p (.D0(sh[0]),  .D1(sh[1]),  .SCLK(clk_5x), .RST(1'b0), .Q(gpdi_dp[ch]));
            ODDRX1F oddr_n (.D0(~sh[0]), .D1(~sh[1]), .SCLK(clk_5x), .RST(1'b0), .Q(gpdi_dn[ch]));
        end
    endgenerate
endmodule

`default_nettype wire
