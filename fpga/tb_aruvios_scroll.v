// Hardware-scroll test: AruviOS prints 70 numbered lines to the scrolling text
// console; the screen (60 rows) should end up showing the most recent lines, with
// the earliest scrolled off the top. We sample the video (which applies the
// hardware scroll) at the top and bottom visible rows, decode the 2-digit line
// numbers against the font, and check the window scrolled correctly.
//
//   AruviOS/kernel-rv32/build_soc.sh
//   iverilog -g2012 -o scroll.vvp fpga/tb_aruvios_scroll.v fpga/aruvix_soc.v \
//        AruviCore/cpu/*.v AruviCore/memory/ram.v AruviCore/io/gpio.v \
//        AruviCore/io/uart_tx.v AruviCore/io/uart_rx.v AruviCore/io/mtimer.v \
//        AruviCore/io/spi_master.v AruviCore/io/video_timing.v \
//        AruviCore/io/text_vram.v AruviCore/io/ps2_kbd.v
//   vvp scroll.vvp

`timescale 1ns/1ps

module tb_aruvios_scroll;
    reg clk = 0, rst_n_btn = 1, rx = 1;
    wire [7:0] led; wire uart_tx_pin;
    wire vid_de, vid_hsync, vid_vsync;
    wire [7:0] vid_red, vid_green, vid_blue;
    integer i, x, y, b;
    localparam integer BAUD = 115200, BIT_NS = 1000000000/BAUD, COLS = 80;

    aruvix_soc #(.CLK_HZ(25_000_000), .BAUD(BAUD),
                 .FONT_FILE("fpga/fontrom.hex")) dut (
        .clk(clk), .rst_n_btn(rst_n_btn),
        .uart_rx_pin(rx), .ps2_clk_pin(1'b1), .ps2_dat_pin(1'b1),
        .led(led), .uart_tx_pin(uart_tx_pin),
        .spi_sclk(), .spi_mosi(), .spi_miso(1'b1), .spi_cs_n(),
        .vid_de(vid_de), .vid_hsync(vid_hsync), .vid_vsync(vid_vsync),
        .vid_red(vid_red), .vid_green(vid_green), .vid_blue(vid_blue)
    );
    always #20 clk = ~clk;

    task send_byte(input [7:0] bb);
        integer k; begin
            rx=1'b0; #(BIT_NS);
            for (k=0;k<8;k=k+1) begin rx=bb[k]; #(BIT_NS); end
            rx=1'b1; #(BIT_NS); #(BIT_NS*3);
        end
    endtask
    task send_str(input [8*8-1:0] s, input integer n);
        integer j; begin
            for (j=0;j<n;j=j+1) send_byte(s[8*(n-1-j) +: 8]); send_byte(8'h0d);
        end
    endtask

    reg [7:0] last0=0,last1=0,uc; reg prompt_seen=0; integer ub;
    initial begin
        forever begin
            @(negedge uart_tx_pin); #(BIT_NS/2+BIT_NS);
            uc=0; for (ub=0;ub<8;ub=ub+1) begin uc[ub]=uart_tx_pin; #(BIT_NS); end
            last1=last0; last0=uc;
            if (last1=="$" && last0==" ") prompt_seen=1'b1;
            #(BIT_NS/2);
        end
    end

    // capture the whole visible frame's cells (mono) at 80x60
    reg cell_on [0:59][0:1];   // we only need the first 2 columns (2-digit numbers)
    reg [7:0] fontchk [0:256*8-1];

    // decode one 8x8 cell (given its 8 mono rows x 8 cols) to a digit 0-9, or 0xFF
    function [7:0] decode_digit(input integer crow, input integer ccol);
        integer d, gy, gx; reg [7:0] frow; reg match; reg pix;
        begin
            decode_digit = 8'hFF;
            for (d = 0; d < 10; d = d + 1) begin
                match = 1'b1;
                for (gy = 0; gy < 8; gy = gy + 1) begin
                    frow = fontchk[(8'h30+d)*8 + gy];
                    for (gx = 0; gx < 8; gx = gx + 1) begin
                        pix = capfull[crow*8+gy][ccol*8+gx];
                        if (pix !== frow[7-gx]) match = 1'b0;
                    end
                end
                if (match) decode_digit = d[7:0];
            end
        end
    endfunction

    // full capture buffer for the two leftmost columns (16 px) over all 480 lines
    reg capfull [0:479][0:15];
    integer topnum, botnum, r;
    reg [7:0] d0, d1;

    initial begin
        $readmemh("fpga/fontrom.hex", fontchk);
        for (i=0;i<32768;i=i+1) dut.ram_i.mem[i]=32'h0;
        $readmemh("fpga/aruvios.hex", dut.ram_i.mem, 32'h8000/4);
        rst_n_btn=0; #400; rst_n_btn=1;

        i=0; while (!prompt_seen && i<8_000_000) begin @(posedge clk); i=i+1; end
        $display("[tb] shell up; running 'lines 70'");

        prompt_seen=1'b0;
        send_str("lines 70", 8);
        i=0; while (!prompt_seen && i<20_000_000) begin @(posedge clk); i=i+1; end
        $display("[tb] done; sampling scrolled screen");

        // capture one full frame (leftmost 16 px of every line)
        @(posedge clk);
        while (!(dut.text_i.timing.hcnt==0 && dut.text_i.timing.vcnt==0)) @(posedge clk);
        while (dut.text_i.timing.vcnt < 480) begin
            x = dut.text_i.timing.hcnt; y = dut.text_i.timing.vcnt;
            if (y < 480 && x >= 2 && x < 18) capfull[y][x-2] = (vid_red != 8'h00); // -2: pixel pipeline latency
            @(posedge clk);
        end

        // decode the number at the top visible row (0) and near the bottom (58)
        d0 = decode_digit(0, 0); d1 = decode_digit(0, 1);
        topnum = (d0==8'hFF||d1==8'hFF) ? -1 : d0*10 + d1;
        d0 = decode_digit(58, 0); d1 = decode_digit(58, 1);
        botnum = (d0==8'hFF||d1==8'hFF) ? -1 : d0*10 + d1;

        $display("=== hardware-scroll: printed 70 lines (00..69) ===");
        $write("top visible rows:\n");
        for (r = 0; r < 24; r = r + 1) begin
            $write("  "); for (x=0;x<16;x=x+1) $write("%s", capfull[r][x]?"#":" "); $write("\n");
        end
        $display("decoded: top row number = %0d, row-58 number = %0d", topnum, botnum);

        // Window shows the most recent 60 lines. 70 lines (00..69) + a trailing
        // empty cursor line: content 69 lands on visible row 58, so the top row is
        // line 11. Require the top scrolled past line 0 and line 69 is on row 58.
        if (topnum == 11 && botnum == 69)
            $display("RESULT: SCROLL PASS");
        else
            $display("RESULT: SCROLL FAIL");
        $finish;
    end
endmodule
