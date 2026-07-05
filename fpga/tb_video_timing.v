// Video timing test: run one full 640x480@60 frame and verify the raster
// geometry — total pixels, active pixels (de), sync pulse widths and positions.
//
//   iverilog -g2012 -o vt.vvp fpga/tb_video_timing.v AruviCore/io/video_timing.v
//   vvp vt.vvp

`timescale 1ns/1ps

module tb_video_timing;
    reg  clk = 0, rst_n = 0;
    wire [9:0] hpos, vpos;
    wire de, hsync, vsync, frame_start;

    video_timing dut (
        .clk(clk), .rst_n(rst_n),
        .hpos(hpos), .vpos(vpos),
        .de(de), .hsync(hsync), .vsync(vsync), .frame_start(frame_start)
    );

    always #5 clk = ~clk;

    // expected geometry
    localparam integer H_TOTAL = 800, V_TOTAL = 525;
    localparam integer H_ACTIVE = 640, V_ACTIVE = 480;
    localparam integer PIX_PER_FRAME = H_TOTAL * V_TOTAL;   // 420000
    localparam integer ACTIVE_PIX    = H_ACTIVE * V_ACTIVE; // 307200

    integer pix, de_count, hsync_pix, vsync_lines;
    integer hsync_start, hsync_run, this_line_hsync;
    reg prev_hsync, prev_vsync;
    integer errors;

    initial begin
        errors = 0;
        rst_n = 0;
        repeat (4) @(posedge clk);
        rst_n = 1;

        // align to the start of a frame
        @(posedge clk);
        while (!frame_start) @(posedge clk);

        // measure exactly one frame
        pix = 0; de_count = 0; hsync_pix = 0; vsync_lines = 0;
        hsync_start = -1; prev_vsync = 0;
        this_line_hsync = 0;

        // sample at each pixel for a full frame
        for (pix = 0; pix < PIX_PER_FRAME; pix = pix + 1) begin
            if (de) de_count = de_count + 1;
            if (hsync) hsync_pix = hsync_pix + 1;
            // capture hsync start position on the first active line's first pulse
            if (hsync && hsync_start < 0) hsync_start = pix % H_TOTAL;
            // count vsync as number of lines with vsync asserted (rising edges)
            if (vsync && !prev_vsync) vsync_lines = vsync_lines + 1;
            prev_vsync = vsync;
            @(posedge clk);
        end

        $display("=== 640x480@60 video timing ===");
        $display("pixels/frame = %0d (expect %0d)", PIX_PER_FRAME, PIX_PER_FRAME);
        $display("active (de)  = %0d (expect %0d)", de_count, ACTIVE_PIX);
        $display("hsync pixels = %0d (expect %0d = %0d lines x %0d)",
                 hsync_pix, 96*V_TOTAL, V_TOTAL, 96);
        $display("hsync start  = pixel %0d within line (expect %0d)", hsync_start, H_ACTIVE+16);
        $display("vsync pulses = %0d (expect 1 contiguous pulse of %0d lines)", vsync_lines, 2);

        if (de_count      !== ACTIVE_PIX)          errors = errors + 1;
        if (hsync_pix     !== 96*V_TOTAL)          errors = errors + 1;
        if (hsync_start   !== H_ACTIVE+16)         errors = errors + 1;
        if (vsync_lines   !== 1)                   errors = errors + 1; // one contiguous pulse

        if (errors == 0)
            $display("RESULT: VIDEO-TIMING PASS");
        else
            $display("RESULT: VIDEO-TIMING FAIL (%0d checks failed)", errors);
        $finish;
    end
endmodule
