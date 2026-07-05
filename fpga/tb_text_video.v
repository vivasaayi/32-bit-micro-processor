// Text-mode video test: preload the text buffer + font, run the top of a frame,
// and (1) render the top-left region as ASCII art so the text is visibly correct,
// (2) rigorously check every emitted pixel against an independent font lookup.
//
//   iverilog -g2012 -o txv.vvp fpga/tb_text_video.v \
//        AruviCore/io/text_video.v AruviCore/io/video_timing.v
//   vvp txv.vvp

`timescale 1ns/1ps

module tb_text_video;
    reg clk = 0, rst_n = 0;
    wire de, hsync, vsync, frame_start;
    wire [7:0] red, green, blue;

    localparam integer COLS = 80;

    text_video #(
        .COLS(COLS), .ROWS(60),
        .TEXT_FILE("fpga/textbuf.hex"),
        .FONT_FILE("fpga/fontrom.hex")
    ) dut (
        .clk(clk), .rst_n(rst_n),
        .de(de), .hsync(hsync), .vsync(vsync), .frame_start(frame_start),
        .red(red), .green(green), .blue(blue)
    );

    always #5 clk = ~clk;

    // independent copies of the font + text for checking
    reg [7:0] fontchk [0:256*8-1];
    reg [7:0] textchk [0:COLS*60-1];

    localparam integer RGN_W = 96;   // 12 char columns
    localparam integer RGN_H = 24;   // 3 char rows
    reg cap [0:RGN_H-1][0:RGN_W-1];

    integer x, y, errors, gx, gy;
    reg [7:0] ch, frow;
    reg expbit;

    initial begin
        $readmemh("fpga/fontrom.hex", fontchk);
        $readmemh("fpga/textbuf.hex", textchk);
        errors = 0;

        rst_n = 0;
        repeat (4) @(posedge clk);
        rst_n = 1;

        // align to a frame, then sample the top-left region
        @(posedge clk);
        while (!frame_start) @(posedge clk);

        // capture until we've passed RGN_H lines
        while (dut.timing.vcnt < RGN_H) begin
            x = dut.timing.hcnt;
            y = dut.timing.vcnt;
            if (y < RGN_H && x < RGN_W)
                cap[y][x] = (red != 8'h00);
            @(posedge clk);
        end

        // ---- rigorous per-pixel check against an independent font lookup ----
        for (y = 0; y < RGN_H; y = y + 1) begin
            for (x = 0; x < RGN_W; x = x + 1) begin
                ch     = textchk[(y/8) * COLS + (x/8)];
                gy     = y % 8;
                gx     = x % 8;
                frow   = fontchk[ch*8 + gy];
                expbit = frow[7 - gx];
                if (cap[y][x] !== expbit) errors = errors + 1;
            end
        end

        // ---- ASCII-art render of the captured region ----
        $display("=== text-mode video: top-left %0dx%0d region ===", RGN_W, RGN_H);
        for (y = 0; y < RGN_H; y = y + 1) begin
            $write("  ");
            for (x = 0; x < RGN_W; x = x + 1) $write("%s", cap[y][x] ? "#" : " ");
            $write("\n");
        end

        $display("per-pixel mismatches vs font lookup: %0d", errors);
        if (errors == 0)
            $display("RESULT: TEXT-VIDEO PASS");
        else
            $display("RESULT: TEXT-VIDEO FAIL");
        $finish;
    end
endmodule
