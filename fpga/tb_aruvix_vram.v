// Text-VRAM integration test: the CPU (running fpga/vram_test.s) writes glyph
// codes into the memory-mapped text buffer; the video side reads them on the
// 25 MHz pixel clock and paints the screen. After the CPU halts we sample the
// frame's top-left region, render it as ASCII art, and check every pixel against
// an independent font lookup of the expected text ("ARUVIX" at cell 0). This
// proves the full MMIO -> VRAM -> (clock-domain crossing) -> video path.
//
//   fpga/gen_firmware.sh fpga/vram_test.s fpga/vram_test.hex
//   iverilog -g2012 -o vram.vvp fpga/tb_aruvix_vram.v fpga/aruvix_soc.v \
//        AruviCore/cpu/*.v AruviCore/memory/ram.v AruviCore/io/gpio.v \
//        AruviCore/io/uart_tx.v AruviCore/io/uart_rx.v AruviCore/io/mtimer.v \
//        AruviCore/io/spi_master.v AruviCore/io/video_timing.v \
//        AruviCore/io/text_vram.v
//   vvp vram.vvp

`timescale 1ns/1ps

module tb_aruvix_vram;
    reg clk = 0, rst_n_btn = 1;
    wire [7:0] led;
    wire uart_tx_pin;
    wire vid_de, vid_hsync, vid_vsync;
    wire [7:0] vid_red, vid_green, vid_blue;
    integer i, x, y;

    aruvix_soc #(.CLK_HZ(25_000_000), .BAUD(115200),
                 .FONT_FILE("fpga/fontrom.hex")) dut (
        .clk(clk), .rst_n_btn(rst_n_btn),
        .uart_rx_pin(1'b1), .led(led), .uart_tx_pin(uart_tx_pin),
        .spi_sclk(), .spi_mosi(), .spi_miso(1'b1), .spi_cs_n(),
        .vid_de(vid_de), .vid_hsync(vid_hsync), .vid_vsync(vid_vsync),
        .vid_red(vid_red), .vid_green(vid_green), .vid_blue(vid_blue)
    );

    always #20 clk = ~clk; // 25 MHz (also the pixel clock)

    // independent font + expected text for checking
    reg [7:0] fontchk [0:256*8-1];
    localparam integer COLS = 80;
    localparam integer RGN_W = 56;   // 7 char columns
    localparam integer RGN_H = 8;    // 1 char row
    reg cap [0:RGN_H-1][0:RGN_W-1];
    reg [7:0] exptext [0:6];
    reg [7:0] ch, frow; reg expbit; integer gx, gy, errors;

    initial begin
        $readmemh("fpga/fontrom.hex", fontchk);
        exptext[0]="A"; exptext[1]="R"; exptext[2]="U"; exptext[3]="V";
        exptext[4]="I"; exptext[5]="X"; exptext[6]=" ";
        errors = 0;

        for (i = 0; i < 32768; i = i + 1) dut.ram_i.mem[i] = 32'h0;
        $readmemh("fpga/vram_test.hex", dut.ram_i.mem, 32'h8000/4);

        rst_n_btn = 0; #400; rst_n_btn = 1;

        // let the CPU clear VRAM + write the message, then halt
        i = 0;
        while (!dut.halted && i < 4_000_000) begin @(posedge clk); i = i + 1; end
        $display("[tb] CPU halted=%b after %0d cycles", dut.halted, i);

        // align to the next frame, then capture the top-left region
        @(posedge clk);
        while (!(dut.text_i.timing.hcnt == 0 && dut.text_i.timing.vcnt == 0))
            @(posedge clk);
        while (dut.text_i.timing.vcnt < RGN_H) begin
            x = dut.text_i.timing.hcnt;
            y = dut.text_i.timing.vcnt;
            if (y < RGN_H && x >= 2 && x < RGN_W+2) cap[y][x-2] = (vid_red != 8'h00); // -2: pixel pipeline latency
            @(posedge clk);
        end

        // check every captured pixel against the expected glyph
        for (y = 0; y < RGN_H; y = y + 1)
            for (x = 0; x < RGN_W; x = x + 1) begin
                ch     = exptext[x/8];
                gy     = y % 8;
                gx     = x % 8;
                frow   = fontchk[ch*8 + gy];
                expbit = frow[7 - gx];
                if (cap[y][x] !== expbit) errors = errors + 1;
            end

        $display("=== text-VRAM: CPU wrote \"ARUVIX\", video render ===");
        for (y = 0; y < RGN_H; y = y + 1) begin
            $write("  ");
            for (x = 0; x < RGN_W; x = x + 1) $write("%s", cap[y][x] ? "#" : " ");
            $write("\n");
        end
        $display("per-pixel mismatches vs expected glyphs: %0d", errors);
        if (dut.halted && errors == 0)
            $display("RESULT: VRAM PASS");
        else
            $display("RESULT: VRAM FAIL");
        $finish;
    end
endmodule
