// Text VRAM: a CPU-writable character buffer that drives the video pipeline.
//
// True dual-clock: the CPU writes character codes on `clk_cpu` (the ~3 MHz core
// clock) while the video side reads on `clk_pix` (25 MHz) to paint the screen.
// The buffer is the clock-domain crossing — for text this is benign (no strict
// coherency; a pixel read racing a write at worst shows the old or new glyph for
// one frame, i.e. no visible tearing at 60 Hz). Contains the 640x480 timing and
// an 8x8 font ROM; emits raw video (de/hsync/vsync + RGB) for the TMDS stage.
//
// MMIO: the CPU writes glyph codes to consecutive addresses (one byte per cell,
// row-major: index = row*COLS + col).

`default_nettype none

module text_vram #(
    parameter integer COLS      = 80,
    parameter integer ROWS      = 60,
    parameter         FONT_FILE = "",
    parameter [23:0]  FG        = 24'hFFFFFF,
    parameter [23:0]  BG        = 24'h000000
) (
    // CPU write port (core clock domain)
    input  wire        clk_cpu,
    input  wire        we,
    input  wire [12:0] waddr,    // character index (0 .. COLS*ROWS-1)
    input  wire [7:0]  wdata,    // glyph code
    input  wire        scroll_we,   // write the hardware-scroll row
    input  wire [7:0]  scroll_wdata,

    // Video port (pixel clock domain)
    input  wire        clk_pix,
    input  wire        rst_n,
    output wire        de,
    output wire        hsync,
    output wire        vsync,
    output wire        frame_start,
    output wire [7:0]  red,
    output wire [7:0]  green,
    output wire [7:0]  blue
);
    // Character buffer — written @clk_cpu, read @clk_pix (dual-clock RAM).
    reg [7:0] textbuf [0:COLS*ROWS-1];
    always @(posedge clk_cpu)
        if (we) textbuf[waddr] <= wdata;

    // Hardware-scroll row: the displayed top line. Scrolling up is just an
    // increment + clearing one line — no data movement, no shadow buffer. Read
    // in the pixel domain; it changes rarely so a metastable frame is invisible.
    reg [7:0] scroll_row;
    always @(posedge clk_cpu or negedge rst_n)
        if (!rst_n)        scroll_row <= 8'd0;
        else if (scroll_we) scroll_row <= scroll_wdata;

    // Font ROM (256 glyphs x 8 rows).
    reg [7:0] fontrom [0:256*8-1];
    initial if (FONT_FILE != "") $readmemh(FONT_FILE, fontrom);

    wire [9:0] hpos, vpos;
    wire       de_t, hs_t, vs_t;
    video_timing timing (
        .clk(clk_pix), .rst_n(rst_n),
        .hpos(hpos), .vpos(vpos),
        .de(de_t), .hsync(hs_t), .vsync(vs_t), .frame_start(frame_start)
    );

    wire [6:0] col = hpos[9:3];
    wire [6:0] row = vpos[9:3];
    wire [2:0] gx  = hpos[2:0];
    wire [2:0] gy  = vpos[2:0];

    // Apply the hardware scroll: physical row = (row + scroll_row) mod ROWS.
    wire [7:0] rowsum   = {1'b0, row} + scroll_row;
    wire [7:0] phys_row = (rowsum >= ROWS[7:0]) ? (rowsum - ROWS[7:0]) : rowsum;

    // ---- 2-stage pixel pipeline. Registered (synchronous) reads let yosys map
    // both memories to block RAM (EBR) instead of LUT RAM, and break the long
    // lookup chain that failed 25 MHz timing in nextpnr. Latency = 2 pixel
    // clocks; de/hsync/vsync are delayed to match, so outputs stay aligned.

    // stage 1: character fetch
    reg [7:0] ch_r;
    reg [2:0] gx_r, gy_r;
    always @(posedge clk_pix) begin
        ch_r <= textbuf[phys_row * COLS + col];
        gx_r <= gx;
        gy_r <= gy;
    end

    // stage 2: font-row fetch
    reg [7:0] frow_r;
    reg [2:0] gx_r2;
    always @(posedge clk_pix) begin
        frow_r <= fontrom[{ch_r, gy_r}];
        gx_r2  <= gx_r;
    end

    wire pixel_on = frow_r[3'd7 - gx_r2];

    // control-signal alignment (2-cycle delay to match the pipeline)
    reg [1:0] de_d, hs_d, vs_d;
    always @(posedge clk_pix or negedge rst_n) begin
        if (!rst_n) begin
            de_d <= 2'b0; hs_d <= 2'b0; vs_d <= 2'b0;
        end else begin
            de_d <= {de_d[0], de_t};
            hs_d <= {hs_d[0], hs_t};
            vs_d <= {vs_d[0], vs_t};
        end
    end
    assign de    = de_d[1];
    assign hsync = hs_d[1];
    assign vsync = vs_d[1];

    wire [23:0] rgb = (de && pixel_on) ? FG : BG;
    assign red   = rgb[23:16];
    assign green = rgb[15:8];
    assign blue  = rgb[7:0];
endmodule

`default_nettype wire
