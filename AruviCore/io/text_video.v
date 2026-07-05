// Text-mode video: a character-cell pixel source for the DVI pipeline.
//
// Combines `video_timing` with an 80x60 text buffer and an 8x8 font ROM to
// produce an RGB pixel stream (plus de/hsync/vsync). For each active pixel it
// finds the character cell (hpos/8, vpos/8), reads the glyph code from the text
// buffer, looks up the font row, and emits foreground or background colour for
// that bit. A full 640x480 bitmap framebuffer is ~300 KB (too big for the 128 KB
// SoC RAM); a 4.8 KB text buffer + 2 KB font is the compact, useful alternative.
//
// The text buffer and font ROM initialise from hex files (so a testbench or the
// bitstream can preload them); wiring the text buffer to the CPU bus (so AruviOS
// can write characters) is the next integration step.
//
// NOTE: the buffer/font lookups are combinational here for clarity. At a real
// 25 MHz pixel clock this is fine on the ECP5; if timing is tight, register the
// two lookups and delay de/hsync/vsync by the matching number of clocks.

`default_nettype none

module text_video #(
    parameter integer COLS      = 80,
    parameter integer ROWS      = 60,
    parameter         TEXT_FILE = "",
    parameter         FONT_FILE = "",
    parameter [23:0]  FG        = 24'hFFFFFF,   // foreground colour (RGB)
    parameter [23:0]  BG        = 24'h000000    // background colour
) (
    input  wire       clk,
    input  wire       rst_n,
    output wire       de,
    output wire       hsync,
    output wire       vsync,
    output wire       frame_start,
    output wire [7:0] red,
    output wire [7:0] green,
    output wire [7:0] blue
);
    wire [9:0] hpos, vpos;

    video_timing timing (
        .clk(clk), .rst_n(rst_n),
        .hpos(hpos), .vpos(vpos),
        .de(de), .hsync(hsync), .vsync(vsync), .frame_start(frame_start)
    );

    // Text buffer: one byte (glyph code) per cell, row-major.
    reg [7:0] textbuf [0:COLS*ROWS-1];
    // Font ROM: 256 glyphs x 8 rows, MSB = leftmost pixel.
    reg [7:0] fontrom [0:256*8-1];
    initial begin
        if (TEXT_FILE != "") $readmemh(TEXT_FILE, textbuf);
        if (FONT_FILE != "") $readmemh(FONT_FILE, fontrom);
    end

    // Cell + glyph-pixel indices (8x8 cells).
    wire [6:0] col   = hpos[9:3];   // hpos / 8
    wire [6:0] row   = vpos[9:3];   // vpos / 8
    wire [2:0] gx    = hpos[2:0];
    wire [2:0] gy    = vpos[2:0];

    wire [7:0] ch        = textbuf[row * COLS + col];
    wire [7:0] font_row  = fontrom[{ch, gy}];        // ch*8 + gy
    wire       pixel_on  = font_row[3'd7 - gx];      // MSB = leftmost

    wire [23:0] rgb = (de && pixel_on) ? FG : BG;
    assign red   = rgb[23:16];
    assign green = rgb[15:8];
    assign blue  = rgb[7:0];
endmodule

`default_nettype wire
