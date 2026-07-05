// Video timing generator — VESA 640x480@60 by default (25.175 MHz pixel clock;
// the SoC's 25 MHz is within tolerance for most monitors).
//
// Produces the raster scan: horizontal/vertical counters, a data-enable (`de`)
// marking the active 640x480 region, and horizontal/vertical sync pulses. Sync
// outputs are ACTIVE HIGH here (1 during the sync interval); VESA 640x480 uses
// NEGATIVE polarity, so a top-level integrator drives the actual sync low during
// the pulse (or feeds ~hsync/~vsync into the TMDS control bits).
//
// `hpos`/`vpos` are the pixel coordinates, valid when `de` is high, so a pixel
// source (framebuffer, pattern, text) can look up the colour for (hpos,vpos).

`default_nettype none

module video_timing #(
    // Horizontal (pixels)
    parameter integer H_ACTIVE = 640,
    parameter integer H_FRONT  = 16,
    parameter integer H_SYNC   = 96,
    parameter integer H_BACK   = 48,
    // Vertical (lines)
    parameter integer V_ACTIVE = 480,
    parameter integer V_FRONT  = 10,
    parameter integer V_SYNC   = 2,
    parameter integer V_BACK   = 33
) (
    input  wire       clk,       // pixel clock
    input  wire       rst_n,
    output reg  [9:0] hpos,      // 0 .. H_ACTIVE-1 during active video
    output reg  [9:0] vpos,      // 0 .. V_ACTIVE-1 during active video
    output wire       de,        // data enable (active-video region)
    output wire       hsync,     // active-high sync pulse
    output wire       vsync,     // active-high sync pulse
    output wire       frame_start // 1 for the first pixel of each frame
);
    localparam integer H_TOTAL = H_ACTIVE + H_FRONT + H_SYNC + H_BACK; // 800
    localparam integer V_TOTAL = V_ACTIVE + V_FRONT + V_SYNC + V_BACK; // 525

    reg [9:0] hcnt, vcnt;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            hcnt <= 10'd0;
            vcnt <= 10'd0;
        end else if (hcnt == H_TOTAL - 1) begin
            hcnt <= 10'd0;
            vcnt <= (vcnt == V_TOTAL - 1) ? 10'd0 : (vcnt + 10'd1);
        end else begin
            hcnt <= hcnt + 10'd1;
        end
    end

    wire h_active = (hcnt < H_ACTIVE);
    wire v_active = (vcnt < V_ACTIVE);
    assign de     = h_active & v_active;

    // sync intervals (after the front porch)
    assign hsync = (hcnt >= H_ACTIVE + H_FRONT) && (hcnt < H_ACTIVE + H_FRONT + H_SYNC);
    assign vsync = (vcnt >= V_ACTIVE + V_FRONT) && (vcnt < V_ACTIVE + V_FRONT + V_SYNC);

    assign frame_start = (hcnt == 10'd0) && (vcnt == 10'd0);

    // Expose active-region pixel coordinates (0-based).
    always @(*) begin
        hpos = h_active ? hcnt : 10'd0;
        vpos = v_active ? vcnt : 10'd0;
    end
endmodule

`default_nettype wire
